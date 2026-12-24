"""EXA-117 Asama A: ISG modulu sayfasi, /idari-isler/isg (kullanici karari 23.12.2026, yontem C).

index.html kullanicinin onayladigi dosyadir; tek fark ornek verinin kapatilmasidir (DEMO=false, karar 23.12.2026). Bayt bayt sunulur; kayit saklamaz, dis kaynak yuklemez.
Portalin genel guvenlik kurali (CSP) satir ici betik ve stili engeller. Bu yuzden yalniz bu sayfa kendi kuralini alir:
- betik: yalniz dosyadaki betigin ozeti (sha256) calisir; 'unsafe-inline' ve dis betik yok.
- stil: sayfa cok sayida satir ici stil ozniteligi urettigi icin 'unsafe-inline' gerekir (yalniz stil).
- ag baglantisi, form gonderimi ve cerceveleme kapali.
"""
import base64, hashlib, re
from pathlib import Path

APP_ID = 'isg'  # yetki: katalogdaki ISG uygulamasi (access-occupational-safety)
HTML = (Path(__file__).resolve().parent / 'index.html').read_bytes()


def script_hashes(html):
    # Tarayici ozeti satir sonlarini LF'ye cevirdikten sonra hesaplar.
    scripts = re.findall(rb'<script\b[^>]*>(.*?)</script>', html.replace(b'\r\n', b'\n'), re.S | re.I)
    return ["'sha256-" + base64.b64encode(hashlib.sha256(s).digest()).decode() + "'" for s in scripts]


CSP = ("default-src 'none'; script-src " + ' '.join(script_hashes(HTML)) + "; style-src 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
