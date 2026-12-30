"""Beden Ölçü iş kuralları; veritabanı ve oturum bilmez. Ekrandaki aynı kurallar yalnız kolaylıktır, karar burada verilir."""
import re

from .temel import Invalid, boolean, day, shape, text, today

DUR = ('Beklemede', 'Mesaj Hazırlandı', 'Mesaj Gönderildi', 'Form Açıldı', 'Form Alındı', 'Form Dolduruldu', 'Kontrol Gerekli', 'Personele Aktarıldı',
       'Personelde', 'Hazırlandı', 'Dağıtımda', 'Teslim Edildi', 'İptal')
KILIT = ('Dağıtımda', 'Teslim Edildi', 'İptal')          # bu durumlarda form düzeltilemez
PDF_GERI = ('Form Alındı', 'Form Dolduruldu', 'Personele Aktarıldı', 'Personelde', 'Hazırlandı')
TESLIME_HAZIR = ('Hazırlandı', 'Dağıtımda')
TOPLU_DURUM = DUR[7:12]                                  # listede seçilenlere verilebilen durumlar
DILLER = ('tr', 'ar', 'fa', 'so')
FORM_SIRASI = DUR.index('Form Alındı')


def kck(s): return str(s).replace('İ', 'i').replace('I', 'ı').lower()


# ---------- Bedenler ----------
def _dizi(on, bas, son, adim=1): return [on + str(i) for i in range(bas, son + 1, adim)]


