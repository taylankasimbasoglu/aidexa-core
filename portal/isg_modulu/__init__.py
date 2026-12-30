"""EXA-117 Asama A: ISG modulu sayfasi, /idari-isler/isg (kullanici karari 23.12.2026, yontem C).

index.html kullanicinin onayladigi dosyadir (ornek veri kapali, DEMO=false, karar 23.12.2026). İSG-K11 (30.12.2026): kisi, birim ve lokasyon İnsan Kaynaklari'ndan gelir; kaza, KKD, egitim ve saglik kaydi İSG ve Uyum'da girilir, burada gorunur.
Sunulurken sabit logo (KAR-051) ve kayit bagi (marka/isg-kayit.js) eklenir; kayitlar /panel/people-v1/isg uclarinda saklanir (aidexa_people/isg_yonetim.py). Dis kaynak yuklemez.
Portalin genel guvenlik kurali (CSP) satir ici betik ve stili engeller. Bu yuzden yalniz bu sayfa kendi kuralini alir:
- betik: yalniz dosyadaki betigin ozeti (sha256) ve portalin kendi dosyalari ('self', sabit logo) calisir; 'unsafe-inline' ve dis betik yok.
- stil: sayfa cok sayida satir ici stil ozniteligi urettigi icin 'unsafe-inline' gerekir (yalniz stil).
- ag baglantisi yalniz kendi sunucumuza (KAR-052: Yenilikler ve kilavuz pencereleri); form gonderimi ve cerceveleme kapali.
"""
import base64, hashlib, re
from pathlib import Path

APP_ID = 'isg'  # yetki: katalogdaki ISG uygulamasi (access-occupational-safety)
HTML = (Path(__file__).resolve().parent / 'index.html').read_bytes()


def script_hashes(html):
    # Tarayici ozeti satir sonlarini LF'ye cevirdikten sonra hesaplar.
    scripts = re.findall(rb'<script\b[^>]*>(.*?)</script>', html.replace(b'\r\n', b'\n'), re.S | re.I)
    return ["'sha256-" + base64.b64encode(hashlib.sha256(s).digest()).decode() + "'" for s in scripts]


# KAR-051: sabit logo butun modullerde aynidir. Onayli dosya degismez; sunulurken basliga yalniz ortak logo dosyalari eklenir ('self').
MARKA = (b'<link rel="stylesheet" href="/portal-v127/marka/marka.css"><script defer src="/portal-v127/marka/marka.js"></script><script src="/portal-v127/marka/isg-kayit.js"></script>')
assert HTML.count(b'</head>') == 1
SAYFA = HTML.replace(b'</head>', MARKA + b'</head>')

CSP = ("default-src 'none'; script-src 'self' " + ' '.join(script_hashes(HTML)) + "; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
       "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
