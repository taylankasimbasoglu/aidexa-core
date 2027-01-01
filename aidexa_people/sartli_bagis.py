"""EXA-137 (SBT-K01…K21): Şartlı Bağış Takip Yönetimi kayıtları ve kuralları.

Bağış girişi (nakit ya da alışveriş kartı), ailelere verilenler ve bağış şartları. Kalan saklanmaz, hesaplanır.
Bütün yazma işlemleri tek kilitle sıraya girer; kalan ve belge numarası denetimi aynı anda gelen iki istekte de doğru kalır.
Her değişiklik eski ve yeni değeriyle sartli_gecmis tablosuna yazılır. `islem` kimliği ekrandan gelir: aynı istek ikinci kez gelirse
yeniden yazılmaz, "Geri al" o işlemin bütün satırlarını eski hâline döndürür.
"""
import base64
import binascii
import json
import re
import zlib
from datetime import date, timedelta
from decimal import Decimal

from .bordro import buyuk
from .db import uuid, vekaleten
from .domain import Conflict, Forbidden, Invalid, Missing, boolean, day, shape, version
from .isg_yonetim import yetki
from .yetki_kapi import KURUM

UYGULAMA = 'restricted-donation'  # katalogdaki uygulama; sayfayı açan yetkiyle aynıdır
S = 'aidexa_people.sartli_'
KOLON = {'sart': ('id', 'ad', 'ad_anahtar', 'aktif', 'version'),
         'bagis': ('id', 'tur', 'tarih', 'no', 'no_anahtar', 'bagisci_no', 'bagisci_ad', 'sart_id', 'adet', 'tutar', 'version'),
         'cikis': ('id', 'bagis_id', 'tarih', 'aile_no', 'aile_ad', 'miktar', 'makbuz', 'makbuz_anahtar', 'version')}
SIRA = ('sart', 'bagis', 'cikis')  # başka kayda bağlı olan sonra yazılır, önce silinir
EN_COK_SATIR, EN_COK_TUTAR, EN_COK_ADET = 5000, Decimal('999999999.99'), 99999
PAKET, PAKET_ACIK = 900_000, 8_000_000  # Nginx'in genel sınırı 1 MB; satırlar bu yüzden sıkıştırılmış gelir

# Şablon sütunları: alan, başlık, tür, açıklama, örnek, genişlik. Ekrandaki tablo, şablon dosyası ve dosya denetimi bunu kullanır.
SUTUN = {'bagis': (('tarih', 'Tarih', 'tarih', 'Bağışın alındığı gün', '05.12.2026', 14), ('no', 'Belge no', 'yazi', 'Alınan bağışın belge numarası. Aynı numara iki kez yazılmaz.', 'ÖRN-010', 18),
                   ('bId', 'Bağışçı ID', 'yazi', 'Bağışçının numarası', 'B-0010', 16), ('bAd', 'Bağışçı adı', 'yazi', 'Bağışçının adı soyadı', 'Örnek Bağışçı 10', 28), ('sart', 'Bağışın şartı', 'liste', 'Listeden seç', 'Gıda', 20),
                   ('adet', 'Kart adedi', 'tam', 'Alışveriş kartında kart sayısı. Nakit bağışta boş bırak.', '10', 14), ('tutar', 'Tutar (TL)', 'sayi', 'Nakitte bağış tutarı. Kartta bir kartın tutarı.', '2.500', 16)),
         'cikis': (('tarih', 'Tarih', 'tarih', 'Aileye verildiği gün', '20.12.2026', 14), ('no', 'Bağış belge no', 'yazi', 'Hangi bağıştan verildiyse onun belge numarası', 'ÖRN-001', 18),
                   ('aId', 'Aile ID', 'yazi', 'Ailenin numarası', 'A-0007', 14), ('aAd', 'Aile adı soyadı', 'yazi', 'Ailenin adı soyadı', 'Örnek Aile 7', 28), ('amac', 'Yardımın amacı', 'liste', 'Listeden seç. Bağışın şartıyla aynı olmalı.', 'Kış yardımı', 20),
                   ('miktar', 'Verilen', 'sayi', 'Nakitte tutar (TL). Kartta kart adedi.', '5.000', 14), ('makbuz', 'Gider makbuzu', 'yazi', 'Teslim belgesinin numarası', 'GM-ÖRN-20', 20))}
SAPKA = str.maketrans('âîû', 'aiu')  # Kâmil, Kamil'in hemen ardından gelir
ALFABE = 'abcçdefgğhıijklmnoöpqrsştuüvwxyz'
UZUNLUK = {'no': 40, 'bId': 40, 'bAd': 120, 'aId': 40, 'aAd': 120, 'makbuz': 40}


