"""Görevler modülünün AIDEXA bağı (A-267): oturum, işlem kaydı, bildirim, İşe Başlatma ve adresler yalnız buradan geçer."""
import os
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

from ..db import gecmis_kimligi
from ..hassas import BELGE_GOVDE, Kapali, belge_adi, belge_coz
from ..calendar_service import revoke
from ..onboarding import task_changed, task_plan
from ..tasks import ACTIONS, new_values
from .hizmet import Gorevler
from .temel import Forbidden, Invalid, Missing, shape
from .veri import Veri

IK = ('insan-kaynaklari', 'İnsan Kaynakları Yönetimi')


def acik(env=None):
    """Yeni ekran hazır olana kadar yeni uçlar kapalıdır; bugünkü ekran değişmeden çalışır."""
    return (os.environ if env is None else env).get('AIDEXA_GOREVLER_YENI', '') == '1'


EKRAN = Path(__file__).parent / 'ekran'
ORTAK = ('ui-kit.js', 'ui-kit.css', 'tarih-secici.js', 'tarih-secici.css', 'searchable-select.js')  # AIDEXA Design System dosyaları
MODUL = ('gorevler.css', 'altcubuk.js', 'ana.js', 'cizelge.js', 'hizli.js', 'toplu.js', 'grafik.js', 'gruplar.js', 'not.js', 'dosyalar.js', 'ekip.js', 'hedef.js', 'etkinlik.js', 'odak.js', 'rapor.js', 'tanim.js', 'otomasyon.js', 'kilavuz.js', 'detay.js', 'dom.js', 'efekt.js', 'form.js', 'islem.js', 'kopru.js', 'liste.js', 'matris.js', 'menu.js', 'onay.js', 'panel.js', 'pano.js', 'simge.js', 'surukle.js', 'takvim.js', 'veri.js')
# Ortak kabuğun kalp düğmesi (KAR-039): İnsan Kaynakları kapalıyken de çalışsın diye aynı dosyalar bu adresten verilir; kopya tutulmaz.
KABUK = {'kalp.css': 'menu.css', 'kalp.js': 'menu.js'}
KABUK_YERI = next((p for p in (EKRAN.parents[2] / 'insan_kaynaklari', EKRAN.parents[2] / 'portal/insan_kaynaklari') if p.is_dir()), None)  # kapsayıcıda ve depoda
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"


def dosya(ad):
    """Ekranın dosyaları; yalnız listedekiler verilir. Oturum denetimi çağırandadır."""
    from flask import abort, send_from_directory
    if ad not in ('gorevler.html', *MODUL, *ORTAK, *KABUK) or (ad in KABUK and not KABUK_YERI): abort(404)
    r = send_from_directory(KABUK_YERI if ad in KABUK else EKRAN.parent.parent / 'static' if ad in ORTAK else EKRAN, KABUK.get(ad, ad)); r.headers['Content-Security-Policy'] = CSP; return r


class HazirDegil(Kapali):
    """Ayar açık ama veritabanı değişiklikleri (080–087) uygulanmamış: ekran bunu ayrı bir durum olarak gösterir."""
    code = 'hazir_degil'


