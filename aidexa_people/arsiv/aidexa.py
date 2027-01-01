"""EXA-151: Arşiv Yönetimi'nin AIDEXA bağı; uçlar ve ana sayfa bildirimleri yalnız buradan bağlanır."""
import os

from .hizmet import SAYFA, Arsiv
from .veri import S

ANAHTAR = 'AIDEXA_ARSIV_ACIK'
GOVDE = 950_000  # Nginx sınırı 1 MB


def acik(env=None): return (os.environ if env is None else env).get(ANAHTAR, '') == '1'


class Bildirimler:
    """Ana sayfadaki bildirim listesinin 'Arşiv Yönetimi' grubu."""
    def __init__(self, store): self.store = store
    def liste(self, sub):
        with self.store.tx() as c:
            L = c.execute('SELECT id,baslik,metin,ekran,kayit,at,okundu_at IS NOT NULL AS okundu FROM ' + S + 'bildirim WHERE kisi=%s ORDER BY okundu_at IS NOT NULL,id DESC LIMIT 100', (sub,)).fetchall()
            n = c.execute('SELECT count(*) AS n FROM ' + S + 'bildirim WHERE kisi=%s AND okundu_at IS NULL', (sub,)).fetchone()['n']
        return {'okunmamis': n, 'satirlar': [{'anahtar': str(r['id']), 'metin': r['baslik'] + (' · ' + r['metin'] if r['metin'] else ''), 'baslik': r['baslik'], 'tur': 'Arşiv Yönetimi', 'simge': 'arsiv', 'zaman': r['at'], 'okundu': r['okundu'], 'adres': SAYFA + '#' + r['ekran'], 'son': None} for r in L]}
    def okundu(self, sub, anahtar):
        with self.store.tx() as c: c.execute('UPDATE ' + S + 'bildirim SET okundu_at=clock_timestamp() WHERE kisi=%s AND okundu_at IS NULL' + ('' if anahtar is None else ' AND id=%s'), (sub,) if anahtar is None else (sub, int(anahtar)))


def bagla(app, prefix, store, kim, body, wrap, istek):
    """kim(): (kişi, portal rolleri, yetki kararı). Her uç kendi yetkisini hizmet içinde yeniden denetler."""
    h = Arsiv(store)
    def buyuk(): istek.max_content_length = GOVDE; return body(GOVDE)  # portal genel sınırı 16 KB; okutulan kodlar, Excel satırları ve form görseli büyür
    def arsiv_oku(): return h.oku(*kim())
    def arsiv_islem(): k = kim(); return h.islem(*k, buyuk())
    def arsiv_denetle(): k = kim(); return h.denetle(*k, buyuk())
    def arsiv_hareket(): return h.hareket(*kim(), istek.args)
    def arsiv_form(form, no): return h.form(*kim(), form, no)
    for yontem, yol, fn in (('GET', '', arsiv_oku), ('POST', '/islem', arsiv_islem), ('POST', '/denetle', arsiv_denetle), ('GET', '/hareket', arsiv_hareket), ('GET', '/form/<form>/<int:no>', arsiv_form)):
        app.add_url_rule(prefix + '/arsiv' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
