"""EXA-151 (ARS-K01…K43): Arşiv Yönetimi sayfası, /arsiv.

Onaylanan prototipin (01.01.2027) ekranları; örnek veri yoktur. Kayıtlar /panel/people-v1/arsiv uçlarındadır (aidexa_people/arsiv).
AIDEXA_ARSIV_ACIK=1 olmadıkça adresler eski portal sayfasını gösterir; canlıya alma onayı: Taylan, 01.01.2027 (ARS-K42).
Portalın genel güvenlik kuralı (CSP) aynen geçerlidir; satır içi betik ve stil yoktur. Ekranlar # ile açılır, yeni Nginx adresi gerekmez.
"""
from pathlib import Path

APP_ID = 'arsiv'  # yetki: access-corporate-archive
ANAHTAR = 'AIDEXA_ARSIV_ACIK'
VARLIK = '/portal-v127/arsiv/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
KENDI = frozenset({'ekran.css', 'secim-ok.svg', 'secim-tik.svg', 'simge.js', 'qrcode.js', 'temel.js', 'veri.js', 'arama.js', 'tablo.js', 'etiket.js', 'soru.js', 'belge.js', 'xlsx.js', 'excel.js', 'ekranlar.js', 'ayarlar.js', 'islemler.js', 'kabuk.js'})
IK = frozenset({'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'menu.js', 'menu.css', 'renkli-simge.js'})
ORTAK = frozenset({'bilesenler.css', 'tarih-secici.js', 'tarih-secici.css'})


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None. Ortak bileşenler kopyalanmaz, kendi yerinden sunulur."""
    if ad in KENDI: return KOK
    if ad in IK: return KOK.parent / 'insan_kaynaklari'
    if ad in ORTAK: return next((d for d in (KOK.parent / 'aidexa_people/static', KOK.parents[1] / 'aidexa_people/static') if (d / ad).is_file()), None)
    return None
