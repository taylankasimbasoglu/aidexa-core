"""Beden Ölçü modülünün AIDEXA bağı (A-267): oturum, yetki, işlem kaydı, şifreleme ve adresler yalnız buradan geçer."""
import os
from contextlib import contextmanager
from functools import wraps

from ..domain import indirme_adi
from ..hassas import Kapali
from . import sayfa
from .aile import AileFormu
from .hizmet import Hizmet
from .kuyruk import Kuyruk
from .temel import Conflict, Forbidden, Invalid, Missing, RizaGerek
from .veri import Veri

SLUG = 'clothing-size-request'
ROL = 'access-' + SLUG
ADRES = '/giyim-yardimi/beden-olcu'
ISTEK = 512 * 1024      # Excel satırları parça parça gelir; Nginx sınırı 1 MB
FORM_ISTEK = 256 * 1024  # 30 kişilik form, açıklamalarıyla
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
BASLIK = {'Cache-Control': 'no-store, private', 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Cross-Origin-Resource-Policy': 'same-origin', 'Permissions-Policy': 'camera=(), microphone=(), geolocation=()', 'Content-Security-Policy': CSP}


def acik(env=None):
    """Kullanıcı canlıya almayı onaylayana kadar modül kapalıdır: hiçbir adres, menü ya da iş açılmaz."""
    return (os.environ if env is None else env).get('AIDEXA_BEDEN_OLCU_ACIK', '') == '1'


class HazirDegil(Kapali):
    """Ayar açık ama veritabanı değişikliği (091) uygulanmamış."""
    code = 'hazir_degil'


class AidexaKapi:
    Kapali = Kapali
    def __init__(self, store, hassas): self.store, self.hassas, self.hazir = store, hassas, False
    @contextmanager
    def islem(self):
        with self.store.tx() as c:
            if not self.hazir:  # bir kez kurulu bulununca yeniden sorulmaz
                if not Veri(c).hazir(): raise HazirDegil('Beden Ölçü bu sunucuda henüz hazır değil: veritabanı güncellemesi bekleniyor.')
                self.hazir = True
            yield c
    def hazirla(self): self.hassas.kasa.anahtarlar()  # anahtar yoksa Kapali: şifresiz kayıt tutulmaz
    def iz(self, c, kim, hedef, islem): self.store.audit(c, kim, hedef, ('beden.' + islem)[:64])
    def sifrele(self, c, tablo, alan, kisi, veri): return self.hassas.sifrele(c, tablo, alan, kisi, veri)
    def coz(self, no, paket, tablo, alan, kisi): return self.hassas.kasa.ac(no, paket, tablo, alan, kisi)


def kur(store, hassas):
    """(personel işlemleri, aile formu, kuyruk)."""
    kapi = AidexaKapi(store, hassas); h = Hizmet(kapi); k = Kuyruk(kapi, h.rapor_verisi); h.baslat = k.baslat
    return h, AileFormu(kapi, k.baslat), k


def bagla(app, prefix, store, hassas, actor, body, wrap, public_origin):
    """Bütün adresleri ekler ve kuyruğu başlatır. actor(True): portal yöneticisi ve taze doğrulama kodu."""
    from flask import abort, redirect, render_template, request, session
    from werkzeug.exceptions import HTTPException
    h, form, kuyruk = kur(store, hassas); app.extensions['aidexa_beden_olcu'] = kuyruk

    def yanit(govde, tur, durum=200, **baslik):
        r = app.response_class(govde, durum, mimetype=tur); r.headers.update({**BASLIK, 'Referrer-Policy': 'no-referrer', **baslik}); return r
    def dosya(ad, izinli):
        if ad not in izinli: abort(404)
        return yanit(sayfa.icerik(ad), sayfa.tur(ad), **{'Cache-Control': 'no-cache'})

    def kim(page=False):
        """(kişi, yönetici mi, salt okunur mu). Bütün kayıtları görmek için portal yöneticisi ve taze doğrulama kodu gerekir."""
        a, roller = actor(with_roles=True)
        if ROL not in roller: raise Forbidden('Bu sayfaya erişim yetkiniz bulunmuyor.')
        if 'portal-admin' in roller: return actor(True, page=page), True, False
        k = app.extensions['aidexa_yetki_v1'](a) if app.extensions.get('aidexa_yetki_v1') else None
        return a, False, bool(k and max(k.uygulamalar().get(SLUG, {}).values(), default=0) < 2)
    def tamsayi(ad):
        v = request.args.get(ad)
        if v is None or v == '': return None
        if not v.isascii() or not v.isdigit() or len(v) > 15: raise Invalid('Geçersiz kayıt')
        return int(v)

    # ---------- personel paneli ----------
    def beden_sayfa():
        try: kim(page=True)
        except HTTPException as e:
            if e.code == 401: session.clear(); return redirect('/giris')
            if e.response is not None or e.code != 403: raise
            return hata_sayfasi('Bu sayfaya erişim yetkiniz bulunmuyor.')
        except Forbidden as e: return hata_sayfasi(str(e))
        return yanit(sayfa.icerik('panel.html'), 'text/html')
    def hata_sayfasi(ileti):
        r = app.make_response((render_template('portal.html', view='error', message=ileti, name=session.get('name') or '', csrf=session.get('csrf')), 403)); r.headers['Cache-Control'] = 'no-store'; return r
    def beden_durum():
        a, y, salt = kim(); return {**h.durum(a, y, tamsayi('dag'), request.args.get('sonra') or None, salt), 'csrf': session.get('csrf')}
    def beden_islem():
        a, y, salt = kim(); request.max_content_length = ISTEK  # portal genel sınırı 16 KB; yalnız bu uçta açılır
        return h.islem(a, y, body(ISTEK), salt)
    def beden_dosya(ad): kim(); return dosya(ad, sayfa.PANEL)
    def indir(ad, veri):
        r = yanit(veri, 'application/pdf' if ad.endswith('.pdf') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', **{'Content-Security-Policy': "default-src 'none'; sandbox"}); indirme_adi(r, ad); return r
    def beden_is_indir(i): a, y, _ = kim(); return indir(*h.is_dosyasi(a, y, i))
    def beden_rapor_indir(i): a, y, _ = kim(); return indir(*h.rapor_dosyasi(a, y, i))
    app.add_url_rule(ADRES, 'beden_olcu_sayfa', beden_sayfa)
    for yontem, yol, f in (('GET', '', beden_durum), ('POST', '', beden_islem), ('GET', '/dosya/<ad>', beden_dosya), ('GET', '/is/<int:i>', beden_is_indir), ('GET', '/rapor/<int:i>', beden_rapor_indir)):
        app.add_url_rule(prefix + '/beden-olcu' + yol, 'people_v1_' + f.__name__, wrap(f), methods=[yontem])

    # ---------- aile formu: girişsiz; yalnız aileye özel anahtar açar ----------
    def acik_sar(f):
        """Aileye iç ayrıntı verilmez; ekran kendi dilinde genel bir açıklama gösterir."""
        @wraps(f)
        def call():
            if request.headers.get('Origin') != public_origin or request.headers.get('Sec-Fetch-Site') not in (None, 'same-origin'): abort(403)
            request.max_content_length = FORM_ISTEK
            if not request.is_json or request.content_length is None or request.content_length > FORM_ISTEK: abort(400)
            d = request.get_json(silent=True)
            try: r, durum = (f(d) if isinstance(d, dict) else {'kod': 'hata'}), 200
            except Missing: r, durum = {'kod': 'gecersiz'}, 404
            except Conflict: r, durum = {'kod': 'kapali'}, 409
            except RizaGerek as e: r, durum = {'kod': 'riza', 'error': str(e)}, 400
            except Invalid as e: r, durum = {'kod': 'hata', 'error': str(e)}, 400
            except Exception as e:
                app.logger.warning('Beden Ölçü formu tamamlanamadı: %s', type(e).__name__); r, durum = {'kod': 'hata'}, 503
            x = app.json.response(r); x.status_code = durum; x.headers.update({**BASLIK, 'Referrer-Policy': 'no-referrer'}); return x
        return call
    app.add_url_rule(ADRES + '/form', 'beden_olcu_form', lambda: yanit(sayfa.icerik('form.html'), 'text/html', **{'X-Robots-Tag': 'noindex, nofollow'}))
    app.add_url_rule(ADRES + '/form/dosya/<ad>', 'beden_olcu_form_dosya', lambda ad: dosya(ad, sayfa.FORM))
    app.add_url_rule(ADRES + '/form/ac', 'beden_olcu_form_ac', acik_sar(form.ac), methods=['POST'])
    app.add_url_rule(ADRES + '/form/gonder', 'beden_olcu_form_gonder', acik_sar(form.gonder), methods=['POST'])
    kuyruk.uyan()
