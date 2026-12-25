"""EXA-121 · İnsan Kaynakları Yönetimi canlı modülü, Aşama 1: arayüz (kullanıcı kararı 24.12.2026).

Onaylanan prototip (sürüm 1798141395-a02d) portalın içinde /insan-kaynaklari altında tam sayfa sunulur:
- Yöntem ve motor Belge Koçan ile ortaktır (belge_kocan/static); ikinci bir motor yoktur.
- Ekran dosyaları prototipteki hâliyle durur. Farklar yalnız taşıma içindir: dış prototip bağlantısı modülün kendi
  ekranına, logo ve kişi görselleri modülün gorsel/ klasörüne gider; Benim Sayfam'daki iki satır içi stil ve gerçek
  bir kişi adı (uydurma adla) değiştirildi.
- Gerçek veri ekran ekran bağlanır. BAGLI içindeki ekranlar yalnız sunucu kayıtlarıyla çalışır (gercek.js); örnek veri
  ve tarayıcı kaydı kullanmaz. Kalan ekranların kayıtları örnektir, yalnız kullanıcının tarayıcısında durur ve
  "Örnek veri" işareti görünür; bunların canlıda gösterilmesi yalnız bu modül için kullanıcı kararıdır.
- Yalnız portal yöneticisi ve İK yöneticisi görür. ROL_IK Keycloak'ta henüz yoktur; açılması ayrı onay ister.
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
PARCALAR = frozenset({'GorevYetkileri', 'OnayKutusu', 'TalepMenu', 'UstArama', 'UstRozet', 'UstYardim', 'PersonelListesiOrnek', 'PersonelKartiOrnek'})

# Gerçek veriye bağlı ekranlar: ekran -> (gereken kaynaklar, boşsa ekranın açılmayacağı kaynak). Kaynak adları gercek.js
# içindeki KAYNAK tablosundadır. Yeni ekran bağlanınca mfa_policy.HR_PAGES listesine sayfa yolu da eklenir (testlidir).
BAGLI = {
    'OrganizasyonTanimlari': ('birim tur unvan sehir kisi', ''),
    'OrganizasyonSemasi': ('birim tur unvan kisi', 'birim'),
    'OrganizasyonSemasiTam': ('birim tur unvan kisi', 'birim'),
    'PersonelListesi': ('birim tur unvan sehir kisi', ''),
    'YeniPersonel': ('birim tur unvan sehir kisi', ''),
    'PersonelKarti': ('birim tur unvan sehir kisi', ''),
    'IzinTakvimi': ('birim unvan sehir kisi izintalep izinozet', ''),
    'CalisanKarnesi': ('birim tur unvan sehir kisi izintalep', ''),
    'Gorevler': ('oturum', ''),
    'Panel': ('birim unvan sehir kisi izintalep izinozet ailetalep belgetalep ikozet', ''),
    'Bildirimler': ('birim unvan sehir kisi izintalep izinozet ailetalep belgetalep ikozet', ''),
    'Performans': ('birim tur unvan sehir kisi performans', ''),
    'ZimmetPaneli': ('birim tur unvan sehir kisi zimmet', ''),
    'IsgEgitimleri': ('birim tur unvan sehir kisi isg isgegitim', ''),
    'EgitimAkademisi': ('birim tur unvan sehir kisi egitim', ''),
    'Raporlar': ('birim tur unvan sehir kisi izintalep izinozet', ''),
    'Vekalet': ('birim tur unvan sehir kisi vekalet iktanim', ''),
    'TakvimMesaiTanimlari': ('birim tur unvan sehir kisi izinozet iktanim', ''),
    'BenimSayfamYonetimi': ('birim tur unvan sehir kisi iktanim', ''),
    'SistemAyarlari': ('birim unvan sehir kisi izintalep izinozet ailetalep belgetalep', ''),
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


def kabuk(dosya):
    kaynak, gerekli = kaynaklar(dosya)
    return ('<!doctype html>\n<html lang="tr" data-bky-ekran="' + escape(dosya) + '" data-bky-taban="' + TABAN + '/"'
            ' data-bky-varlik="' + VARLIK + '"' + (' data-bky-gercek="' + kaynak + '" data-bky-gerekli="' + gerekli + '"' if kaynak else '') + '>\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<title>' + escape(AD[dosya]) + ' · İnsan Kaynakları Yönetimi</title>\n'
            '<link rel="icon" href="/portal-v127/assets/favicon.ico">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'bky.css">\n'
            '<script src="' + VARLIK + 'preact.min.js" defer></script>\n'
            '<script src="' + VARLIK + 'adresler.js" defer></script>\n'
            + ('<script src="' + VARLIK + 'gercek.js" defer></script>\n' if kaynak else '') +
            '<script src="' + VARLIK + 'bky-runtime.js" defer></script>\n'
            '</head>\n<body>\n'
            + ('' if kaynak else '<div class="bky-ornek-veri sag" role="note">Örnek veri · gerçek kayıt değildir'
               ' · <a href="/panel">Çalışma Sayfam</a></div>\n') + '</body>\n</html>\n')


def register(app, guard, acik, bulunamadi):
    """guard(): None (oturum ve yetki var) ya da hazır yanıt. acik: AIDEXA_IK_ACIK."""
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

    def denetimli(fn):
        def sar(**kw):
            red = guard()
            if red is not None:
                return red
            return fn(**kw) if acik else bulunamadi()
        return sar

    def sayfa(adres=None):
        if adres is None:  # ekranların göreli bağlantıları için sondaki yol parçası gerekir
            return git(TABAN + '/' + DOSYA_ADRES[ILK_EKRAN])
        dosya = ADRES_DOSYA.get(adres)
        return ver(kabuk(dosya), 'text/html') if dosya else bulunamadi()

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
        if dosya == 'gercek.js':
            return ver((ROOT / 'gercek.js').read_text(encoding='utf-8'), 'text/javascript')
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
        app.add_url_rule(kural, ad, denetimli(fn))