_COCUK = ['AGE_0_1', *_dizi('AGE_', 1, 14), 'AGE_15_16', 'UNKNOWN']
_YETISKIN = ['XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '4XL', '5XL', 'UNKNOWN']
_BEDEN = {
    'upperAdult': _YETISKIN, 'upperChild': _COCUK, 'lowerAdult': [*_dizi('SIZE_', 26, 56, 2), 'UNKNOWN'], 'lowerChild': _COCUK, 'coatAdult': _YETISKIN, 'coatChild': _COCUK,
    'underwear': ['AGE_2_3', 'AGE_4_5', 'AGE_6_7', 'AGE_8_9', 'AGE_10_11', 'AGE_12_13', 'AGE_14_15', 'XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '4XL', 'UNKNOWN'],
    'shoe': [*_dizi('SHOE_', 17, 47), 'UNKNOWN'], 'babyDiaper': [*_dizi('BABY_DIAPER_', 1, 6), 'UNKNOWN'], 'patientDiaper': ['S', 'M', 'L', 'XL', 'UNKNOWN']}
BEDEN_BICIM = {'lowerAdult': r'SIZE_\d{2}', 'shoe': r'SHOE_\d{2}', 'babyDiaper': r'BABY_DIAPER_\d', **{k: r'AGE_\d{1,2}(_\d{1,2})?' for k in ('upperChild', 'lowerChild', 'coatChild')},
               'underwear': r'AGE_\d{1,2}(_\d{1,2})?|[A-Z0-9-]{1,8}'}
OZEL = ('SLIM_BUILD', 'LARGE_BUILD', 'SPECIAL_SIZE_NEED', 'DISABILITY_CLOTHING_NEED', 'COLOR_REQUIRED', 'EASY_WEAR_REQUIRED')
BAKIM = ('SPECIAL_CARE_NONE', 'DISABLED', 'BEDRIDDEN', 'SPECIAL_CARE_OTHER')
UYRUK = ('TURKEY', 'SYRIA', 'IRAQ', 'IRAN', 'AFGHANISTAN', 'SOMALIA', 'OTHER')


def beden_varsayilan(): return {k: [{'k': x, 'aktif': True} for x in l] for k, l in _BEDEN.items()}


def beden_liste(ad, l):
    """Tanımlar ekranından gelen beden listesi."""
    if ad not in _BEDEN or not isinstance(l, list) or not 1 <= len(l) <= 80: raise Invalid('Geçersiz beden listesi')
    out, b = [], BEDEN_BICIM.get(ad, r'[A-Z0-9-]{1,8}')
    for x in l:
        shape(x, ('k', 'aktif'))
        if not isinstance(x['k'], str) or x['k'] != 'UNKNOWN' and not re.fullmatch(b, x['k']): raise Invalid('Geçersiz beden')
        out.append({'k': x['k'], 'aktif': boolean(x['aktif'])})
    if len({x['k'] for x in out}) != len(out): raise Invalid('Bu beden listede zaten var.')
    if not any(x['aktif'] for x in out): raise Invalid('Listede en az bir aktif beden kalmalı.')
    return out


def etiket(k):
    if not k: return '—'
    if k == 'UNKNOWN': return 'Bilinmiyor'
    m = re.fullmatch(r'AGE_(\d+)(?:_(\d+))?', k)
    if m: return m[1] + ('-' + m[2] if m[2] else '') + ' yaş'
    m = re.fullmatch(r'BABY_DIAPER_(\d)', k)
    return m[1] + ' numara' if m else re.sub(r'^(SIZE|SHOE)_', '', k)


def grup(yas, cins):
    k = cins == 'FEMALE'
    return 'Bebek' if yas <= 2 else 'Çocuk' if yas <= 12 else 'Genç' if yas <= 17 else ('Yaşlı ' if yas >= 60 else 'Yetişkin ') + ('kadın' if k else 'erkek')


# ---------- Metinler ----------
MESAJ = ('DENİZ FENERİ DERNEĞİ {TEMSİLCİLİK}\nGiyim Yardımı Beden Ölçüsü Talep Formu\n\nSayın {AD},\n\n{UZAK} uzak olmanızdan dolayı mağazamıza gelip giyim yardımı alamıyorsunuz. '
         'Mağazamızda hazırlık yaptıktan sonra bu yardımı sizlere ulaştırmak istiyoruz.\n\nBeden ölçüsü bilgilerinizi eklemek için aşağıdaki bağlantıya tıklayınız:\n{BAĞLANTI}\n\n'
         'Lütfen formu doldururken bilgileri dikkatlice okuyunuz.')
SMS = 'Sayın {AD}, giyim yardımı için beden ölçülerinizi bu bağlantıdan doldurunuz: {BAĞLANTI} Deniz Feneri Derneği'
HATIRLATMA = ('Sayın {AD}, giyim yardımı beden ölçüsü formunuz henüz bize ulaşmadı. Hazırlık yapabilmemiz için formu bu bağlantıdan doldurunuz: {BAĞLANTI}\n'
              'Bağlantı {SON GÜN} tarihine kadar açıktır. Deniz Feneri Derneği')
TESLIM = ('Sayın {AD}, giyim yardımınız hazırlandı.\n\nTeslim günü: {TARİH}\nSaat: {SAAT}\nYer: {NOKTA}\nHarita: {HARİTA}\nDosya no: {DOSYA NO}\n\nDeniz Feneri Derneği')
ZORUNLU = {'mesaj': ('{BAĞLANTI}',), 'sms': ('{BAĞLANTI}',), 'hat': ('{BAĞLANTI}',), 'tes': ('{TARİH}', '{SAAT}', '{NOKTA}')}
METIN_AD = {'mesaj': 'WhatsApp metninde', 'sms': 'SMS metninde', 'hat': 'Hatırlatma metninde', 'tes': 'Teslim günü metninde'}
UZUN = {'mesaj': 3000, 'sms': 1000, 'hat': 3000, 'tes': 3000}
SAYILAR = {'sure': (1, 60), 'azami': (1, 30), 'taslak': (5, 300), 'pdf': (1, 100), 'deneme': (1, 20)}


def cok_satir(v, limit, zorunlu=True):
    """text() gibi, satır sonuna izin verir."""
    if not isinstance(v, str): raise Invalid('Geçersiz metin')
    v = v.replace('\r\n', '\n').strip()
    if len(v) > limit or zorunlu and not v or any(ord(c) < 32 and c != '\n' for c in v): raise Invalid('Geçersiz metin uzunluğu veya karakter')
    return v


def mesaj_metni(tur, v):
    v = cok_satir(v, UZUN[tur])
    if not all(k in v for k in ZORUNLU[tur]): raise Invalid(METIN_AD[tur] + ' ' + ', '.join(ZORUNLU[tur]) + ' bulunmalı.')
    return v


YAYIN = ('kapali', 'yayinda')  # kvkk: aydınlatma metni, riza: açık rıza kutusu aile formunda görünür mü; metinler onaylanana kadar kapalı başlar


def genel_varsayilan(birim=''):
    """Temsilciliğin ilk metinleri. Akdeniz metni onaylı taslaktaki gibidir; diğerlerinde merkez adı yazılmaz."""
    m = MESAJ.replace('{TEMSİLCİLİK}', birim.replace('i', 'İ').upper()).replace('{UZAK}', 'Antalya Merkeze' if 'akdeniz' in kck(birim) else 'Merkeze')
    return dict(sure=7, azami=15, taslak=25, pdf=25, deneme=5, iletisim='', kvkk='kapali', riza='kapali', mesaj=m, sms=SMS, hat=HATIRLATMA, tes=TESLIM)


def genel(d):
    shape(d, tuple(genel_varsayilan())); out = {}
    for k, (a, b) in SAYILAR.items(): out[k] = tam(d[k], a, b)
    out['iletisim'] = text(d['iletisim'], 40, False)
    for k in ('kvkk', 'riza'):
        if d[k] not in YAYIN: raise Invalid('Yayınlansın veya Yayınlanmasın seçiniz.')
        out[k] = d[k]
    for k in ZORUNLU: out[k] = mesaj_metni(k, d[k])
    return out


def tam(v, a, b, ileti=None):
    """Ekran sayıları yazı olarak da gönderir."""
    if isinstance(v, str) and re.fullmatch(r'\d{1,6}', v.strip()): v = int(v)
    if type(v) is not int or not a <= v <= b: raise Invalid(ileti or '%d ile %d arasında bir sayı yazınız.' % (a, b))
    return v


def neden(v, enaz=5):
    v = ' '.join(v.split()) if isinstance(v, str) else ''
    if len(v) < enaz: raise Invalid('Nedenini yazınız.' if enaz == 1 else 'Nedeni en az %d karakterle yazınız.' % enaz)
    return text(v, 500)


# ---------- Aile ve nokta ----------
_TEL = re.compile(r'(?:\+?90|0090|0)?[\s.-]*\(?(5\d{2})\)?[\s.-]*(\d{3})[\s.-]*(\d{2})[\s.-]*(\d{2})(?!\d)')


def telefon(v):
    """Cep telefonunu '05xx xxx xx xx' biçimine çevirir. İki numara yazılmışsa ilki alınır."""
    s = str(v or ''); m = _TEL.search(s)
    if not m or re.match(r'\D*\d{11,}', re.sub(r'^\D*(?:0090|90|0)', '', s)): raise Invalid('Cep telefonu hatalı: ' + s[:40])
    return '0' + ' '.join(m.groups())


def aile(d):
    shape(d, ('no', 'ad', 'tel'), ('il', 'ilce', 'mah', 'nokta'))
    if not all(isinstance(d[k], str) and d[k].strip() for k in ('no', 'ad', 'tel')): raise Invalid('Dosya no, ad soyad ve telefon zorunludur.')
    return dict(no=text(d['no'], 40), ad=text(' '.join(d['ad'].split()), 120), tel=telefon(d['tel']), il=text(d.get('il') or '', 60, False), ilce=text(d.get('ilce') or '', 60, False), mah=text(d.get('mah') or '', 120, False))


HARITA = re.compile(r'https://(maps\.app\.goo\.gl/|goo\.gl/maps/|maps\.google\.(com|[a-z]{2}|com?\.[a-z]{2})/|(www\.)?google\.(com|[a-z]{2}|com?\.[a-z]{2})/maps)\S*', re.A)


def nokta(d):
    shape(d, ('tr', 'ar', 'fa', 'so', 'il', 'ilce', 'adres', 'harita', 'sira'))
    if not isinstance(d['tr'], str) or not d['tr'].strip(): raise Invalid('Türkçe adı yazınız.')
    o = {'tr': text(d['tr'], 120)}
    for k in DILLER[1:]: o[k] = text(d[k] or '', 120, False) or o['tr']
    o.update(il=text(d['il'] or '', 60, False), ilce=text(d['ilce'] or '', 60, False), adres=text(d['adres'] or '', 300, False), harita=text(d['harita'] or '', 500, False), sira=tam(d['sira'], 1, 99, 'Sıraya 1 ile 99 arasında bir sayı yazınız.'))
    if o['harita'] and not HARITA.fullmatch(o['harita']): raise Invalid('Google Haritalar bağlantısı https://maps.app.goo.gl/ veya https://www.google.com/maps ile başlamalıdır.')
    return o


def teslim(gun, bas, bit):
    g = day(gun)
    if g < today(): raise Invalid('Teslim günü geçmiş bir tarih olamaz.')
    if not all(isinstance(x, str) and re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', x) for x in (bas, bit)): raise Invalid('Başlangıç ve bitiş saatini yazınız.')
    if bit <= bas: raise Invalid('Bitiş saati başlangıçtan sonra olmalıdır.')
    return {'gun': g.isoformat(), 'bas': bas, 'bit': bit}


def teslim_izi(t, n):
    """Teslim mesajının içeriği. Gün, saat ya da yer değişince iz de değişir ve mesaj yeniden hazırlanır."""
    return '|'.join([t['gun'], t['bas'], t['bit'], n['tr'], n['adres'], n['harita']]) if t and n else ''


GUNAD = ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar')
AYLAR = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık')
def uzun_gun(g): t = day(g); return '%d %s %d %s' % (t.day, AYLAR[t.month - 1], t.year, GUNAD[t.weekday()])


# ---------- Aile formu ----------
UYE = ('ad', 'cins', 'yil', 'ust', 'alt', 'ayak', 'ic', 'montFarkli', 'mont', 'bakim', 'bezKul', 'hBez', 'bBez', 'ozel', 'not')


def yas(u, yil=None): return (yil or today().year) - int(u['yil'])


def uye(d, ic, bedenler, ilk_ad=None, eski=()):
    """Bir kişinin ölçüleri. bedenler: liste adı -> seçilebilen bedenler; eski: düzeltmede, listeden kalkmış olsa da kabul edilen bedenler."""
    shape(d, UYE, ('cev',))
    ad = ilk_ad or text(' '.join(d['ad'].split()) if isinstance(d['ad'], str) else None, 120)
    if len(ad) < 3: raise Invalid('Kişi adı en az 3 harf olmalıdır.')
    y = d['yil'] if isinstance(d['yil'], str) else ''
    if not re.fullmatch(r'\d{4}', y, re.A) or not 1900 <= int(y) <= today().year: raise Invalid('Doğum yılını dört rakamla yazınız.')
    if d['cins'] not in ('FEMALE', 'MALE'): raise Invalid('Cinsiyet seçiniz.')
    n = today().year - int(y); tur = 'Child' if n <= 17 else 'Adult'
    def sec(k, liste):
        v = d[k]
        if not isinstance(v, str) or v not in bedenler[liste] and v not in eski: raise Invalid(ad + ': beden seçimi eksik veya geçersiz.')
        return v
    if d['bakim'] not in BAKIM or not isinstance(d['ozel'], list) or any(x not in OZEL for x in d['ozel']): raise Invalid('Geçersiz seçim')
    bakim = d['bakim'] != 'SPECIAL_CARE_NONE'; fark = boolean(d['montFarkli'])
    if bakim and d['bezKul'] not in ('YES', 'NO'): raise Invalid(ad + ': hasta bezi kullanımını seçiniz.')
    hasta = bakim and d['bezKul'] == 'YES'
    return dict(ad=ad, cins=d['cins'], yil=y, ust=sec('ust', 'upper' + tur), alt=sec('alt', 'lower' + tur), ayak=sec('ayak', 'shoe'), ic=sec('ic', 'underwear') if ic else '',
                montFarkli=fark, mont=sec('mont', 'coat' + tur) if fark else '', bakim=d['bakim'], bezKul=d['bezKul'] if bakim else '', hBez=sec('hBez', 'patientDiaper') if hasta else '',
                bBez=sec('bBez', 'babyDiaper') if n <= 2 else '', ozel=sorted(set(d['ozel']), key=OZEL.index), **{'not': ' '.join(cok_satir(d['not'], 1000, False).split())}, cev='')


def saglik(u):
    """Kişi için engellilik, özel bakım ya da hasta bezi bilgisi yazılmış mı; açık rıza bunun için istenir."""
    return u['bakim'] != 'SPECIAL_CARE_NONE' or 'DISABILITY_CLOTHING_NEED' in u['ozel']


def bilinmeyen(u): return 'UNKNOWN' in (u['ust'], u['alt'], u['ayak'], u['ic'], u['mont'], u['bBez'], u['hBez'])


def kontrol_nedeni(uyeler, yeni_adres):
    """Kişi adı yazılmaz: bu metin veritabanında şifresiz durur. Adı ekrana kontrol_adli ekler."""
    b = ['%d.' % i for i, u in enumerate(uyeler, 1) if bilinmeyen(u)]
    return ' '.join(x for x in (', '.join(b) + ' kişi için bilinmeyen beden var.' if b else '', 'Aile yeni adres bildirdi: ' + yeni_adres if yeni_adres else '') if x)


def kontrol_adli(metin, uyeler):
    m = re.match(r'(\d+\.(?:, \d+\.)*) kişi için', metin)
    return ', '.join(uyeler[int(i) - 1]['ad'] for i in re.findall(r'\d+', m[1]) if int(i) <= len(uyeler)) + ' için' + metin[m.end():] if m else metin


# ---------- Bağlantı ----------
def bag_var(a): return a['durum'] != 'İptal' and a['hazir'] and (not a['kisi'] or bool(a['acik_gun']))
def bag_bitti(a, t): return bool(a['bitis']) and a['bitis'] <= t


def ilk_mesaj(a): return not a['mesaj'] and not a['acik_gun']  # süre bu mesajla başlar; aile formu önceden açmış olsa da


def gonderilir(a, t):
    """Bu aileye form bağlantısı şimdi gönderilebilir mi?"""
    return a['durum'] != 'İptal' and not a['bag_kapali'] and (ilk_mesaj(a) or not bag_bitti(a, t)) and (not a['kisi'] or bool(a['acik_gun']))


def form_durumu(a, dagitim_acik, t):
    """Aileye gösterilecek ekran: acik, kapali, baglanti (elle iptal), sure (süresi doldu), gonderilmis."""
    if a['durum'] == 'İptal' or not dagitim_acik and not a['kisi']: return 'kapali'
    if a['kisi'] and (not a['acik_gun'] or a['durum'] in KILIT) or not dagitim_acik: return 'gonderilmis'
    if a['bag_kapali']: return 'baglanti'
    return 'sure' if bag_bitti(a, t) else 'acik'


def durum_uygun(a, yeni):
    """Durum Yönetimi: Form Alındı ve sonrası yalnız formu gelen, öncesi yalnız formu gelmeyen aileye verilir."""
    return a['durum'] not in ('İptal', yeni) and (DUR.index(yeni) >= FORM_SIRASI) == bool(a['kisi'])
