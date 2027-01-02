"""EXA-16: Dokümantasyon Yönetimi'nin AIDEXA bağı; uçlar ve ortak zildeki bildirimler yalnız buradan bağlanır."""
import os

from .belge import onay_anahtari
from .hizmet import KISISEL, SAYFA, Dokumantasyon, Oturum
from .veri import Depo, S

ANAHTAR = 'AIDEXA_DOKUMANTASYON_ACIK'
GOVDE = 262144  # portal genel sınırı 16 KB; yetki listesi bütün yöneticileri taşıyabilir
PARCA_GOVDE = 1048576  # Nginx istek sınırı


def acik(env=None): return (os.environ if env is None else env).get(ANAHTAR, '') == '1'


class Bildirimler:
    """KAR-062: ortak bildirim zilindeki 'Dokümantasyon Yönetimi' grubu."""
    grup, ad = 'dokuman', 'Dokümantasyon Yönetimi'
    def __init__(self, store): self.store = store
    def _sonradan(self, v, sub):
        """Onaylayan, talep geldikten sonra değişmiş olabilir: yeni yönetici ya da izin başlayınca vekil. Kişi zile baktığında, haberi yoksa yazılır."""
        L = v.talep_acik() if v.gorevli(sub) else []; belge = v.onay_gorevlisi(sub) or v.sahipsiz(sub)
        if belge: self._belge_sonradan(v, sub)
        if not L: return
        k = v.kurum()
        for t in L:
            if not k.onaylar_mi(t['durum'], t['birim'], t['kisi'], sub): continue
            a = k.onaylayan(t['durum'], t['birim'], t['kisi'])
            v.bildir(sub, f"talep:{t['id']}:{t['durum']}", t['ad'], t['tur'] + ' talebi onayınızı bekliyor' + ('' if a == sub else f" ({k.kisiler[a]['ad']} vekili)"), 'talep', True)
    def _belge_sonradan(self, v, sub):
        """Doküman onayı ya da yayını kişiye sonradan geçtiyse haber; onay süresi geçtiyse, Ayarlar'da açıksa bir kez hatırlatma."""
        o = Oturum(v.c, sub, (), None); b = o.belgeler
        for d in b.L.values():
            c = d['c']
            if b.devralan(d): v.bildir(sub, f"dok:{d['id']}:devir:{d['sorumlu']}", d['ad'], b.sorumlu(d)[1] + ' artık sorumlu değil, yeni sorumluyu seçin', f"dok-{d['id']}", True)
            if not c or c['durum'] not in ('onay', 'yayin'): continue
            i = b.onay(d); a = b.yayin(d) if i is None else b.onay_sahibi(c, i)
            if a is None: continue
            i = 'yayin' if i is None else i; ek = '' if a == sub else f" ({o.k.kisiler[a]['ad']} vekili)"; n = onay_anahtari(c, i); ekran = f"dok-{d['id']}"
            v.bildir(sub, n, d['ad'], ('Yayınlamanızı' if i == 'yayin' else 'Onayınızı') + ' bekliyor' + ek, ekran, True)
            gun = o.butun_tipler[d['tip']]['onay_gun']
            if i != 'yayin' and o.ayar['onay_hatirlat'] and c['adim_tarih'] and (o.bugun - c['adim_tarih']).days > gun: v.bildir(sub, n + ':gec', d['ad'], f'Onay süresi ({gun} gün) geçti, onayınızı bekliyor' + ek, ekran, True)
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
    """Benim Sayfam'daki 'Talep' listesinde doküman satırı: talep rolü olan kişi, birim yöneticisi, vekili ve sırası gelen doküman onaylayanı görür. Yönetici talep rolünü oradan verir, onayını oradan yapar."""
    with store.tx() as c:
        v = Depo(c)
        if v.gorevli(sub) or c.execute('SELECT 1 AS v FROM ' + S + 'talepci WHERE kisi=%s LIMIT 1', (sub,)).fetchone(): return True
        if not v.onay_gorevlisi(sub): return False
        b = Oturum(c, sub, (), None).belgeler; return any(b.sirada(d) for d in b.L.values())


def bagla(app, prefix, store, hassas, kim, body, wrap, istek):
    """kim(): (kişi, portal rolleri, yetki kararı). Her uç kendi yetkisini hizmet içinde yeniden denetler."""
    from ..ik_uclar import akis
    h = Dokumantasyon(store, hassas)
    def dokumantasyon_oku(): a = istek.args.get('dokuman', ''); return h.oku(*kim(), int(a) if a.isascii() and a.isdigit() and len(a) < 16 else None)
    def dokumantasyon_dosya_baslat(): return h.dosya_baslat(*kim(), body())
    def dokumantasyon_dosya_parca(ident, sira): s = kim()[0]; istek.max_content_length = PARCA_GOVDE; return h.dosyalar.parca(s, ident, sira, body(PARCA_GOVDE))
    def dokumantasyon_dosya_ac(no): return akis(app, *h.dosya_ac(*kim(), no, istek.args.get('islem'), istek.headers.get('Sec-Fetch-Dest', 'empty') == 'empty'))
    def dokumantasyon_islem(): k = kim(); istek.max_content_length = GOVDE; return h.islem(*k, body(GOVDE))
    for yontem, yol, fn in (('GET', '', dokumantasyon_oku), ('POST', '/islem', dokumantasyon_islem), ('POST', '/dosya', dokumantasyon_dosya_baslat), ('POST', '/dosya/<ident>/<int:sira>', dokumantasyon_dosya_parca), ('GET', '/dosya/<int:no>', dokumantasyon_dosya_ac)):
        app.add_url_rule(prefix + '/dokumantasyon' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
