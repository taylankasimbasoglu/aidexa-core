"""EXA-128: yetki ekranının modül / alt modül / ekran / işlem kataloğu.

Kaynak: portal/catalog.json (uygulamalar ve bölümler) ve yetki.ekran_listesi (İnsan Kaynakları ekranları dahil).
Çıktı: aidexa_people/yetki_katalog.json. Çalışma anında API çağrısı yoktur; yeni modül, alt modül veya ekran
eklendiğinde `python -m aidexa_people.yetki_katalog` ile yeniden derlenir ve CI bayat dosyayı reddeder.

Her ekranda standart altı işlem bulunur. Bir ekranın desteklemediği işlem KISITLI ile işaretlenir; bu sözlük
yalnız ürün kararıyla doldurulur. Burada olmayan ekranlarda altı işlem de desteklenir kabul edilir.
"""
import json
from pathlib import Path

from .yetki import ekran_listesi

ROOT = Path(__file__).resolve().parents[1]
CIKTI = Path(__file__).resolve().parent / 'yetki_katalog.json'
KAYNAK = ROOT / 'portal' / 'catalog.json'

ISLEMLER = (('gor', 'Gör'), ('ekle', 'Ekle'), ('duzenle', 'Düzenle'), ('sil', 'Sil'), ('onayla', 'Onayla'), ('disa_aktar', 'Dışa aktar'))
IK_MODUL = 'İnsan Kaynakları Yönetimi'
# ekran anahtarı -> desteklenmeyen işlem anahtarları. Ürün kararı olmadan eklenmez.
KISITLI = {
    'ik/ik-paneli': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/isg-ve-uyum': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/zimmet-paneli': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/raporlar': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/organizasyon-semasi': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/organizasyon-semasi-tam-sayfa': ('ekle', 'duzenle', 'sil', 'onayla'),
    'ik/organizasyon-tanimlari': ('onayla',),
    'ik/takvim-ve-mesai-tanimlari': ('onayla',),
    'ik/sistem-ayarlari': ('onayla',),
    'app/e-social-review/degerlendirme': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/aid-decision-support/karar-surecleri': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/aid-decision-support/degerlendirme': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/cash-aid-tracking/takip': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/international-student-registration/takip': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/clothing-performance/gerceklesme': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/data-protection/uyum': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/digital-instruction-notice/takip': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/donation-box/takip': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/invoice-payment/takip': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/serial-document-control/genel-durum': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/serial-document-control/raporlar': ('ekle', 'duzenle', 'sil', 'onayla'),
    'app/serial-document-control/ayarlar-ve-tanimlar': ('onayla',),
}


def katalog_uret(katalog):
    """Katalog listesinden (portal/catalog.json biçimi) derlenmiş ağacı döndürür. Sıra ekran_listesi sırasıdır."""
    moduller, sira = {}, []
    for e in ekran_listesi(katalog):
        grup = e['group']
        if grup not in moduller:
            moduller[grup] = {'ad': grup, 'alt_moduller': {}}
            sira.append(grup)
        alt_anahtar = e['app'] or 'ik'
        alt = moduller[grup]['alt_moduller'].setdefault(alt_anahtar, {
            'anahtar': alt_anahtar,
            'ad': e['module'],
            'ekranlar': [],
        })
        kisitli = KISITLI.get(e['key'], ())
        alt['ekranlar'].append({
            'anahtar': e['key'],
            'ad': e['name'],
            'islemler': [{'anahtar': k, 'ad': ad, 'desteklenir': k not in kisitli} for k, ad in ISLEMLER],
        })
    agac = []
    for grup in sira:
        m = moduller[grup]
        agac.append({'ad': m['ad'], 'alt_moduller': list(m['alt_moduller'].values())})
    ekran_sayisi = sum(len(a['ekranlar']) for m in agac for a in m['alt_moduller'])
    uygulama_sayisi = sum(1 for m in agac for a in m['alt_moduller'] if a['anahtar'] != 'ik')
    return {
        'surum': 1,
        'kaynak': 'portal/catalog.json, aidexa_people/yetki.py (ekran_listesi)',
        'ekran_sayisi': ekran_sayisi,
        'uygulama_sayisi': uygulama_sayisi,
        'moduller': agac,
    }


def yaz(cikti=CIKTI, kaynak=KAYNAK):
    katalog = json.loads(Path(kaynak).read_text(encoding='utf-8'))
    metin = json.dumps(katalog_uret(katalog), ensure_ascii=False, indent=2) + '\n'
    Path(cikti).write_text(metin, encoding='utf-8')
    return metin


if __name__ == '__main__':
    yaz()
    print('yetki_katalog.json derlendi:', CIKTI)
