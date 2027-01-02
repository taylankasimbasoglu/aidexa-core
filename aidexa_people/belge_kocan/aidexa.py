"""EXA-114: Belge Koçan'ın AIDEXA bağı; uçlar ve ortak zildeki grubu yalnız buradan bağlanır."""
import os

from .hizmet import SAYFA, BelgeKocan
from .veri import S

ANAHTAR = 'AIDEXA_BELGE_KOCAN_VERI_ACIK'  # 3. aşama bitince açılır (K-98); AIDEXA_BELGE_KOCAN_ACIK örnek verili prototiptir
GOVDE = 950_000  # Nginx sınırı 1 MB


def acik(env=None): return (os.environ if env is None else env).get(ANAHTAR, '') == '1'


class Bildirimler:
    """KAR-062: ortak bildirim zilindeki 'Belge Koçan Yönetimi' grubu."""
    grup, ad = 'belge-kocan', 'Belge Koçan Yönetimi'
    def __init__(self, store): self.store = store
    def liste(self, sub):
        with self.store.tx() as c:
            L = c.execute('SELECT id,baslik,metin,ekran,at,okundu_at IS NOT NULL AS okundu FROM ' + S + 'bildirim WHERE kisi=%s ORDER BY okundu_at IS NOT NULL,id DESC LIMIT 100', (sub,)).fetchall()
            n = c.execute('SELECT count(*) AS n FROM ' + S + 'bildirim WHERE kisi=%s AND okundu_at IS NULL', (sub,)).fetchone()['n']
        return {'okunmamis': n, 'satirlar': [{'anahtar': str(r['id']), 'metin': r['baslik'] + (' · ' + r['metin'] if r['metin'] else ''), 'baslik': r['baslik'], 'tur': self.ad, 'simge': 'belge-kocan', 'acil': False, 'zaman': r['at'], 'okundu': r['okundu'], 'adres': SAYFA + '/' + r['ekran'], 'son': None} for r in L]}
    def okundu(self, sub, anahtar, okundu):
        with self.store.tx() as c: c.execute('UPDATE ' + S + 'bildirim SET okundu_at=CASE WHEN %s THEN clock_timestamp() END WHERE kisi=%s AND (okundu_at IS NULL)=%s' + ('' if anahtar is None else ' AND id=%s'), (okundu, sub, okundu) if anahtar is None else (okundu, sub, okundu, int(anahtar)))


def bagla(app, prefix, store, kim, body, wrap, istek):
    """kim(): (kişi, portal rolleri, yetki kararı). Her uç kendi yetkisini hizmet içinde yeniden denetler."""
    h = BelgeKocan(store)
    def buyuk(): istek.max_content_length = GOVDE; return body(GOVDE)  # portal genel sınırı 16 KB; Excel satırları büyür
    def belge_kocan_oku(): return h.oku(*kim(), istek.args.get('gorev'))
    def belge_kocan_islem(): k = kim(); return h.islem(*k, buyuk())
    def belge_kocan_denetle(): k = kim(); return h.denetle(*k, buyuk())
    def belge_kocan_kullanim(): return h.yapraklar(*kim(), istek.args.get('gorev'), istek.args.get('bas'), istek.args.get('son'))
    def belge_kocan_cikti(): k = kim(); return h.cikti(*k, body())
    def belge_kocan_logo():
        v = h.logo(*kim(), istek.args.get('gorev')); return app.response_class(v[0], mimetype=v[1])
    for yontem, yol, fn in (('GET', '/logo', belge_kocan_logo), ('GET', '/kullanim', belge_kocan_kullanim), ('POST', '/cikti', belge_kocan_cikti), ('GET', '', belge_kocan_oku), ('POST', '/islem', belge_kocan_islem), ('POST', '/denetle', belge_kocan_denetle)):
        app.add_url_rule(prefix + '/belge-kocan' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