# ---------- yazım ----------
def yanlis(alan, mesaj):
    """Hangi kutunun altında gösterileceği `code` ile gider."""
    e = Invalid(mesaj); e.code = alan; return e


def nf(n):
    """Türkçe sayı: 12.500 ya da 1.500,5"""
    t, _, k = format(Decimal(str(n)).quantize(Decimal('.01')), ',').partition('.'); k = k.rstrip('0')
    return t.replace(',', '.') + (',' + k if k else '')


def tl(n): return nf(n) + ' TL'
def gun(t): return t.strftime('%d.%m.%Y') if t else ''
def anahtar(s): return buyuk(s.strip())
def sirali(s):
    """Ekrandaki sıralama (temel.js sirala): Türk alfabesi, sayılar değerine göre."""
    k = s.replace('I', 'ı').replace('İ', 'i').lower()
    return [(1, int(p)) if p.isdecimal() else (2, ALFABE.index(p)) if p in ALFABE else (0, ord(p)) for p in re.findall(r'\d+|\D', k.translate(SAPKA))] + [(-1, k)]
def bozuk(s): return any(ord(c) < 32 or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000 for c in s)


def yazi(v, alan, uzun=None):
    if not isinstance(v, str): raise yanlis(alan, 'Bu alanı doldur.')
    v = re.sub(r'\s+', ' ', v).strip(); uzun = uzun or UZUNLUK[alan]
    if not v: raise yanlis(alan, 'Bu alanı doldur.')
    if len(v) > uzun: raise yanlis(alan, 'En çok %d karakter yazılabilir.' % uzun)
    if bozuk(v): raise yanlis(alan, 'Geçersiz karakter var.')
    return v


def gunu(v, alan='tarih'):
    if not v: raise yanlis(alan, 'Bu alanı doldur.')
    try: t = day(v)
    except Invalid: t = None
    if t is None or not 2000 <= t.year <= 2100: raise yanlis(alan, 'Tarihi kontrol et. Örnek: 05.12.2026')
    return t


def para(v, alan, mesaj):
    if type(v) not in (int, float) or v != v or not 0 < v <= EN_COK_TUTAR: raise yanlis(alan, mesaj)
    d = Decimal(str(v))
    if d != d.quantize(Decimal('.01')): raise yanlis(alan, 'Virgülden sonra en çok iki basamak yazılabilir.')
    return d


# ---------- bağış ve verilen hesapları ----------
def miktar(b): return Decimal(b['adet']) if b['tur'] == 'kart' else b['tutar']
def birim(b): return b['tutar'] if b['tur'] == 'kart' else Decimal(1)
def verilen(L): return sum((c['miktar'] for c in L), Decimal(0))
def miktar_yaz(b, n): return nf(n) + ' kart' if b['tur'] == 'kart' else tl(n)


def bagis_oku(d):
    b = {'tur': d['tur'], 'tarih': gunu(d['tarih']), 'no': yazi(d['no'], 'no'), 'bagisci_no': yazi(d['bId'], 'bId'), 'bagisci_ad': yazi(d['bAd'], 'bAd'), 'adet': None}
    if d['tur'] not in ('nakit', 'kart'): raise yanlis('tur', 'Bağış türünü seç.')
    if not d['sart']: raise yanlis('sart', 'Bu alanı doldur.')
    b['sart_id'] = uuid(d['sart']); b['no_anahtar'] = anahtar(b['no'])
    b['tutar'] = para(d['tutar'], 'tutar', 'Sıfırdan büyük bir tutar yaz. Örnek: 2.500')
    if b['tur'] == 'kart':
        if type(d['adet']) is not int or not 1 <= d['adet'] <= EN_COK_ADET: raise yanlis('adet', 'Kart sayısını tam sayı yaz. Örnek: 10')
        b['adet'] = d['adet']
    return b


def bagis_kural(b, eski, cik):
    """Verilmiş bağış düzeltilirken: tür değişmez, miktar verilenin altına inmez, tarih ilk vermeden sonra olmaz."""
    if not cik: return
    if b['tur'] != eski['tur']: raise yanlis('tur', 'Bu bağıştan ailelere verildiği için türü değiştirilemez.')
    v, ilk = verilen(cik), min(c['tarih'] for c in cik)
    if miktar(b) < v: raise yanlis('adet' if b['tur'] == 'kart' else 'tutar', 'Ailelere %s verilmiş. Bundan az olamaz.' % miktar_yaz(b, v))
    if b['tarih'] > ilk: raise yanlis('tarih', 'İlk verme tarihi %s. Bağış bundan sonra olamaz.' % gun(ilk))


