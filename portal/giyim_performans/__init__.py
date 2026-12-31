"""EXA-130 (GYP-K01…K14): Giyim Yardımı Hedef ve Performans Takip Sistemi sayfası, /giyim-performans.

Onaylanan taslağın (30.12.2026) ekranları; örnek veri yoktur. Kayıtlar /panel/people-v1/giyim-performans uçlarındadır (aidexa_people/giyim_performans.py).
AIDEXA_GIYIM_PERFORMANS_ACIK=1 olmadıkça adresler eski portal sayfasını gösterir (canlıya alma onayı: GYP-K12).
Portalın genel güvenlik kuralı (CSP) aynen geçerlidir; satır içi betik ve stil yoktur. Tatil ve Takip Yılları ekranlarının ayrı adresi yoktur (yeni Nginx adresi gerekmez).
"""
from pathlib import Path

APP_ID = 'giyim-performans'  # yetki: access-clothing-performance
ANAHTAR = 'AIDEXA_GIYIM_PERFORMANS_ACIK'
VARLIK = '/portal-v127/giyim-performans/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
KENDI = frozenset({'ekran.css', 'motor.js', 'temel.js', 'tablo.js', 'ekranlar.js', 'arama.js', 'ana.js'})
IK = frozenset({'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'menu.js', 'menu.css'})
ORTAK = frozenset({'bilesenler.css', 'tarih-secici.js', 'tarih-secici.css'})
LOGO = 'logo.png'  # Deniz Feneri logosu; Beden Ölçü formundaki dosyanın aynısı. Yalnız giriş formunda ve yazdırılan çıktıda görünür (GYP-K14).


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None. Ortak bileşenler kopyalanmaz, kendi yerinden sunulur."""
    if ad in KENDI: return KOK
    if ad in IK: return KOK.parent / 'insan_kaynaklari'
    if ad in ORTAK or ad == LOGO:
        alt = Path('beden_olcu/ekran') if ad == LOGO else Path('static')
        return next((d for d in (KOK.parent / 'aidexa_people' / alt, KOK.parents[1] / 'aidexa_people' / alt) if (d / ad).is_file()), None)
    return None
