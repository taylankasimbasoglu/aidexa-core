"""EXA-144: Araç ve Filo kuralları; veritabanı ve Flask gerekmez."""
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from ..domain import TZ, Invalid, day, text, today

UYGULAMA = 'fleet-management'  # katalogdaki uygulama; sayfayı açan yetkiyle aynıdır
TAKIP = ('Yıllık bakım', 'Muayene', 'Trafik sigortası', 'Kasko', 'Egzoz ölçümü', 'Kira sözleşmesi')
POLICELI = ('Trafik sigortası', 'Kasko', 'Kira sözleşmesi')
OLCUMLU = ('Muayene', 'Egzoz ölçümü')
LISTE = {'arac': 'Araç türleri', 'yakit': 'Yakıt türleri', 'cins': 'Yakıt fişi cinsleri', 'gorev': 'Görev türleri', 'gider': 'Gider türleri', 'neden': 'Servis nedenleri', 'is': 'Yapılan iş türleri', 'parca': 'Parça türleri', 'hasar': 'Hasar türleri', 'belge': 'Belge türleri'}
KILITLI = {'cins': ('AdBlue',), 'neden': ('Periyodik bakım',), 'is': ('Periyodik bakım',), 'gider': ('Sigorta', 'Muayene ve ölçüm', 'Diğer')}  # sistemin kendisi yazdığı adlar
TEKER = ('Sol ön', 'Sağ ön', 'Sol arka', 'Sağ arka', 'Sol arka iç', 'Sağ arka iç')
SEMBOL = ('Yok', 'M+S', 'Kar tanesi', 'M+S ve kar tanesi')
LASTIK = ('Yaz lastiği', 'Kış lastiği', 'Dört mevsim')
SAHIP = ('Dernek malı', 'Kiralık', 'Tahsisli')
HASAR = ('Bildirildi', 'Sigortada', 'Onarımda', 'Kapandı')
TUTANAK = ('Yok', 'Anlaşmalı tutanak', 'Polis veya jandarma tutanağı')
UCRETSIZ = ('Garanti', 'Firma bağışı', 'Kampanya', 'Diğer')
YAKIT_SEVIYE = ('Boş', '¼', '½', '¾', 'Dolu')
EKIPMAN = ('Ruhsat', 'Stepne', 'Kriko', 'İlk yardım seti', 'Yangın tüpü')
SINIR = ('Yalnız arıza tespiti', 'Önce fiyat teklifi', 'Yalnız onaylanan iş')
KONTROL = ('Kontrol edildi', 'Denendi', 'Evrak alındı')
KMKAYNAK = {'ilk': 'İlk kayıt', 'elle': 'Elle girildi', 'yakit': 'Yakıt', 'zimmet': 'Zimmet', 'iade': 'Geri alma', 'gorev_bas': 'Görev başlangıcı', 'gorev_bit': 'Görev bitişi', 'servis_giris': 'Servis girişi', 'servis_cikis': 'Servis çıkışı'}
KIME = ('sorumlu', 'onay', 'zimmetli')
GUNLER = (60, 30, 15, 7, 1)
KUCUK = str.maketrans('Iİ', 'ıi')
OLCU = re.compile(r'(\d{3})/(\d{2})(Z?R)(\d{2})(C?)(\d{2,3}(?:/\d{2,3})?[A-Z])?')
KM_SICRAMA = 20000  # filo sorumlusu olmayan kişinin tek girişte ekleyebileceği en çok km; fazladan basılan rakamı yakalar


def kucuk(s): return ' '.join(s.translate(KUCUK).lower().split())
def buyuk(s): return s.replace('i', 'İ').replace('ı', 'I').upper()
def simdi(): return datetime.now(TZ).replace(tzinfo=None, microsecond=0)
def tr(g): return g.strftime('%d.%m.%Y') if g else ''
def bin_(n): return f'{n:,}'.replace(',', '.')
def tl(n): return f'{Decimal(n):,.2f}'.replace(',', '#').replace('.', ',').replace('#', '.') + ' TL'


