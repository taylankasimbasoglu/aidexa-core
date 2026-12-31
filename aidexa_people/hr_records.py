"""EXA-121: Performans, Zimmet Paneli, İSG ve Uyum, DF Eğitim Akademisi ekranlarının sunucuda karşılığı olmayan kayıtları (migrations/053, 057).

Tek tablo, tür başına kapalı alan listesi: burada tanımlı olmayan tür veya alan kabul edilmez. Bir ekranın işlemi birden çok
kaydı birlikte değiştirir (demirbaş + servis kaydı gibi); hepsi tek işlemde, tek kilit altında ve kayıt sürümüyle yazılır.
Kurallar değişiklik uygulandıktan SONRAKİ duruma bakar; biri tutmazsa hiçbiri yazılmaz.
Sağlık raporu, muayene ve test sonucu, belge dosyası için tür YOKTUR; bu yoldan kaydedilemez.
Karşılığı olan bilgi burada çoğaltılmaz: eğitim ve yetkinlik ADI katalogdadır (KATALOG), kişinin tehlike sınıfı person kaydındadır.
"""
import re
from psycopg.types.json import Jsonb
from . import ik_erisim, onboarding
from .catalog import Catalog
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, day, shape, subject, text, today, version
from .izinli import gunluk, izinler

KILIT = 8216053
EN_COK_DEGISIKLIK = 200
EN_COK_KAYIT = 5000


# ---- alan doğrulayıcıları: değer alır, temizlenmiş değeri döndürür
def T(n, zorunlu=True): return lambda v: text(v, n, zorunlu)


def Cok(n, en_az=0):
    """Satır sonu içerebilen metin (tutanak)."""
    def f(v):
        if not isinstance(v, str): raise Invalid('Geçersiz metin')
        v = v.replace('\r\n', '\n').strip()
        if not en_az <= len(v) <= n or any(ord(c) < 32 and c != '\n' for c in v): raise Invalid('Geçersiz metin uzunluğu veya karakter')
        return v
    return f


def Tam(a, b):
    def f(v):
        if type(v) is not int or not a <= v <= b: raise Invalid(f'Değer {a} ile {b} arasında tam sayı olmalı')
        return v
    return f