class AidexaKapi:
    Kapali = Kapali
    def __init__(self, store, hassas=None): self.store, self.hassas, self.hazir = store, hassas, False
    @contextmanager
    def islem(self):
        with self.store.tx() as c:
            if not self.hazir:  # bir kez kurulu bulununca yeniden sorulmaz
                if not Veri(c).hazir(): raise HazirDegil('Görevler bu sunucuda henüz hazır değil: veritabanı güncellemesi bekleniyor.')
                self.hazir = True
            yield c
    def kisiyi_kilitle(self, c, ben):
        """Store.lock ile aynı denetim, daha dar kilit: aynı kişinin istekleri sıraya girer ama başkasının ona görev ya da bildirim yazması beklemez; karşılıklı işlemler kilitlenmez."""
        p = Veri(c).kisi_kilitle(ben)
        if not p: raise Missing('Personel kaydı bulunamadı')
        if not p['active'] or p['account_type'] != 'staff': raise Forbidden('Bu işlem için personel kaydı gerekli')
    def kimlik(self, c, kim, olay='', aciklama=''): gecmis_kimligi(c, kim, olay, aciklama)
    def iz(self, c, kim, hedef, islem): self.store.audit(c, kim, hedef, 'gorev.' + islem)
    def bildir(self, v, kime, gorev, tur, olay, kim, etkinlik=None, son=None): v.bildirim_ekle(kime, gorev, tur, olay, kim, etkinlik, son)
    # Etkinlik, Benim Sayfam takvimiyle aynı kayıttır: aynı kilit kullanılır, zamanı değişen ya da kalkan etkinliğin takvim bildirimi oradan da düşer.
    def takvim_kilitle(self, c): c.execute('SELECT pg_advisory_xact_lock(8216005)')
    def takvim_degisti(self, c, eski): revoke(c, [eski])
    def bag_kilitle(self, c, gorev): return task_plan(c, gorev)
    def bag_degisti(self, c, kim, bag, durum): task_changed(c, self.store, kim, bag, durum)

    # Dosyalar Doküman Yönetimi ile aynı kasada şifrelenir; biçim içerikten bulunur (PDF, JPEG, PNG), en çok 700 KB
    def dosya_oku(self, v): return belge_coz(v)
    def dosya_adi(self, ad, bicim): return belge_adi(ad, bicim)
    def dosya_kapali(self):
        """Dosya eklenemiyorsa nedeni, eklenebiliyorsa boş yazı."""
        try: self._kasa().anahtarlar(); return ''
        except Kapali: return 'Dosya ekleme şu anda kapalı: sunucuda şifreleme anahtarı hazır değil. Bağlantı ekleyebilirsiniz.'
    def _kasa(self):
        if not self.hassas: raise Kapali('Dosya ekleme kapalı')
        return self.hassas.kasa
    def sifrele(self, c, alan, veri): self._kasa(); return self.hassas.sifrele(c, 'gorev_dosya', alan, 'gorev', veri)
    def ac(self, no, paket, alan): return self._kasa().ac(no, paket, 'gorev_dosya', alan, 'gorev')


def hizmet(store, katalog=None, hassas=None): return Gorevler(AidexaKapi(store, hassas), [IK, *((m['id'], m['title']) for m in katalog or ())])


class EskiUclar:
    """Bugünkü görev uçlarının (/me/tasks) yazma tarafı, yeni ekran açıkken: istek ve yanıt biçimi aynıdır, işlem yeni kurallardan (kabul, amir ve tamamlama onayı) geçer.

    Benim Sayfam'ın eski Görevler sayfası ve İnsan Kaynakları › Görevler bu uçları kullanır."""
    ISLEM = {'start': {'islem': 'durum', 'durum': 'doing'}, 'finish': {'islem': 'durum', 'durum': 'done'}, 'reopen': {'islem': 'durum', 'durum': 'doing'}, 'cancel': {'islem': 'cop'}}
    def __init__(self, h): self.h = h
    def create(self, ben, ident, d):
        kime, baslik, aciklama, son, oncelik = new_values(d)
        r = self.h.olustur(ben, ident, {'baslik': baslik, 'aciklama': aciklama, 'kime': kime, 'son': son and son.isoformat(), 'oncelik': 'urgent' if oncelik == 'high' else oncelik, 'gorunurluk': 'ozel'})  # eski ekranda görevi yalnız iki kişi görür
        return {'id': str(r['id']), 'version': r['version']}
    def act(self, ben, ident, d):
        shape(d, ('version', 'action', 'note')); ad = d['action']
        if not isinstance(ad, str) or ad not in ACTIONS: raise Invalid('Geçersiz işlem')
        if d['note'] is not None and ad != 'finish': raise Invalid('Not yalnız görevi tamamlarken yazılır')
        r = self.h.islem(ben, ident, {'version': d['version'], **self.ISLEM[ad], **({'not': d['note']} if d['note'] else {})})
        return {'id': str(r['id']), 'status': r.get('durum', ACTIONS[ad][2]), 'version': r['version']}


