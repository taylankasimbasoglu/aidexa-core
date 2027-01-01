"""A-263 / A-264 / A-265: ilk rol ve unvan önerileri. Yalnız öneridir; portal yöneticisi Admin'den onaylamadan kaydedilmez.

Genel anlamlı unvanlara (Müdür, Uzman, Koordinatör, Danışman…) bilerek öneri yapılmaz: hangi işi yaptıkları unvandan anlaşılmaz.
"""
from .titles import title_key

IK_HEPSI = 'ik/*'
IK_OKUR = ('ik/ik-paneli', 'ik/personel-listesi', 'ik/personel-karti', 'ik/calisan-karnesi', 'ik/organizasyon-semasi')
EKIP = {**{k: 1 for k in IK_OKUR}, 'ik/izin-takvimi': 3, 'ik/giris-cikis': 2, 'ik/performans': 2, 'ik/dijital-talimatlar': 2}


def _alan(*app, duzey): return {'app/%s/*' % a: duzey for a in app}


SOSYAL = ('e-social-review', 'household-analysis', 'aid-decision-support', 'cash-aid-tracking', 'international-student-registration', 'periodic-aid')
LOJISTIK = ('clothing-size-request', 'clothing-performance', 'store-appointment')
IDARI = ('facility-management', 'fixed-assets', 'asset-custody', 'fleet-management')
MALI = ('restricted-donation', 'donation-box', 'invoice-payment')
BAGIS = ('restricted-donation', 'donation-box', 'feedback-satisfaction')
KALITE = ('quality-management', 'feedback-satisfaction', 'data-protection', 'documentation')
PROJE = ('project-proposal-studio', 'training-exercise-research')
DIS = ('grant-research', 'training-exercise-research', 'project-proposal-studio')
IK_CALISAN = {IK_HEPSI: 2, 'ik/sistem-ayarlari': 0, 'ik/ik-butcesi': 0, 'ik/bordro-ve-puantaj': 1, 'ik/personel-borclari': 1}
MALI_IK = {'ik/bordro-ve-puantaj': 1, 'ik/harcama-ve-avans': 1, 'ik/personel-borclari': 1, 'ik/ik-butcesi': 1}


def _rol(ad, ack, ekran=None, kapsam='kurum', hassas=(), tum=False, tanitim=False):
    return {'name': ad, 'description': ack, 'scope': kapsam, 'screens': ekran or {}, 'sensitive': list(hassas), 'all': tum, 'tour': tanitim}