def cikis_oku(d):
    c = {'tarih': gunu(d['tarih']), 'aile_no': yazi(d['aId'], 'aId'), 'aile_ad': yazi(d['aAd'], 'aAd'), 'makbuz': yazi(d['makbuz'], 'makbuz'), 'miktar': para(d['miktar'], 'miktar', 'Sıfırdan büyük bir sayı yaz.')}
    if not d['amac']: raise yanlis('amac', 'Önce yardımın amacını seç.')
    if not d['bagis']: raise yanlis('no', 'Bağışı seç.')
    c['bagis_id'] = uuid(d['bagis']); c['makbuz_anahtar'] = anahtar(c['makbuz']); return c


def cikis_kural(c, b, diger, makbuzlu):
    """diger: aynı bağıştan verilen öteki kayıtlar; makbuzlu: aynı makbuzu taşıyan öteki kayıtlar."""
    if c['tarih'] < b['tarih']: raise yanlis('tarih', 'Bağış %s tarihinde alındı. Daha önceki bir gün seçilemez.' % gun(b['tarih']))
    if b['tur'] == 'kart' and c['miktar'] != int(c['miktar']): raise yanlis('miktar', 'Kart bölünemez, tam sayı yaz.')
    k = miktar(b) - verilen(diger)
    if c['miktar'] > k: raise yanlis('miktar', 'Bu bağıştan en fazla %s verilebilir.' % miktar_yaz(b, max(k, 0)))
    if any(x['bagis_id'] != b['id'] for x in makbuzlu): raise yanlis('makbuz', 'Bu gider makbuzu başka bir bağışa bağlı.')


# ---------- Excel satırları ----------
def sayi(v):
    """2.500, 2500, 2500,50 ve 2500.50 yazımları; okunamazsa None."""
    if type(v) in (int, float): return Decimal(str(round(v, 2))) if v == v and abs(v) < 1e12 else None
    t = re.sub(r'\s|TL', '', str(v or ''), flags=re.I)
    if re.fullmatch(r'\d{1,12}\.\d{1,2}', t, re.A): return Decimal(t)
    if len(t) > 20 or not re.fullmatch(r'(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?', t, re.A): return None
    return Decimal(t.replace('.', '').replace(',', '.'))


def tarih_oku(v):
    """Excel tarih sayısı, 05.12.2026, 5/12/2026 ve 2026-12-05; okunamazsa None."""
    try:
        if type(v) in (int, float): t = date(1899, 12, 30) + timedelta(days=int(v))
        else:
            m = re.fullmatch(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})', str(v or '').strip(), re.A)
            if m: t = date(int(m[3]), int(m[2]), int(m[1]))
            else: m = re.fullmatch(r'(\d{4})-(\d{1,2})-(\d{1,2})', str(v or '').strip(), re.A); t = date(*map(int, m.groups())) if m else None
        return t if t and 2000 <= t.year <= 2100 else None
    except (ValueError, OverflowError): return None


def paket_ac(v):
    """[[satır no, sütunlar…], …]: sıkıştırılmış JSON."""
    try:
        z = zlib.decompressobj(31); ham = z.decompress(base64.b64decode(v, validate=True), PAKET_ACIK)
        if not z.eof: raise Invalid('Dosyadaki bilgi çok büyük. Dosyayı bölüp yeniden dene.')
        L = json.loads(ham)
    except (TypeError, ValueError, binascii.Error, zlib.error, RecursionError) as e:
        if isinstance(e, Invalid): raise
        raise Invalid('Dosya okunamadı.') from None
    if not isinstance(L, list) or not L or not all(isinstance(r, list) and len(r) == 8 and type(r[0]) is int and all(type(x) in (str, int, float) for x in r[1:]) for r in L): raise Invalid('Dosya okunamadı.')
    if len(L) > EN_COK_SATIR: raise Invalid('Bir seferde en çok 5.000 satır aktarılır.')
    return L


