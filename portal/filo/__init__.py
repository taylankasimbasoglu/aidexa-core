"""EXA-144: Araç ve Filo sayfası, /filo.

Onaylanan prototipin (31.12.2026) ekranları; örnek veri yoktur. Kayıtlar /panel/people-v1/filo uçlarındadır (aidexa_people/filo).
AIDEXA_FILO_ACIK=1 olmadıkça /filo eski portal sayfasını gösterir. Menüler sayfa içindedir (#gorev, #yakit gibi); yeni Nginx adresi gerekmez.
Portalın genel güvenlik kuralı (CSP) geçerlidir; yalnız bu sayfada ana ekrana ekleme tanımı (manifest-src 'self') eklenir.
"""
from pathlib import Path

APP_ID = 'filo'
VARLIK = '/portal-v127/filo/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
YOLLAR = frozenset({'/filo', '/filo/arac-kayitlari', '/filo/bakim', '/filo/gider'})
KENDI = frozenset({'ekran.css', 'temel.js', 'ekranlar.js', 'islemler.js', 'aktar.js', 'aktarim.js', 'qrcode.js',
                   'uygulama.webmanifest', 'simge-180.png', 'simge-192.png', 'simge-512.png'})


def csp_for(path, csp):
    return csp + "; manifest-src 'self'" if path in YOLLAR and 'manifest-src' not in csp else csp
