"""EXA-16: Dokümantasyon Yönetimi'nin AIDEXA bağı; uçlar ve ortak zildeki bildirimler yalnız buradan bağlanır."""
import os

from .hizmet import KISISEL, SAYFA, Dokumantasyon
from .veri import Depo, S

ANAHTAR = 'AIDEXA_DOKUMANTASYON_ACIK'
GOVDE = 262144  # portal genel sınırı 16 KB; yetki listesi bütün yöneticileri taşıyabilir


def acik(env=None): return (os.environ if env is None else env).get(ANAHTAR, '') == '1'


class Bildirimler:
    """KAR-062: ortak bildirim zilindeki 'Dokümantasyon Yönetimi' grubu."""
    grup, ad = 'dokuman', 'Dokümantasyon Yönetimi'
    def __init__(self, store): self.store = store
    def _sonradan(self, v, sub):
        """Onaylayan, talep geldikten sonra değişmiş olabilir: yeni yönetici ya da izin başlayınca vekil. Kişi zile baktığında, haberi yoksa yazılır."""
        L = v.talep_acik() if v.gorevli(sub) else []
        if not L: return
        k = v.kurum()
        for t in L:
            if not k.onaylar_mi(t['durum'], t['birim'], t['kisi'], sub): continue
            a = k.onaylayan(t['durum'], t['birim'], t['kisi'])
            v.bildir(sub, f"talep:{t['id']}:{t['durum']}", t['ad'], t['tur'] + ' talebi onayınızı bekliyor' + ('' if a == sub else f" ({k.kisiler[a]['ad']} vekili)"), 'talep', True)
    def liste(self, sub):
        with self.store.tx() as c:
            self._sonradan(Depo(c), sub)
            L = c.execute('SELECT id,baslik,metin,ekran,acil,at,okundu_at IS NOT NULL AS okundu FROM ' + S + 'bildirim WHERE kisi=%s ORDER BY okundu_at IS NOT NULL,id DESC LIMIT 100', (sub,)).fetchall()
            n = c.execute('SELECT count(*) AS n FROM ' + S + 'bildirim WHERE kisi=%s AND okundu_at IS NULL', (sub,)).fetchone()['n']
        # Talep ve yetki işleri Kalite yetkisi olmayan kişiye de gelir; o adres herkese açılır
        return {'okunmamis': n, 'satirlar': [{'anahtar': str(r['id']), 'metin': r['baslik'] + ': ' + r['metin'], 'baslik': r['baslik'], 'tur': 'Doküman', 'simge': 'onay' if r['acil'] else 'arsiv', 'acil': r['acil'], 'zaman': r['at'], 'okundu': r['okundu'],
                                              'adres': (SAYFA if r['ekran'] in ('genel', 'kutuphane') else KISISEL) + '#' + r['ekran'], 'son': None} for r in L]}
    def okundu(self, sub, anahtar, okundu):
        with self.store.tx() as c: c.execute('UPDATE ' + S + 'bildirim SET okundu_at=CASE WHEN %s THEN clock_timestamp() END WHERE kisi=%s AND (okundu_at IS NULL)=%s' + ('' if anahtar is None else ' AND id=%s'), (okundu, sub, okundu) if anahtar is None else (okundu, sub, okundu, int(anahtar)))


def talep_rolu(store, sub):
    """Benim Sayfam'daki 'Talep' listesinde doküman satırı: talep rolü olan kişi, birim yöneticisi ve vekili görür. Yönetici talep rolünü oradan verir, onayını oradan yapar."""
    with store.tx() as c: return bool(Depo(c).gorevli(sub) or c.execute('SELECT 1 AS v FROM ' + S + 'talepci WHERE kisi=%s LIMIT 1', (sub,)).fetchone())


def bagla(app, prefix, store, kim, body, wrap, istek):
    """kim(): (kişi, portal rolleri, yetki kararı). Her uç kendi yetkisini hizmet içinde yeniden denetler."""
    h = Dokumantasyon(store)
    def dokumantasyon_oku(): return h.oku(*kim())
    def dokumantasyon_islem(): k = kim(); istek.max_content_length = GOVDE; return h.islem(*k, body(GOVDE))
    for yontem, yol, fn in (('GET', '', dokumantasyon_oku), ('POST', '/islem', dokumantasyon_islem)):
        app.add_url_rule(prefix + '/dokumantasyon' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
