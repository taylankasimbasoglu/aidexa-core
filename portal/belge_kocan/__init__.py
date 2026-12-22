"""EXA-74 · Belge Koçan Yönetimi canlı modülü, Aşama 1: arayüz (T-26, K-94, KAR-034).

Tuvaldeki 66 prototip ekranı portalın içinde, www.aidexacore.org.tr/belge-kocan altında birebir sunulur:
- Modül tam sayfa açılır; prototipin kendi sol menüsü ve üst çubuğu kullanılır (K-94).
- Alt ekranlar /belge-kocan/<kısa adres> adreslerindedir (adresler.json; T-26).
- Her istek portal oturumu ve uygulama yetkisiyle (access-serial-document-control) denetlenir.
- Ekran dosyaları (ekranlar/*.dc.html) tuvaldeki hâliyle durur; betik ve stil sunucuda ayrı .js/.css olarak
  verilir, böylece portalın güvenlik kuralı (CSP) gevşetilmez. Yalnız yazdırmadaki iki sabit A4 sayfa
  stili (dikey/yatay) özetleriyle (hash) izinlidir.
- Ekranlardaki kayıtlar örnektir; sayfada "Örnek veri" işareti görünür. Gerçek veri Aşama 2'dedir (EXA-114).
"""
import base64
import hashlib
import json
import re
from functools import lru_cache
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EKRANLAR = ROOT / 'ekranlar'
STATIK = ROOT / 'static'
APP_ID = 'belge-kocan'
TABAN = '/belge-kocan'
VARLIK = '/portal-v127/belge-kocan/'
GOREVLERIM = 'gorevlerim'  # seçili role göre başlangıç ekranı (K-26, K-89); istemci seçer
# Portal menüsündeki (catalog.json) ana gruplar -> grubun ilk ekranı. Grup adresi A-69 kuralıyla başlıktan türer.
GRUPLAR = {'talep': 'taleplerim', 'belge-stogu': 'kocan-belge-listesi', 'islemler': 'kullanimlar',
           'raporlar': 'rapor-birim-bazli-stok', 'ayarlar-ve-tanimlar': 'tanimlar'}

ADRESLER = json.loads((ROOT / 'adresler.json').read_text(encoding='utf-8'))
DOSYA_ADRES = {e['dosya']: e['adres'] for e in ADRESLER}
ADRES_DOSYA = {e['adres']: e['dosya'] for e in ADRESLER}
AD = {e['dosya']: e['ad'] for e in ADRESLER}
assert len(ADRESLER) == 66 and len(DOSYA_ADRES) == 66 and len(ADRES_DOSYA) == 66
assert GOREVLERIM not in ADRES_DOSYA
assert set(GRUPLAR.values()) <= set(ADRES_DOSYA) and not set(GRUPLAR) & set(ADRES_DOSYA)
assert {p.name[:-len('.dc.html')] for p in EKRANLAR.glob('*.dc.html')} == set(DOSYA_ADRES)