def denetle(tur, satirlar, sartlar, bagislar, cikislar):
    """Satırları sırayla denetler; dosyadaki önceki satırlar da hesaba katılır. (ekran satırları, yazılacak kayıtlar)"""
    sart = {x['ad_anahtar']: x for x in sartlar}; adi = {x['id']: x['ad'] for x in sartlar}; nolar = {b['no_anahtar']: b for b in bagislar}; mk = {c['makbuz_anahtar']: c['bagis_id'] for c in cikislar}
    kalan = {b['id']: miktar(b) for b in bagislar}
    for c in cikislar: kalan[c['bagis_id']] -= c['miktar']
    iz = lambda c: (c['bagis_id'], c['tarih'], anahtar(c['aile_no']), c['miktar'], c['makbuz_anahtar'])
    izler = {iz(c) for c in cikislar}; out, yeni = [], []
    for r in satirlar:
        t = {a: re.sub(r'\s+', ' ', str(v)).strip() for (a, *_), v in zip(SUTUN[tur], r[1:])}; ham = {a: v if type(v) in (int, float) else t[a] for (a, *_), v in zip(SUTUN[tur], r[1:])}
        tarih = tarih_oku(ham['tarih']); h = [ad + ' boş' for a, ad, *_ in SUTUN[tur] if a != 'adet' and not t[a]]; y = None
        if t['tarih'] and not tarih: h.append('Tarih okunamadı')
        for a, ad, *_ in SUTUN[tur]:
            if len(t[a]) > UZUNLUK.get(a, 60): h.append('%s çok uzun' % ad)
            elif bozuk(t[a]): h.append('%s içinde geçersiz karakter var' % ad)
        goster = lambda a: gun(tarih) if a == 'tarih' and tarih else nf(ham[a]) if a in ('adet', 'tutar', 'miktar') and type(ham[a]) in (int, float) and abs(ham[a]) < 1e12 else t[a][:120]
        if tur == 'bagis':
            kart, adet, tutar, sr = t['adet'] != '', sayi(ham['adet']), sayi(ham['tutar']), sart.get(anahtar(t['sart']))
            if t['no'] and anahtar(t['no']) in nolar: h.append('Bu belge numarası daha önce girilmiş')
            if t['sart'] and not (sr and sr['aktif']): h.append('"%s" şartı listede yok' % t['sart'][:60])
            if kart and not (adet is not None and adet == int(adet) and 1 <= adet <= EN_COK_ADET): h.append('Kart adedi tam sayı olmalı')
            if t['tutar'] and not (tutar is not None and 0 < tutar <= EN_COK_TUTAR): h.append('Tutar okunamadı')
            if not h:
                y = {'tur': 'kart' if kart else 'nakit', 'tarih': tarih, 'no': t['no'], 'no_anahtar': anahtar(t['no']), 'bagisci_no': t['bId'], 'bagisci_ad': t['bAd'], 'sart_id': sr['id'], 'adet': int(adet) if kart else None, 'tutar': tutar}
                nolar[y['no_anahtar']] = y
            hucre = [goster('tarih'), t['no'][:120], t['bAd'][:120], sr['ad'] if y else t['sart'][:120], (nf(adet) + ' × ' + tl(tutar) if kart else tl(tutar)) if y else (goster('adet') + ' × ' if kart else '') + goster('tutar')]
        else:
            b, n, m = nolar.get(anahtar(t['no'])), sayi(ham['miktar']), mk.get(anahtar(t['makbuz']))
            if t['no'] and not b: h.append('Bu belge numarasıyla bağış yok')
            if b and t['amac'] and anahtar(t['amac']) != anahtar(adi[b['sart_id']]): h.append('Bağışın şartı %s, %s için verilemez' % (adi[b['sart_id']], t['amac'][:60]))
            if b and tarih and tarih < b['tarih']: h.append('Bağış %s tarihinde alınmış, daha önce verilemez' % gun(b['tarih']))
            if b and t['makbuz'] and m and m != b['id']: h.append('Gider makbuzu başka bir bağışa bağlı')
            if t['miktar'] and not (n is not None and 0 < n <= EN_COK_TUTAR): h.append('Verilen okunamadı')
            elif b and n:
                aday = {'bagis_id': b['id'], 'tarih': tarih, 'aile_no': t['aId'], 'aile_ad': t['aAd'], 'miktar': n, 'makbuz': t['makbuz'], 'makbuz_anahtar': anahtar(t['makbuz'])}
                if b['tur'] == 'kart' and n != int(n): h.append('Kart adedi tam sayı olmalı')
                elif not h and iz(aday) in izler: h.append('Bu kayıt daha önce girilmiş')
                elif n > kalan[b['id']]: h.append('Bu bağıştan %s kaldı' % miktar_yaz(b, kalan[b['id']]))
                if not h: y = aday; kalan[b['id']] -= n; mk[y['makbuz_anahtar']] = b['id']; izler.add(iz(y))
            hucre = [goster('tarih'), t['no'][:120], t['aAd'][:120], t['amac'][:120], miktar_yaz(b, n) if y else goster('miktar'), t['makbuz'][:120]]
        if y: yeni.append(y)
        out.append({'s': r[0], 'ok': bool(y), 'sonuc': 'Uygun' if y else '. '.join(h) + '.', 'h': hucre})
    return out, yeni


# ---------- veritabanı ----------
def duz(r): return None if r is None else {k: v if v is None or isinstance(v, (bool, int, str)) else v.isoformat() if hasattr(v, 'isoformat') else str(v) for k, v in r.items()}


def turlu(r):
    """Geçmişteki (JSON) satırı veritabanı türlerine döndürür."""
    if r is None: return None
    f = {'tarih': day, 'tutar': Decimal, 'miktar': Decimal, 'id': uuid, 'sart_id': uuid, 'bagis_id': uuid}
    return {k: f[k](v) if k in f and v is not None else v for k, v in r.items()}


