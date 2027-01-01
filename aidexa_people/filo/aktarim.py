"""EXA-144: Excel'den aktarım. Dosya tarayıcıda okunur; sunucuya yalnız satırlar gelir ve her satır elle girişle aynı kurallardan geçer.

Önizleme gerçek kaydetme yoludur, sonunda geri alınır; bu yüzden önizlemede görülen sonuç ile kaydedilen aynıdır. Hatalı satır atlanır, nedeni satır numarasıyla döner.
Aynı dosya ikinci kez yüklenirse satırlar "zaten kayıtlı" diye atlanır."""
import math
import re
from datetime import date, datetime, timedelta

from psycopg.errors import UniqueViolation

from ..domain import Conflict, Forbidden, Invalid, Missing
from . import kurallar as K
from .veri import S, hepsi, tek

EN_COK = 1000
# tür: (ad, alanlar). Alan adları ekrandaki şablonun sütunlarıyla aynıdır (portal/filo/aktarim.js).
TUR = {
    'arac': ('Araçlar', ('plaka', 'ad', 'tip', 'yil', 'yakit', 'km', 'birim', 'sasi', 'motor', 'tescil', 'sahip', 'sahipAd', 'dn', 'muayene', 'sigorta', 'bakim', 'not')),
    'tarih': ('Muayene, sigorta ve bakım tarihleri', ('plaka', 'tur', 'bitis', 'pol', 'sir', 'km')),
    'yakit': ('Yakıt', ('plaka', 'tarih', 'km', 'cins', 'lt', 'tutar', 'dolu', 'ist')),
    'gider': ('Gider', ('plaka', 'tur', 'tarih', 'tutar', 'not')),
    'firma': ('Servis firmaları', ('ad', 'tel', 'is')),
}


def metin(v):
    """Hücre: Excel sayıyı sayı olarak gönderir; "2020.0" ya da "5,3E+09" gibi görünmesin."""
    if v is None: return ''
    if isinstance(v, bool) or not isinstance(v, (str, int, float)): raise Invalid('Geçersiz hücre')
    if isinstance(v, float):
        if not math.isfinite(v): raise Invalid('Geçersiz hücre')
        v = int(v) if v == int(v) else repr(v)
    return ' '.join(str(v).split())


def tarih(v, ad, zorunlu=True):
    """Excel tarih sayısı, 05.03.2026, 5/3/2026 ya da 2026-03-05."""
    if v in (None, ''):
        if zorunlu: raise Invalid(ad + ' boş')
        return ''
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if 18264 <= v <= 73415: return (date(1899, 12, 30) + timedelta(days=int(v))).isoformat()
        raise Invalid(ad + ' okunamadı: ' + metin(v))
    s = metin(v)
    for b in ('%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d'):
        try: return datetime.strptime(s.split(' ')[0], b).date().isoformat()
        except ValueError: pass
    raise Invalid(f'{ad} okunamadı: {s}. 05.03.2026 biçiminde yazın')


def sayi(v, ad, zorunlu=True):
    """Kuruşa yuvarlanmış sayı metni. Yazı olarak gelen 1.234,50 Türkçe okunur; sayı hücresi olduğu gibi alınır."""
    if v in (None, ''):
        if zorunlu: raise Invalid(ad + ' boş')
        return ''
    if isinstance(v, (int, float)) and not isinstance(v, bool): return '%.2f' % v
    s = re.sub(r'(?i)\s|₺|tl$|km$|lt$', '', metin(v))
    if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', s) or ',' in s: s = s.replace('.', '').replace(',', '.')
    if not re.fullmatch(r'\d+(\.\d+)?', s): raise Invalid(f'{ad} okunamadı: {metin(v)}')
    return '%.2f' % float(s)


def tam(v, ad, zorunlu=True):
    s = sayi(v, ad, zorunlu)
    if not s: return None
    if not s.endswith('.00'): raise Invalid(ad + ' tam sayı olmalı')
    return int(s[:-3])


def evet(v):
    s = K.kucuk(metin(v))
    if s in ('', 'evet', 'e', 'x', '1', 'dolu', 'var'): return True
    if s in ('hayır', 'hayir', 'h', '0', 'yok'): return False
    raise Invalid('Depo doldu sütununa Evet ya da Hayır yazın')


