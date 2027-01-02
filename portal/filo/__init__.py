"""EXA-144: Araç ve Filo sayfası, /filo.

Onaylanan prototipin (31.12.2026) ekranları; örnek veri yoktur. Kayıtlar /panel/people-v1/filo uçlarındadır (aidexa_people/filo).
AIDEXA_FILO_ACIK=1 olmadıkça /filo eski portal sayfasını gösterir. Menüler sayfa içindedir (#gorev, #yakit gibi); yeni Nginx adresi gerekmez.
Portalın genel güvenlik kuralı (CSP) geçerlidir; yalnız bu sayfada ana ekrana ekleme tanımı (manifest-src 'self') eklenir.
"""
import re
from pathlib import Path

APP_ID = 'filo'
VARLIK = '/portal-v127/filo/'
KOK = Path(__file__).resolve().parent
SECICI = next((d for d in (KOK.parent / 'aidexa_people/static', KOK.parents[1] / 'aidexa_people/static') if d.is_dir()), KOK)  # imajda ve depoda
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
TELEFON = (KOK / 'telefon.html').read_text(encoding='utf-8')  # girişsiz açılan görev formu
YOLLAR = frozenset({'/filo', '/filo/arac-kayitlari', '/filo/bakim', '/filo/gider'})
KENDI = frozenset({'ekran.css', 'temel.js', 'ekranlar.js', 'islemler.js', 'aktar.js', 'aktarim.js', 'qrcode.js', 'telefon.js', 'foto.js', 'gecmis.js', 'kilavuz.js',
                   'uygulama.webmanifest', 'simge.svg', 'simge-180.png', 'simge-192.png', 'simge-512.png'})
IK = frozenset({'menu.js', 'menu.css', 'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'renkli-simge.js'})  # KAR-039 kalp düğmesi, KAR-042 tarih kutusu ve renkli simgeler; kopyalanmaz, İnsan Kaynakları klasöründen sunulur
ORTAK = frozenset({'tarih-secici.js', 'tarih-secici.css'})  # Design System tarih seçicisi (aidexa_people/static)
GIRISSIZ = frozenset({'ekran.css', 'telefon.js', 'foto.js', 'simge.svg', 'simge-180.png', 'uygulama.webmanifest', 'simge-192.png', 'simge-512.png'})  # telefon sayfasının ve ana ekran simgesinin dosyaları; kayıt içermez

# Üst şeritteki "Kullanım kılavuzu" düğmesinin içeriği (portal/marka/ust.js); yalnız modül açıkken verilir.
KILAVUZ = {'adres': '/filo#kilavuz', 'bolumler': [{'ad': ad, 'adres': '/filo#kilavuz-' + k} for k, ad in (
    ('hizli', 'Hızlı başlangıç'), ('telefon', 'Telefonla görev formu'), ('gecmis', 'İşlem geçmişi ve belgeler'), ('servis', 'Servis ve bakım'), ('tarih', 'Muayene, sigorta ve hatırlatma'), ('zimmet', 'Araç zimmeti'), ('yakit', 'Yakıt, gider ve ceza'), ('rapor', 'Rapor ve çıktı'), ('sss', 'Sık sorulan sorular'))]}


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None."""
    return KOK if ad in KENDI else KOK.parent / 'insan_kaynaklari' if ad in IK else SECICI if ad in ORTAK else None


def telefon_adresi(yol, sorgu):
    """/filo?telefon= ya da /filo?telefon=12: karekodun ve telefon formunun adresi."""
    return yol == '/filo' and re.fullmatch(rb'telefon=[0-9]{0,9}', sorgu) is not None


def csp_for(path, csp):
    return csp + "; manifest-src 'self'" if path in YOLLAR and 'manifest-src' not in csp else csp
