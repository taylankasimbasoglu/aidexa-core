"""EXA-137 (SBT-K01…K21): Şartlı Bağış Takip Yönetimi sayfası, /sartli-bagis.

Onaylanan prototipin (31.12.2026) ekranları; örnek veri yoktur. Kayıtlar /panel/people-v1/sartli-bagis uçlarındadır (aidexa_people/sartli_bagis.py).
AIDEXA_SARTLI_BAGIS_ACIK=1 olmadıkça adresler eski portal sayfasını gösterir; canlıya alma onayı: Taylan, 01.01.2027 (SBT-K22).
Portalın genel güvenlik kuralı (CSP) aynen geçerlidir; satır içi betik ve stil yoktur. Ekranlar # ile açılır, yeni Nginx adresi gerekmez.
"""
from pathlib import Path

APP_ID = 'sartli-bagis'  # yetki: access-restricted-donation
ANAHTAR = 'AIDEXA_SARTLI_BAGIS_ACIK'
VARLIK = '/portal-v127/sartli-bagis/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
KENDI = frozenset({'ekran.css', 'temel.js', 'simge.js', 'excel.js', 'ornek.js', 'arama.js', 'ekranlar.js', 'ana.js'})
IK = frozenset({'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'menu.js', 'menu.css'})
ORTAK = frozenset({'bilesenler.css', 'tarih-secici.js', 'tarih-secici.css'})


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None. Ortak bileşenler kopyalanmaz, kendi yerinden sunulur."""
    if ad in KENDI: return KOK
    if ad in IK: return KOK.parent / 'insan_kaynaklari'
    if ad in ORTAK: return next((d for d in (KOK.parent / 'aidexa_people/static', KOK.parents[1] / 'aidexa_people/static') if (d / ad).is_file()), None)
    return None
