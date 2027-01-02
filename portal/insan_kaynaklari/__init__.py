"""EXA-121 · İnsan Kaynakları Yönetimi canlı modülü, Aşama 1: arayüz (kullanıcı kararı 24.12.2026).

Onaylanan prototip (sürüm 1798141395-a02d) portalın içinde /insan-kaynaklari altında tam sayfa sunulur:
- Yöntem ve motor Belge Koçan ile ortaktır (belge_kocan/static); ikinci bir motor yoktur.
- Ekran dosyaları prototipteki hâliyle durur. Farklar yalnız taşıma içindir: dış prototip bağlantısı modülün kendi
  ekranına, logo ve kişi görselleri modülün gorsel/ klasörüne gider; Benim Sayfam'daki iki satır içi stil ve gerçek
  bir kişi adı (uydurma adla) değiştirildi.
- Gerçek veri ekran ekran bağlanır. BAGLI içindeki ekranlar yalnız sunucu kayıtlarıyla çalışır (gercek.js); örnek veri
  ve tarayıcı kaydı kullanmaz. Kalan ekranların kayıtları örnektir, yalnız kullanıcının tarayıcısında durur ve
  "Örnek veri" işareti görünür; bunların canlıda gösterilmesi yalnız bu modül için kullanıcı kararıdır.
- Girişten sonra açılan /benim-sayfam da bu modülün Benim Sayfam ekranıdır ve bütün personele açıktır (kullanıcı kararı
  25.12.2026: "Eski sayfa değişsin"). Sayfayı aidexa_people/api.py verir; İK yetkisi olmayan personel yalnız KISISEL
  dosyalarını alabilir, sol menüde yalnız açabildiği sayfaları görür.
- Diğer ekranları yalnız portal yöneticisi ve İK yöneticisi görür. ROL_IK Keycloak'ta henüz yoktur; açılması ayrı onay ister.
- AIDEXA_IK_ACIK=1 değilse bütün modül adresleri Türkçe 404 verir ve menü değişmez.
"""
import base64
import hashlib
import json
import os
from functools import lru_cache
from html import escape
from pathlib import Path

from belge_kocan import STATIK, STATIK_TURLER, _HELMET, _SCRIPT, _STYLE

ROOT = Path(__file__).resolve().parent
EKRANLAR = ROOT / 'ekranlar'
GORSELLER = ROOT / 'gorsel'
TABAN = '/insan-kaynaklari'
VARLIK = '/portal-v127/insan-kaynaklari/'
ILK_EKRAN = 'Panel'
ROL_IK = 'access-human-resources'
# Başka ekranların içine yerleşen parçalar: dosyaları verilir, kendi sayfa adresleri yoktur.
# ...Ornek parçaları: henüz gerçek kayda bağlanmamış ekranların açtığı örnek kişi kartı; son ekran da bağlanınca silinir.
PARCALAR = frozenset({'GorevYetkileri', 'OnayKutusu', 'TalepMenu', 'UstArama', 'UstRozet', 'UstYardim', 'PersonelListesiOrnek', 'PersonelKartiOrnek', 'TebligOku', 'TebligBelge', 'TebligKutuphane', 'TebligTanim'})