class Depo:
    """Bütün SQL. Tablo ve sütun adları yalnız KOLON listesinden gelir."""
    def __init__(self, store, c): self.store, self.c = store, c
    def kilit(self): self.c.execute('SELECT pg_advisory_xact_lock(8216137)')

    def liste(self, tablo, **esit):
        kosul = ' AND '.join(k + ('=ANY(%s)' if isinstance(v, list) else '=%s') for k, v in esit.items())
        return self.c.execute('SELECT ' + ','.join(KOLON[tablo]) + ' FROM ' + S + tablo + (' WHERE ' + kosul if kosul else ''), tuple(esit.values())).fetchall()

    def ekle(self, tablo, L, kim):
        k = KOLON[tablo]
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + tablo + '(' + ','.join(k) + ',updated_by) VALUES(' + ','.join(['%s'] * (len(k) + 1)) + ')', [(*(r[x] for x in k), kim) for r in L])

    def degis(self, tablo, L, kim):
        k = KOLON[tablo][1:]
        with self.c.cursor() as u: u.executemany('UPDATE ' + S + tablo + ' SET ' + ','.join(x + '=%s' for x in k) + ',updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', [(*(r[x] for x in k), kim, r['id']) for r in L])

    def sil(self, tablo, idler): self.c.execute('DELETE FROM ' + S + tablo + ' WHERE id=ANY(%s)', (idler,))

    def iz_yaz(self, islem, konu, L, kim):
        from psycopg.types.json import Jsonb
        J = lambda r: None if r is None else Jsonb(duz(r))
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + 'gecmis(islem,konu,tablo,kayit,eski,yeni,kim) VALUES(%s,%s,%s,%s,%s,%s,%s)', [(islem, konu, t, (y or e)['id'], J(e), J(y), kim) for t, e, y in L])
        self.store.audit(self.c, kim, 'sartli-bagis:%s' % islem, 'sartli.' + konu)

    def iz_oku(self, islem, kim): return [(r['tablo'], turlu(r['eski']), turlu(r['yeni'])) for r in self.c.execute('SELECT tablo,eski,yeni FROM ' + S + 'gecmis WHERE islem=%s AND kim=%s ORDER BY id', (islem, kim)).fetchall()]

    def sonraki(self, islem, kim, bagislar):
        """Bu işlemden sonra aynı bağışlarda yapılan değişiklikler: (tablo, eski, yeni)."""
        return [(r['tablo'], turlu(r['eski']), turlu(r['yeni'])) for r in self.c.execute('SELECT tablo,eski,yeni FROM ' + S + 'gecmis WHERE id>(SELECT max(id) FROM ' + S + "gecmis WHERE islem=%s AND kim=%s) AND (tablo='bagis' AND kayit=ANY(%s) OR tablo='cikis' AND ((eski->>'bagis_id')::uuid=ANY(%s) OR (yeni->>'bagis_id')::uuid=ANY(%s)))", (islem, kim, bagislar, bagislar, bagislar)).fetchall()]


def disa(tablo, r):
    """Ekrana giden kayıt."""
    s = lambda v: None if v is None else int(v) if v == int(v) else float(v)
    if tablo == 'sart': return {'id': str(r['id']), 'ad': r['ad'], 'aktif': r['aktif'], 'version': r['version']}
    if tablo == 'bagis': return {'id': str(r['id']), 'tur': r['tur'], 'tarih': r['tarih'].isoformat(), 'no': r['no'], 'bId': r['bagisci_no'], 'bAd': r['bagisci_ad'], 'sart': str(r['sart_id']), 'miktar': s(miktar(r)), 'birim': s(birim(r)), 'version': r['version']}
    return {'id': str(r['id']), 'bagis': str(r['bagis_id']), 'tarih': r['tarih'].isoformat(), 'aId': r['aile_no'], 'aAd': r['aile_ad'], 'miktar': s(r['miktar']), 'makbuz': r['makbuz'], 'version': r['version']}


DEGISTI = 'Bu kayıt başka biri tarafından değiştirildi. Güncel hâli getirildi.'
GERI_OLMAZ = 'Bu işlemden sonra kayıt değişti. Geri alınamaz.'