ROLLER = {
    'genel_personel': _rol('Genel Personel', 'Yalnız Benim Sayfam. Modül ekranı açmaz.'),
    'denetci': _rol('Denetçi', 'Her ekranı gerçek kayıtlarla salt okunur görür; kaydedemez, değiştiremez, silemez, onaylayamaz.', tum=True),
    'tanitim': _rol('Tanıtım', 'Yeni personel içindir. Her ekranı görür, formları açıp dener; hiçbir işlem kaydedilmez.', tum=True, tanitim=True),
    'ust_yonetim': _rol('Üst Yönetim', 'Her ekranı salt okunur görür.', tum=True),
    'temsilci': _rol('Temsilci', 'Kendi temsilciliğinin personelini, izin ve giriş-çıkış kayıtlarını yönetir; ücretlerini görür.', EKIP, 'kendi_birim', ('ucret',)),
    'temsilcilik_yonetimi': _rol('Şube ve Temsilcilik Yönetimi', 'Kendi şube veya temsilciliğinin personelini, izin ve giriş-çıkış kayıtlarını yönetir; ücret görmez.', EKIP, 'kendi_birim'),
    'ik_yonetici': _rol('İnsan Kaynakları Yöneticisi', 'İnsan Kaynakları ekranlarının tamamını yönetir ve onaylar; ücret, TC kimlik no ve IBAN görür.', {IK_HEPSI: 3}, hassas=('ucret', 'kimlik', 'iban')),
    'ik_calisan': _rol('İnsan Kaynakları Personeli', 'İnsan Kaynakları kayıtlarını girer ve düzenler; ücret ve kimlik bilgisi görmez.', IK_CALISAN),
    'mali_yonetici': _rol('Mali İşler Yöneticisi', 'Mali işlem ekranlarını yönetir ve onaylar; bordro, avans ve borç ekranlarını görür.', {**_alan(*MALI, duzey=3), **MALI_IK}),
    'mali_calisan': _rol('Mali İşler Personeli', 'Mali işlem kayıtlarını girer ve düzenler.', _alan(*MALI, duzey=2)),
    'bagisci_yonetici': _rol('Bağışçı İlişkileri Yöneticisi', 'Bağış ve geri bildirim ekranlarını yönetir ve onaylar.', _alan(*BAGIS, duzey=3)),
    'bagisci_calisan': _rol('Bağışçı İlişkileri Personeli', 'Bağış ve geri bildirim kayıtlarını girer ve düzenler.', _alan(*BAGIS, duzey=2)),
    'yardim_yonetici': _rol('Sosyal Yardım Yöneticisi', 'Sosyal yardım ekranlarını yönetir ve onaylar.', _alan(*SOSYAL, duzey=3)),
    'yardim_calisan': _rol('Sosyal Yardım Personeli', 'Sosyal yardım kayıtlarını girer ve düzenler.', _alan(*SOSYAL, duzey=2)),
    'lojistik_yonetici': _rol('Lojistik ve Dağıtım Yöneticisi', 'Lojistik ve dağıtım ekranlarını yönetir ve onaylar.', _alan(*LOJISTIK, duzey=3)),
    'lojistik_calisan': _rol('Lojistik ve Dağıtım Personeli', 'Lojistik ve dağıtım kayıtlarını girer ve düzenler.', _alan(*LOJISTIK, duzey=2)),
    'idari_yonetici': _rol('İdari İşler Yöneticisi', 'Tesis, demirbaş, zimmet ve araç ekranlarını yönetir ve onaylar.', _alan(*IDARI, duzey=3)),
    'idari_calisan': _rol('İdari İşler Personeli', 'Tesis, demirbaş, zimmet ve araç kayıtlarını girer ve düzenler.', _alan(*IDARI, duzey=2)),
    'ik_idari_yonetici': _rol('İnsan Kaynakları ve İdari İşler Yöneticisi', 'İnsan Kaynakları ile idari işler ekranlarını yönetir ve onaylar; ücret, TC kimlik no ve IBAN görür.', {IK_HEPSI: 3, **_alan(*IDARI, duzey=3)}, hassas=('ucret', 'kimlik', 'iban')),
    'kalite_yonetici': _rol('Kurumsal Gelişim ve Kalite Yöneticisi', 'Kalite, uyum ve dokümantasyon ekranlarını yönetir ve onaylar.', _alan(*KALITE, duzey=3)),
    'kalite_calisan': _rol('Kurumsal Gelişim ve Kalite Personeli', 'Kalite, uyum ve dokümantasyon kayıtlarını girer ve düzenler.', _alan(*KALITE, duzey=2)),
    'proje_yonetici': _rol('Proje ve Etkinlikler Yöneticisi', 'Proje ve öneri ekranlarını yönetir ve onaylar.', _alan(*PROJE, duzey=3)),
    'proje_calisan': _rol('Proje ve Etkinlikler Personeli', 'Proje ve öneri kayıtlarını girer ve düzenler.', _alan(*PROJE, duzey=2)),
    'uluslararasi_yonetici': _rol('Uluslararası İlişkiler Yöneticisi', 'Hibe, fon ve proje ekranlarını yönetir ve onaylar.', _alan(*DIS, duzey=3)),
    'uluslararasi_calisan': _rol('Uluslararası İlişkiler Personeli', 'Hibe, fon ve proje kayıtlarını girer ve düzenler.', _alan(*DIS, duzey=2)),
    'iletisim_yonetici': _rol('Kurumsal İletişim Yöneticisi', 'Geri bildirim ve memnuniyet ekranlarını yönetir ve onaylar.', _alan('feedback-satisfaction', duzey=3)),
    'iletisim_calisan': _rol('Kurumsal İletişim Personeli', 'Geri bildirim ve memnuniyet kayıtlarını girer ve düzenler.', _alan('feedback-satisfaction', duzey=2)),
    'arama_yonetici': _rol('Arama Kurtarma Yöneticisi', 'Afet ve acil durum ekranlarını yönetir ve onaylar.', _alan('disaster-emergency', duzey=3)),
    'arama_calisan': _rol('Arama Kurtarma Personeli', 'Afet ve acil durum kayıtlarını girer ve düzenler.', _alan('disaster-emergency', duzey=2)),
    'bt_yonetici': _rol('Bilgi Teknolojileri Yöneticisi', 'Demirbaş ve zimmet ekranlarını yönetir ve onaylar.', _alan('fixed-assets', 'asset-custody', duzey=3)),
    'bt_calisan': _rol('Bilgi Teknolojileri Personeli', 'Demirbaş ve zimmet kayıtlarını girer ve düzenler.', _alan('fixed-assets', 'asset-custody', duzey=2)),
    # Unvana bağlanmayan, kişiye ek rol olarak verilen görevler
    'isg_sorumlusu': _rol('İSG Sorumlusu', 'İSG Yönetimi ile İSG ve Uyum ekranlarını yönetir. Kişiye ek rol olarak verilir.', {**_alan('occupational-safety', duzey=3), 'ik/isg-ve-uyum': 3}),
    'belge_kocan_sorumlusu': _rol('Belge Koçan Sorumlusu', 'Belge Koçan Yönetimi ekranlarını yönetir. Kişiye ek rol olarak verilir.', _alan('serial-document-control', duzey=3)),
    'arsiv_sorumlusu': _rol('Arşiv Sorumlusu', 'Arşiv Yönetimi ekranlarını yönetir. Kişiye ek rol olarak verilir.', _alan('corporate-archive', duzey=3)),
    'egitim_sorumlusu': _rol('Eğitim Sorumlusu', 'Eğitim Akademisi ekranlarını yönetir. Kişiye ek rol olarak verilir.', {**_alan('training-competency', duzey=3), 'ik/df-egitim-akademisi': 3}),
}