# Portala giren her personelin alabildiği dosyalar: yalnız kendi kaydını gösteren Benim Sayfam için gerekenler.
KISISEL = frozenset({'BenimSayfam', 'TalepMenu', 'TebligOku', 'UstArama', 'UstRozet', 'UstYardim'})
KISISEL_VARLIK = frozenset({'bky.css', 'preact.min.js', 'bky-runtime.js', 'adresler.js', 'gercek.js', 'menu.css', 'menu.js', 'gorsel/logo.png', 'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'simge-liste-oku.svg', 'simge-isaret.svg', 'simge-secim.svg', 'simge-temizle.svg', 'simge-takvim.svg', 'tarih-secici.js', 'tarih-secici.css', 'renkli-simge.js'})
KENDI_VARLIK = {'gercek.js': 'text/javascript', 'menu.js': 'text/javascript', 'menu.css': 'text/css', 'tarih-kutu.js': 'text/javascript', 'tarih-kutu.css': 'text/css', 'tarih-takvim.svg': 'image/svg+xml', 'renkli-simge.js': 'text/javascript'}
# PDF görüntüleyici: pdfjs-dist 6.5.438 (Apache-2.0), değiştirilmeden; lisansları klasördedir (EXA-133).
PDFJS = {'pdfjs/' + d: 'text/javascript' for d in ('pdf.min.mjs', 'pdf.worker.min.mjs', 'jbig2_nowasm_fallback.js', 'openjpeg_nowasm_fallback.js')}
# A-292, KAR-067: tarayıcının çizdiği liste oku, işaret, seçim noktası, arama çarpısı ve takvimin yerine kütüphane çizimleri.
KENDI_VARLIK.update({f'simge-{a}.svg': 'image/svg+xml' for a in ('liste-oku', 'isaret', 'secim', 'temizle', 'takvim')})
KENDI_VARLIK.update(PDFJS)
KISISEL_VARLIK |= frozenset(PDFJS)
# Design System tarih seçicisi (KAR-042) tek dosyadır; aidexa_people/static içinden aynen sunulur.
ORTAK_VARLIK = {'tarih-secici.js': 'text/javascript', 'tarih-secici.css': 'text/css'}
ORTAK_KOK = next(k for k in (ROOT.parent / 'aidexa_people' / 'static', ROOT.parent.parent / 'aidexa_people' / 'static') if k.is_dir())

# Gerçek veriye bağlı ekranlar: ekran -> (gereken kaynaklar, boşsa ekranın açılmayacağı kaynak). Kaynak adları gercek.js
# içindeki KAYNAK tablosundadır. Yeni ekran bağlanınca mfa_policy.HR_PAGES listesine sayfa yolu da eklenir (testlidir).
BAGLI = {
    'OrganizasyonTanimlari': ('birim tur unvan sehir kisi lokasyon orggunluk', ''),
    'OrganizasyonSemasi': ('birim tur unvan kisi gizli', 'birim'),
    'OrganizasyonSemasiTam': ('birim tur unvan kisi gizli gecmis', 'birim'),
    'PersonelListesi': ('birim tur unvan sehir kisi kart degisiklik zimmet performans', ''),
    'YeniPersonel': ('birim tur unvan sehir kisi kart degisiklik zimmet performans', ''),
    'PersonelKarti': ('birim tur unvan sehir kisi kart degisiklik zimmet performans', ''),
    'IzinTakvimi': ('birim unvan sehir kisi izintalep izinozet iktanim', ''),
    'CalisanKarnesi': ('birim tur unvan sehir kisi izintalep kart zimmet vekalet iktanim', ''),
    'Gorevler': ('oturum', ''),
    'BenimSayfam': ('oturum', ''),
    'Panel': ('birim unvan sehir kisi izintalep izinozet ailetalep belgetalep iletisimtalep ikozet iktanim', ''),
    'Bildirimler': ('birim unvan sehir kisi izintalep izinozet ailetalep belgetalep iletisimtalep ikozet hatirlatma', ''),
    'Performans': ('birim tur unvan sehir kisi performans', ''),
    'ZimmetPaneli': ('birim tur unvan sehir kisi zimmet', ''),
    'IsgEgitimleri': ('birim tur unvan sehir kisi isg isgegitim isgsaglik', ''),
    'EgitimAkademisi': ('birim tur unvan sehir kisi egitim', ''),
    'Raporlar': ('birim tur unvan sehir kisi izintalep izinozet iktanim rapor', ''),
    'Vekalet': ('birim tur unvan sehir kisi vekalet iktanim', ''),
    'TakvimMesaiTanimlari': ('birim tur unvan sehir kisi izinozet iktanim', ''),
    'BenimSayfamYonetimi': ('birim tur unvan sehir kisi izinozet iktanim sayfa', ''),
    'SistemAyarlari': ('iktanim birim unvan sehir kisi izintalep izinozet ailetalep belgetalep iletisimtalep', ''),
    'IseAlim': ('birim tur unvan sehir kisi isealim', ''),
    'IseBaslatma': ('birim unvan sehir kisi izinozet isebaslatma', ''),
    'OryantasyonTakip': ('birim unvan sehir kisi izinozet isebaslatma', ''),
    'GirisCikis': ('birim unvan sehir kisi iktanim giriscikis', ''),
    'PersonelBorclari': ('birim unvan sehir kisi borc', ''),
    'HarcamaAvans': ('birim unvan sehir kisi harcama', ''),
    'BordroPuantaj': ('birim unvan sehir kisi izinozet bordro', ''),
    'IkButcesi': ('birim unvan sehir kisi butce', ''),
    'DokumanYonetimi': ('birim tur unvan sehir kisi dokuman', ''),
    'DijitalTalimatlar': ('birim unvan kisi teblig', ''),
}
# Bir ekranın sekmesinde açılan başka ekran: o ekran da gerçek veriye bağlıysa kaynakları birlikte yüklenir.
ICINDE = {'EgitimAkademisi': 'OryantasyonTakip'}


def kaynaklar(dosya):
    k, gerekli = BAGLI.get(dosya, ('', ''))
    ek = BAGLI.get(ICINDE.get(dosya), ('', ''))[0]
    return ' '.join(dict.fromkeys((k + ' ' + ek).split())), gerekli


ADRESLER = json.loads((ROOT / 'adresler.json').read_text(encoding='utf-8'))
DOSYA_ADRES = {e['dosya']: e['adres'] for e in ADRESLER}
ADRES_DOSYA = {e['adres']: e['dosya'] for e in ADRESLER}
AD = {e['dosya']: e['ad'] for e in ADRESLER}
DOSYALAR = frozenset(DOSYA_ADRES) | PARCALAR
assert len(ADRES_DOSYA) == len(DOSYA_ADRES) == len(ADRESLER)
assert {p.name[:-len('.dc.html')] for p in EKRANLAR.glob('*.dc.html')} == DOSYALAR

# Çalışan Karnesi'nin yazdırma çerçevesindeki tek sabit stil.
YAZDIRMA_STILI = '@page{size:A4;margin:0}body{margin:0}img{width:210mm;height:296.5mm;display:block;page-break-after:always}'
STIL_OZETI = "'sha256-" + base64.b64encode(hashlib.sha256(YAZDIRMA_STILI.encode()).digest()).decode() + "'"


def yetkili(roles):
    return 'portal-access' in roles and bool({'portal-admin', ROL_IK} & set(roles))


def donus_sayfasi(path):
    """MFA yeniden doğrulamasından sonra dönülebilecek modül sayfası: tam eşleşme, modül açıkken; değilse None. Yetki vermez."""
    acik = os.environ.get('AIDEXA_IK_ACIK', '') == '1'
    return path if acik and isinstance(path, str) and (path == TABAN or path in {TABAN + '/' + a for a in ADRES_DOSYA}) else None


def is_module_path(path):
    return path == TABAN or path.startswith(TABAN + '/') or path.startswith(VARLIK)


def csp_for(path, csp):
    """Modül yollarında yalnız sabit yazdırma stilinin özeti eklenir; başka hiçbir şey gevşemez."""
    if not is_module_path(path) or "style-src 'self'" not in csp:
        return csp
    return csp.replace("style-src 'self'", "style-src 'self' " + STIL_OZETI, 1)


@lru_cache(maxsize=None)
def _kaynak(dosya):
    return (EKRANLAR / (dosya + '.dc.html')).read_text(encoding='utf-8')


@lru_cache(maxsize=None)
def ekran_css(dosya):
    h = _HELMET.search(_kaynak(dosya))
    return '\n'.join(_STYLE.findall(h.group(1))) if h else ''


@lru_cache(maxsize=None)
def ekran_js(dosya):
    m = _SCRIPT.search(_kaynak(dosya))
    return ('(window.BKY_TANIM = window.BKY_TANIM || {})[' + json.dumps(dosya) + '] = function (DCLogic) {\n'
            + (m.group(1) if m else '') + '\n;return typeof Component !== "undefined" ? Component : null;\n};\n')


def kisisel_dosya(ad, deger):
    """Uç nokta (ik_ekran ya da ik_varlik) ve dosya adı bütün personele açık mı?"""
    return ad == 'ik_ekran' and deger in KISISEL or ad == 'ik_varlik' and (deger in KISISEL_VARLIK or deger.startswith('fonts/'))


def giris_sayfasi(roles, izin=None, dolap_talebi=False):
    """/benim-sayfam: İK yetkisi olan kişi modül menüsünün tamamını, diğer personel yalnız kendi sayfalarını görür."""
    return kabuk('BenimSayfam', giris=True, calisan=not yetkili(roles), izin=izin, dolap_talebi=dolap_talebi)


def kabuk(dosya, giris=False, calisan=False, izin=None, dolap_talebi=False):
    """izin: yetki düzeni etkinken kişiye açık ekran adresleri; menü yalnız bunları gösterir. None: hepsi. Yetki kararı sunucudadır."""
    kaynak, gerekli = kaynaklar(dosya)
    return ('<!doctype html>\n<html lang="tr" data-bky-ekran="' + escape(dosya) + '" data-bky-taban="' + TABAN + '/"'
            ' data-bky-varlik="' + VARLIK + '"' + (' data-bky-gercek="' + kaynak + '" data-bky-gerekli="' + gerekli + '"' if kaynak else '')
            + (' data-gor="calisan"' if calisan else '') + (' data-dolap-talebi="1"' if dolap_talebi else '') + (' data-izin="' + ' '.join(sorted(ADRES_DOSYA[a] for a in izin if a in ADRES_DOSYA)) + '"' if izin is not None else '') + '>\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<title>' + escape(AD[dosya]) + (' · AIDEXA CORE' if giris else ' · İnsan Kaynakları Yönetimi') + '</title>\n'
            '<link rel="icon" href="/portal-v127/assets/favicon.ico">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'bky.css">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'menu.css">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'tarih-secici.css">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'tarih-kutu.css">\n'
            '<link rel="stylesheet" href="/portal-v127/marka/marka.css">\n'
            '<script src="/portal-v127/marka/marka.js" defer></script>\n'
            '<script src="' + VARLIK + 'menu.js" defer></script>\n'
            '<script src="' + VARLIK + 'tarih-secici.js" defer></script>\n'
            '<script src="' + VARLIK + 'tarih-kutu.js" defer></script>\n'
            + ('<script src="' + VARLIK + 'renkli-simge.js" defer></script>\n' if dosya == 'BenimSayfam' else '') +
            '<script src="' + VARLIK + 'preact.min.js" defer></script>\n'
            '<script src="' + VARLIK + 'adresler.js" defer></script>\n'
            + ('<script src="' + VARLIK + 'gercek.js" defer></script>\n' if kaynak else '') +
            '<script src="' + VARLIK + 'bky-runtime.js" defer></script>\n'
            + ('<script src="/panel/people-v1/home-assets/update-notice.js" defer></script>\n' if giris else '') +
            '</head>\n<body>\n'
            + ('' if kaynak else '<div class="bky-ornek-veri sag" role="note">Örnek veri · gerçek kayıt değildir'
               ' · <a href="/panel">Çalışma Sayfam</a></div>\n') + '</body>\n</html>\n')


def register(app, guard, acik, bulunamadi, kisisel_guard=None, izin=lambda: None, yasak=None):
    """guard(): None (oturum ve İK yetkisi var) ya da hazır yanıt; kisisel_guard(): aynısı, yalnız portal erişimi arar. acik: AIDEXA_IK_ACIK.
    izin(): yetki düzeni etkinken kişiye açık ekran adresleri, değilse None; yasak(): açık olmayan ekranın yanıtı."""
    from flask import make_response, redirect, request

    def git(hedef):
        r = redirect(hedef, 302)
        r.headers['Cache-Control'] = 'no-store'
        return r

    def ver(body, mimetype):
        r = make_response(body)
        r.mimetype = mimetype
        if mimetype.startswith('text/'):
            r.charset = 'utf-8'
        r.headers['Cache-Control'] = 'no-store'
        return r

    def denetimli(ad, fn):
        def sar(**kw):
            herkese = kisisel_guard is not None and kisisel_dosya(ad, kw.get('dosya', ''))
            red = (kisisel_guard if herkese else guard)()
            if red is not None:
                return red
            return fn(**kw) if acik else bulunamadi()
        return sar

    def sayfa(adres=None):
        L = izin()
        if adres is None and L is not None:
            return git(TABAN + '/' + next((e['adres'] for e in ADRESLER if e['adres'] in L and e['dosya'] not in KISISEL and e['adres'] not in ('gorevler', 'bildirimler')), DOSYA_ADRES[ILK_EKRAN]))
        if adres is None:  # ekranların göreli bağlantıları için sondaki yol parçası gerekir
            return git(TABAN + '/' + DOSYA_ADRES[ILK_EKRAN])
        dosya = ADRES_DOSYA.get(adres)
        if dosya and L is not None and adres not in L:
            return yasak()
        return ver(kabuk(dosya, izin=L), 'text/html') if dosya else bulunamadi()

    def eski_adres(dosya):
        adres = DOSYA_ADRES.get(dosya)
        if adres is None:
            return bulunamadi()
        q = request.query_string.decode('latin-1')
        return git(TABAN + '/' + adres + ('?' + q if q else ''))

    def ekran(dosya, tur):
        if dosya not in DOSYALAR:
            return bulunamadi()
        if tur == 'html':
            return ver(_kaynak(dosya), 'text/plain')  # fetch ile okunur, çalıştırılmaz
        if tur == 'js':
            return ver(ekran_js(dosya), 'text/javascript')
        if tur == 'css':
            return ver(ekran_css(dosya), 'text/css')
        return bulunamadi()

    def varlik(dosya):
        if dosya == 'adresler.js':
            return ver('window.BKY_ADRES = ' + json.dumps(DOSYA_ADRES, ensure_ascii=False, sort_keys=True) + ';\n', 'text/javascript')
        if dosya in KENDI_VARLIK:
            return ver((ROOT / dosya).read_text(encoding='utf-8'), KENDI_VARLIK[dosya])
        if dosya in ORTAK_VARLIK:
            return ver((ORTAK_KOK / dosya).read_text(encoding='utf-8'), ORTAK_VARLIK[dosya])
        gorsel = dosya.startswith('gorsel/')
        kok = GORSELLER if gorsel else STATIK
        hedef = kok / (dosya[len('gorsel/'):] if gorsel else dosya)
        tur = STATIK_TURLER.get(hedef.suffix.lower())
        try:
            gecerli = (tur is not None and hedef.is_file() and not hedef.is_symlink()
                       and hedef.resolve().is_relative_to(kok.resolve()))
        except OSError:
            gecerli = False
        return ver(hedef.read_bytes(), tur) if gecerli else bulunamadi()

    for kural, ad, fn in ((TABAN, 'ik_kok', sayfa), (TABAN + '/<adres>', 'ik_sayfa', sayfa),
                          (TABAN + '/<dosya>.dc.html', 'ik_eski_adres', eski_adres),
                          (VARLIK + 'ekran/<dosya>.<tur>', 'ik_ekran', ekran),
                          (VARLIK + '<path:dosya>', 'ik_varlik', varlik)):
        app.add_url_rule(kural, ad, denetimli(ad, fn))