class Aktarim:
    """filo: hizmet.Filo; satırlar onun kendi işlem yöntemleriyle yazılır."""
    def __init__(self, filo, c, kim):
        self.f, self.c, self.kim = filo, c, kim; self.plaka = {}; self.sinir = tek(c, f'SELECT COALESCE(max(id),0) AS n FROM {S}filo_gider')['n']
        self.ad = {}
        for r in hepsi(c, f'SELECT liste,ad FROM {S}filo_tanim'): self.ad.setdefault(r['liste'], {})[K.kucuk(r['ad'])] = r['ad']
        self.birim = {}
        for r in hepsi(c, f'SELECT id,name FROM {S}units WHERE active'): self.birim.setdefault(K.kucuk(r['name']), []).append(str(r['id']))

    def tanim(self, liste, v): s = metin(v); return self.ad.get(liste, {}).get(K.kucuk(s), s)
    @staticmethod
    def sec(L, v, bos=''): s = metin(v); return next((x for x in L if K.kucuk(x) == K.kucuk(s)), s) or bos

    def arac_bul(self, v):
        p = K.plaka(metin(v)); r = tek(self.c, f"SELECT id FROM {S}filo_arac WHERE replace(plaka,' ','')=%s", p.replace(' ', ''))
        if not r: raise Missing(p + ' plakalı araç kayıtlı değil. Önce aracı ekleyin')
        return r['id']

    def arac(self, d):
        b = K.kucuk(metin(d['birim'])); B = self.birim.get(b, [])
        if b and len(B) != 1: raise Invalid('Birim bulunamadı: ' + metin(d['birim']) if not B else 'Bu adda birden çok birim var; birimi araç kartından seçin')
        self.f._aracYaz(self.c, self.kim, {'id': None, 's': None, 'plaka': metin(d['plaka']), 'ad': metin(d['ad']), 'tip': self.tanim('arac', d['tip']), 'yil': tam(d['yil'], 'Model yılı'), 'yakit': self.tanim('yakit', d['yakit']), 'birim': B[0] if b else None, 'km': tam(d['km'], 'Kilometre'), 'aktif': True, 'sasi': metin(d['sasi']), 'motor': metin(d['motor']),
                                           'tescil': tarih(d['tescil'], 'İlk tescil', False), 'sahip': self.sec(K.SAHIP, d['sahip'], 'Dernek malı'), 'sahipAd': metin(d['sahipAd']), 'dn': metin(d['dn']), 'not': metin(d['not']), 'muayene': tarih(d['muayene'], 'Muayene', False), 'sigorta': tarih(d['sigorta'], 'Trafik sigortası', False), 'bakim': tarih(d['bakim'], 'Yıllık bakım', False)})

    def tarih(self, d): self.f._tarihEkle(self.c, self.kim, {'v': self.arac_bul(d['plaka']), 'tur': self.sec(K.TAKIP, d['tur']), 'bitis': tarih(d['bitis'], 'Son tarih'), 'pol': metin(d['pol']), 'sir': metin(d['sir']), 'km': tam(d['km'], 'Bakım kilometresi', False)})

    def yakit(self, d):
        v = self.arac_bul(d['plaka']); y = {'v': v, 'tarih': tarih(d['tarih'], 'Tarih'), 'km': tam(d['km'], 'Kilometre'), 'cins': self.tanim('cins', d['cins']), 'lt': sayi(d['lt'], 'Litre'), 'tutar': sayi(d['tutar'], 'Tutar'), 'dolu': evet(d['dolu']), 'ist': metin(d['ist'])}
        if tek(self.c, f'SELECT 1 FROM {S}filo_yakit WHERE arac=%s AND tarih=%s AND km=%s AND litre=%s AND cins=%s AND NOT iptal', v, y['tarih'], y['km'], y['lt'], y['cins']): raise Conflict('Bu yakıt kaydı zaten kayıtlı')
        self.f._yakit(self.c, self.kim, y, gecmis=True)

    def gider(self, d):
        v = self.arac_bul(d['plaka']); y = {'v': v, 'tur': self.tanim('gider', d['tur']), 'tarih': tarih(d['tarih'], 'Tarih'), 'tutar': sayi(d['tutar'], 'Tutar'), 'not': metin(d['not'])}
        # Aynı dosyadaki iki eş satır (aynı gün iki geçiş ücreti) olabilir; yalnız bu aktarımdan önceki kayıtlarla karşılaştırılır.
        if tek(self.c, f'SELECT 1 FROM {S}filo_gider WHERE arac=%s AND tur=%s AND tarih=%s AND tutar=%s AND aciklama=%s AND NOT iptal AND id<=%s', v, y['tur'], y['tarih'], y['tutar'], y['not'], self.sinir): raise Conflict('Bu gider zaten kayıtlı')
        self.f._gider(self.c, self.kim, y)

    def firma(self, d): self.f._firmaEkle(self.c, self.kim, {x: metin(d[x]) for x in ('ad', 'tel', 'is')})

    def yap(self, tur, satirlar, tekil):
        """Her satır ayrı kayıt noktasındadır: hatalı satır ötekileri bozmaz. [(satır no, hata)]"""
        alan = set(TUR[tur][1]); hata = []
        if not isinstance(satirlar, list) or not satirlar: raise Invalid('Aktarılacak satır yok')
        if len(satirlar) > EN_COK: raise Invalid(f'Bir seferde en çok {K.bin_(EN_COK)} satır aktarılır')
        for x in satirlar:
            if not isinstance(x, dict) or set(x) != {'s', 'd'} or type(x['s']) is not int or not isinstance(x['d'], dict) or set(x['d']) != alan: raise Invalid('Geçersiz satır')
        if tur == 'yakit': satirlar = sorted(satirlar, key=self._sira)  # kilometre denetimi tarih sırasıyla yapılır
        for x in satirlar:
            try:
                with self.c.transaction(): getattr(self, tur)(x['d'])
            except (Invalid, Conflict, Missing, Forbidden) as e: hata.append({'s': x['s'], 'hata': str(e)})
            except UniqueViolation as e: hata.append({'s': x['s'], 'hata': tekil.get(e.diag.constraint_name, 'Bu kayıt zaten var')})
        return sorted(hata, key=lambda h: h['s'])

    @staticmethod
    def _sira(x):
        try: return tarih(x['d']['tarih'], ''), float(sayi(x['d']['km'], ''))
        except Invalid: return '9', 0.0