class SartliBagis:
    def __init__(self, store): self.store = store

    def depo(self):
        from contextlib import contextmanager
        @contextmanager
        def ac():
            with self.store.tx() as c: yield Depo(self.store, c)
        return ac()

    @staticmethod
    def _okur(roller, k):
        yazar, neden, kapsam, z = yetki(roller, k, UYGULAMA)
        if kapsam is not None: raise Forbidden(KURUM)  # kayıt birime ya da kişiye bağlı değildir, kapsama göre süzülemez
        return yazar and z.sinir is None, neden or z.red or ''

    @staticmethod
    def _yazar(roller, k):
        _, _, _, z = yetki(roller, k, UYGULAMA)
        if z.red: raise Forbidden(z.red)
        if z.sinir is not None: raise Forbidden(KURUM)
        if z.kaynak: vekaleten.set({'kisiler': z.vekaleten(None), 'n': 0})

    @staticmethod
    def _yanit(islem, L):
        out = {'islem': str(islem) if L else None, 'degisen': {t: [] for t in SIRA}, 'silinen': {t: [] for t in SIRA}}
        for t, e, y in L: out['degisen'][t].append(disa(t, y)) if y else out['silinen'][t].append(str(e['id']))
        return out

    def _islet(self, actor, d, konu, is_):
        """is_(depo) → [(tablo, eski, yeni)]. Aynı işlem kimliği ikinci kez gelirse ilk sonucu verir."""
        islem = uuid(d['islem'])
        with self.depo() as v:
            v.kilit(); once = v.iz_oku(islem, actor)
            if once: return self._yanit(islem, once)
            L = [(t, e, y) for t, e, y in is_(v) if e is None or y is None or any(e[x] != y[x] for x in y if x != 'version')]
            for t in reversed(SIRA):
                sil = [e['id'] for x, e, y in L if x == t and y is None]
                if sil: v.sil(t, sil)
            for t in SIRA:
                for f, M in ((v.ekle, [y for x, e, y in L if x == t and e is None]), (v.degis, [y for x, e, y in L if x == t and e and y])):
                    if M: f(t, M, actor)
            if L: v.iz_yaz(islem, konu, L, actor)
            if konu == 'geri': self._saglam(v, L)
            return self._yanit(islem, L)

    @staticmethod
    def _eski(v, tablo, ident, surum):
        r = next(iter(v.liste(tablo, id=ident)), None)
        if surum is None:
            if r: raise Conflict('Bu kayıt zaten var.')
            return None
        if not r: raise Missing('Bu kayıt silinmiş.')
        if r['version'] != version(surum): raise Conflict(DEGISTI)
        return r

    @staticmethod
    def _saglam(v, L):
        """Geri alınan işlemden sonra kurallar yeniden denetlenir; bozuluyorsa işlem bütünüyle iptal olur."""
        try:
            B = {b['id']: b for b in v.liste('bagis', id=list({*(y['id'] for t, _, y in L if t == 'bagis' and y), *(y['bagis_id'] for t, _, y in L if t == 'cikis' and y)}))}
            cik = {}
            for c in v.liste('cikis', bagis_id=list(B)): cik.setdefault(c['bagis_id'], []).append(c)
            for i, b in B.items():
                bagis_kural(b, b, cik.get(i))
                if b['tur'] == 'kart' and any(c['miktar'] != int(c['miktar']) for c in cik.get(i, ())): raise Invalid('miktar')
            sahip = {}
            for c in v.liste('cikis', makbuz_anahtar=list({y['makbuz_anahtar'] for t, _, y in L if t == 'cikis' and y})):
                if sahip.setdefault(c['makbuz_anahtar'], c['bagis_id']) != c['bagis_id']: raise Invalid('makbuz')
        except Invalid: raise Conflict(GERI_OLMAZ) from None

    # ---- okuma
    def oku(self, roller, k):
        yazar, neden = self._okur(roller, k)
        with self.depo() as v: L = {t: [disa(t, r) for r in v.liste(t)] for t in SIRA}
        return {'yaz': yazar, 'neden': neden, 'sutun': {t: [[a, ad, or_] for a, ad, _, _, or_, _ in x] for t, x in SUTUN.items()}, **L}

    # ---- şart tanımları
    def sart_yaz(self, actor, roller, k, ident, d):
        self._yazar(roller, k); shape(d, ('islem', 'version', 'ad', 'aktif')); i = uuid(ident)
        ad = d['ad'].strip() if isinstance(d['ad'], str) else ''
        if not ad: raise yanlis('ad', 'Şartın adını yaz.')
        y = {'id': i, 'ad': yazi(ad, 'ad', 60), 'aktif': boolean(d['aktif'])}; y['ad_anahtar'] = anahtar(y['ad'])
        def is_(v):
            e = self._eski(v, 'sart', i, d['version'])
            if any(x['id'] != i for x in v.liste('sart', ad_anahtar=y['ad_anahtar'])): raise yanlis('ad', 'Bu şart listede zaten var.')
            return [('sart', e, {**y, 'version': e['version'] + 1 if e else 1})]
        return self._islet(actor, d, 'sart', is_)

    # ---- bağış
    def bagis_yaz(self, actor, roller, k, ident, d):
        self._yazar(roller, k); shape(d, ('islem', 'version', 'tur', 'tarih', 'no', 'bId', 'bAd', 'sart', 'adet', 'tutar'), ('sart_onay',)); i = uuid(ident); y = {'id': i, **bagis_oku(d)}
        def is_(v):
            e = self._eski(v, 'bagis', i, d['version'])
            if any(x['id'] != i for x in v.liste('bagis', no_anahtar=y['no_anahtar'])): raise yanlis('no', 'Bu belge numarası daha önce girilmiş.')
            s = next(iter(v.liste('sart', id=y['sart_id'])), None)
            if not s or not s['aktif'] and not (e and e['sart_id'] == s['id']): raise yanlis('sart', 'Bu şart artık listede yok. Başka bir şart seç.')
            cik = v.liste('cikis', bagis_id=i) if e else []; bagis_kural(y, e, cik)
            if cik and e['sart_id'] != y['sart_id'] and d.get('sart_onay') is not True: raise yanlis('sart_onay', 'Bu bağıştan ailelere %d kez verilmiş. Şart değişirse bu kayıtların amacı da değişir.' % len(cik))
            return [('bagis', e, {**y, 'version': e['version'] + 1 if e else 1})]
        return self._islet(actor, d, 'bagis', is_)

    def bagis_sil(self, actor, roller, k, ident, d):
        self._yazar(roller, k); shape(d, ('islem', 'version')); i = uuid(ident); version(d['version'])
        def is_(v):
            e = self._eski(v, 'bagis', i, d['version'])
            if v.liste('cikis', bagis_id=i): raise Conflict('Bu bağıştan ailelere verilmiş. Önce verilenleri sil, sonra bağışı silebilirsin.')
            return [('bagis', e, None)]
        return self._islet(actor, d, 'bagis_sil', is_)

    # ---- aileye verilen
    def cikis_yaz(self, actor, roller, k, ident, d):
        self._yazar(roller, k); shape(d, ('islem', 'version', 'amac', 'bagis', 'tarih', 'aId', 'aAd', 'miktar', 'makbuz')); i = uuid(ident); y = {'id': i, **cikis_oku(d)}; amac = uuid(d['amac'])
        def is_(v):
            e = self._eski(v, 'cikis', i, d['version']); b = next(iter(v.liste('bagis', id=y['bagis_id'])), None)
            if not b: raise yanlis('no', 'Bu bağış silinmiş. Başka bir bağış seç.')
            if b['sart_id'] != amac: raise yanlis('no', 'Bu bağışın şartı %s. Başka amaçla verilemez.' % v.liste('sart', id=b['sart_id'])[0]['ad'])
            cikis_kural(y, b, [c for c in v.liste('cikis', bagis_id=b['id']) if c['id'] != i], [c for c in v.liste('cikis', makbuz_anahtar=y['makbuz_anahtar']) if c['id'] != i])
            return [('cikis', e, {**y, 'version': e['version'] + 1 if e else 1})]
        return self._islet(actor, d, 'cikis', is_)

    def cikis_sil(self, actor, roller, k, ident, d):
        self._yazar(roller, k); shape(d, ('islem', 'version')); i = uuid(ident); version(d['version'])
        return self._islet(actor, d, 'cikis_sil', lambda v: [('cikis', self._eski(v, 'cikis', i, d['version']), None)])

    # ---- Excel'den aktarım
    @staticmethod
    def _denetle(v, tur, L): return denetle(tur, L, v.liste('sart'), v.liste('bagis'), v.liste('cikis'))

    @staticmethod
    def _tur(d):
        if d['tur'] not in ('bagis', 'cikis'): raise Invalid('Geçersiz liste')
        return d['tur']

    def aktar_denetle(self, actor, roller, k, d):
        """Hiçbir şey yazmaz. Hatalı satırlar üstte, en çok 200 satır döner."""
        self._yazar(roller, k); shape(d, ('tur', 'paket')); L = paket_ac(d['paket']); tur = self._tur(d)
        with self.depo() as v: out, yeni = self._denetle(v, tur, L)
        return {'uygun': len(yeni), 'hatali': len(out) - len(yeni), 'satir': sorted(out, key=lambda r: (r['ok'], r['s']))[:200]}

    def aktar(self, actor, roller, k, d):
        """uygun: ekranda görülen uygun satır sayısı. Bu arada kayıtlar değiştiyse aktarmaz, yeniden denetlenir."""
        self._yazar(roller, k); shape(d, ('islem', 'tur', 'paket', 'uygun')); L = paket_ac(d['paket']); tur = self._tur(d)
        from uuid import uuid4
        def is_(v):
            _, yeni = self._denetle(v, tur, L)
            if not yeni or len(yeni) != d['uygun']: raise Conflict('Kayıtlar bu arada değişti. Satırlar yeniden denetlendi, sonucu kontrol edip aktar.')
            return [(tur, None, {'id': uuid4(), **y, 'version': 1}) for y in yeni]
        return self._islet(actor, d, 'aktar', is_)

    # ---- geri al
    def geri_al(self, actor, roller, k, d):
        """Kişi yalnız kendi işlemini, kayıtlar o günden beri değişmediyse geri alır."""
        self._yazar(roller, k); shape(d, ('islem', 'geri')); geri = uuid(d['geri'])
        def is_(v):
            once = v.iz_oku(geri, actor); L = []
            if not once: raise Missing('Geri alınacak işlem bulunamadı.')
            simdi = {t: {r['id']: r for r in v.liste(t, id=[(y or e)['id'] for x, e, y in once if x == t])} for t in {x[0] for x in once}}
            for t, e, y in once:
                s = simdi[t].get((y or e)['id'])
                if (s and s['version']) != (y and y['version']): raise Conflict(GERI_OLMAZ)
                L.append((t, s, e and {**e, 'version': (s or e)['version'] + 1}))
            # Bağışın türü ya da şartı ile ondan verilenler, araya giren işlem yüzünden birbirine uymaz hâle gelmesin
            fark = lambda e, y: bool(e and y and (e['tur'], e['sart_id']) != (y['tur'], y['sart_id']))
            degisen = {y['id'] for x, e, y in once if x == 'bagis' and fark(e, y)}; donen = {y['bagis_id'] for x, _, y in L if x == 'cikis' and y}
            for x, e, y in v.sonraki(geri, actor, list(degisen | donen)) if degisen | donen else ():
                if x == 'cikis' and {r['bagis_id'] for r in (e, y) if r} & degisen or x == 'bagis' and fark(e, y) and y['id'] in donen: raise Conflict(GERI_OLMAZ)
            for t, alt, bag in (('sart', 'bagis', 'sart_id'), ('bagis', 'cikis', 'bagis_id')):
                sil = [s['id'] for x, s, y in L if x == t and y is None]
                if sil and v.liste(alt, **{bag: sil}): raise Conflict(GERI_OLMAZ)
            for t, a in (('sart', 'ad_anahtar'), ('bagis', 'no_anahtar')):  # eski ad ya da belge no bu arada başka kayda verilmiş olabilir
                M = {y[a]: y['id'] for x, _, y in L if x == t and y}
                if M and any(M[r[a]] != r['id'] for r in v.liste(t, **{a: list(M)})): raise Conflict(GERI_OLMAZ)
            var = {r['id'] for r in v.liste('bagis', id=[y['bagis_id'] for x, _, y in L if x == 'cikis' and y])}
            if any(y['bagis_id'] not in var for x, _, y in L if x == 'cikis' and y): raise Conflict(GERI_OLMAZ)
            sart = {r['id'] for r in v.liste('sart', id=[y['sart_id'] for x, _, y in L if x == 'bagis' and y])}
            if any(y['sart_id'] not in sart for x, _, y in L if x == 'bagis' and y): raise Conflict(GERI_OLMAZ)
            return L
        return self._islet(actor, d, 'geri', is_)

    # ---- raporlar ve şablon (dosya adı, tür, içerik)
    def bagis_raporu(self, roller, k, ident, bicim):
        from . import sartli_bagis_cikti as C
        self._okur(roller, k); i = uuid(ident)
        with self.depo() as v:
            b = next(iter(v.liste('bagis', id=i)), None)
            if not b: raise Missing('Bu bağış silinmiş.')
            return C.bagis(b, v.liste('sart', id=b['sart_id'])[0]['ad'], sorted(v.liste('cikis', bagis_id=i), key=lambda c: (c['tarih'], sirali(c['makbuz']))), bicim)

    def belge_raporu(self, roller, k, d, bicim):
        from . import sartli_bagis_cikti as C
        self._okur(roller, k); shape(d, ('ara', 'bas', 'son', 'sira', 'yon'))
        if not isinstance(d['ara'], str) or len(d['ara']) > 120 or d['yon'] not in (1, -1): raise Invalid('Geçersiz süzme')
        bas, son = (gunu(d[x], x) if d[x] else None for x in ('bas', 'son'))
        with self.depo() as v: S_, B, L = v.liste('sart'), v.liste('bagis'), v.liste('cikis')
        return C.belge({s['id']: s['ad'] for s in S_}, B, L, d['ara'].strip(), bas, son, d['sira'], d['yon'], bicim)

    def sablon(self, roller, k, tur):
        from . import sartli_bagis_cikti as C
        self._yazar(roller, k)
        if tur not in SUTUN: raise Missing('Şablon bulunamadı')
        with self.depo() as v: L = sorted((s['ad'] for s in v.liste('sart') if s['aktif']), key=sirali)
        if not L: raise Invalid('Önce Tanımlar ve ayarlar sayfasından şart ekle.')
        return C.sablon(tur, L)