def Sayi(a, b):
    def f(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not a <= v <= b: raise Invalid(f'Değer {a} ile {b} arasında olmalı')
        return round(v, 2)
    return f


def Bool(v):
    if type(v) is not bool: raise Invalid('Geçersiz seçim')
    return v


def Gun(v): return day(v).isoformat()
def Kimlik(v): return str(uuid(v))
def Kisi(v): return subject(v)


def Sec(*l):
    def f(v):
        if not isinstance(v, (str, int)) or isinstance(v, bool) or v not in l: raise Invalid('Geçersiz seçim')
        return v
    return f


def Bos(f): return lambda v: None if v is None else f(v)


def Liste(f, en_cok, en_az=0):
    def g(v):
        if not isinstance(v, list) or not en_az <= len(v) <= en_cok: raise Invalid('Geçersiz liste')
        return [f(x) for x in v]
    return g


def Nesne(**alan):
    alan = {k.rstrip('_'): d for k, d in alan.items()}  # not_ ve def_: Python'un ayrılmış sözcükleri

    def f(v):
        shape(v, tuple(alan))
        return {k: d(v[k]) for k, d in alan.items()}
    return f


def Ekli(nesne, **ek):
    """Sonradan eklenen isteğe bağlı alanlar: yazılmamışsa kayıt eskisi gibi geçerlidir; değişiklikte yazılmayan alanın eski değeri kalır (uygula)."""
    def f(v):
        if not isinstance(v, dict): raise Invalid('Geçersiz alanlar')
        return {**nesne({k: x for k, x in v.items() if k not in ek}), **{k: d(v[k]) for k, d in ek.items() if k in v}}
    f.ek = tuple(ek)
    return f


ROL360 = ('Kendisi', 'Üst', 'Ast', 'Eşdeğer')
KIMLIK = r'[A-Za-z0-9_-]{1,40}'


def Ic(v):
    """Form içindeki bölüm/yetkinlik/soru kimliği."""
    if not isinstance(v, str) or not re.fullmatch(KIMLIK, v): raise Invalid('Geçersiz kimlik')
    return v


FORM = Nesne(ad=T(120), kitle=Sec('Tüm çalışanlar', 'Yöneticiler'), aktif=Bool, bolumler=Liste(Nesne(
    id=Ic, ad=T(120), ag=Tam(0, 100), yet=Liste(Nesne(id=Ic, ad=T(120), ag=Tam(0, 100), sorular=Liste(Nesne(id=Ic, m=T(300)), 30, 1)), 20, 1)), 20, 1))

# tür: (alan doğrulayıcı, kişiye bağlı mı: None hayır / True zorunlu / False isteğe bağlı)
PERFORMANS = {
    'donem': (Nesne(ad=T(80), bas=Gun, bit=Gun, son=Gun, hB=Gun, hS=Gun, oB=Gun, oS=Gun, yB=Gun, yS=Gun, tB=Gun, tS=Gun, kal=Gun, sonuc=Gun, form=Kimlik, formY=Kimlik, durum=Sec('Planlandı', 'Açık', 'Kapandı')), None),
    'form': (FORM, None),
    'skala': (Nesne(etiket=Liste(Nesne(n=Tam(1, 5), ad=T(40), acik=T(200, False)), 5, 5)), None),
    'hkategori': (Nesne(ad=T(80), tur=Sec('all', 'yer', 'birim'), aktif=Bool), None),
    'hsablon': (Nesne(ad=T(120), acik=T(300, False), tip=Sec('Sayısal', 'Sözel'), ag=Tam(1, 100), deger=T(40, False), olcu=T(40), kat=Kimlik, aktif=Bool), None),
    'kalibrasyon': (Nesne(kalOn=Bool, hedefAg=Tam(0, 100), fark=Sayi(0, 4), azami=Sayi(0, 2), dagilim=Bool, kilit=Bool, roller=Liste(Sec('İK', 'Birim Yöneticisi', 'Eğitim ve Yetkinlik Yöneticisi', 'Denetmen'), 4)), None),
    'hatirlatma': (Nesne(asama=Sec('Hedef belirleme', 'Öz değerlendirme', 'Yönetici değerlendirmesi', '360° geri bildirim', 'Kalibrasyon toplantısı', 'Sonuçların paylaşılması'), grup=Sec('Öz değerlendirme bekleyen', 'Yönetici değerlendirmesi bekleyen', 'Başlamayan', 'Tüm katılımcılar'), zaman=Sec(-7, -3, -1, 0, 1, 3), kanal=Liste(Sec('Portal', 'E-posta', 'Mobil'), 3, 1), yon=Bool, aktif=Bool), None),
    'amir360': (Nesne(birim=Kimlik), True),
    'sayi360': (Nesne(ast=Tam(1, 5), es=Tam(1, 5)), None),
    'degerlendirme': (Nesne(donem=Kimlik, hedef=Tam(0, 100), oz=Bos(Sayi(1, 5)), yon=Bos(Sayi(1, 5)), not_=T(500, False), durum=Sec('Başlamadı', 'Öz değerlendirme', 'Yöneticide', 'Tamamlandı')), True),
    'hedef': (Nesne(ad=T(120), acik=T(300, False), tip=Sec('Sayısal', 'Sözel'), kat=Kimlik, birim=Bos(Kimlik), ag=Tam(1, 100), il=Tam(0, 100), gercek=T(120)), None),
    'geri360': (Nesne(deg=Sec(90, 180, 270, 360), kapsam=T(160), kisiler=Liste(Nesne(s=Kisi, il=Sec(*ROL360)), 60, 1), yanit=Liste(Nesne(i=Tam(0, 59), p=Sayi(1, 5), n=T(500, False)), 60)), True),
}
DEPODA, ZIMMETTE, IADE, SERVISTE, HURDA = ST = ('Depoda', 'Zimmette', 'İade bekliyor', 'Serviste', 'Hurda')
KKDLER = {
    'kk': (Nesne(ad=T(80), kat=T(60), ay=Tam(1, 120), std=T(80, False), aktif=Bool), None),
    'gr': (Nesne(ad=T(120), risk=T(300, False), hedef=T(40), items=Liste(Kimlik, 60), per=Liste(Nesne(k=Kimlik, ay=Tam(1, 120)), 60)), None),
}
ZIMMET = {
    'zkat': (Nesne(ad=T(80), ac=T(200, False), on=Bool), None),
    'zkalem': (Nesne(cat=Kimlik, ad=T(120), marka=T(80), model=T(80), on=Bool), None),
    'zdemirbas': (Ekli(Nesne(no=Tam(1, 9999999), k=Kimlik, seri=T(80), d=Gun, st=Sec(*ST), tut=Sec('—', 'İmza bekliyor', 'İmzalı', 'Eksik'), alis=Gun, bedel=Sayi(0, 1e9), loc=Kimlik, raf=T(120, False),
                        used=Bool, yen=Bos(Gun), tpl=Bos(Kimlik), rtpl=Bos(Kimlik), hg=T(300, False)),
                       arac=Bos(Tam(1, 2**53)), aracDurum=Bos(Sec('Sağlam', 'Hasarlı', 'Eksik'))), False),  # arac (EXA-144): kişi yerine Araç ve Filo'daki araca zimmetli
    'zservis': (Nesne(no=Tam(1, 9999999), item=Kimlik, giris=Gun, neden=T(300), firma=T(120, False), bedel=Sayi(0, 1e9), durum=Sec('Açık', 'Kapalı', 'İptal'), cikis=Bos(Gun), sonuc=T(60, False)), None),
    'ztutanak': (Nesne(tur=Sec('Zimmet teslim', 'İade'), ad=T(120), metin=Cok(4000, 30), on=Bool, def_=Bool), None),
    'kkt': (Ekli(Nesne(no=Tam(1, 9999999), k=Kimlik, teslim=Gun, yen=Gun, tut=Sec('İmza bekliyor', 'İmzalı', 'Eksik'), tpl=Bos(Kimlik), durum=Sec('Aktif', 'Yenilendi', 'İptal')),
                 adet=Tam(1, 999), model=T(60, False), egitim=Bool), True),
    **KKDLER,
}
SINIF = ('az_tehlikeli', 'tehlikeli')
SGK_TUR = ('İş kazası', 'Meslek hastalığı şüphesi')  # SGK'ya 3 iş günü içinde bildirilen olaylar
KKD_TESLIM = {'kkt': ZIMMET['kkt']}
ISG = {
    # ad ve kid eğitim kataloğundandır; kid yeni kayıtta null gelir, sunucu katalogdan bulur veya ekler.
    'egturu': (Nesne(kid=Bos(Kimlik), ad=T(180), per=Sec('sinif', 'sabit'), ay=Tam(0, 120), zor=Bool, hedef=Sec('all', 'loj', 'arac', 'tasima'), aktif=Bool), None),
    'tehlike': (Nesne(sinif=Bos(Sec(*SINIF)), gerekce=T(140, False)), True),
    'isyeri': (Nesne(birim=Kimlik, nace=T(10, False), resmi=Sec('', 'Az tehlikeli', 'Tehlikeli', 'Çok tehlikeli')), None),
    'mturu': (Nesne(ad=T(60), kay=Sec('sinif', 'sabit', 'tek'), ay=Tam(0, 120), ozel6=Bool, aktif=Bool), None),
    'testset': (Nesne(ad=T(60), testler=Liste(T(60), 8, 1), aktif=Bool), None),
    'uyari': (Nesne(ad=T(60), key=Sec('egit', 'saglik', 'sgk', 'ozel'), yasal=T(100, False), gun=Liste(Tam(0, 365), 12, 1), birim=Sec('gün', 'iş günü'), roller=Liste(Sec('isg', 'ik', 'by', 'kisi', 'sorumlu'), 5, 1),
                    kanal=Liste(Sec('portal', 'mobil'), 2, 1), aktif=Bool), None),
    'program': (Nesne(yil=Tam(2020, 2100), ay=Tam(0, 11), egt=Bos(Kimlik), ad=T(60), hedef=T(80), kisi=Tam(0, 9999), dur=Sec('Planlandı', 'Sürüyor', 'Tamamlandı', 'İptal')), None),
    # Kişi: DÖF sorumlusu. Olay kaydında yaralanan kişi ve sağlık bilgisi için alan yoktur.
    'olay': (Ekli(Nesne(tur=Sec('Ramak kala', *SGK_TUR), d=Gun, loc=Kimlik, yer=T(60, False), t=T(140), sgk=Bos(Gun), dof=Sec('Yok', 'Açık', 'Devam ediyor', 'Kapandı'), ter=Bos(Gun), akt=T(140, False)), kolluk=Bool), False),
    **KKDLER, **KKD_TESLIM,
}
SINAV = Nesne(tarih=Gun, gecme=Tam(0, 100))
EGITIM = {
    'egtalan': (Nesne(ad=T(120), acik=T(300, False), aktif=Bool), None),
    'egtyetkinlik': (Nesne(kid=Bos(Kimlik), ad=T(180), acik=T(300, False), alan=Bos(Kimlik), aktif=Bool), None),
    'egtseviye': (Nesne(ad=T(80), acik=T(300, False)), None),
    'egtayar': (Nesne(hedef=Kimlik), None),
    'egtadim': (Nesne(ad=T(80), acik=T(300, False), hafta=Tam(1, 52)), None),
    'egticerik': (Nesne(kid=Bos(Kimlik), ad=T(180), sure=Tam(1, 200), alan=Bos(Kimlik), egitmen=Kisi, adim=Bos(Kimlik), aktif=Bool), None),
    'egtdonem': (Nesne(ad=T(80), bas=Gun, bit=Gun, sinav=Liste(SINAV, 2, 2), alanlar=Liste(Kimlik, 60, 1), norm=Liste(Nesne(b=Kimlik, a=Kimlik, n=Tam(0, 99)), 3000)), None),
    'egtesle': (Nesne(donem=Kimlik, mentor=Kisi, yet=Liste(Kimlik, 60, 1), adim=Kimlik, bas=Gun), True),
    'egtsonuc': (Nesne(donem=Kimlik, sinav=Sec(1, 2), puan=Tam(0, 100)), True),
}


def Surum(v):
    v = text(v, 20)
    if not re.fullmatch(r'[0-9]+(\.[0-9]+){0,2}', v): raise Invalid('Sürüm sayısal olmalı (örnek: 1.0)')
    return v


def surum_sirasi(v): return [int(x) for x in (v.split('.') + ['0', '0'])[:3]]


# Doküman Yönetimi: dosyaların kendisi ve personel belgeleri burada değildir (dokuman.py, şifreli). Saklama süresi kararı
# verilmediği için alanı yoktur. grup.uye: Lokasyon ve Birim'de birim kimliği, Görev yetkisi'nde yetki kodu, Kişi grubu'nda kişi.
GRUP_TUR = ('Lokasyon', 'Birim', 'Görev yetkisi', 'Kişi grubu')
HEDEF = Nesne(tum=Bool, birimler=Liste(Kimlik, 300), unvanlar=Liste(Kimlik, 300), loks=Liste(Kimlik, 60), kisiler=Liste(Kisi, 1000))
DOKUMAN = {
    'dkategori': (Nesne(ad=T(80), acik=T(200), ic=Sec('file', 'shield', 'lock', 'users', 'edit', 'bell'), okundu=Bool, on=Bool), None),
    'dklasor': (Nesne(kat=Kimlik, ad=T(120), erisim=Bos(Kimlik), okundu=Sec('devral', 'evet', 'hayir'), aciklama=T(200, False), on=Bool), None),
    'dgrup': (Nesne(ad=T(120), tur=Sec(*GRUP_TUR), uye=Liste(T(128), 1000, 1), on=Bool), None),
    'dsablon': (Nesne(ad=T(120), klasor=Kimlik, surum=Surum, dosya=T(160), acik=T(200, False), on=Bool), None),
    'dtalimat': (Nesne(ad=T(160), tur=Sec('kural', 'genel', 'ozel'), ozet=T(300), surum=Surum, dosya=Kimlik, yayin=Gun, hedef=HEDEF, onay=Bool, sure=Tam(0, 90), yeniden=Bool, on=Bool), None),
}
# Personel Listesi, Personel Kartı ve Çalışan Karnesi (kuralları personel_ek.kart_kural). Kişi başına tek kkart ve tek kayrilis vardır; tutar yazılmaz.
BelgeKodu = lambda v: text(v, 40) if isinstance(v, str) and re.fullmatch(r'[a-z][a-z_]{1,39}', v) else Sec()(v)
KART = {
    'kturu': (Nesne(kod=Bos(BelgeKodu), ad=T(50), ack=T(160, False), deneme=Bool, belirli=Bool, aktif=Bool), None),
    'kbelge': (Nesne(kod=BelgeKodu, ad=T(50), zorunlu=Bool, kosul=Sec('tum', 'yabanci'), saglik=Bool, aktif=Bool), None),
    'kdeneme': (Nesne(varsayilan=Tam(1, 6), azami=Tam(1, 6), hatirlat=T(60), bitis=Sec('ik', 'oto')), None),
    'kkart': (Nesne(yaka=Sec('', 'beyaz', 'mavi'), yemek=Sec('', 'kart', 'nakit', 'yok'), yol=Sec('', 'var', 'servis', 'yok'), tur=Bos(Kimlik), metin=Liste(Nesne(id=Sec(*('m%d' % i for i in range(1, 10))), d=Sec('imza', 'yok', 'red'), t=Bos(Gun)), 9)), True),
    'kayrilis': (Nesne(tarih=Gun, neden=Sec('istifa', 'emeklilik', 'fesih', 'ikale', 'sure', 'devir'), ac=T(300, False), durum=Sec('surec', 'bitti'), borcOk=Bool, yontem=Sec('maas', 'kidem', 'elden'), kidemOk=Bool, hesap=Liste(Bool, 4, 4)), True),
}
ALANLAR = {'kart': KART, 'performans': PERFORMANS, 'zimmet': ZIMMET, 'isg': ISG, 'egitim': EGITIM, 'dokuman': DOKUMAN}
# Adı katalogda duran türler: (katalog türü, yeni öğenin grubu). Kayıtta yalnız kid saklanır, ad okunurken katalogdan gelir.
KATALOG = {'egturu': ('training', 'İş Sağlığı, Güvenlik ve İlk Yardım'), 'egticerik': ('training', 'Kurumsal Uyum ve Oryantasyon'), 'egtyetkinlik': ('competency', 'Kurumsal (Temel) Yetkinlikler')}
# KKD kalemi ve görev tanımı İSG ve Uyum ekranında yapılır; Zimmet Paneli yalnız okur.
OKUNAN = {'zimmet': set(KKDLER)}
# Kendi modülünün ucundan yazılan alanlar (isg_yonetim.py): alan -> (türler, kural, birimler(tur, d), kisiler(tur, d)). /admin/hr/records buradan uç açmaz.
MODUL = {}
TEKIL = {'kdeneme', 'skala', 'kalibrasyon', 'sayi360', 'egtayar'}


def kucuk(s): return s.strip().replace('İ', 'i').replace('I', 'ı').casefold()


def tekil_ad(rows, ad, mesaj):
    gorulen = set()
    for r in rows:
        k = kucuk(ad(r))
        if k in gorulen: raise Conflict(mesaj)
        gorulen.add(k)


def _form(d):
    if sum(b['ag'] for b in d['bolumler']) != 100: raise Invalid('Bölüm ağırlıkları toplamı 100 olmalı')
    if any(sum(y['ag'] for y in b['yet']) != 100 for b in d['bolumler']): raise Invalid('Her bölümde yetkinlik ağırlıkları toplamı 100 olmalı')


def _donem(d):
    if d['bit'] <= d['bas']: raise Invalid('Bitiş tarihi başlangıçtan sonra olmalı')
    if not d['bas'] <= d['son'] <= d['bit']: raise Invalid('Son gün dönem aralığı içinde olmalı')
    for a, b in (('hB', 'hS'), ('oB', 'oS'), ('yB', 'yS'), ('tB', 'tS')):
        if not d['bas'] <= d[a] <= d[b] <= d['bit']: raise Invalid('Aşama tarihleri dönem aralığı içinde ve sıralı olmalı')
    if d['oB'] < d['hS']: raise Invalid('Öz değerlendirme, hedef belirleme bittikten sonra başlamalı')
    if d['kal'] < d['yS']: raise Invalid('Kalibrasyon toplantısı yönetici değerlendirmesi bittikten sonra olmalı')
    if not d['kal'] <= d['sonuc'] <= d['bit']: raise Invalid('Sonuç paylaşım tarihi kalibrasyondan sonra ve dönem bitişinden önce olmalı')


def performans(D, degisen):
    """D: tür -> {id: kayıt}; degisen: [(tür, id, eski, yeni)]"""
    don, form, kat = D['donem'], D['form'], D['hkategori']
    for tur, _, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'donem':
            if e is None:
                if y['durum'] != 'Planlandı': raise Invalid('Yeni dönem Planlandı durumunda başlar')
            elif e['durum'] == 'Kapandı': raise Conflict('Kapanmış dönem değiştirilemez')
            elif y is None:
                if e['durum'] != 'Planlandı': raise Conflict('Yalnız planlanan dönem silinebilir')
            elif (e['durum'], y['durum']) not in {('Planlandı', 'Planlandı'), ('Planlandı', 'Açık'), ('Açık', 'Açık'), ('Açık', 'Kapandı')}: raise Conflict('Dönem durumu bu şekilde değişmez')
            if y:
                _donem(y)
                if y['durum'] != 'Kapandı':
                    for k, kitle in (('form', 'Tüm çalışanlar'), ('formY', 'Yöneticiler')):
                        f = form.get(y[k])
                        if not f or not f['data']['aktif'] or f['data']['kitle'] != kitle: raise Invalid('Çalışan ve yönetici formunu seçin')
        elif tur == 'form':
            if y: _form(y)
        elif tur == 'skala':
            if [x['n'] for x in y['etiket']] != [1, 2, 3, 4, 5]: raise Invalid('Skala 1 ile 5 arasındaki puanlardan oluşur')
            tekil_ad(y['etiket'], lambda x: x['ad'], 'Bir etiket birden fazla puanda kullanılmış')
        elif tur == 'hsablon':
            if y and y['tip'] == 'Sayısal' and not y['deger']: raise Invalid('Sayısal şablonda hedef değeri gerekir')
        elif tur == 'kalibrasyon':
            if len(set(y['roller'])) != len(y['roller']) or (y['kalOn'] and not y['roller']): raise Invalid('Kalibrasyon açıkken en az bir katılımcı rol seçin')
        elif tur == 'amir360': raise Conflict('360° amiri artık organizasyondan gelir; ayrıca seçilmez. Sayfayı yenileyin')  # A-277: eski kayıtlar durur, kullanılmaz
        elif tur == 'hatirlatma':
            if y and len(set(y['kanal'])) != len(y['kanal']): raise Invalid('Bir kanal birden fazla yazılmış')
        elif tur == 'degerlendirme':
            if e and y and (e['donem'] != y['donem'] or eski['subject'] != yeni['subject']): raise Invalid('Değerlendirmenin kişisi ve dönemi değişmez')
            p = don.get((y or e)['donem'])
            if not p or p['data']['durum'] != 'Açık': raise Conflict('Değerlendirme yalnız açık dönemde değişir')
            if y is None:
                if e['durum'] != 'Başlamadı': raise Conflict('Yalnız başlamamış değerlendirme listeden çıkarılır')
            else:
                if y['yon'] is not None and y['oz'] is None: raise Invalid('Yönetici puanından önce öz değerlendirme puanı girilmeli')
                uygun = {'Tamamlandı'} if y['yon'] is not None else {'Yöneticide'} if y['oz'] is not None else {'Başlamadı', 'Öz değerlendirme'}
                if y['durum'] not in uygun: raise Invalid('Değerlendirme durumu puanlarla uyuşmuyor')
        elif tur == 'geri360':
            if e is None:
                if y['yanit']: raise Invalid('Yeni 360° değerlendirme yanıtsız başlar')
                ks = [k['s'] for k in y['kisiler']]
                if len(set(ks)) != len(ks): raise Invalid('Bir değerlendirici birden fazla seçilmiş')
                if any((k['il'] == 'Kendisi') != (k['s'] == yeni['subject']) for k in y['kisiler']): raise Invalid('Değerlendirici ilişkisi geçersiz')
                if y['deg'] != 90 * len({k['il'] for k in y['kisiler']}): raise Invalid('Değerlendirme kapsamı seçilen gruplarla uyuşmuyor')
            elif y:
                if eski['subject'] != yeni['subject'] or any(e[k] != y[k] for k in ('deg', 'kapsam', 'kisiler')): raise Conflict('Başlatılmış 360° değerlendirmenin kişileri değişmez')
                i = [a['i'] for a in y['yanit']]
                if len(set(i)) != len(i) or any(a >= len(y['kisiler']) for a in i) or not {a['i'] for a in e['yanit']} <= set(i): raise Invalid('Geçersiz yanıt')
    dl = sorted((r['data'] for r in don.values()), key=lambda d: d['bas'])
    tekil_ad(dl, lambda d: d['ad'], 'Bu adla başka bir dönem var')
    if any(a['bit'] >= b['bas'] for a, b in zip(dl, dl[1:])): raise Conflict('Dönem tarihleri başka bir dönemle çakışıyor')
    if sum(d['durum'] == 'Açık' for d in dl) > 1: raise Conflict('Aynı anda yalnız bir dönem açık olabilir')
    tekil_ad(form.values(), lambda r: r['data']['ad'], 'Bu adla başka bir form var')
    for d in dl:
        for k in ('form', 'formY'):
            if d[k] not in form: raise Conflict('Dönemde kullanılan form silinemez')
            if d['durum'] != 'Kapandı' and not form[d[k]]['data']['aktif']: raise Conflict('Dönemde kullanılan form pasife alınamaz')
    if any(d['donem'] not in don for d in (r['data'] for r in D['degerlendirme'].values())): raise Conflict('Değerlendirmesi olan dönem silinemez')
    tekil_ad(kat.values(), lambda r: r['data']['ad'], 'Bu adla başka bir kategori var')
    if not any(r['data']['aktif'] for r in kat.values()): raise Conflict('En az bir etkin hedef kategorisi kalmalı')
    tekil_ad(D['hsablon'].values(), lambda r: r['data']['ad'], 'Bu adla başka bir şablon var')
    for r in list(D['hsablon'].values()) + list(D['hedef'].values()):
        if r['data']['kat'] not in kat: raise Conflict('Hedef veya şablonda kullanılan kategori silinemez')
    if sum(r['data']['ag'] for r in D['hedef'].values()) > 100: raise Conflict('Hedeflerin toplam ağırlığı 100 değerini aşamaz')
    if len({(r['data']['asama'], r['data']['grup'], r['data']['zaman']) for r in D['hatirlatma'].values()}) != len(D['hatirlatma']): raise Conflict('Aynı aşama, kitle ve zamanlamayla başka bir kural var')
    if len({(r['subject'], r['data']['donem']) for r in D['degerlendirme'].values()}) != len(D['degerlendirme']): raise Conflict('Bu kişi değerlendirme listesinde zaten var')
    acik = [r['subject'] for r in D['geri360'].values() if len(r['data']['yanit']) < len(r['data']['kisiler'])]
    if len(set(acik)) != len(acik): raise Conflict('Bu kişi için süren bir 360° değerlendirme var')


ARAC_KONU = 'Araç ve Filo'  # değişiklik günlüğündeki konu; Zimmet Paneli kendi konusunu yazar
GECIS = {(DEPODA, ZIMMETTE), (DEPODA, SERVISTE), (DEPODA, HURDA), (ZIMMETTE, IADE), (ZIMMETTE, DEPODA), (ZIMMETTE, SERVISTE), (IADE, DEPODA), (IADE, SERVISTE), (SERVISTE, DEPODA), (SERVISTE, HURDA)}


def kkt_kurali(D, degisen):
    """KKD teslim kayıtları: silinmez, kişi ve kalem değişmez, kişi başına kalemde tek geçerli kayıt olur."""
    bugun = today().isoformat()
    for tur, _, eski, yeni in degisen:
        if tur != 'kkt': continue
        if yeni is None: raise Conflict('KKD teslim kaydı silinmez, iptal edilir')
        e = eski and eski['data']; y = yeni['data']
        if y['k'] not in D['kk']: raise Invalid('KKD kalemi bulunamadı')
        if y['yen'] <= y['teslim']: raise Invalid('Yenileme tarihi teslim tarihinden sonra olmalı')
        if y['teslim'] > bugun: raise Invalid('Teslim tarihi bugünden ileri olamaz')
        if e is None:
            if y['durum'] != 'Aktif' or y['tut'] == 'İmzalı': raise Invalid('Yeni teslim kaydı geçerli ve imzasız başlar')
        else:
            if e['durum'] != 'Aktif': raise Conflict('Kapanmış KKD teslim kaydı değiştirilemez')
            if eski['subject'] != yeni['subject'] or any(e[k] != y[k] for k in ('no', 'k', 'teslim')): raise Conflict('KKD teslim kaydının kişisi, kalemi ve teslim tarihi değişmez')
    tekil_ad(D['kkt'].values(), lambda r: str(r['data']['no']), 'Kayıt numarası başka bir oturumda kullanıldı; ekran yenilendi')
    ak = [(r['subject'], r['data']['k']) for r in D['kkt'].values() if r['data']['durum'] == 'Aktif']
    if len(set(ak)) != len(ak): raise Conflict('Bu kişide bu KKD kaleminin geçerli bir teslim kaydı var')


def zimmet(D, degisen):
    kat, kalem, dem, srv, tut = D['zkat'], D['zkalem'], D['zdemirbas'], D['zservis'], D['ztutanak']
    bugun = today().isoformat()
    for tur, ident, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'zdemirbas':
            if y is None:
                if e['st'] != DEPODA or e['used'] or any(r['data']['item'] == ident for r in srv.values()): raise Conflict('Zimmet veya servis geçmişi olan demirbaş silinmez, hurdaya ayrılır')
                continue
            if yeni['subject'] is not None or y['st'] not in (ZIMMETTE, IADE): y.pop('arac', None); y.pop('aracDurum', None)  # kişiye verilen, depoya ya da servise giden demirbaş araçtan çıkar
            elif y.get('arac') is None: y.pop('arac', None); y.pop('aracDurum', None)
            sahipsiz = yeni['subject'] is None and 'arac' not in y
            if sahipsiz == (y['st'] in (ZIMMETTE, IADE)) or (y['tut'] == '—') != sahipsiz: raise Invalid('Demirbaş durumu ile zimmet kişisi uyuşmuyor')
            if y['alis'] > bugun: raise Invalid('Alış tarihi bugünden ileri olamaz')
            if y['st'] == HURDA and not y['hg']: raise Invalid('Hurdaya ayırma gerekçesi zorunludur')
            if yeni['subject'] and y['yen'] and y['yen'] <= y['d']: raise Invalid('Yenileme tarihi teslim tarihinden sonra olmalı')
            if y['k'] not in kalem: raise Invalid('Kalem tanımı bulunamadı')
            if any(y[k] and y[k] not in tut and (not e or e[k] != y[k]) for k in ('tpl', 'rtpl')): raise Invalid('Tutanak şablonu bulunamadı')
            if e is None:
                if y['st'] != DEPODA or y['used']: raise Invalid('Yeni demirbaş depoda başlar')
            else:
                if e['st'] == HURDA: raise Conflict('Hurdaya ayrılmış demirbaş değiştirilemez')
                if e['st'] != y['st'] and (e['st'], y['st']) not in GECIS: raise Conflict('Demirbaş durumu bu şekilde değişmez')
                if e['no'] != y['no']: raise Conflict('Demirbaş numarası değişmez')
                if e['used'] and (not y['used'] or e['k'] != y['k']): raise Conflict('Zimmet veya servis geçmişi olan demirbaşın kalem tanımı değiştirilemez')
                if e['st'] != y['st'] and not y['used']: raise Invalid('Zimmet veya servis geçmişi olan demirbaş kullanılmış sayılır')
                if e['st'] == y['st'] and (eski['subject'] != yeni['subject'] or e.get('arac') != y.get('arac')): raise Conflict('Zimmet kişisi değişmez; önce iade alın')
            if y['st'] == ZIMMETTE and (not e or e['st'] == DEPODA) and not kalem[y['k']]['data']['on']: raise Conflict('Kalem tanımı pasif; bu demirbaş zimmete verilemez')
        elif tur == 'zservis':
            if y is None: raise Conflict('Servis kaydı silinmez, iptal edilir')
            if y['item'] not in dem: raise Invalid('Demirbaş bulunamadı')
            if y['giris'] > bugun: raise Invalid('Giriş tarihi bugünden ileri olamaz')
            if (y['cikis'] is not None) != (y['durum'] == 'Kapalı'): raise Invalid('Çıkış tarihi yalnız kapanan kayıtta bulunur')
            if y['cikis'] and not y['giris'] <= y['cikis'] <= bugun: raise Invalid('Çıkış tarihi girişten önce veya bugünden ileri olamaz')
            if e is None:
                if y['durum'] != 'Açık': raise Invalid('Yeni servis kaydı açık başlar')
            elif e['durum'] != 'Açık': raise Conflict('Kapanmış servis kaydı değiştirilemez')
            elif e['item'] != y['item'] or e['no'] != y['no']: raise Conflict('Servis kaydının demirbaşı değişmez')
        elif tur == 'ztutanak':
            if y and ('[KİŞİ]' not in y['metin'] or '[DEMİRBAŞ]' not in y['metin']): raise Invalid('Metinde [KİŞİ] ve [DEMİRBAŞ] alanları bulunmalı')
            if y is None and any(ident in (r['data']['tpl'], r['data'].get('rtpl')) for t in ('zdemirbas', 'kkt') for r in D[t].values()): raise Conflict('Tutanakta kullanılmış şablon silinemez; pasife alabilirsiniz')
        elif tur == 'zkalem' and y and (not e or e['cat'] != y['cat']) and not (y['cat'] in kat and kat[y['cat']]['data']['on']): raise Invalid('Etkin bir kategori seçin')
    kkt_kurali(D, degisen)
    tekil_ad(kat.values(), lambda r: r['data']['ad'], 'Bu adla bir kategori zaten var')
    if any(t == 'zkat' for t, *_ in degisen) and kat and not any(r['data']['on'] for r in kat.values()): raise Conflict('En az bir aktif kategori kalmalı')
    tekil_ad(kalem.values(), lambda r: '\n'.join(kucuk(r['data'][k]) for k in ('ad', 'marka', 'model')), 'Aynı ad, marka ve model ile bir kalem tanımı zaten var')
    if any(r['data']['cat'] not in kat for r in kalem.values()): raise Conflict('Kalem tanımı bağlı kategori silinemez')
    if any(r['data']['k'] not in kalem for r in dem.values()): raise Conflict('Demirbaşı olan kalem tanımı silinemez')
    tekil_ad(dem.values(), lambda r: r['data']['seri'], 'Bu seri no başka bir demirbaşta kayıtlı')
    for t in (dem, srv): tekil_ad(t.values(), lambda r: str(r['data']['no']), 'Kayıt numarası başka bir oturumda kullanıldı; ekran yenilendi')
    acik = sorted(r['data']['item'] for r in srv.values() if r['data']['durum'] == 'Açık')
    if acik != sorted(i for i, r in dem.items() if r['data']['st'] == SERVISTE): raise Conflict('Servisteki demirbaş ile açık servis kaydı uyuşmuyor')
    tekil_ad(tut.values(), lambda r: r['data']['tur'] + '\n' + kucuk(r['data']['ad']), 'Bu türde aynı adla bir şablon var')
    for t in ('Zimmet teslim', 'İade'):
        l = [r['data'] for r in tut.values() if r['data']['tur'] == t]
        v = [d for d in l if d['def']]
        if len(v) > 1 or any(not d['on'] for d in v) or (not v and any(d['on'] for d in l)): raise Conflict('Her türde bir etkin varsayılan şablon bulunur')


def katalog_kurali(degisen):
    for tur, _, eski, yeni in degisen:
        if tur in KATALOG and yeni and yeni['data']['kid'] != (eski['data']['kid'] if eski else None): raise Invalid('Katalog bağlantısı değişmez')


def isg(D, degisen):
    kk, gr, et = D['kk'], D['gr'], D['egturu']; bugun = today().isoformat()
    katalog_kurali(degisen)
    for tur, ident, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'egturu':
            if (y or e)['per'] == 'sinif' or (e and e['per'] == 'sinif'):  # Temel İSG: periyot tehlike sınıfına göre, yasal zorunlu
                if not e or not y or any(e[k] != y[k] for k in ('per', 'ay', 'ad')) or not y['aktif']: raise Conflict('Tehlike sınıfına bağlı temel İSG eğitiminin adı ve periyodu değişmez; pasife alınamaz ve silinemez')
            elif y and y['ay'] < 1: raise Invalid('Geçerlilik periyodu 1 ile 120 ay arasında olmalı')
        elif tur == 'mturu':
            if (y or e)['kay'] == 'sinif' or (e and e['kay'] == 'sinif'):
                if not e or not y or any(e[k] != y[k] for k in ('kay', 'ay', 'ad', 'ozel6')) or not y['aktif']: raise Conflict('Periyodik muayene yasal zorunludur; değiştirilemez, pasife alınamaz ve silinemez')
            elif y and ((y['kay'] == 'sabit') != (y['ay'] > 0) or (y['kay'] == 'tek' and y['ozel6'])): raise Invalid('Sabit süre 1 ile 120 ay arasında olmalı')
        elif tur == 'uyari':
            if (e or y)['key'] != 'ozel':
                if not e or not y or e['key'] != y['key'] or e['ad'] != y['ad'] or e['birim'] != y['birim'] or not y['aktif']: raise Conflict('Yasal zorunlu uyarı kuralı kapatılamaz, silinemez ve adı değişmez')
            elif y and (y['key'] != 'ozel' or y['birim'] != 'gün'): raise Invalid('Geçersiz uyarı kuralı')
            if y:
                if y['gun'] != sorted(set(y['gun']), reverse=True): raise Invalid('Aynı gün birden fazla yazılmış')
                if any(len(set(y[k])) != len(y[k]) for k in ('roller', 'kanal')): raise Invalid('Bir alıcı veya kanal birden fazla yazılmış')
        elif tur == 'tehlike':
            if y is None: raise Conflict('Kişi ataması silinmez; sınıf kaldırılarak kapatılır')
            if e and eski['subject'] != yeni['subject']: raise Conflict('Atamanın kişisi değişmez')
            if y['sinif'] and len(y['gerekce']) < 5: raise Invalid('Gerekçe en az 5 karakter olmalı')
        elif tur == 'isyeri' and y:
            if y['nace'] and not re.fullmatch(r'[0-9]{2}\.[0-9]{2}(\.[0-9]{2})?', y['nace']): raise Invalid('NACE kodu 00.00 veya 00.00.00 biçiminde olmalı')
            if bool(y['nace']) != bool(y['resmi']): raise Invalid('NACE kodu ile resmî tehlike sınıfı birlikte girilir')
        elif tur == 'testset' and y: tekil_ad(y['testler'], lambda x: x, 'Bir rapor veya test birden fazla yazılmış')
        elif tur == 'program' and y:
            if y['egt'] and y['egt'] not in et: raise Invalid('Eğitim türü bulunamadı')
        elif tur == 'gr' and y:
            if len(set(y['items'])) != len(y['items']) or any(k not in kk for k in y['items']): raise Invalid('KKD kalemi bulunamadı')
            if len({p['k'] for p in y['per']}) != len(y['per']) or not {p['k'] for p in y['per']} <= set(y['items']): raise Invalid('Yenileme periyodu yalnız seçilen kalemler için girilir')
        elif tur == 'olay' and y:
            if y['d'] > bugun: raise Invalid('Olay tarihi bugünden sonra olamaz')
            if len(y['t']) < 5: raise Invalid('Kısa olay tanımı en az 5 karakter olmalı')
            if y['sgk'] and (y['tur'] not in SGK_TUR or not y['d'] <= y['sgk'] <= bugun): raise Invalid('SGK bildirim tarihi geçersiz')
            if y.get('kolluk') and y['tur'] not in SGK_TUR: raise Invalid('Ramak kala kaydında kolluğa bildirim yazılmaz')
            if y['dof'] == 'Yok':
                if y['tur'] == 'İş kazası': raise Invalid('İş kazası için DÖF açılmalı')
                if yeni['subject'] or y['ter'] or y['akt']: raise Invalid('DÖF açılmadıysa sorumlu ve termin bulunmaz')
            elif not yeni['subject'] or not y['ter'] or y['ter'] < y['d'] or len(y['akt']) < 3: raise Invalid('DÖF sorumlusu, termini ve yapılacak iş gerekli')
    kkt_kurali(D, degisen)
    for t, m in (('egturu', 'eğitim türü'), ('mturu', 'muayene türü'), ('testset', 'test seti'), ('uyari', 'kural'), ('kk', 'KKD kalemi'), ('gr', 'görev')): tekil_ad(D[t].values(), lambda r: r['data']['ad'], f'Bu adla bir {m} zaten var')
    if any(r['data']['egt'] and r['data']['egt'] not in et for r in D['program'].values()): raise Conflict('Programda kullanılan eğitim türü silinemez; pasife alın')
    if any(k not in kk for r in gr.values() for k in r['data']['items']) or any(r['data']['k'] not in kk for r in D['kkt'].values()): raise Conflict('Görev eşleşmesi veya teslim kaydı olan KKD kalemi silinemez; pasife alın')
    if len({r['data']['birim'] for r in D['isyeri'].values()}) != len(D['isyeri']): raise Conflict('Bu işyerinin NACE kaydı zaten var')
    if len({r['subject'] for r in D['tehlike'].values()}) != len(D['tehlike']): raise Conflict('Bu kişi için atama zaten var')


def egitim(D, degisen):
    al, yt, sv, ad, ic, don, es, so = (D[k] for k in ('egtalan', 'egtyetkinlik', 'egtseviye', 'egtadim', 'egticerik', 'egtdonem', 'egtesle', 'egtsonuc'))
    bugun = today().isoformat()
    katalog_kurali(degisen)

    def donem(i, acik=False):
        d = don.get(i)
        if not d: raise Invalid('Dönem bulunamadı')
        if d['data']['bit'] < bugun: raise Conflict('Kapanmış dönem değiştirilemez')
        if acik and d['data']['bas'] > bugun: raise Conflict('Planlanan dönemde sonuç girilemez')
        return d['data']
    for tur, ident, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'egtdonem':
            if y is None: raise Conflict('Dönem silinmez')
            if e and e['bit'] < bugun: raise Conflict('Kapanmış dönem değiştirilemez')
            if y['bit'] <= y['bas']: raise Invalid('Bitiş tarihi başlangıçtan sonra olmalı')
            if y['bit'] < bugun: raise Invalid('Dönem bitişi bugünden önce olamaz')
            a, b = (s['tarih'] for s in y['sinav'])
            if not y['bas'] <= a < b <= y['bit']: raise Invalid('Sınav tarihleri dönem aralığında olmalı; 2. sınav 1. sınavdan sonra olmalı')
            if len(set(y['alanlar'])) != len(y['alanlar']) or (not e and any(k not in al for k in y['alanlar'])): raise Invalid('Geçersiz alan seçimi')
            if len({(n['b'], n['a']) for n in y['norm']}) != len(y['norm']): raise Invalid('Norm birden fazla yazılmış')
        elif tur == 'egtesle':
            if y is None: raise Conflict('Mentor eşleşmesi silinmez')
            d = donem(y['donem'])
            if e: raise Conflict('Mentor eşleşmesi değiştirilemez')
            if y['mentor'].casefold() == yeni['subject'].casefold(): raise Invalid('Kişi kendisinin mentoru olamaz')
            if len(set(y['yet'])) != len(y['yet']) or any(k not in yt for k in y['yet']): raise Invalid('Hedef yetkinlik bulunamadı')
            if y['adim'] not in ad: raise Invalid('Gelişim adımı bulunamadı')
            if y['bas'] > d['bit']: raise Invalid('Başlangıç tarihi dönem bitişinden sonra olamaz')
        elif tur == 'egtsonuc':
            if e and y and (eski['subject'] != yeni['subject'] or any(e[k] != y[k] for k in ('donem', 'sinav'))): raise Conflict('Sınav sonucunun kişisi ve sınavı değişmez')
            donem((y or e)['donem'], True)
            if y and not any(r['subject'] == yeni['subject'] and r['data']['donem'] == y['donem'] for r in es.values()): raise Invalid('Sonuç yalnız mentor eşleşmesi olan çalışana girilir')
        elif tur == 'egticerik' and y and any(y[k] and y[k] not in D[t] for k, t in (('alan', 'egtalan'), ('adim', 'egtadim'))): raise Invalid('Alan veya gelişim adımı bulunamadı')
        elif tur == 'egtyetkinlik' and y and y['alan'] and y['alan'] not in al: raise Invalid('Alan bulunamadı')
    for t, m in (('egtalan', 'alan'), ('egtyetkinlik', 'yetkinlik'), ('egtseviye', 'seviye'), ('egtadim', 'adım'), ('egticerik', 'eğitim içeriği'), ('egtdonem', 'dönem')): tekil_ad(D[t].values(), lambda r: r['data']['ad'], f'Bu adla başka bir {m} var')
    silinen = {t for t, _, e, y in degisen if y is None}
    if {'egtalan'} & {t for t, *_ in degisen} and al and not any(r['data']['aktif'] for r in al.values()): raise Conflict('En az bir etkin alan kalmalı')
    for t, m in (('egtseviye', 'seviye'), ('egtadim', 'gelişim adımı')):
        if t in silinen and len(D[t]) < 2: raise Conflict(f'En az iki {m} kalmalı')
    if any(r['data']['hedef'] not in sv for r in D['egtayar'].values()): raise Conflict('Hedef seviye silinemez; önce başka bir seviyeyi hedef yapın')
    if any(r['data']['alan'] and r['data']['alan'] not in al for t in (yt, ic) for r in t.values()): raise Conflict('Eğitim içeriği veya yetkinliği olan alan silinemez; pasife alın')
    if any(k not in yt for r in es.values() for k in r['data']['yet']): raise Conflict('Mentor eşleşmesinde seçilmiş yetkinlik silinemez; pasife alın')
    if any(r['data']['adim'] not in ad for r in es.values()) or any(r['data']['adim'] and r['data']['adim'] not in ad for r in ic.values()): raise Conflict('Eşleşmede veya eğitim içeriğinde kullanılan adım silinemez')
    dl = sorted((r['data'] for r in don.values()), key=lambda d: d['bas'])
    if any(a['bit'] >= b['bas'] for a, b in zip(dl, dl[1:])): raise Conflict('Dönem tarihleri başka bir dönemle çakışıyor')
    if len({(r['subject'], r['data']['donem']) for r in es.values()}) != len(es): raise Conflict('Bu çalışanın bu dönemde mentoru var')
    if len({(r['subject'], r['data']['donem'], r['data']['sinav']) for r in so.values()}) != len(so): raise Conflict('Bu sınav sonucu zaten girilmiş')


def dokuman(D, degisen):
    kat, kl, gr, sab, tal = (D[k] for k in ('dkategori', 'dklasor', 'dgrup', 'dsablon', 'dtalimat')); acik = lambda r: r['data']['on']
    for tur, ident, eski, yeni in degisen:
        e = eski and eski['data']; y = yeni and yeni['data']
        if tur == 'dkategori' and e and e['on'] and not (y and y['on']) and kat and not any(acik(r) for r in kat.values()): raise Conflict('En az bir aktif kategori kalmalı')
        if tur == 'dgrup' and y:
            if e and e['tur'] != y['tur']: raise Invalid('Grubun türü değiştirilemez; yeni grup açın')
            if len(set(y['uye'])) != len(y['uye']): raise Invalid('Gruba aynı üye iki kez eklenemez')
            for u in y['uye']: (Kimlik if y['tur'] in GRUP_TUR[:2] else Kisi)(u)
        if tur == 'dsablon' and y and not re.search(r'\.(docx|xlsx|pdf)$', y['dosya'], re.I): raise Invalid('Dosya adı .docx, .xlsx veya .pdf ile bitmeli')
        if tur == 'dtalimat' and y:
            h = y['hedef']; secili = h['birimler'] or h['unvanlar'] or h['loks'] or h['kisiler']
            if h['tum'] == bool(secili): raise Invalid('Hedef kitle için tüm personeli ya da en az bir birim, unvan/görev, lokasyon veya kişi seçin')
            if y['tur'] == 'ozel' and h['tum']: raise Invalid('İş talimatı (özel) tüm personele atanamaz')
            if y['onay'] != (y['sure'] > 0) or (y['yeniden'] and not y['onay']): raise Invalid('Son onay süresi 1 ile 90 gün arasında olmalı')
    if any(r['data']['kat'] not in kat for r in kl.values()): raise Conflict('Kategori kullanımda: bağlı klasör var, silinemez')
    if any(r['data']['erisim'] and r['data']['erisim'] not in gr for r in kl.values()): raise Conflict('Hedef kitle grubu kullanımda: bir klasör bu gruba erişim veriyor, silinemez')
    if any(acik(r) and r['data']['erisim'] and not acik(gr[r['data']['erisim']]) for r in kl.values()): raise Conflict('Grup aktif bir klasörün erişim grubu; önce klasör erişimini değiştirin')
    if any(r['data']['klasor'] not in kl for r in sab.values()): raise Conflict('Klasör kullanımda: bağlı şablon var, silinemez')
    tekil_ad(kat.values(), lambda r: r['data']['ad'], 'Bu adla bir kategori zaten var')
    tekil_ad(kl.values(), lambda r: r['data']['kat'] + ' ' + r['data']['ad'], 'Bu kategoride aynı adla bir klasör var')
    tekil_ad(gr.values(), lambda r: r['data']['ad'], 'Bu adla bir hedef kitle grubu zaten var')
    tekil_ad(sab.values(), lambda r: r['data']['klasor'] + ' ' + r['data']['ad'], 'Bu klasörde aynı adla bir şablon var')
    tekil_ad(tal.values(), lambda r: r['data']['ad'], 'Bu adla bir talimat/kural zaten var')


def _kart(D, degisen):
    from .personel_ek import kart_kural
    kart_kural(D, degisen)


KURAL = {'kart': _kart, 'performans': performans, 'zimmet': zimmet, 'isg': isg, 'egitim': egitim, 'dokuman': dokuman}


def birimler(tur, d):
    """Kayıttaki birim kimlikleri: gerçek birim kaydı olmalı."""
    for m in MODUL.values():
        if tur in m[0]: return m[2](tur, d)
    alan = {'amir360': ('birim',), 'hedef': ('birim',), 'zdemirbas': ('loc',), 'isyeri': ('birim',), 'olay': ('loc',)}.get(tur, ())
    if tur == 'dtalimat': return set(d['hedef']['birimler'] + d['hedef']['loks'])
    if tur == 'dgrup': return set(d['uye']) if d['tur'] in GRUP_TUR[:2] else set()
    return {d[k] for k in alan if d[k]} | ({n['b'] for n in d['norm']} if tur == 'egtdonem' else set())


def kisiler(tur, d):
    for m in MODUL.values():
        if tur in m[0]: return m[3](tur, d)
    if tur == 'geri360': return {k['s'] for k in d['kisiler']}
    if tur == 'dtalimat': return set(d['hedef']['kisiler'])
    if tur == 'dgrup': return set(d['uye']) if d['tur'] == GRUP_TUR[3] else set()
    return {d[k] for k in {'egtesle': ('mentor',), 'egticerik': ('egitmen',)}.get(tur, ())}


def alan(area):
    if area in MODUL: return MODUL[area][0]
    if area not in ALANLAR: raise Invalid('Geçersiz kayıt alanı')
    return ALANLAR[area]


def coz(area, d):
    """İstek gövdesi -> (konu, özet, [(tür, kimlik, sürüm, yeni kayıt ya da None)]); biçim denetimi, veritabanı gerekmez."""
    turler = alan(area); shape(d, ('changes', 'topic', 'summary'))
    konu = text(d['topic'], 60, False); ozet = text(d['summary'], 300, False)
    if not isinstance(d['changes'], list) or not 1 <= len(d['changes']) <= EN_COK_DEGISIKLIK: raise Invalid('Geçersiz değişiklik listesi')
    istek = []
    for x in d['changes']:
        shape(x, ('kind', 'id', 'version', 'subject', 'sort', 'data'))
        if not isinstance(x['kind'], str) or x['kind'] not in turler or x['kind'] in OKUNAN.get(area, ()): raise Invalid('Geçersiz kayıt türü')
        tur = x['kind']; dogrula, kisi = turler[tur]; ident = str(uuid(x['id']))
        surum = None if x['version'] is None else version(x['version'])
        if x['data'] is None:
            if surum is None or tur in TEKIL: raise Invalid('Bu kayıt silinemez')
            istek.append((tur, ident, surum, None)); continue
        if not isinstance(x['data'], dict): raise Invalid('Geçersiz alanlar')
        sub = None if x['subject'] is None else subject(x['subject'])
        if (kisi is True and sub is None) or (kisi is None and sub is not None): raise Invalid('Personel seçimi geçersiz')
        if type(x['sort']) is not int or not 0 <= x['sort'] <= 100000: raise Invalid('Geçersiz sıra')
        istek.append((tur, ident, surum, {'id': ident, 'kind': tur, 'subject': sub, 'sort': x['sort'], 'data': dogrula(x['data'])}))
    if len({i[1] for i in istek}) != len(istek): raise Invalid('Bir kayıt birden fazla yazılmış')
    return konu, ozet, istek


def uygula(area, hepsi, istek, actor, ik=False):
    """hepsi: {kimlik: kayıt}. Sürüm, kendi kaydı ve alan kuralları; sonuç [(tür, kimlik, eski, yeni)]."""
    turler = alan(area); D = {t: {} for t in turler}; degisen = []
    for r in hepsi.values(): D[r['kind']][r['id']] = r
    for tur, ident, surum, yeni in istek:
        eski = hepsi.get(ident)
        if (eski is None) != (surum is None) or (eski and (eski['version'] != surum or eski['kind'] != tur)): raise Conflict('Kayıt başka bir oturumda değişti; ekran yenilendi')
        if ik and actor.casefold() in {str(r['subject']).casefold() for r in (eski, yeni) if r}: raise Forbidden(ik_erisim.KENDI_KAYDI)
        if yeni and eski:
            for k in getattr(turler[tur][0], 'ek', ()):
                if k in eski['data'] and k not in yeni['data']: yeni['data'][k] = eski['data'][k]
        if yeni: D[tur][ident] = yeni
        else: del D[tur][ident]
        degisen.append((tur, ident, eski, yeni))
    for t in TEKIL & set(turler):
        if len(D[t]) > 1: raise Conflict('Bu tanım zaten kayıtlı')
    (MODUL[area][1] if area in MODUL else KURAL[area])(D, degisen)
    return degisen


def zimmet_ek(rows, istekler):
    """İşe başlatma planlarından gelen istekler ve hangi kalem tanımının hangi isteği karşıladığı."""
    return {'istekler': istekler, 'kalemKodu': {r['id']: onboarding.item_code(r['data']['ad']) for r in rows if r['kind'] == 'zkalem'}}


def arac_ek(c):
    """EXA-144: araçların plakası (araçtaki demirbaşın yeri için) ve süren araç zimmetleri; asıl kayıt Araç ve Filo'dadır, burada yalnız okunur."""
    return {'araclar': {str(r['id']): r['plaka'] for r in c.execute('SELECT id,plaka FROM aidexa_people.filo_arac').fetchall()},
            'aracZimmetleri': c.execute('SELECT z.no,z.kisi AS subject,a.plaka,a.ad,z.veris,z.tutanak,z.malzeme FROM aidexa_people.filo_zimmet z JOIN aidexa_people.filo_arac a ON a.id=z.arac WHERE z.iade IS NULL ORDER BY z.veris DESC,z.id DESC').fetchall()}


class HrRecords:
    def __init__(self, store): self.store = store

    def _oku(self, c, turler, kilit=False, en_cok=EN_COK_KAYIT):
        rows = c.execute('SELECT id,kind,subject,sort,data,version,created_at,updated_at FROM aidexa_people.hr_record WHERE kind=ANY(%s) ORDER BY kind,sort,created_at,id LIMIT %s' + (' FOR UPDATE' if kilit else ''), (list(turler), en_cok + 1)).fetchall()
        if len(rows) > en_cok: raise Conflict('Kayıt sayısı sınırı aşıldı')
        for r in rows: r['id'] = str(r['id'])
        for tur in KATALOG.keys() & set(turler):  # ad katalogdan gelir; birleştirilmiş öğede hedefin adı ve kimliği görünür
            l = [r for r in rows if r['kind'] == tur]
            ad = Catalog(self.store, KATALOG[tur][0]).adlar(c, [r['data']['kid'] for r in l]) if l else {}
            for r in l: r['data']['kid'], r['data']['ad'] = ad[r['data']['kid']]
        return rows

    def listing(self, area):
        turler = alan(area)
        with self.store.tx() as c:
            rows = self._oku(c, turler)
            log = c.execute('SELECT topic,summary,created_at,actor FROM aidexa_people.hr_record_log WHERE area=%s ORDER BY id DESC LIMIT 40', (area,)).fetchall()
            ek = {**zimmet_ek(rows, onboarding.asset_wanted(c)), **arac_ek(c)} if area == 'zimmet' else {}
            if area == 'isg': ek = {'izin': [{'subject': s, 'vekil': v} for s, v in gunluk(izinler(c, today(), today()), today()).items()]}  # A-287: bugün izinli olan ve vekili; tür ve neden gitmez
        return {'items': rows, 'log': log, 'today': today(), **ek}

    def save(self, actor, area, d, ik=False, sonra=None, sinir=None):
        """ik: isteği İK yöneticisi rolüyle yapan kişi; kendisine ait kaydı yazamaz. sonra(c, degisen): aynı işlemde ek denetim ve yazma."""
        konu, ozet, istek = coz(area, d)
        with self.store.tx() as c: return self._kaydet(c, actor, area, konu, ozet, istek, ik, sonra, sinir)

    def kaydet(self, c, actor, area, konu, ozet, istek):
        """Başka modülün kendi veritabanı işlemi içinde, aynı biçim ve alan kurallarıyla yazması (EXA-144). istek: coz() sonucundaki gibi."""
        turler = alan(area)
        return self._kaydet(c, actor, area, konu, ozet, [(t, i, s, y and {**y, 'data': turler[t][0](y['data'])}) for t, i, s, y in istek], arac=True)

    def _kaydet(self, c, actor, area, konu, ozet, istek, ik=False, sonra=None, sinir=None, arac=False):
        # arac: çağıran Araç ve Filo modülüdür. İstekteki konu metnine güvenilmez; onu herkes yazabilir.
        c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
        hepsi = {r['id']: r for r in self._oku(c, alan(area), True, 20000 if area in MODUL else EN_COK_KAYIT)}
        degisen = uygula(area, hepsi, istek, actor, ik)
        if sinir is not None and any(r and r['subject'] not in sinir for _, _, e, y in degisen for r in (e, y)): raise Forbidden('Bu kayıt, rolünüzün kapsamı dışındadır.')  # tanımlar kişiye bağlı değildir; kapsamı bütün kurum olan rol ister
        if not arac and any(t == 'zdemirbas' and y and y['data'].get('arac') is not None and (not e or e['data'].get('arac') != y['data']['arac']) for t, _, e, y in degisen): raise Invalid('Demirbaş araca Araç ve Filo ekranından zimmetlenir')
        self._baglar(c, degisen)
        for tur, ident, eski, yeni in degisen:
            if yeni and tur in KATALOG:
                ek, grup = KATALOG[tur]
                kid = Catalog(self.store, ek).ata(c, actor, yeni['data']['kid'], yeni['data']['ad'], grup)
                if eski is None and any(r['id'] != ident and r['kind'] == tur and r['data']['kid'] == kid for r in hepsi.values()): raise Conflict('Bu katalog öğesi listede zaten var')
                yeni['data'] = {**{k: v for k, v in yeni['data'].items() if k != 'ad'}, 'kid': kid}
            elif yeni and tur == 'tehlike':  # sınıfın asıl yeri kişinin kaydıdır; burada gerekçesi ve geçmişi durur
                c.execute('UPDATE aidexa_people.person SET hazard_class=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s', (yeni['data']['sinif'], yeni['subject']))
            if yeni is None: c.execute('DELETE FROM aidexa_people.hr_record WHERE id=%s', (ident,)); islem = 'delete'
            elif eski is None:
                if c.execute('INSERT INTO aidexa_people.hr_record(id,kind,subject,sort,data,updated_by) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id', (ident, tur, yeni['subject'], yeni['sort'], Jsonb(yeni['data']), actor)).fetchone() is None: raise Conflict('Bu kayıt zaten mevcut')
                islem = 'create'
            else: c.execute('UPDATE aidexa_people.hr_record SET subject=%s,sort=%s,data=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (yeni['subject'], yeni['sort'], Jsonb(yeni['data']), actor, ident)); islem = 'update'
            self.store.audit(c, actor, (yeni or eski)['subject'] or ident, 'hr.' + tur + '.' + islem)
        if sonra: sonra(c, degisen)
        if ozet: c.execute('INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES(%s,%s,%s,%s)', (area, actor, konu, ozet))
        self._ise_baslatma(c, actor, degisen, hepsi); arac or self._aractan_cikan(c, actor, degisen)
        return {'saved': len(degisen)}

    @staticmethod
    def _aractan_cikan(c, actor, degisen):
        """Araçtaki demirbaş Zimmet Paneli'nden iade alınır ya da servise gönderilirse aracın hareket listesine de yazılır. Araç ekranından yapılan işlem kendi hareketini yazar."""
        for tur, ident, eski, yeni in degisen:
            if tur == 'zdemirbas' and eski and eski['data'].get('arac') and (not yeni or yeni['data'].get('arac') is None): c.execute("INSERT INTO aidexa_people.filo_hareket(tur,arac,demirbas,tarih,aciklama,kim) VALUES('demirbas',%s,%s,%s,%s,%s)", (eski['data']['arac'], ident, today(), 'Zimmet Paneli üzerinden araçtan alındı: ' + (yeni['data']['st'] if yeni else 'silindi'), actor))

    def _ise_baslatma(self, c, actor, degisen, hepsi):
        """Zimmet verilince ya da iade alınınca kişinin işe başlatma planındaki istek de aynı işlemde yazılır."""
        ad = {**{i: r['data']['ad'] for i, r in hepsi.items() if r['kind'] == 'zkalem'}, **{i: y['data']['ad'] for t, i, _, y in degisen if t == 'zkalem' and y}}
        for tur, ident, eski, yeni in degisen:
            if tur != 'zdemirbas' or not yeni or not eski or eski['subject'] == yeni['subject']: continue
            for r, verildi in ((eski, ''), (yeni, yeni['data']['d'])):
                if r['subject']: onboarding.asset_changed(c, self.store, actor, r['subject'], ident, ad[r['data']['k']], r['data']['seri'], verildi)

    @staticmethod
    def _baglar(c, degisen):
        """Yeni bağlanan kişi gerçek personel, yeni bağlanan birim gerçek birim olmalı (eski bağlar geçmiş kayıt olarak kalır)."""
        kisi, birim = set(), set()
        for tur, _, eski, yeni in degisen:
            if not yeni: continue
            e = eski['data'] if eski else None
            kisi |= ({yeni['subject']} | kisiler(tur, yeni['data'])) - (({eski['subject']} | kisiler(tur, e)) if eski else set())
            birim |= birimler(tur, yeni['data']) - (birimler(tur, e) if eski else set())
        kisi.discard(None)
        if kisi and c.execute("SELECT count(*) AS n FROM aidexa_people.person WHERE subject=ANY(%s) AND account_type='staff' AND active", (list(kisi),)).fetchone()['n'] != len(kisi): raise Invalid('Seçilen kişi çalışan personel kaydında yok')
        if birim and c.execute('SELECT count(*) AS n FROM aidexa_people.units WHERE id=ANY(%s::uuid[])', (list(birim),)).fetchone()['n'] != len(birim): raise Invalid('Seçilen birim bulunamadı')


FIRMA = 'Belirtilmedi'


class IsgEgitim:
    """İSG eğitim geçerliliği: ortak eğitim kaydı (learning_record). İSG ekranı ayrı bir kopya tutmaz."""
    def __init__(self, store, development): self.store, self.development = store, development

    def listing(self):
        """İSG ekranında tanımlı eğitimlerin kişi başına en son tamamlanmış kaydı; başka eğitimler ve belge bilgisi dönmez."""
        with self.store.tx() as c:
            return {'items': c.execute("""SELECT DISTINCT ON (r.subject,r.training_id) r.id,r.subject,r.training_id,r.completed,r.expires FROM aidexa_people.learning_record r
              WHERE r.active AND r.status='completed' AND r.training_id IN (SELECT COALESCE(t.merged_into,t.id) FROM aidexa_people.hr_record h JOIN aidexa_people.trainings t ON t.id=(h.data->>'kid')::uuid WHERE h.kind='egturu')
              ORDER BY r.subject,r.training_id,r.completed DESC,r.updated_at DESC,r.id""").fetchall()}

    def put(self, actor, sub, ident, d):
        """Ekran yalnız tarih ve geçerlilik bitişi sorar; eğitim kaydının zorunlu diğer alanları neyin bilinmediğini açıkça yazar."""
        shape(d, ('trainingId', 'completed', 'expires')); bas, son = Gun(d['completed']), Gun(d['expires'])
        if son <= bas: raise Invalid('Geçerlilik bitişi eğitim tarihinden sonra olmalı')
        with self.store.tx() as c:
            if not c.execute("SELECT 1 FROM aidexa_people.hr_record h JOIN aidexa_people.trainings t ON t.id=(h.data->>'kid')::uuid WHERE h.kind='egturu' AND COALESCE(t.merged_into,t.id)=%s LIMIT 1", (Kimlik(d['trainingId']),)).fetchone(): raise Invalid('Eğitim, İSG eğitim türleri arasında değil')
        return self.development.put(actor, sub, 'learning', ident, dict(title='İSG eğitimi', trainingId=Kimlik(d['trainingId']), provider=FIRMA, status='completed', started=bas, completed=bas, minutes=0,
                                    certificate_ref='Belge no girilmedi', expires=son, evidence='İSG ve Uyum ekranından girildi', active=True, version=None))