def yil_ekle(g, n):
    try: return g.replace(year=g.year + n)
    except ValueError: return g.replace(year=g.year + n, day=28)


def tam(v, az, cok, ad):
    if type(v) is not int or not az <= v <= cok: raise Invalid('%s %s ile %s arasında tam sayı olmalı' % (ad, bin_(az), bin_(cok)))
    return v


def km(v): return tam(v, 0, 9999999, 'Kilometre')
def kimlik(v): return tam(v, 1, 2**53, 'Kayıt')


def para(v, ad='Tutar', sifir=False):
    """Kuruşlu tutar: sayı ya da "1234.56" metni."""
    if isinstance(v, bool) or not isinstance(v, (int, float, str)): raise Invalid(ad + ' geçersiz')
    try: d = Decimal(str(v))
    except InvalidOperation: raise Invalid(ad + ' geçersiz') from None
    if not d.is_finite() or d.as_tuple().exponent < -2 or not 0 <= d < 10**9: raise Invalid(ad + ' geçersiz')
    if not d and not sifir: raise Invalid(ad + ' sıfırdan büyük olmalı')
    return d


def gun(v, bugun=None):
    """Geçmiş ya da bugünkü tarih."""
    g = day(v)
    if g < date(1950, 1, 1) or g > (bugun or today()): raise Invalid('Gelecek bir tarih yazılamaz')
    return g


def ileri(v, zorunlu=True):
    if not v and not zorunlu: return None
    g = day(v)
    if not date(2000, 1, 1) <= g <= date(2100, 12, 31): raise Invalid('Geçersiz tarih')
    return g


def zaman(tarih, saat, su_an=None):
    if not isinstance(saat, str) or not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', saat): raise Invalid('Saat 00:00 biçiminde olmalı')
    z = datetime.fromisoformat(day(tarih).isoformat() + 'T' + saat)
    if z > (su_an or simdi()) + timedelta(minutes=1): raise Invalid('Gelecek bir tarih veya saat yazılamaz')
    return z


def zaman_ya_simdi(tarih, saat):
    """Görev formu: boş gelirse sunucunun saati yazılır, telefonun saatine güvenilmez."""
    return simdi().replace(second=0) if tarih == '' and saat == '' else zaman(tarih, saat)


def secim(v, L, ad):
    if not isinstance(v, str) or v not in L: raise Invalid(ad + ' listeden seçilmeli')
    return v


def secimler(v, L, ad, en_az=0):
    if not isinstance(v, list) or len(v) > 40 or any(not isinstance(x, str) or x not in L for x in v) or len(set(v)) != len(v): raise Invalid(ad + ' geçersiz')
    if len(v) < en_az: raise Invalid('En az bir %s seçin' % kucuk(ad))
    return v


ARIZA_DEGIL = ('Periyodik bakım', 'Muayene öncesi kontrol')  # servis nedeni olup telefondaki araç arızasında seçilmeyenler


def uzun(v, sinir, zorunlu=False, ad='Açıklama'):
    """Çok satırlı metin: satır sonu dışında denetim karakteri alınmaz."""
    if not isinstance(v, str): raise Invalid(ad + ' geçersiz')
    v = v.replace('\r\n', '\n').strip()
    if len(v) > sinir or any(ord(c) < 32 and c != '\n' for c in v): raise Invalid('%s en çok %d karakter olabilir' % (ad, sinir))
    if zorunlu and not v: raise Invalid(ad + ' boş bırakılamaz')
    return v


def plaka(v):
    p = buyuk(text(v, 16))
    if not re.fullmatch(r'[A-Z0-9 ]{4,16}', p): raise Invalid('Plakayı 07 ABC 123 biçiminde yazın')
    return ' '.join(p.split())


def sasi(v):
    s = re.sub(r'\s', '', text(v, 40, False)).upper()
    if s and not re.fullmatch('[A-HJ-NPR-Z0-9]{17}', s): raise Invalid('Şasi no 17 karakter olmalı; I, O ve Q harfleri bulunmaz')
    return s