def uclar(store, katalog, actor, body, istek, hassas=None, yanit=None):
    """api.py'nin ekleyeceği (yöntem, adres, işlev) listesi. actor(True): portal yöneticisi ve doğrulama kodu."""
    h = hizmet(store, katalog, hassas)
    def gorev_liste(): return h.liste(actor(), istek.args.get('gorunum', 'acik'))
    def gorev_ozet(): return h.ozet(actor())
    def gorev_ekipler(): return h.ekip_gorevleri(actor())
    def gorev_rapor(): a = istek.args; return h.rapor(actor(), a.get('bas'), a.get('son'), a.get('kutu', ''), a.get('kisi', ''))
    def gorev_hedefler(): return h.hedefler(actor())
    def gorev_hedef_ekle(ident): return h.hedef_ekle(actor(), ident, body())
    def gorev_hedef_sil(ident): a = actor(); body(); return h.hedef_sil(a, ident)
    def gorev_etkinlikler(): return h.etkinlikler(actor(), istek.args.get('bas'), istek.args.get('son'))
    def gorev_etkinlik_yaz(ident): return h.etkinlik_yaz(actor(), ident, body())
    def gorev_etkinlik_yanit(ident): return h.etkinlik_yanit(actor(), ident, body())
    def gorev_etkinlik_sil(ident): return h.etkinlik_sil(actor(), ident, body())
    def gorev_bos_saat(): return h.bos_saatler(actor(), body())
    def gorev_odak(): return h.odak(actor())
    def gorev_odak_ekle(ident): return h.odak_ekle(actor(), ident, body())
    def gorev_aliskanlik_ekle(ident): return h.aliskanlik_ekle(actor(), ident, body())
    def gorev_aliskanlik_gun(ident): return h.aliskanlik_gun(actor(), ident, body())
    def gorev_aliskanlik_sil(ident): a = actor(); body(); return h.aliskanlik_sil(a, ident)
    def gorev_geri_ekle(ident): return h.geri_sayim_ekle(actor(), ident, body())
    def gorev_geri_sil(ident): a = actor(); body(); return h.geri_sayim_sil(a, ident)
    def gorev_secenek():
        a, roller = actor(with_roles=True)
        return {**h.secenekler(a), 'yonetici': 'portal-admin' in roller}  # yalnız menüyü seçer; yönetici uçları yetkiyi kendisi denetler
    def gorev_tek(ident): return h.tek(actor(), ident)
    def gorev_gecmis(ident): return h.gecmis(actor(), ident)
    def gorev_olustur(ident): return h.olustur(actor(), ident, body())
    def gorev_islem(ident): return h.islem(actor(), ident, body())
    def gorev_kisisel(ident): return h.kisisel(actor(), ident, body())
    def gorev_grup(ident): return h.grup_yaz(actor(), ident, body())
    def gorev_grup_sil(ident): a = actor(); body(); return h.grup_sil(a, ident)
    def gorev_toplu(): return h.toplu(actor(), body())
    def gorev_tercih(): return h.tercih_yaz(actor(), body())
    def gorev_dosyalar(ident): return h.dosyalar(actor(), ident)
    def gorev_dosya_ekle(ident, dosya_id):
        a = actor(); istek.max_content_length = BELGE_GOVDE  # portal genel sınırı 16 KB; yalnız bu uçta dosya boyutuna açılır
        return h.dosya_ekle(a, ident, dosya_id, body(BELGE_GOVDE))
    def gorev_dosya_kaldir(ident, dosya_id): a = actor(); body(); return h.dosya_kaldir(a, ident, dosya_id)
    def gorev_dosya_indir(ident, dosya_id):
        ad, bicim, veri = h.dosya_indir(actor(), ident, dosya_id); r = yanit(veri, mimetype=bicim); r.headers['Content-Disposition'] = "attachment; filename*=UTF-8''" + quote(ad, safe='')  # Türkçe harfli ad
        r.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"; return r
    def gorev_bildirim(): return h.bildirimler(actor())
    def gorev_okundu(): return h.okundu(actor(), body())
    def gorev_tanim(): actor(True); return h.tanimlar()
    def gorev_ayar(): return h.ayar_yaz(actor(True), body())
    def gorev_ekip(ident): return h.ekip_yaz(actor(True), ident, body())
    def gorev_renk(): return h.renk_yaz(actor(True), body())
    def gorev_sablon(ident): return h.sablon_yaz(actor(True), ident, body())
    def gorev_sablon_sil(ident): return h.sablon_sil(actor(True), ident, body())
    def gorev_oto_ekle(ident): return h.otomasyon_ekle(actor(True), ident, body())
    def gorev_oto_ac(ident): return h.otomasyon_ac(actor(True), ident, body())
    def gorev_oto_sil(ident): return h.otomasyon_sil(actor(True), ident, body())
    def gorev_dosya(ident): actor(); return dosya(ident) if ident != 'gorevler.html' else dosya('')
    return [('GET', '/gorevler', gorev_liste), ('GET', '/gorevler/dosya/<ident>', gorev_dosya), ('GET', '/gorevler/ozet', gorev_ozet), ('GET', '/gorevler/secenekler', gorev_secenek), ('GET', '/gorevler/ekip', gorev_ekipler), ('GET', '/gorevler/rapor', gorev_rapor), ('GET', '/gorevler/hedefler', gorev_hedefler), ('PUT', '/gorevler/hedefler/<ident>', gorev_hedef_ekle), ('DELETE', '/gorevler/hedefler/<ident>', gorev_hedef_sil), ('GET', '/gorevler/etkinlikler', gorev_etkinlikler), ('PUT', '/gorevler/etkinlikler/<ident>', gorev_etkinlik_yaz), ('PATCH', '/gorevler/etkinlikler/<ident>', gorev_etkinlik_yanit), ('DELETE', '/gorevler/etkinlikler/<ident>', gorev_etkinlik_sil), ('PATCH', '/gorevler/bos-saat', gorev_bos_saat), ('GET', '/gorevler/odak', gorev_odak), ('PUT', '/gorevler/odak/<ident>', gorev_odak_ekle), ('PUT', '/gorevler/aliskanlik/<ident>', gorev_aliskanlik_ekle), ('PATCH', '/gorevler/aliskanlik/<ident>', gorev_aliskanlik_gun),
            ('DELETE', '/gorevler/aliskanlik/<ident>', gorev_aliskanlik_sil), ('PUT', '/gorevler/geri-sayim/<ident>', gorev_geri_ekle), ('DELETE', '/gorevler/geri-sayim/<ident>', gorev_geri_sil), ('GET', '/gorevler/bildirimler', gorev_bildirim), ('PUT', '/gorevler/bildirimler', gorev_okundu),
            ('GET', '/gorevler/kayit/<ident>', gorev_tek), ('PUT', '/gorevler/kayit/<ident>', gorev_olustur), ('PATCH', '/gorevler/kayit/<ident>', gorev_islem), ('GET', '/gorevler/kayit/<ident>/gecmis', gorev_gecmis),
            ('PATCH', '/gorevler/kayit/<ident>/kisisel', gorev_kisisel), ('PUT', '/gorevler/gruplar/<ident>', gorev_grup), ('DELETE', '/gorevler/gruplar/<ident>', gorev_grup_sil),
            ('PATCH', '/gorevler/toplu', gorev_toplu), ('PATCH', '/gorevler/tercih', gorev_tercih), ('GET', '/gorevler/kayit/<ident>/dosyalar', gorev_dosyalar), ('PUT', '/gorevler/kayit/<ident>/dosyalar/<dosya_id>', gorev_dosya_ekle),
            ('DELETE', '/gorevler/kayit/<ident>/dosyalar/<dosya_id>', gorev_dosya_kaldir), ('GET', '/gorevler/kayit/<ident>/dosyalar/<dosya_id>', gorev_dosya_indir), ('GET', '/admin/gorevler/tanimlar', gorev_tanim), ('PUT', '/admin/gorevler/ayarlar', gorev_ayar), ('PUT', '/admin/gorevler/ekipler/<ident>', gorev_ekip), ('PUT', '/admin/gorevler/renkler', gorev_renk),
            ('PUT', '/admin/gorevler/sablonlar/<ident>', gorev_sablon), ('DELETE', '/admin/gorevler/sablonlar/<ident>', gorev_sablon_sil), ('PUT', '/admin/gorevler/otomasyon/<ident>', gorev_oto_ekle), ('PATCH', '/admin/gorevler/otomasyon/<ident>', gorev_oto_ac), ('DELETE', '/admin/gorevler/otomasyon/<ident>', gorev_oto_sil)]
