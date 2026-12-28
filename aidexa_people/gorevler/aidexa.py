"""Görevler modülünün AIDEXA bağı (A-267): oturum, işlem kaydı, bildirim, İşe Başlatma ve adresler yalnız buradan geçer."""
import os
from pathlib import Path

from ..db import gecmis_kimligi
from ..onboarding import task_changed, task_plan
from .hizmet import Gorevler

IK = ('insan-kaynaklari', 'İnsan Kaynakları Yönetimi')


def acik(env=None):
    """Yeni ekran hazır olana kadar yeni uçlar kapalıdır; bugünkü ekran değişmeden çalışır."""
    return (os.environ if env is None else env).get('AIDEXA_GOREVLER_YENI', '') == '1'


EKRAN = Path(__file__).parent / 'ekran'
ORTAK = ('ui-kit.js', 'ui-kit.css', 'tarih-secici.js', 'tarih-secici.css', 'searchable-select.js')  # AIDEXA Design System dosyaları
MODUL = ('gorevler.css', 'ana.js', 'detay.js', 'dom.js', 'efekt.js', 'form.js', 'islem.js', 'kopru.js', 'liste.js', 'menu.js', 'onay.js', 'pano.js', 'simge.js', 'veri.js')
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"


def dosya(ad):
    """Ekranın dosyaları; yalnız listedekiler verilir. Oturum denetimi çağırandadır."""
    from flask import abort, send_from_directory
    if ad not in ('gorevler.html', *MODUL, *ORTAK): abort(404)
    r = send_from_directory(EKRAN.parent.parent / 'static' if ad in ORTAK else EKRAN, ad); r.headers['Content-Security-Policy'] = CSP; return r


class AidexaKapi:
    def __init__(self, store): self.store = store
    def islem(self): return self.store.tx()
    def kisiyi_kilitle(self, c, ben): self.store.lock(c, ben, staff=True)
    def kimlik(self, c, kim, olay='', aciklama=''): gecmis_kimligi(c, kim, olay, aciklama)
    def iz(self, c, kim, hedef, islem): self.store.audit(c, kim, hedef, 'gorev.' + islem)
    def bildir(self, v, kime, gorev, tur, olay, kim): v.bildirim_ekle(kime, gorev, tur, olay, kim)
    def bag_kilitle(self, c, gorev): return task_plan(c, gorev)
    def bag_degisti(self, c, kim, bag, durum): task_changed(c, self.store, kim, bag, durum)


def hizmet(store, katalog=None): return Gorevler(AidexaKapi(store), [IK, *((m['id'], m['title']) for m in katalog or ())])


def uclar(store, katalog, actor, body, istek):
    """api.py'nin ekleyeceği (yöntem, adres, işlev) listesi. actor(True): portal yöneticisi ve doğrulama kodu."""
    h = hizmet(store, katalog)
    def gorev_liste(): return h.liste(actor(), istek.args.get('gorunum', 'acik'))
    def gorev_secenek(): return h.secenekler(actor())
    def gorev_tek(ident): return h.tek(actor(), ident)
    def gorev_gecmis(ident): return h.gecmis(actor(), ident)
    def gorev_olustur(ident): return h.olustur(actor(), ident, body())
    def gorev_islem(ident): return h.islem(actor(), ident, body())
    def gorev_kisisel(ident): return h.kisisel(actor(), ident, body())
    def gorev_grup(ident): return h.grup_yaz(actor(), ident, body())
    def gorev_grup_sil(ident): a = actor(); body(); return h.grup_sil(a, ident)
    def gorev_bildirim(): return h.bildirimler(actor())
    def gorev_okundu(): return h.okundu(actor(), body())
    def gorev_tanim(): actor(True); return h.tanimlar()
    def gorev_ayar(): return h.ayar_yaz(actor(True), body())
    def gorev_ekip(ident): return h.ekip_yaz(actor(True), ident, body())
    def gorev_dosya(ident): actor(); return dosya(ident) if ident != 'gorevler.html' else dosya('')
    return [('GET', '/gorevler', gorev_liste), ('GET', '/gorevler/dosya/<ident>', gorev_dosya), ('GET', '/gorevler/secenekler', gorev_secenek), ('GET', '/gorevler/bildirimler', gorev_bildirim), ('PUT', '/gorevler/bildirimler', gorev_okundu),
            ('GET', '/gorevler/kayit/<ident>', gorev_tek), ('PUT', '/gorevler/kayit/<ident>', gorev_olustur), ('PATCH', '/gorevler/kayit/<ident>', gorev_islem), ('GET', '/gorevler/kayit/<ident>/gecmis', gorev_gecmis),
            ('PATCH', '/gorevler/kayit/<ident>/kisisel', gorev_kisisel), ('PUT', '/gorevler/gruplar/<ident>', gorev_grup), ('DELETE', '/gorevler/gruplar/<ident>', gorev_grup_sil),
            ('GET', '/admin/gorevler/tanimlar', gorev_tanim), ('PUT', '/admin/gorevler/ayarlar', gorev_ayar), ('PUT', '/admin/gorevler/ekipler/<ident>', gorev_ekip)]