def olcu(v):
    m = OLCU.fullmatch(re.sub(r'\s', '', text(v, 40, False)).upper())
    return f'{m[1]}/{m[2]} {m[3]}{m[4]}{m[5]}' + (' ' + m[6] if m[6] else '') if m else ''


def dot(v, k):
    d = text(v, 30, False).upper(); m = re.search(r'(\d\d)\d\d$', re.sub(r'\s', '', d))
    if d and not (m and 1 <= int(m[1]) <= 53): raise Invalid(k + ' için DOT kodunun son dört rakamı hafta ve yıl olmalı, örneğin 3825')
    return d


def lastikler(L, ad):
    """[{k, no, sem, dot}] doğrular; ad: takımın adı."""
    stepne = ad == 'Stepne'
    if not isinstance(L, list) or not 1 <= len(L) <= (1 if stepne else len(TEKER)): raise Invalid('En az bir lastik yazın')
    out = []
    for x in L:
        if not isinstance(x, dict) or set(x) != {'k', 'no', 'sem', 'dot'}: raise Invalid('Geçersiz lastik bilgisi')
        k = secim(x['k'], ('Stepne',) if stepne else TEKER, 'Tekerlek'); no = olcu(x['no'])
        if not no: raise Invalid(k + ' ölçüsünü yanakta yazdığı gibi yazın, örneğin 205/55 R16 91V')
        if x['sem'] not in SEMBOL: raise Invalid(k + ' için mevsim sembolünü seçin. Sembol yoksa "Yok" seçin')
        if ad == 'Kış lastiği' and x['sem'] == 'Yok': raise Invalid(k + ': kış lastiğinde M+S veya kar tanesi işareti olmalı')
        out.append({'k': k, 'no': no, 'sem': x['sem'], 'dot': dot(x['dot'], k)})
    if len({x['k'] for x in out}) != len(out): raise Invalid('Aynı tekerlek iki kez seçilmiş')
    return out


def malzemeler(L):
    if not isinstance(L, list) or len(L) > 60: raise Invalid('Geçersiz malzeme listesi')
    out = []
    for x in L:
        if not isinstance(x, dict) or set(x) != {'ad', 'adet'}: raise Invalid('Geçersiz malzeme')
        ad = text(x['ad'], 80); out.append({'ad': ad, 'adet': tam(x['adet'], 1, 999, ad + ' adedi')})
    if len({kucuk(x['ad']) for x in out}) != len(out): raise Invalid('Aynı malzeme iki kez yazılmış')
    return out


def kalan_durum(bitis, hedef_km, arac_km, bugun, esik_gun, esik_km):
    """'gecti' | 'yakin' | '' ; gün ya da kilometreden hangisi önce gelirse."""
    n = (bitis - bugun).days; k = None if hedef_km is None else hedef_km - arac_km
    if n < 0 or (k is not None and k < 0): return 'gecti'
    return 'yakin' if n <= esik_gun or (k is not None and k <= esik_km) else ''


def hatirlatmalar(b, ayar, bugun):
    """Bir takip tarihi için bugün geçerli panel ve e-posta anahtarları: [(yol, anahtar)]. Aynı anahtar kişiye bir kez gider.

    Aşama anahtarda durur: 30 gün kala giden bildirim 7 gün kala yeniden gider. Tarih geçince yenilenene kadar her gün yeni anahtar oluşur."""
    n = (b['bitis'] - bugun).days; k = None if b['km'] is None else b['km'] - b['arac_km']; kok = f"t{b['id']}-{b['bitis'].isoformat()}-"
    if kalan_durum(b['bitis'], b['km'], b['arac_km'], bugun, 0, 0) == 'gecti': return [(yol, kok + 'x' + bugun.isoformat()) for yol in ('panel', 'eposta')]
    out = []; asama = min((g for g in ayar['gun'] if n <= g), default=None)
    if asama is not None: out.append(('panel', kok + str(asama)))
    if n <= ayar['eposta_gun']: out.append(('eposta', kok + 'e'))
    if k is not None and k <= ayar['km']: out += [(yol, kok + 'km') for yol in ('panel', 'eposta')]
    return out
