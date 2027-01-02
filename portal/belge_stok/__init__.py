"""EXA-114 (K-95…K-100, T-27): Belge Koçan Yönetimi, gerçek kayıtla çalışan ekranlar; /belge-kocan.

Kayıtlar /panel/people-v1/belge-kocan uçlarındadır (aidexa_people/belge_kocan). AIDEXA_BELGE_KOCAN_VERI_ACIK=1 olmadıkça bu ekranlar kapalıdır.
Açıkken örnek verili prototip (portal/belge_kocan) sunulmaz. Yapılan aşamaların ekranları ADRESLER'dedir; öteki adresler Türkçe 404 verir.
Genel tablo, pencere, arama ve Excel dosyaları Arşiv ile ortaktır, kopyalanmaz.
"""
from pathlib import Path

APP_ID = 'belge-kocan'  # yetki: access-serial-document-control
ANAHTAR = 'AIDEXA_BELGE_KOCAN_VERI_ACIK'
TABAN, VARLIK = '/belge-kocan', '/portal-v127/belge-stok/'
KOK = Path(__file__).resolve().parent
SAYFA = (KOK / 'sayfa.html').read_text(encoding='utf-8')
ADRESLER = ('genel-durum', 'gorevlerim', 'yeni-talep', 'taleplerim', 'gelen-talepler', 'kocan-belge-listesi', 'zimmetli', 'zimmetsiz', 'stok-girisi', 'kullanimlar', 'iade-islemleri', 'gelen-transferler', 'giden-transferler',
            'gelen-transferler-temsilcilik', 'giden-transferler-temsilcilik', 'klasor-islemleri', 'rapor-birim-bazli-stok', 'rapor-kocan-takip-listesi', 'rapor-stok-girisleri', 'rapor-stok-cikislari', 'rapor-belge-kocan-kullanimi',
            'rapor-iptal-ve-zayi', 'rapor-alinan-zimmetler', 'rapor-iade-edilen-zimmetler', 'rapor-zimmet-tutanaklari', 'rapor-transfer', 'rapor-klasor', 'rapor-celiski', 'tanimlar', 'rol-yetkileri', 'ayarlar', 'formlar')
KENDI = frozenset({'stok.css', 'simge.js', 'veri.js', 'giris.js', 'ekranlar.js', 'tanimlar.js', 'aktar.js', 'ortak.js', 'cikti.js', 'talep.js', 'transfer.js', 'kullanim.js', 'iade.js', 'klasor.js', 'rapor.js', 'pano.js', 'form.js', 'kabuk.js'})
ARSIV = frozenset({'ekran.css', 'secim-ok.svg', 'secim-tik.svg', 'temel.js', 'arama.js', 'tablo.js', 'soru.js', 'xlsx.js'})
IK = frozenset({'tarih-kutu.js', 'tarih-kutu.css', 'tarih-takvim.svg', 'menu.js', 'menu.css'})
ORTAK = frozenset({'bilesenler.css', 'tarih-secici.js', 'tarih-secici.css'})


def klasor(ad):
    """İzinli dosyanın bulunduğu klasör; izinli değilse None."""
    if ad in KENDI: return KOK
    if ad in ARSIV: return KOK.parent / 'arsiv'
    if ad in IK: return KOK.parent / 'insan_kaynaklari'
    if ad in ORTAK: return next((d for d in (KOK.parent / 'aidexa_people/static', KOK.parents[1] / 'aidexa_people/static') if (d / ad).is_file()), None)
    return None


def kaydet(app, guard, yanit, bulunamadi, menu_gruplari):
    """guard(): None ya da hazır yanıt (giriş, 403, 503). Kök ve portal menüsündeki grup adresleri modülün ilk ekranını açar."""
    def sayfa(adres=None):
        red = guard()
        if red is not None: return red
        return yanit(SAYFA) if adres is None or adres in ADRESLER or adres in menu_gruplari else bulunamadi()
    app.add_url_rule(TABAN, 'belge_stok', sayfa); app.add_url_rule(TABAN + '/<path:adres>', 'belge_stok_ekran', sayfa)
