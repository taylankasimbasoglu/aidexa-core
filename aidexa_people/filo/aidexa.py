"""EXA-144: Araç ve Filo'nun AIDEXA bağı; uçlar, yetki ve hatırlatıcı yalnız buradan bağlanır."""
import os
import re

from ..domain import Forbidden, Invalid, indirme_adi
from ..hassas import BELGE_GOVDE
from .eposta import Hatirlatici, Posta
from .hizmet import Filo
from .telefon import CEREZ, OMUR, Telefon
from .veri import S

ANAHTAR = 'AIDEXA_FILO_ACIK'
AKTAR_GOVDE = 900_000  # Nginx sınırı 1 MB


def acik(env=None): return (os.environ if env is None else env).get(ANAHTAR, '') == '1'


class Bildirimler:
    """Ortak zildeki (KAR-062) 'Araç ve Filo' grubu. Süresi geçen iş ile onay bekleyen kayıt, sonuçlanana kadar "acil"dir; kişi bunları kapatamaz."""
    grup, ad = 'filo', 'Araç ve Filo'
    def __init__(self, store): self.store = store
    def liste(self, sub):
        with self.store.tx() as c:
            L = c.execute(f'SELECT id,anahtar,metin,adres,tarih,at,okundu_at IS NOT NULL AS okundu FROM {S}filo_bildirim WHERE kisi=%s ORDER BY okundu_at IS NOT NULL,id DESC LIMIT 100', (sub,)).fetchall()
            n = c.execute(f'SELECT count(*) AS n FROM {S}filo_bildirim WHERE kisi=%s AND okundu_at IS NULL', (sub,)).fetchone()['n']
            bekleyen = {r['k'] for r in c.execute(f"""SELECT no AS k FROM {S}filo_servis WHERE durum='Açıldı' UNION ALL SELECT 'tel'||id FROM {S}filo_telefon WHERE durum='Bekliyor'
                UNION ALL SELECT 't'||t.id||'-'||to_char(t.bitis,'YYYY-MM-DD')||'-x' FROM {S}filo_tarih t JOIN {S}filo_arac a ON a.id=t.arac AND a.aktif""").fetchall()}
        out = []
        for r in L:
            k = r['anahtar']; gec = re.match(r't[0-9]+-[0-9]{4}-[0-9]{2}-[0-9]{2}-x', k); kok = gec[0] if gec else k
            acil = kok in bekleyen; bekleyen.discard(kok)  # gecikme her gün yeniden yazılır; yalnız en yenisi acildir
            out.append({'anahtar': str(r['id']), 'metin': r['metin'], 'simge': 'gecikme' if gec else 'onay' if acil else 'yaklasan' if r['tarih'] else 'filo', 'zaman': r['at'], 'okundu': r['okundu'], 'adres': r['adres'], 'son': r['tarih'], 'acil': acil})
        return {'okunmamis': n, 'satirlar': out}
    def okundu(self, sub, anahtar, okundu=True):
        with self.store.tx() as c: c.execute(f'UPDATE {S}filo_bildirim SET okundu_at=' + ('clock_timestamp()' if okundu else 'NULL') + ' WHERE kisi=%s AND (okundu_at IS NULL)=%s' + ('' if anahtar is None else ' AND id=%s'), (sub, okundu) if anahtar is None else (sub, okundu, int(anahtar)))


def bagla(app, prefix, store, hassas, hr, kim, body, wrap, public_origin, istek):
    """kim(): (kişi, portal rolleri, yetki kararı). Her uç kendi yetkisini hizmet içinde yeniden denetler."""
    posta = Posta(); h = Filo(store, hassas, hr, posta.acik); hatirlatici = Hatirlatici(store, public_origin, posta)
    app.extensions['aidexa_filo'] = h.erisim
    def filo_oku(): r = h.oku(*kim()); hatirlatici.uyan(); return r
    def filo_islem(): k = kim(); istek.max_content_length = 65536; return h.islem(*k, body(65536))  # portal genel sınırı 16 KB
    def filo_aktar(): k = kim(); istek.max_content_length = AKTAR_GOVDE; return h.aktar(*k, body(AKTAR_GOVDE))
    def filo_dosya_ekle(ident): k = kim(); istek.max_content_length = BELGE_GOVDE; return h.dosya_ekle(*k, ident, body(BELGE_GOVDE))
    def filo_dosya_indir(ident):
        ad, bicim, veri = h.dosya_indir(*kim(), ident); r = app.response_class(veri, mimetype=bicim)
        # Resim sayfada açılır: başlık yoksa tarayıcı gösterir. İndirmede ad ortak işlevle verilir.
        if istek.args.get('goster') != '1' or bicim == 'application/pdf': indirme_adi(r, ad)
        r.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"; r.headers['Cache-Control'] = 'no-store'; return r
    # Telefon uçları oturumsuzdur: kişi onaylı telefonun çereziyle tanınır. Yazmalar yalnız bu sitenin sayfasından ve JSON olarak kabul edilir.
    tel = Telefon(h); cerez = lambda: istek.cookies.get(CEREZ)
    def tel_yanit(veri, anahtar=None):
        r = app.json.response(veri); r.headers['Cache-Control'] = 'no-store'
        if anahtar: r.set_cookie(CEREZ, anahtar, max_age=OMUR, secure=True, httponly=True, samesite='Strict', path='/')
        return r
    def tel_govde(sinir=8192):
        istek.max_content_length = sinir
        if istek.headers.get('Origin') != public_origin or istek.headers.get('Sec-Fetch-Site') not in (None, 'same-origin'): raise Forbidden('İstek bu sayfadan gönderilmedi')
        d = istek.get_json(silent=True) if istek.is_json else None
        if not isinstance(d, dict): raise Invalid('JSON nesnesi gerekli')
        return d
    def filo_telefon(): v = tel.oku(cerez()); return tel_yanit(v, cerez() if v['durum'] == 'onayli' else None)
    def filo_telefon_kayit(): a, v = tel.kaydol(cerez(), istek.headers.get('User-Agent'), tel_govde()); return tel_yanit(v, a)
    def filo_telefon_islem(): return tel_yanit(tel.islem(cerez(), tel_govde()))
    def filo_telefon_dosya(): return tel_yanit(tel.dosya(cerez(), tel_govde(BELGE_GOVDE)))
    for yontem, yol, fn in (('POST', '/telefon/dosya', filo_telefon_dosya), ('GET', '/telefon', filo_telefon), ('POST', '/telefon/kayit', filo_telefon_kayit), ('POST', '/telefon/islem', filo_telefon_islem)): app.add_url_rule(prefix + '/filo' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
    for yontem, yol, fn in (('GET', '', filo_oku), ('POST', '/islem', filo_islem), ('POST', '/aktar', filo_aktar), ('PUT', '/dosya/<ident>', filo_dosya_ekle), ('GET', '/dosya/<ident>', filo_dosya_indir)): app.add_url_rule(prefix + '/filo' + yol, 'people_v1_' + fn.__name__, wrap(fn), methods=[yontem])
    if os.environ.get('AIDEXA_FILO_HATIRLATICI', '1') == '1' and not app.testing: hatirlatici.uyan()