TAM = {
    'İç Denetçi': 'denetci', 'Rehberlik ve Denetim Koordinatörü': 'denetci',
    'Genel Başkan': 'ust_yonetim', 'Genel Müdür': 'ust_yonetim', 'Genel Müdür Yardımcısı': 'ust_yonetim', 'Yönetim Kurulu Başkanı': 'ust_yonetim',
    'Temsilci': 'temsilci', 'Temsilci Yardımcısı': 'temsilcilik_yonetimi', 'Şube Müdürü': 'temsilcilik_yonetimi', 'Şube Başkanı': 'temsilcilik_yonetimi',
    'İnsan Kaynakları ve İdari İşler Müdürü': 'ik_idari_yonetici', 'İnsan Kaynakları ve İdari İşler Yöneticisi': 'ik_idari_yonetici',
    'Mağaza Sorumlusu': 'lojistik_yonetici', 'Depo Sorumlusu': 'lojistik_yonetici',
    'Psikolog': 'yardim_calisan', 'Sosyal Çalışmacı': 'yardim_calisan', 'Muhasebe Elemanı': 'mali_calisan', 'Çağrı Merkezi Personeli': 'bagisci_calisan',
    **dict.fromkeys(('Temizlik Personeli', 'Güvenlik Görevlisi', 'Şoför', 'Eleman', 'Teknisyen', 'Destek Personeli', 'Destek Hizmetleri Personeli', 'Stajyer'), 'genel_personel'),
}
BAS = (  # unvanın başı -> alan; sıra önemlidir
    ('İnsan Kaynakları', 'ik'), ('Muhasebe', 'mali'), ('Mali İşler', 'mali'), ('Bağış', 'bagisci'), ('Ayni Bağış', 'bagisci'), ('Kurumsal Bağışçı', 'bagisci'), ('İletişim ve Kayıt', 'bagisci'),
    ('Yardım Hizmetleri', 'yardim'), ('Sosyal Hizmet', 'yardim'), ('Sosyal İnceleme', 'yardim'), ('Sosyal Yardım', 'yardim'), ('Yetim', 'yardim'),
    ('Lojistik', 'lojistik'), ('Depo', 'lojistik'), ('Mağaza', 'lojistik'), ('Ulus İrtibat', 'lojistik'), ('İdari İşler', 'idari'), ('Satın Alma', 'idari'),
    ('Kalite', 'kalite'), ('Kurumsal Gelişim', 'kalite'), ('Proje', 'proje'), ('Gönüllü', 'proje'), ('Uluslararası', 'uluslararasi'), ('Kaynak Geliştirme', 'uluslararasi'),
    ('Kurumsal İletişim', 'iletisim'), ('Halkla', 'iletisim'), ('Grafik', 'iletisim'), ('Sosyal Medya', 'iletisim'), ('Kamera', 'iletisim'), ('Dijital Medya', 'iletisim'),
    ('Arama Kurtarma', 'arama'), ('Bilgi Teknolojileri', 'bt'),
)
_TAM = {title_key(k): v for k, v in TAM.items()}
_BAS = tuple((title_key(k), v) for k, v in BAS)
_YONETICI = tuple(title_key(x) for x in ('Müdürü', 'Yöneticisi', 'Direktörü', 'Koordinatörü'))


def unvan_rolu(ad):
    """Unvan adı için önerilen rol kodu; ad işi belli etmiyorsa None."""
    k = title_key(ad)
    if k in _TAM: return _TAM[k]
    for bas, alan in _BAS:
        if k.startswith(bas): return alan + ('_yonetici' if k.endswith(_YONETICI) else '_calisan')
    return None


def ekranlar(rol, gecerli):
    """Önerideki 'x/*' kısaltmalarını gerçek ekranlara açar; tek tek yazılan ekran kısaltmayı ezer (0: kapalı)."""
    out = {}
    for k, v in rol['screens'].items():
        if k.endswith('*'): out.update({e: v for e in gecerli if e.startswith(k[:-1])})
    for k, v in rol['screens'].items():
        if not k.endswith('*'): out[k] = v
    return {k: v for k, v in out.items() if v and k in gecerli}