# Yazdırmada A4 yönü için ekranların oluşturduğu iki sabit stil (Rapor_*, Islem_*, Tutanak_Iade ...).
PAGE_STYLES = ('@page{size:A4 portrait;margin:0}', '@page{size:A4 landscape;margin:0}')
STYLE_HASHES = tuple("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in PAGE_STYLES)

STATIK_TURLER = {'.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.woff2': 'font/woff2',
                 '.txt': 'text/plain'}
_HELMET = re.compile(r'<helmet>(.*?)</helmet>', re.S | re.I)
_STYLE = re.compile(r'<style[^>]*>(.*?)</style>', re.S | re.I)
_SCRIPT = re.compile(r'<script\b[^>]*type="text/x-dc"[^>]*>(.*?)</script>', re.S | re.I)


def module_paths():
    """Modülün sayfa adresleri: kök, Görevlerim ve 66 ekran."""
    return {TABAN, TABAN + '/' + GOREVLERIM} | {TABAN + '/' + a for a in ADRES_DOSYA} | {TABAN + '/' + g for g in GRUPLAR}


def is_module_path(path):
    """Kendi güvenlik kuralını (CSP) alan sayfa ve dosya yolları."""
    return path == TABAN or path.startswith(TABAN + '/') or path.startswith(VARLIK)


def csp_for(path, csp):
    """Modül yollarında yalnız iki sabit A4 sayfa stilinin özetini style-src'ye ekler; başka hiçbir şey değişmez."""
    if not is_module_path(path) or "style-src 'self'" not in csp:
        return csp
    return csp.replace("style-src 'self'", "style-src 'self' " + ' '.join(STYLE_HASHES), 1)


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
    code = m.group(1) if m else ''
    # Prototip motoru betiği new Function('DCLogic', code) ile çalıştırıyordu; aynı anlam, ayrı dosya olarak:
    return ('(window.BKY_TANIM = window.BKY_TANIM || {})[' + json.dumps(dosya) + '] = function (DCLogic) {\n'
            + code + '\n;return typeof Component !== "undefined" ? Component : null;\n};\n')


@lru_cache(maxsize=None)
def adres_js():
    return 'window.BKY_ADRES = ' + json.dumps(DOSYA_ADRES, ensure_ascii=False, sort_keys=True) + ';\n'


def kabuk(dosya):
    """Tam sayfa kabuk: yalnız dış dosyalar (satır içi betik/stil yok)."""
    baslik = 'Görevlerim' if dosya == GOREVLERIM else AD[dosya]
    return ('<!doctype html>\n<html lang="tr" data-bky-ekran="' + escape(dosya) + '" data-bky-taban="' + TABAN + '/"'
            ' data-bky-varlik="' + VARLIK + '">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<title>' + escape(baslik) + ' · Belge Koçan Yönetimi</title>\n'
            '<link rel="icon" href="/portal-v127/assets/favicon.ico">\n'
            '<link rel="stylesheet" href="' + VARLIK + 'bky.css">\n'
            '<script src="' + VARLIK + 'preact.min.js" defer></script>\n'
            '<script src="' + VARLIK + 'adresler.js" defer></script>\n'
            '<script src="' + VARLIK + 'bky-runtime.js" defer></script>\n'
            '</head>\n<body>\n<div class="bky-ornek-veri" role="note">Örnek veri · gerçek kayıt değildir</div>\n'
            '</body>\n</html>\n')


def register(app, guard):
    """guard(): None (izinli) ya da hazır yanıt (giriş yönlendirmesi / Türkçe 403-404-503 sayfası)."""
    from flask import abort, make_response, redirect, request

    def protected(body, mimetype):
        r = make_response(body)
        r.mimetype = mimetype
        if mimetype in ('text/html', 'text/javascript', 'text/css'):
            r.charset = 'utf-8'
        r.headers['Cache-Control'] = 'no-store'
        return r

    def sayfa(adres=None):
        denied = guard()
        if denied is not None:
            return denied
        if adres is None:
            return protected(kabuk(GOREVLERIM), 'text/html')
        if adres == GOREVLERIM:
            return protected(kabuk(GOREVLERIM), 'text/html')
        if adres in GRUPLAR:
            r = redirect(TABAN + '/' + GRUPLAR[adres], 302)
            r.headers['Cache-Control'] = 'no-store'
            return r
        dosya = ADRES_DOSYA.get(adres)
        if dosya is None:
            abort(404)
        return protected(kabuk(dosya), 'text/html')

    def eski_adres(dosya):
        # Prototip bağlantıları (X.dc.html?…) kısa adrese yönlenir; sorgu korunur.
        denied = guard()
        if denied is not None:
            return denied
        adres = DOSYA_ADRES.get(dosya)
        if adres is None:
            abort(404)
        q = request.query_string.decode('latin-1')
        r = redirect(TABAN + '/' + adres + ('?' + q if q else ''), 302)
        r.headers['Cache-Control'] = 'no-store'
        return r

    def ekran(dosya, tur):
        denied = guard()
        if denied is not None:
            return denied
        if dosya not in DOSYA_ADRES:
            abort(404)
        if tur == 'html':
            return protected(_kaynak(dosya), 'text/plain')  # fetch ile okunur, çalıştırılmaz
        if tur == 'js':
            return protected(ekran_js(dosya), 'text/javascript')
        if tur == 'css':
            return protected(ekran_css(dosya), 'text/css')
        abort(404)

    def varlik(dosya):
        denied = guard()
        if denied is not None:
            return denied
        if dosya == 'adresler.js':
            return protected(adres_js(), 'text/javascript')
        hedef = (STATIK / dosya)
        tur = STATIK_TURLER.get(hedef.suffix.lower())
        if (tur is None or not hedef.is_file() or hedef.is_symlink()
                or not hedef.resolve().is_relative_to(STATIK.resolve())):
            abort(404)
        return protected(hedef.read_bytes(), tur)

    app.add_url_rule(TABAN, 'bky_kok', sayfa)
    app.add_url_rule(TABAN + '/<adres>', 'bky_sayfa', sayfa)
    app.add_url_rule(TABAN + '/<dosya>.dc.html', 'bky_eski_adres', eski_adres)
    app.add_url_rule(VARLIK + 'ekran/<dosya>.<tur>', 'bky_ekran', ekran)
    app.add_url_rule(VARLIK + '<path:dosya>', 'bky_varlik', varlik)
