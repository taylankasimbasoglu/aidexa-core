"""EXA-151: Arşiv işlemleri. Ekrandan tek istek biçimi gelir: {islem, tur, …}; her işlem kendi yetkisini ve kuralını burada denetler.

Bütün yazmalar tek kilitle sıraya girer. Aynı `islem` kimliği ikinci kez gelirse yeniden yapılmaz, ilk sonuç döner.
Onay isteği ekranda görülen adımı (`asama`) taşır; adım bu sırada ilerlediyse onay verilmez.
"""
import calendar
import json
import math
import re
from datetime import timedelta

from ..bordro import buyuk
from ..db import uuid, vekaleten
from ..domain import TZ, Conflict, Forbidden, Invalid, Missing, day, today
from ..isg_yonetim import yetki
from ..yetki_kapi import KURUM
from . import kurallar as K
from .veri import Depo

UYGULAMA = 'corporate-archive'  # katalogdaki uygulama; sayfayı açan yetkiyle aynıdır
SAYFA = '/arsiv'
ESKIDI = 'Kayıt bu sırada değişti. Güncel hâli getirildi.'
YETKI_YOK = 'Bu işlem için arşiv rolünüzün yetkisi yok'
ROL_YOK = 'Size arşivde bir rol verilmemiş. Rolü Admin, Kullanıcılar ekranından verir.'
AD = {'paket': 'Paket', 'koli': 'Koli', 'sandik': 'Arşiv sandığı', 'raf': 'Raf'}
VEKALET_NEDEN = {'assignment': 'Görevlendirme', 'other': 'Diğer'}


# ---- istek alanları
def metin(d, ad, sinir, bos=None):
    """bos: alan boş bırakılabiliyorsa None; zorunluysa boşken verilecek açıklama."""
    v = d.get(ad)
    if v is None: v = ''
    if not isinstance(v, str) or any(ord(c) < 32 and c not in '\n\t' or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000 for c in v): raise Invalid('Yazı alanında geçersiz karakter var')
    v = v.strip()
    if len(v) > sinir: raise Invalid(f'Yazı en çok {sinir} karakter olabilir')
    if not v and bos: raise Invalid(bos)
    return v


def tam(d, ad, mesaj, ilk=1, son=10 ** 15, bos=False):
    v = d.get(ad)
    if v is None and bos: return None
    if type(v) is not int or not ilk <= v <= son: raise Invalid(mesaj)
    return v


def evet(d, ad):
    if type(d.get(ad)) is not bool: raise Invalid('Seçim geçersiz')
    return d[ad]


def sec(d, ad, liste, mesaj='Seçim geçersiz'):
    v = d.get(ad)
    if not isinstance(v, str) or v not in liste: raise Invalid(mesaj)
    return v


def gunu(d, ad, mesaj):
    try: return day(d.get(ad))
    except (Invalid, TypeError, ValueError): raise Invalid(mesaj) from None


def dizi(d, ad, sinir=500, bos=False):
    v = d.get(ad)
    if not isinstance(v, list) or len(v) > sinir or not v and not bos: raise Invalid('Kayıt seçin')
    return v


def nolar(d, ad, sinir=500, bos=False):
    v = dizi(d, ad, sinir, bos)
    if not all(isinstance(x, str) and 0 < len(x) <= 40 for x in v) or len(set(v)) != len(v): raise Invalid('Kayıt numarası geçersiz')
    return v


def tasarim(v, derin=0):
    """Etiket ve form tasarımı: yalnız sayı, kısa yazı, işaret ve PNG/JPEG görsel."""
    if derin > 5: raise Invalid('Tasarım geçersiz')
    if v is None or isinstance(v, bool): return v
    if isinstance(v, (int, float)):
        if not math.isfinite(v) or abs(v) > 100000: raise Invalid('Tasarımdaki ölçü geçersiz')
        return v
    if isinstance(v, str):
        if v.startswith('data:'):
            if len(v) > 400_000 or not re.fullmatch(r'data:image/(?:png|jpeg);base64,[A-Za-z0-9+/]+={0,2}', v): raise Invalid('Görsel PNG veya JPEG olmalı ve 300 KB sınırını aşmamalı')
        elif len(v) > 1000 or '\x00' in v or any(0xD800 <= ord(c) < 0xE000 for c in v): raise Invalid('Tasarımdaki yazı çok uzun')
        return v
    if isinstance(v, list):
        if len(v) > 200: raise Invalid('Tasarımda çok fazla öğe var')
        return [tasarim(x, derin + 1) for x in v]
    if isinstance(v, dict) and len(v) <= 60 and all(isinstance(k, str) and re.fullmatch(r'[A-Za-z0-9_]{1,24}', k) for k in v): return {k: tasarim(x, derin + 1) for k, x in v.items()}
    raise Invalid('Tasarım geçersiz')


def iso(t): return t.isoformat() if t else None
def saat(t): return t.astimezone(TZ).strftime('%d.%m.%Y %H:%M')
def bin_(n): return f'{n:,}'.replace(',', '.')


class Oturum:
    """Tek isteğin okuduğu tanımlar, kişinin arşivdeki yeri ve ortak denetimler."""
    def __init__(self, c, store, sub, roller, k):
        self.v, self.store, self.c, self.sub, self.bugun = Depo(c), store, c, sub, today()
        _, self.salt, self.kapsam, self.z = yetki(roller, k, UYGULAMA)
        self.birimler, self.yer, self.merkez = self.v.birimler()
        self.kisiler = self.v.kisiler(self.yer)
        a = self.ayar = self.v.ayarlar()
        self.kural = {x: a.get('kural', {}).get(x) if a.get('kural', {}).get(x) in o else o[0] for x, o in K.KURAL.items()}
        self.nos = {x: {**t, **a.get('numara', {}).get(x, {})} for x, t in K.NUMARA.items()}
        self.donem = {**K.DONEM, **a.get('donem', {})}
        self.yetkiler = K.yetki_tablo(a.get('yetki'))
        self.turler = {t['id']: t for t in self.v.liste('tur')}; self.klasorler = {t['id']: t for t in self.v.liste('klasor')}
        self._tanit(roller)

    def _tanit(self, roller):
        ben = self.ben = self.kisiler.get(self.sub); g = self.bugun
        self.ad = ben['ad'] if ben else 'Yönetici'
        self.rol = 'admin' if 'portal-admin' in roller else ben and ben['rol'] or ''
        self.birim = self.merkez if self.rol and K.ROL[self.rol]['duzey'] == 'G' else ben and ben['birim'] or self.merkez
        self.vekaletler = self.v.vekiller()
        self.vekil = []  # bugün yerine onay verebileceği kişiler
        if not self.rol or not K.ROL[self.rol]['w'] or self.rol == 'admin':
            for x in self.vekaletler:
                a = self.kisiler.get(x['asil'])
                if x['vekil'] == self.sub and x['starts'] <= g <= x['ends'] and a and a['rol'] and not K.ROL[a['rol']]['w'] and a['rol'] != 'denetmen': self.vekil.append(a)
        self.odunc = not self.rol and bool(self.vekil)  # kendi rolü yok: vekâlet süresince asılın ekranlarını görür
        if self.odunc: self.rol = self.vekil[0]['rol']; self.birim = self.merkez if K.ROL[self.rol]['duzey'] == 'G' else self.vekil[0]['birim']
        self.r = K.ROL.get(self.rol)
        if self.r and self.r['duzey'] == 'G' and self.kapsam is not None: raise Forbidden(KURUM)
        self.gorulen = None if self.r and self.r['duzey'] == 'G' else [self.birim]  # None: bütün birimler

    # ---- yetki
    def yetkili(self, *sayfalar, duzey='İ'): return bool(self.r) and any(self.yetkiler[self.rol][p] in ('İ', duzey) for p in sayfalar)
    def iste(self, *sayfalar, arsiv=False):
        if not self.yetkili(*sayfalar) or arsiv and not self.r['w']: raise Forbidden(YETKI_YOK)
    def icinde(self, birim):
        if birim not in self.birimler or self.gorulen is not None and birim not in self.gorulen: raise Forbidden('Bu kayıt başka bir birime ait')
        return birim
    def birim_sec(self, d, ad='birim'):
        """Bütün birimleri gören kişi birimi seçer; ötekiler yalnız kendi birimi için işlem yapar."""
        return self.birim if d.get(ad) is None else self.icinde(uuid(d[ad]))
    def tip(self, birim): return self.birimler[birim]['tip'] if birim in self.birimler else K.MERKEZ
    def bad(self, birim): return self.birimler[birim]['ad'] if birim in self.birimler else '—'

    # ---- kişi adları
    def tutan(self, ad, birim): return [p for p in self.kisiler.values() if p['rol'] and K.ROL[p['rol']]['ad'] == ad and (self.merkez if K.ROL[p['rol']]['duzey'] == 'G' else p['birim']) == birim]
    def idari(self, birim): return any(p['rol'] == 'subeidari' and p['birim'] == birim for p in self.kisiler.values())
    def rol_ad(self, ad, birim): p = self.tutan(ad, birim); return ad + (' · ' + p[0]['ad'] if p else '')
    @property
    def kim(self): return self._vekil_ad(self.vekil[0]) if self.odunc else (self.r['ad'] + ' · ' if self.r else '') + self.ad
    def _vekil_ad(self, a): return f"{self.ad} · {K.ROL[a['rol']]['ad']} vekili (asıl: {a['ad']})"
    def vekili(self, adim, birim): return next((a for a in self.vekil if K.ROL[a['rol']]['ad'] == adim and (self.merkez if K.ROL[a['rol']]['duzey'] == 'G' else a['birim']) == birim), None)
    def adim_kim(self, adim, birim):
        a = self.vekili(adim, birim)
        if self.r and not self.odunc and self.r['ad'] == adim: return self.kim
        return self._vekil_ad(a) if a else f'{self.kim} · {adim} adımı' if self.rol == 'admin' else self.kim

    # ---- onay sırası
    def sira(self, x): return K.sira(self.tip(x['birim']), self.idari(x['birim']), x.get('yalniz_son', False))
    def bitti(self, x): return K.bitti(x, self.tip(x['birim']))
    def adim(self, x): s = self.sira(x); return s[x['asama'] - 1] if 1 <= x['asama'] <= len(s) else None
    def _benim(self, adim, birim): return self.r['ap'] == '*' or self.r['ad'] == adim and (self.r['duzey'] == '*' and self.birim == birim or K.DUZEY.get(self.r['duzey']) == self.tip(birim) and (self.r['duzey'] == 'G' or self.birim == birim))
    def onaylar(self, x):
        n = self.adim(x)
        return bool(n and self.r and (self.vekili(n, x['birim']) or self.yetkili('a-onay') and self.r['ap'] and self._benim(n, x['birim'])))
    def talep_sira(self, t): return K.talep_sira(self.tip(t['birim']), self.idari(t['birim']))
    def talep_adim(self, t): s = self.talep_sira(t); return None if t['ret'] or t['cekildi'] or t['asama'] >= len(s) else s[t['asama']]
    def talep_onaylar(self, t):
        n = self.talep_adim(t)
        if not n or not self.r: return False
        if self.vekili(n, t['birim']) and t['acan'] != self.sub: return True
        return self.yetkili('a-tonay') and not (self.odunc and t['acan'] == self.sub) and self._benim(n, t['birim'])
    def uzatma_adim(self, t, kural): return K.sira(self.tip(t['birim']), self.idari(t['birim']))[0] if kural == 'ilk' else K.AY
    def uzatir(self, t, kural):
        if kural != 'ilk': return bool(self.r and self.r['w'])
        n = self.uzatma_adim(t, kural); return bool(self.r and (self.vekili(n, t['birim']) or self.r['ap'] and self._benim(n, t['birim'])))

    # ---- iz ve bildirim
    def iz(self, tur, kayit, islem, birim, kim=None): self.v.hareket(tur, str(kayit), islem, birim, (kim or self.kim)[:400], self.sub)
    def piz(self, p, islem, kim=None): self.iz('Klasör' if p['klasor_ad'] else 'Paket', p['no'], islem, p['birim'], kim)
    def bildir(self, olay, rol, birim, baslik, metin_, ekran, kayit, ayri=None):
        """Bildirim roldeki kişiye ve bugün onun yerine bakan vekile gider. ayri: aynı bildirim ikinci kez üretilmesin diye sabit anahtar."""
        if olay not in K.BILDIRIM_SABIT and self.ayar.get('bildirim', {}).get(olay) is False: return
        L = {p['kisi'] for p in self.tutan(rol, birim)}; g = self.bugun
        L |= {x['vekil'] for x in self.vekaletler if x['asil'] in L and x['starts'] <= g <= x['ends'] and x['vekil'] in self.kisiler}
        if ayri is None: L.discard(self.sub)
        self.v.bildir(L, ayri or f'{self.islem}:{olay}:{kayit}:{rol}', baslik, metin_, ekran, kayit)

    # ---- kayıtlar
    def kayit(self, tablo, no, gor=True):
        if not isinstance(no, str): raise Invalid('Kayıt numarası geçersiz')
        r = next(iter(self.v.liste(tablo, 'no=%s', no)), None)
        if not r or r.get('iptal'): raise Missing(f'{no[:40]} kaydı bulunamadı')
        if gor: self.icinde(r['birim'])
        return r
    def tanim(self, L, d, ad, mesaj):
        v = d.get(ad)
        if type(v) is not int or v not in L: raise Invalid(mesaj)
        return L[v]
    def tur_sec(self, d, ad='belge_turu'):
        t = self.tanim(self.turler, d, ad, 'Belge türü tanımlarda yok')
        if not t['aktif']: raise Invalid(f"{t['ad']} kullanımda değil")
        return t
    def klasor_of(self, t): return K.klasoru(t, self.klasorler)
    def icerik(self, koli): return self.v.liste('paket', 'koli=%s AND iptal IS NULL', koli)
    def yeni_no(self, tur, birim, n=None):
        tablo, kosul = ('paket', "klasor_ad<>''" if tur == 'klasor' else "klasor_ad=''") if tur in ('paket', 'klasor') else (tur, '')
        t = self.nos[tur]; n = n or max(t['bas'] - 1, self.v.son_no(tablo, kosul)) + 1
        for _ in range(1000):
            no = K.numara(t, n, self.birimler[birim]['kod'], self.bugun.year)
            if not self.v.no_var(no): return no
            n += 1
        raise Conflict('Boş numara bulunamadı; Kayıt numaralama ayarını denetleyin')
    def sira_no(self, tablo, on_ek):
        n = self.v.bir(f'SELECT count(*) AS n FROM aidexa_people.arsiv_{tablo}')['n'] + 1
        while self.v.bir(f'SELECT 1 AS v FROM aidexa_people.arsiv_{tablo} WHERE no=%s', f'{on_ek}-{K.dort(n, 3)}'): n += 1
        return f'{on_ek}-{K.dort(n, 3)}'
    def ozet(self, L): k = sum(bool(p['klasor_ad']) for p in L); n = len(L) - k; return ', '.join(x for x in (f'{n} paket' if n or not k else '', f'{k} klasör' if k else '') if x)


class Islemler:
    """Her işlem (oturum, istek) → ekrana yazılacak ileti ya da (ileti, yeni kayıtların numaraları)."""

    # ---- paketi hazır belgeler
    @staticmethod
    def _satir(o, a, gorulen):
        """Excel satırının denetimi: (hazır satır, hata)."""
        XS = ('tur', 'birim', 'on_ek', 'ilk', 'son', 'tarih', 'not')
        if not isinstance(a, dict) or any(not isinstance(a.get(x, ''), str) for x in XS): raise Invalid('Satır biçimi geçersiz')
        s = {x: a.get(x, '').strip()[:200] for x in XS}
        bos = [ad for x, ad in (('tur', 'Belge türü'), ('birim', 'Birim'), ('ilk', 'İlk no'), ('son', 'Son no'), ('tarih', 'Tarih')) if not s[x]]
        if bos: return None, 'Boş bırakılamaz: ' + ', '.join(bos)
        t = next((x for x in o.turler.values() if x['ad_anahtar'] == K.sade(s['tur'])), None); b = next((i for i, x in o.birimler.items() if K.sade(x['ad']) == K.sade(s['birim'])), None); on = buyuk(s['on_ek'])
        if not t: return None, 'Belge türü tanımlarda yok'
        if not t['aktif']: return None, 'Belge türü kullanımda değil'
        if not t['seri']: return None, 'Bu tür seri-sıra numaralı değil; Manuel paket ekranından girilir'
        if not b: return None, 'Birim tanımlarda yok'
        if o.gorulen is not None and b not in o.gorulen: return None, 'Başka birime ait'
        if not re.fullmatch(r'[A-ZÇĞİÖŞÜ]{0,12}', on): return None, 'Seri ön eki yalnız harf olabilir'
        if not all(re.fullmatch(r'[0-9]{1,15}', s[x]) and int(s[x]) for x in ('ilk', 'son')): return None, 'Numara yalnız rakam olmalı'
        ilk, son = int(s['ilk']), int(s['son'])
        if son < ilk: return None, 'Son numara ilk numaradan küçük'
        if son - ilk >= 1_000_000: return None, 'Bir satırda en çok 1.000.000 belge olabilir'
        m = re.fullmatch(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', s['tarih'])
        try: tarih = day(f'{m[3]}-{int(m[2]):02}-{int(m[1]):02}') if m else None
        except (Invalid, ValueError): tarih = None
        if not tarih: return None, 'Tarih gün.ay.yıl olmalı'
        if tarih > o.bugun: return None, 'Tarih bugünden sonra olamaz'
        if o.v.cakis(on, t['id'], ilk, son): return None, 'Numara aralığı zaten kayıtlı'
        if any(x['on_ek'] == on and (on or x['tur'] == t['id']) and x['ilk'] <= son and x['son'] >= ilk for x in gorulen): return None, 'Numara aralığı dosyada iki kez var'
        r = {'tur': t['id'], 'birim': b, 'on_ek': on, 'ilk': ilk, 'son': son, 'tarih': tarih, 'not': s['not']}; gorulen.append(r); return r, ''

    @classmethod
    def _satirlar(cls, o, d): g = []; return [cls._satir(o, a, g) for a in dizi(d, 'satirlar', 2000)]

    def aktar(self, o, d):
        o.iste('entegre', arsiv=True)
        L = self._satirlar(o, d); uygun = [r for r, h in L if r]; hatali = len(L) - len(uygun)
        if not uygun: raise Invalid('Aktarılacak uygun satır yok')
        if hatali and d.get('hatali') != hatali: raise Conflict('Satırların denetim sonucu değişti. Dosyayı yeniden seçin.')
        for r in uygun:
            t = o.turler[r['tur']]; x = {k: r[k] for k in ('tur', 'birim', 'on_ek', 'ilk', 'son', 'tarih')}; x['yillar'] = [{'y': r['tarih'].year, 'son': r['son']}]
            ident = o.v.ekle('seri', **x); o.iz('Seri', ident, f"{t['ad']} {K.aralik(x)} Excel'den aktarıldı" + (' · ' + r['not'] if r['not'] else ''), r['birim'])
            self._seri_bildir(o, {**x, 'id': ident, 'hazir': False}, t)
        B = {r['birim'] for r in uygun}
        o.v.ekle('aktarim', tip='Excel', birim=next(iter(B)) if len(B) == 1 else None, turler='Excel satırları', adet=len(uygun), kim=o.kim)
        for b in B: o.bildir('aktarim', K.AY, b, 'Aktarım tamamlandı', f"{sum(r['birim'] == b for r in uygun)} seri eklendi", 'gelen', '')
        return f'{len(uygun)} satır aktarıldı' + (f', {hatali} hatalı satır aktarılmadı' if hatali else '')

    @staticmethod
    def _seri_bildir(o, g, t):
        if K.seri_durum(g, t, o.klasor_of(t), o.bugun) == 'Paketlenebilir': o.bildir('paketlenebilir', K.AY, g['birim'], 'Paketlenebilir belge', f"{t['ad']} {K.aralik(g)}", 'gelen', '', f"seri:{g['id']}:{g['ilk']}:{g['son']}")

    @staticmethod
    def _seri(o, d):
        r = next(iter(o.v.liste('seri', 'id=%s AND NOT kapandi', tam(d, 'seri', 'Seri geçersiz'))), None)
        if not r: raise Missing('Bu seri artık listede değil')
        o.icinde(r['birim'])
        if 'ilk' in d and d['ilk'] != r['ilk']: raise Conflict(ESKIDI)
        return r, o.turler[r['tur']]

    def hazir(self, o, d):
        o.iste('gelen', arsiv=True); g, _ = self._seri(o, d)
        if not g['hazir']: o.v.degis('seri', g['id'], hazir=True); o.iz('Seri', g['id'], K.aralik(g) + ' paketlemeye hazır konumuna alındı', g['birim'])
        return 'Paketlemeye hazır konumuna alındı'

    @staticmethod
    def _acik(o, g, t):
        """Devreden belgelerin ekleneceği açık paketler: numarası bu serinin hemen öncesinde biten, koliye kapanmamış kayıt."""
        L = o.v.liste('paket', "acik AND iptal IS NULL AND asama=0 AND tur=%s AND birim=%s AND on_ek=%s AND son=%s AND (koli IS NULL OR koli IN (SELECT no FROM aidexa_people.arsiv_koli WHERE durum='Açık'))", g['tur'], g['birim'], g['on_ek'], g['ilk'] - 1)
        return [p for p in L if not t['yil_ayri'] or K.yil_son(p) == g['yillar'][0]['y']] if len(L) == (2 if t['nusha'] == 'Asıl + suret' else 1) else []

    def paketle(self, o, d):
        o.iste('gelen', arsiv=True); g, t = self._seri(o, d); mod = sec(d, 'mod', ('yeni', 'acik', 'ekle')); k = o.klasor_of(t); kap = K.kap_belge(t, k); u = K.birim_adet(t); acik = self._acik(o, g, t)
        if mod == 'ekle' and not acik: raise Conflict('Eklenebilecek açık paket yok. Güncel liste getirildi.')
        if mod == 'yeni' and K.seri_durum(g, t, k, o.bugun) == 'Birikiyor': raise Invalid('Bu seri bir paketi doldurmuyor. Beklemeden paketlemek için açık paket oluşturun.')
        yer = acik[0]['kapasite'] - (acik[0]['son'] - acik[0]['ilk'] + 1) if mod == 'ekle' else kap
        son = min(g['son'], g['ilk'] + yer - 1, K.yil_ucu(g, t) if t['yil_ayri'] else g['son'])
        if d.get('son') != son: raise Conflict(ESKIDI)
        yk, ne = None, ''
        if t['nusha'] == 'Koçan seti':
            bek = [min(son, a + u - 1) - a + 1 for a in range(g['ilk'], son + 1, u)]; yk = d.get('yapraklar')
            if not isinstance(yk, list) or len(yk) != len(bek) or any(type(x) is not int or x < 0 for x in yk): raise Invalid('Sayılmamış koçan var')
            if any(x > b for x, b in zip(yk, bek)): raise Invalid('Sayılan yaprak beklenenden fazla olamaz')
            ek = sum(bek) - sum(yk); ac = metin(d, 'neden', 500)
            if ek and o.kural['eksik'] == 'yok': raise Invalid(f'{ek} yaprak eksik. Eksik koçan paketlenemez.')
            if ek and o.kural['eksik'] == 'ack' and not ac: raise Invalid(f'{ek} yaprak eksik. Açıklama yazmadan paketlenemez.')
            if ek: ne = f"{ek} yaprak eksik: {ac or 'açıklama yazılmadı'}"
        ar = f"{g['on_ek']}{K.dort(g['ilk'])}–{g['on_ek']}{K.dort(son)}"; yb = K.yil_kes(g, g['ilk'], son); kapan = K.yil_bitti(g, t, o.bugun) and son >= K.yil_ucu(g, t)
        ek_yazi = (f' · {len(yk)} koçan' + (' · ' + ne if ne else ' · yaprak sayısı tam') if yk is not None else '') + (' · ' + '–'.join(str(q['y']) for q in yb) + ' belgeleri' if len(yb) > 1 else f" · {yb[0]['y']} yılı kapandı" if kapan else '')
        if t['yil_ayri'] and mod != 'ekle':
            for p in o.v.liste('paket', 'acik AND iptal IS NULL AND tur=%s AND birim=%s AND on_ek=%s AND son=%s', g['tur'], g['birim'], g['on_ek'], g['ilk'] - 1):
                if K.yil_son(p) < yb[0]['y']: o.v.degis('paket', p['no'], acik=False); o.piz(p, f'{K.yil_son(p)} yılı bittiği için kapandı')
        if mod == 'ekle':
            for p in acik:
                eski = -(-(p['son'] - p['ilk'] + 1) // u); dolu = son - p['ilk'] + 1 >= p['kapasite'] or kapan
                x = {'son': son, 'yillar': K.yil_ekle(p['yillar'], yb), 'acik': not dolu, 'eksik': '; '.join(q for q in (p['eksik'], ne) if q)[:1000]}
                if yk is not None: x['yapraklar'] = (p['yapraklar'] or [u] * eski) + yk
                o.v.degis('paket', p['no'], **x); o.piz(p, f'{ar} devirle eklendi{ek_yazi}' + (' · kapandı' if dolu else ''))
            ids = [p['no'] for p in acik]; m = f"{' ve '.join(ids)} paketine eklendi" + (', paket tamamlandı ve kapandı' if dolu else '')
        else:
            ids = []; acik_mi = son - g['ilk'] + 1 < kap and not kapan
            for n in ('Asıl', 'Suret') if t['nusha'] == 'Asıl + suret' else (t['nusha'],):
                no = o.yeni_no('klasor' if k else 'paket', g['birim']); ids.append(no)
                p = {'no': no, 'birim': g['birim'], 'tur': g['tur'], 'kaynak': 'Otomatik', 'on_ek': g['on_ek'], 'ilk': g['ilk'], 'son': son, 'nusha': n, 'tarih': o.bugun, 'klasor_ad': k['ad'] if k else '', 'kapasite': kap, 'acik': acik_mi, 'yillar': yb, 'yapraklar': yk, 'eksik': ne}
                o.v.ekle('paket', **p); o.piz(p, f"{ar} {k['ad'] + ' içine kondu' if k else 'paketlendi'} · {n}{ek_yazi}" + (' · açık ' + ('klasör' if k else 'paket') if acik_mi else ''))
            m = ' ve '.join(ids) + ' hazırlandı, etiket üretildi' + ('. Paket açık; devreden belgeler eklenebilir.' if acik_mi else '')
        if son < g['son']: o.v.degis('seri', g['id'], ilk=son + 1, yillar=K.yil_kes(g, son + 1, g['son']), hazir=False)
        else: o.v.degis('seri', g['id'], kapandi=True)
        return m, ids

    def mpaket(self, o, d):
        o.iste('mpaket', arsiv=True); t = o.tur_sec(d); b = o.birim_sec(d)
        ilk, son = gunu(d, 'ilk_tarih', 'İlk tarih geçerli olmalı.'), gunu(d, 'son_tarih', 'Son tarih geçerli olmalı.')
        if son < ilk: raise Invalid('Son tarih ilk tarihten önce olamaz.')
        if son > o.bugun: raise Invalid('Son tarih bugünden sonra olamaz.')
        adet = tam(d, 'adet', 'Belge adedi en az 1 olmalı.', 1, 1_000_000); ac = metin(d, 'aciklama', 200)
        if t['yil_ayri'] and ilk.year != son.year: raise Invalid(f"{t['ad']} için yıllar ayrılıyor: {ilk.year} ve {son.year} belgeleri için ayrı paket oluşturun.")
        x = {}
        if t['seri']:
            on = buyuk(metin(d, 'on_ek', 12, 'Bu tür seri-sıra numaralı: ön ek, ilk ve son numara zorunlu.')); n1, n2 = (tam(d, a, 'Bu tür seri-sıra numaralı: ön ek, ilk ve son numara zorunlu.') for a in ('ilk', 'son'))
            if not re.fullmatch(r'[A-ZÇĞİÖŞÜ]{1,12}', on): raise Invalid('Seri ön eki yalnız harf olabilir')
            if n2 < n1: raise Invalid('Son seri-sıra no ilk numaradan küçük olamaz.')
            c = o.v.cakis(on, t['id'], n1, n2)
            if c: raise Conflict(f"{on}{K.dort(n1)}–{on}{K.dort(n2)} aralığı {c['no'] or 'paketi hazır belgeler'} kaydıyla çakışıyor ({K.aralik(c)}).")
            x = {'on_ek': on, 'ilk': n1, 'son': n2}
        k = o.tanim(o.klasorler, d, 'klasor', 'Klasör seçimi geçersiz') if d.get('klasor') is not None else None
        if k and (not k['aktif'] or not k['kapasite']): raise Invalid(f"{k['ad']} için kapasite girilmemiş")
        if k and adet > k['kapasite']: raise Invalid(f"{k['ad']} kapasitesi aşıldı: en çok {bin_(k['kapasite'])} belge sığar.")
        if not k and adet > t['paket'] * K.birim_adet(t): raise Invalid(f"Paket adedi aşıldı: {t['ad']} için bir pakete en çok {bin_(t['paket'] * K.birim_adet(t))} belge girer.")
        ne = ''
        if t['nusha'] == 'Koçan seti' and x:
            bek = x['son'] - x['ilk'] + 1
            if adet > bek: raise Invalid(f'Numara aralığında {bek} yaprak var; {adet} yaprak girilemez.')
            if adet < bek and o.kural['eksik'] == 'yok': raise Invalid(f'Yaprak sayısı eksik: beklenen {bek}, girilen {adet}. Eksik koçan paketlenemez.')
            if adet < bek and o.kural['eksik'] == 'ack' and not ac: raise Invalid(f'Yaprak sayısı eksik: beklenen {bek}, girilen {adet}. Eksiğin nedenini Açıklama alanına yazın.')
            if adet < bek: ne = f"{bek - adet} yaprak eksik: {ac or 'açıklama yazılmadı'}"
        ids = []
        for n in ('Asıl', 'Suret') if t['nusha'] == 'Asıl + suret' else (t['nusha'],):
            no = o.yeni_no('klasor' if k else 'paket', b); ids.append(no)
            p = {'no': no, 'birim': b, 'tur': t['id'], 'kaynak': 'Manuel', 'ilk_tarih': ilk, 'son_tarih': son, 'adet': adet, 'aciklama': ac, 'nusha': n, 'tarih': o.bugun, 'klasor_ad': k['ad'] if k else '', 'eksik': ne, **x}
            o.v.ekle('paket', **p); o.piz(p, f"Manuel {k['ad'] + ' içine kondu' if k else 'paketlendi'} · {n} · {adet} belge")
        return ' ve '.join(ids) + ' oluşturuldu, etiket hazır. Paketler ve klasörler listesinde koliye hazır.', ids

    # ---- koli, sandık, raf
    def koli(self, o, d):
        o.iste('koli', 'olustur', arsiv=True); t, b = o.tur_sec(d), o.birim_sec(d); no = o.yeni_no('koli', b)
        o.v.ekle('koli', no=no, birim=b, tur=t['id'], durum='Açık', tarih=o.bugun); o.iz('Koli', no, 'Koli tanımlandı · ' + t['ad'], b); return no + ' tanımlandı. Paket etiketlerini okutun.', [no]

    def sandik(self, o, d):
        o.iste('sandik', 'olustur', arsiv=True); b = o.birim_sec(d); ids = []; n = None
        if d.get('numara') is not None:
            n = tam(d, 'numara', 'Sandık numarası yazın', 1, 99_999_999); no = K.numara(o.nos['sandik'], n, o.birimler[b]['kod'], o.bugun.year)
            if o.v.no_var(no): raise Conflict(no + ' zaten tanımlı')
        for _ in range(1 if n else tam(d, 'adet', 'Adet 1 ile 50 arasında olmalı', 1, 50)):
            ids.append(no if n else o.yeni_no('sandik', b)); o.v.ekle('sandik', no=ids[-1], birim=b, tarih=o.bugun)
        for no in ids: o.iz('Arşiv sandığı', no, 'Sandık tanımlandı', b)
        return (ids[0] if len(ids) == 1 else f'{ids[0]} – {ids[-1]} ({len(ids)} sandık)') + ' tanımlandı, etiket hazır', ids

    def yerlestir(self, o, d):
        """Okutulan kayıtları koliye, sandığa ya da rafa koyar. Biri uymazsa hiçbiri yazılmaz."""
        tip = sec(d, 'hedef_tur', ('koli', 'sandik', 'raf')); o.iste(tip, 'olustur', arsiv=True); ic = {'koli': 'paket', 'sandik': 'koli', 'raf': 'sandik'}[tip]
        h = o.kayit(tip, d.get('hedef')); L = nolar(d, 'kodlar', bos=True)
        if tip == 'koli' and h['durum'] != 'Açık': raise Conflict(h['no'] + ' tamamlanmış koli, paket eklenemez')
        if not L and tip != 'koli': raise Invalid('Okutulan kayıt yok')
        dolu = len(o.v.liste(ic, tip + '=%s AND iptal IS NULL', h['no'])); kap = {'koli': o.turler[h['tur']]['koli'] if tip == 'koli' else 0, 'sandik': o.donem['sandik'], 'raf': 0}[tip]
        for no in L:
            x = o.kayit(ic, no); eski = x[tip]
            if x['birim'] != h['birim']: raise Invalid(f"{no} {o.bad(x['birim'])} birimine, {h['no']} {o.bad(h['birim'])} birimine ait")
            if eski == h['no']: raise Conflict(f'{no} zaten {eski} içinde')
            if tip == 'koli':
                if x['tur'] != h['tur']: raise Invalid(f"{no} {o.turler[x['tur']]['ad']}; koli {o.turler[h['tur']]['ad']} için tanımlı")
                if x['asama']: raise Conflict(f"{no} {'arşivlenmiş' if o.bitti(x) else 'arşiv onayında'}; başka koliye taşınamaz")
                if x['imha_tarih']: raise Conflict(f'{no} imha edilmiş')
                if eski and o.kayit('koli', eski)['durum'] != 'Açık': raise Conflict(f'{no} tamamlanmış {eski} kolisinde; taşınamaz')
            if tip == 'sandik' and x['durum'] != 'Tamamlandı': raise Invalid(no + ' tamamlanmamış koli, önce koliyi tamamlayın')
            dolu += 1
            if kap and dolu > kap: raise Invalid(f"{h['no']} dolu: " + (f'bu türde koliye en çok {kap} paket veya klasör girer' if tip == 'koli' else f'sandığa en çok {kap} koli girer'))
            o.v.degis(ic, no, **{tip: h['no']}); m = f"{eski} içinden {h['no']} içine taşındı" if eski else f"{h['no']} içine kondu"
            o.piz(x, m) if ic == 'paket' else o.iz(AD[ic], no, m, x['birim'])
            o.iz(AD[tip], h['no'], f'{no} eklendi', h['birim'])
            if eski: o.iz(AD[tip], eski, f"{no} {h['no']} içine taşındı", h['birim'])
        if tip == 'koli' and d.get('tamamla') is not False:
            P = o.icerik(h['no'])
            if not P: raise Invalid('Kolide paket yok')
            o.v.degis('koli', h['no'], durum='Tamamlandı'); o.iz('Koli', h['no'], 'Koli tamamlandı · ' + o.ozet(P), h['birim']); return f"{h['no']} tamamlandı: {o.ozet(P)} · 4 etiket ve içerik listesi hazır", [h['no']]
        return f"{h['no']}: {len(L)} " + {'koli': 'paket eklendi', 'sandik': 'koli eklendi, sandık listesi hazır', 'raf': 'sandık rafa yerleştirildi'}[tip], [h['no']]

    def paket_cikar(self, o, d):
        o.iste('koli', 'paket', 'olustur', arsiv=True); p = o.kayit('paket', d.get('no')); n = metin(d, 'neden', 500); n = ': ' + n if n else ''
        if not p['koli']: raise Conflict(p['no'] + ' zaten bir kolide değil')
        if p['asama']: raise Conflict(p['no'] + (' arşivlenmiş' if o.bitti(p) else ' onay sırasında') + '; koliden çıkarılamaz')
        if o.kayit('koli', p['koli'])['durum'] != 'Açık': raise Conflict('Önce koliyi yeniden açın')
        o.v.degis('paket', p['no'], koli=None); o.piz(p, p['koli'] + ' içinden çıkarıldı' + n); o.iz('Koli', p['koli'], p['no'] + ' çıkarıldı' + n, p['birim']); return p['no'] + ' koliden çıkarıldı'

    def koli_ac(self, o, d):
        o.iste('koli', 'olustur', arsiv=True); h = o.kayit('koli', d.get('no')); n = metin(d, 'neden', 500, 'Gerekçe zorunlu.'); z = o.kural['koli']; P = o.icerik(h['no'])
        if h['durum'] == 'Açık': raise Conflict(h['no'] + ' zaten açık')
        son, sure = [p for p in P if o.bitti(p)], [p for p in P if p['asama'] and not o.bitti(p)]
        if son and z != 'hep': raise Conflict(f"{h['no']} içinde arşivlenmiş paket var ({son[0]['no']}); koli yeniden açılamaz")
        if sure and z == 'yok': raise Conflict(sure[0]['no'] + ' onay sırasında; önce onaydan geri çekin')
        for p in sure: o.v.degis('paket', p['no'], asama=0, onaylar=[]); o.piz(p, h['no'] + ' yeniden açıldığı için onaydan çekildi')
        o.v.degis('koli', h['no'], durum='Açık'); o.iz('Koli', h['no'], 'Yeniden açıldı: ' + n, h['birim']); return h['no'] + ' yeniden açıldı'

    def iptal(self, o, d):
        tip = sec(d, 'kayit_turu', AD); o.iste(tip, 'olustur', arsiv=True); x = o.kayit(tip, d.get('no')); n = metin(d, 'neden', 500, 'Gerekçe zorunlu.'); L = [x]
        if tip == 'paket':
            if x['on_ek'] is not None: L += o.v.liste('paket', 'iptal IS NULL AND no<>%s AND on_ek=%s AND ilk=%s AND son=%s AND nusha<>%s AND kaynak=%s AND tur=%s', x['no'], x['on_ek'], x['ilk'], x['son'], x['nusha'], x['kaynak'], x['tur'])
            for p in L:
                if p['imha_tarih']: raise Conflict(p['no'] + ' imha edilmiş; iptal edilemez')
                if p['asama']: raise Conflict(p['no'] + (' arşivlenmiş' if o.bitti(p) else ' onay sırasında') + '; iptal edilemez')
                if p['koli'] and o.kayit('koli', p['koli'])['durum'] != 'Açık': raise Conflict(f"{p['no']} tamamlanmış {p['koli']} kolisinde; önce koliyi yeniden açın")
        else:
            s = len(o.v.liste({'koli': 'paket', 'sandik': 'koli', 'raf': 'sandik'}[tip], tip + '=%s AND iptal IS NULL', x['no']))
            if s: raise Conflict(f"{x['no']} boş değil; içindeki {s} kaydı önce çıkarın")
        for y in L:
            o.v.degis(tip, y['no'], iptal={'tarih': iso(o.bugun), 'neden': n, 'kim': o.kim}, **({'koli': None} if tip == 'paket' else {'sandik': None} if tip == 'koli' else {'raf': None} if tip == 'sandik' else {}))
            o.piz(y, 'Kayıt iptal edildi: ' + n) if tip == 'paket' else o.iz(AD[tip], y['no'], 'Kayıt iptal edildi: ' + n, y['birim'])
        ad = ' ve '.join(y['no'] for y in L)
        if tip == 'paket' and x['kaynak'] == 'Otomatik':
            g = o.v.ekle('seri', birim=x['birim'], tur=x['tur'], on_ek=x['on_ek'], ilk=x['ilk'], son=x['son'], tarih=o.bugun, yillar=x['yillar']); o.iz('Seri', g, ad + ' iptali ile listeye döndü', x['birim'])
        return ad + ' iptal edildi'

    # ---- arşiv onayı
    @staticmethod
    def _onaya_hazir(o, p): k = p['koli'] and o.kayit('koli', p['koli']); return bool(k and k['durum'] == 'Tamamlandı' and k['sandik'])

    def onaya(self, o, d):
        o.iste('onay', arsiv=True); L = [o.kayit('paket', no) for no in nolar(d, 'kayitlar')]
        for p in L:
            if p['asama'] or p['imha_tarih']: raise Conflict(p['no'] + ' zaten onaya gönderilmiş')
            if not self._onaya_hazir(o, p): raise Conflict(p['no'] + ': önce koli tamamlanmalı ve sandığa alınmalı')
            g = p['geri'] or {}; s = g.get('adim', 1) if 1 < g.get('adim', 1) <= K.adim_sayisi(o.tip(p['birim'])) else 1; p.update(asama=s, onaylar=g.get('onaylar', []) if s > 1 else [], geri=None, acik=False)
            o.v.degis('paket', p['no'], asama=s, onaylar=p['onaylar'], geri=None, acik=False); n = o.adim(p)
            o.piz(p, f'Arşiv onayına yeniden gönderildi · onay {n} adımından sürer' if s > 1 else 'Arşiv onayına gönderildi')
            o.bildir('onaya_gonderildi', n, p['birim'], 'Arşiv onayı bekliyor: ' + p['no'], o.turler[p['tur']]['ad'], 'onay', p['no'])
        return f"{L[0]['no']} onaya gönderildi · Bildirim: {o.adim(L[0])}" if len(L) == 1 else f'{len(L)} kayıt onaya gönderildi'

    @staticmethod
    def _adimlar(o, d, tablo):
        """[{no, asama}] → sırası ekranda görülenle aynı kayıtlar."""
        out = []
        for x in dizi(d, 'kayitlar'):
            if not isinstance(x, dict): raise Invalid('Kayıt geçersiz')
            r = o.kayit(tablo, x.get('no'))
            if x.get('asama') != r['asama']: raise Conflict(ESKIDI)
            out.append(r)
        if len({r['no'] for r in out}) != len(out): raise Invalid('Bir kayıt iki kez yazılmış')
        return out

    def onay(self, o, d):
        L = self._adimlar(o, d, 'paket')
        for p in L:
            n = o.adim(p)
            if not o.onaylar(p): raise Forbidden(f"{p['no']}: onay sırası {n or 'bitti'}")
            kk = o.adim_kim(n, p['birim']); p['asama'] += 1; o.v.degis('paket', p['no'], asama=p['asama'], onaylar=p['onaylar'] + [{'kim': kk, 'kisi': o.sub, 'tarih': iso(o.bugun)}]); son = o.bitti(p)
            o.piz(p, f'{n} son onayı verildi · arşivlendi' if son else f'{n} onayı verildi', kk)
            if son: o.bildir('son_onay', K.AY, p['birim'], 'Arşivlendi: ' + p['no'], n + ' son onayı verdi', 'onay', p['no'])
            else: o.bildir('onay_adimi', o.adim(p), p['birim'], 'Arşiv onayı bekliyor: ' + p['no'], n + ' onayı verildi', 'onay', p['no'])
        p = L[0]
        return (f"{p['no']} onaylandı ve arşivlendi" if o.bitti(p) else f"{p['no']} {n} onayı tamam · Bildirim: {o.adim(p)}") if len(L) == 1 else f'{len(L)} kayıt onaylandı'

    def geri(self, o, d):
        p = o.kayit('paket', d.get('no')); n = o.adim(p); ac = metin(d, 'neden', 500, 'Açıklama zorunlu.')
        if d.get('asama') != p['asama']: raise Conflict(ESKIDI)
        if not o.onaylar(p): raise Forbidden(YETKI_YOK)
        kk = o.adim_kim(n, p['birim']); g = {'kim': kk, 'neden': ac, 'tarih': iso(o.bugun)}
        if o.kural['geri'] == 'kal': g |= {'adim': p['asama'], 'onaylar': p['onaylar']}
        o.v.degis('paket', p['no'], asama=0, onaylar=[], geri=g); o.piz(p, 'Onaydan geri gönderildi: ' + ac, kk); o.bildir('geri_gonderildi', K.AY, p['birim'], 'Geri gönderildi: ' + p['no'], ac, 'onay', p['no'])
        return p['no'] + ' geri gönderildi · Bildirim: Arşiv Yöneticisi'

    def onay_cek(self, o, d):
        o.iste('onay', arsiv=True); p = o.kayit('paket', d.get('no')); n = metin(d, 'neden', 500, 'Gerekçe zorunlu.')
        if not p['asama'] or o.bitti(p): raise Conflict(p['no'] + ' onay sırasında değil')
        o.v.degis('paket', p['no'], asama=0, onaylar=[]); o.piz(p, 'Onaydan geri çekildi: ' + n); return p['no'] + ' onaydan geri çekildi'

    # ---- belge talebi
    @staticmethod
    def _suren(o, paket, belge=None): return o.v.liste('talep', 'paket=%s AND ret IS NULL AND cekildi IS NULL AND iade IS NULL' + (' AND belge=%s' if belge else ''), paket, *((belge,) if belge else ()))

    def talep_ac(self, o, d):
        o.iste('a-talep'); b = o.birim_sec(d); tip = o.tip(b); r = o.r
        sahipler = [K.SORUMLU] if o.rol == 'birimsor' else [r['ad']] if r['ap'] and r['ap'] != '*' else [K.SORUMLU, *K.SAHIP[tip]]
        sah = sec(d, 'sahip', sahipler, 'Talep sahibi geçersiz'); t = o.tanim(o.turler, d, 'belge_turu', 'Belge türü seçin'); nus = sec(d, 'nusha', ('Asıl', 'Suret') if t['nusha'] == 'Asıl + suret' else (t['nusha'],), 'Nüsha seçin')
        ham = metin(d, 'belge', 40, 'Belge numarası veya tarihi zorunlu.'); m = re.fullmatch(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', ham); dm = None; no = K.belge_no(ham)
        if m:
            try: dm = day(f'{m[3]}-{int(m[2]):02}-{int(m[1]):02}')
            except (Invalid, ValueError): raise Invalid('Belge tarihi geçersiz.') from None
            L = o.v.liste('paket', 'iptal IS NULL AND tur=%s AND ilk_tarih<=%s AND son_tarih>=%s', t['id'], dm, dm); L = [p for p in L if p['birim'] == b] or L
        else: L = o.v.liste('paket', 'iptal IS NULL AND on_ek=%s AND ilk<=%s AND son>=%s' + ('' if no[0] else ' AND tur=%s'), no[0], no[1], no[1], *(() if no[0] else (t['id'],))) if no else []
        p = next((x for x in L if x['nusha'] == nus), None) or next(iter(L), None)
        if not p: raise Invalid('Bu belge arşivde bulunamadı.')
        if p['imha_tarih']: raise Invalid(f"Bu belge {p['imha']} ile {K.gun(p['imha_tarih'])} tarihinde imha edildi.")
        if p['imha']: raise Conflict(f"Bu belgenin paketi imha listesinde ({p['imha']}); talep edilemez.")
        if p['tur'] != t['id']: raise Invalid(f"Bu numara {o.turler[p['tur']]['ad']} türünde; seçilen tür farklı.")
        if sah == K.SORUMLU and p['birim'] != b: raise Invalid('Bu belge biriminize ait değil; yalnız belgeyi kullanan birim talep edebilir.')
        if not o.bitti(p): raise Conflict(f"Bu belge henüz arşivlenmedi (paket {p['no']}); son arşiv onayından sonra talep edilebilir.")
        belge = K.gun(dm) if dm else no[0] + K.dort(no[1]); v = None if dm else next(iter(self._suren(o, p['no'], belge)), None)
        if v: raise Conflict(f"Bu belge şu anda dışarıda: {v['no']} ile {v['teslim']['alan']} teslim aldı, planlanan iade {K.gun(v['iade_plan'])}." if v['teslim'] else f"Bu belge için süren bir talep var: {v['no']} ({K.talep_durum(v, o.tip(v['birim']), o.bugun)}).")
        plan = gunu(d, 'iade_plan', 'Planlanan iade tarihi GG.AA.YYYY biçiminde olmalı.')
        if plan < o.bugun: raise Invalid('İade tarihi bugünden önce olamaz.')
        ne = metin(d, 'neden', 1000, 'Talep nedeni zorunlu.'); ident = self._talep_no(o, b)
        x = {'no': ident, 'birim': b, 'tur': t['id'], 'belge': belge, 'paket': p['no'], 'nusha': p['nusha'], 'neden': ne, 'tarih': o.bugun, 'iade_plan': plan, 'asama': 0, 'onaylar': [], 'sahip': sah, 'acan_rol': r['ad'], 'acan': o.sub, 'teslim': None, 'ret': None, 'cekildi': None, 'iade': None,
             'kayit': [self._satir_t(o, 'Talep oluşturuldu' + (f' · talep sahibi: {o.rol_ad(sah, b)}' if sah != r['ad'] else ''))]}
        s = o.talep_sira(x); i = next((i for i, a in enumerate(s) if a == sah or sah == 'Şube Müdürü' and a == 'İdari İşler Müdürü' and tip == K.SUBE), -1)
        if sah == r['ad'] and i >= 0 and not o.odunc: x['asama'] = i + 1; x['onaylar'] = [{'i': j, 'kim': o.kim, 'kisi': o.sub, 'tarih': iso(o.bugun)} for j in range(i + 1)]; x['kayit'].append(self._satir_t(o, 'Onaylandı: talebi üst amir kendisi açtı, kaydı onay yerine geçer'))
        o.v.ekle('talep', **x); o.iz('Talep', ident, f"{t['ad']} {belge} için talep açıldı", b); n = o.talep_adim(x)
        if n: o.bildir('talep_acildi', n, b, 'Talep onayı bekliyor: ' + ident, f"{t['ad']} · {belge}", 'talep', ident)
        else: self._teslime_hazir(o, x)
        return f"{ident} oluşturuldu · " + (f'Bildirim: {n}' if n else 'Onay tamam, teslime hazır'), [ident]

    @staticmethod
    def _satir_t(o, yazi, kim=None): return {'t': K.gun(o.bugun), 'o': yazi, 'k': kim or o.kim}

    @staticmethod
    def _talep_no(o, b):
        t = o.nos['talep']; k, a = ['true'], []
        if t['birim']: k.append('birim=%s'); a.append(b)
        if t['yil'] and t['sifirla']: k.append('extract(year FROM tarih)=%s'); a.append(o.bugun.year)
        n = t['bas'] + o.v.bir('SELECT count(*) AS n FROM aidexa_people.arsiv_talep WHERE ' + ' AND '.join(k), *a)['n']
        while True:
            no = K.numara(t, n, o.birimler[b]['kod'], o.bugun.year)
            if not o.v.bir('SELECT 1 AS v FROM aidexa_people.arsiv_talep WHERE no=%s', no): return no
            n += 1

    @staticmethod
    def _teslime_hazir(o, t):
        y = f"{o.turler[t['tur']]['ad']} · {t['belge']}"; o.bildir('talep_son', K.AY, t['birim'], 'Teslime hazır: ' + t['no'], y, 'talep', t['no'])
        if t['sahip'] != K.AY: o.bildir('talep_son', t['sahip'], t['birim'], 'Talep onaylandı: ' + t['no'], y, 'talep', t['no'])

    def _talep_yaz(self, o, t, yazi, kim=None, **x): o.v.degis('talep', t['no'], kayit=t['kayit'] + [self._satir_t(o, yazi, kim)], **x); o.iz('Talep', t['no'], yazi, t['birim'], kim)
    @staticmethod
    def _talebi(o, t): return o.yetkili('a-talep') and (o.r['w'] or t['sahip'] == o.r['ad'] or t['acan_rol'] == o.r['ad'] or t['acan'] == o.sub)

    def talep_onay(self, o, d):
        L = self._adimlar(o, d, 'talep')
        for t in L:
            n = o.talep_adim(t)
            if not o.talep_onaylar(t): raise Forbidden(f"{t['no']}: onay sırası {n or 'bitti'}")
            kk = o.adim_kim(n, t['birim']); im = t['onaylar'] + [{'i': t['asama'], 'kim': kk, 'kisi': o.sub, 'tarih': iso(o.bugun)}]; t['asama'] += 1; s = o.talep_adim(t)
            self._talep_yaz(o, t, 'Onaylandı' if s else 'Son onay verildi', kk, asama=t['asama'], onaylar=im)
            if s: o.bildir('talep_adimi', s, t['birim'], 'Talep onayı bekliyor: ' + t['no'], n + ' onayı verildi', 'talep', t['no'])
            else: self._teslime_hazir(o, t)
        return (f"{t['no']} onaylandı · Bildirim: {s}" if s else f"{t['no']} onaylandı. Arşiv Yöneticisi belgeyi teslim edebilir.") if len(L) == 1 else f'{len(L)} talep onaylandı'

    def talep_ret(self, o, d):
        t = o.kayit('talep', d.get('no')); ac = metin(d, 'neden', 500, 'Ret açıklaması zorunlu.')
        if d.get('asama') != t['asama']: raise Conflict(ESKIDI)
        if not o.talep_onaylar(t): raise Forbidden(YETKI_YOK)
        kk = o.adim_kim(o.talep_adim(t), t['birim']); self._talep_yaz(o, t, 'Reddedildi: ' + ac, kk, ret={'adim': kk, 'neden': ac, 'tarih': iso(o.bugun)}); o.bildir('talep_ret', t['sahip'], t['birim'], 'Talep reddedildi: ' + t['no'], ac, 'talep', t['no'])
        return f"{t['no']} reddedildi. Arşivden belge verilmez. Bildirim: talep eden ({t['sahip']})"

    def talep_teslim(self, o, d):
        t = o.kayit('talep', d.get('no')); rol = sec(d, 'alan', ('İlgili Birim Müdürü', K.SORUMLU), 'Teslim alanı seçin')
        o.iste('a-arsiv', arsiv=True)
        if not K.talep_bitti(t, o.tip(t['birim'])) or t['teslim']: raise Conflict(t['no'] + ' teslime hazır değil')
        p = o.kayit('paket', t['paket'], False); ad = o.rol_ad(rol, t['birim'])
        if p['imha_tarih']: raise Conflict('Bu belgenin paketi imha edilmiş')
        self._talep_yaz(o, t, f'Belge teslim edildi · teslim eden: {o.kim}', ad + ' teslim aldı', teslim={'alan': ad, 'rol': rol, 'tarih': iso(o.bugun), 'eden': o.kim}); o.piz(p, f"{t['belge']} teslim edildi · {t['no']} · {ad}"); o.bildir('teslim', t['sahip'], t['birim'], 'Belge teslim edildi: ' + t['no'], f"{t['belge']} · {ad}", 'talep', t['no'])
        return 'Teslim kaydedildi, tutanak hazır', [t['no']]

    def talep_iade(self, o, d):
        o.iste('a-arsiv', arsiv=True); t = o.kayit('talep', d.get('no')); dr = sec(d, 'durum', ('Tam', 'Eksik', 'Hasarlı')); ac = '' if dr == 'Tam' else metin(d, 'aciklama', 500, 'Eksik veya hasar açıklaması zorunlu.')
        if not t['teslim'] or t['iade']: raise Conflict(t['no'] + ' dışarıda değil')
        ek = ': ' + ac if ac else ''; self._talep_yaz(o, t, f'Belge iade alındı · {dr}{ek}', iade=o.bugun, iade_durum=dr, iade_not=ac, uzatma=None); o.piz(o.kayit('paket', t['paket'], False), f"{t['belge']} iade alındı · {t['no']} · {dr}{ek}")
        if ac: o.bildir('talep_son', o.talep_sira(t)[-1], t['birim'], f"{dr} iade: {t['no']}", f"{t['belge']} · {ac}", 'talep', t['no'])
        return t['no'] + (' iade alındı, belge arşive döndü' if dr == 'Tam' else f' {dr.lower()} iade olarak kaydedildi')

    def talep_cek(self, o, d):
        t = o.kayit('talep', d.get('no')); ac = metin(d, 'neden', 500)
        if not self._talebi(o, t): raise Forbidden(YETKI_YOK)
        if t['ret'] or t['cekildi'] or t['teslim']: raise Conflict(t['no'] + ' geri çekilemez')
        self._talep_yaz(o, t, 'Talep geri çekildi' + (': ' + ac if ac else ''), cekildi={'tarih': iso(o.bugun), 'neden': ac}); return t['no'] + ' geri çekildi'

    def talep_uzat(self, o, d):
        t = o.kayit('talep', d.get('no')); yeni = gunu(d, 'tarih', 'Yeni iade tarihi GG.AA.YYYY biçiminde olmalı.'); ac = metin(d, 'neden', 500, 'Gerekçe zorunlu.'); z = o.kural['uz']
        if not self._talebi(o, t): raise Forbidden(YETKI_YOK)
        if not t['teslim'] or t['iade'] or t['uzatma']: raise Conflict(t['no'] + ' için uzatma istenemez')
        if yeni <= t['iade_plan'] or yeni < o.bugun: raise Invalid('Yeni tarih, planlanan iade tarihinden ve bugünden sonra olmalı.')
        u = {'tarih': iso(yeni), 'neden': ac, 'kim': o.kim, 'rol': o.r['ad'], 'kural': z}; self._talep_yaz(o, t, f'İade süresi uzatma istendi: {K.gun(yeni)} · {ac}', uzatma=u)
        if z == 'yok' or o.uzatir(t, z): return self._uzat(o, o.kayit('talep', t['no']))
        n = o.uzatma_adim(t, z); o.bildir('uzatma', n, t['birim'], 'Süre uzatma isteği: ' + t['no'], f"{t['belge']} · {K.gun(yeni)}", 'talep', t['no']); return 'İstek gönderildi · Bildirim: ' + n

    def _uzat(self, o, t):
        u = t['uzatma']; yeni = day(u['tarih']); self._talep_yaz(o, t, 'İade süresi uzatıldı: ' + K.gun(yeni), iade_plan=yeni, uzatma=None)
        if u['rol'] != o.r['ad']: o.bildir('uzatma', u['rol'], t['birim'], 'İade süresi uzatıldı: ' + t['no'], 'Yeni tarih ' + K.gun(yeni), 'talep', t['no'])
        return f"{t['no']} yeni iade tarihi {K.gun(yeni)}"

    def talep_uzat_karar(self, o, d):
        t = o.kayit('talep', d.get('no')); u = t['uzatma']
        if not u or t['iade']: raise Conflict(ESKIDI)
        if not o.uzatir(t, u['kural']): raise Forbidden(YETKI_YOK)
        if evet(d, 'onay'): return self._uzat(o, t)
        ac = metin(d, 'neden', 500, 'Açıklama zorunlu.'); self._talep_yaz(o, t, 'Süre uzatma reddedildi: ' + ac, uzatma=None); o.bildir('uzatma', u['rol'], t['birim'], 'Süre uzatma reddedildi: ' + t['no'], ac, 'talep', t['no']); return t['no'] + ' iade tarihi değişmedi'

    # ---- raf sayımı
    def sayim(self, o, d):
        o.iste('sayim', arsiv=True); r = o.kayit('raf', d.get('raf')); ok = nolar(d, 'okunan', bos=True); bek = [s['no'] for s in o.v.liste('sandik', 'raf=%s AND iptal IS NULL', r['no'])]
        if d.get('beklenen') != len(bek): raise Conflict('Raftaki sandıklar bu sırada değişti. Sayımı yeniden başlatın.')
        eksik, fazla = [x for x in bek if x not in ok], [x for x in ok if x not in bek]; no = o.sira_no('sayim', 'SY')
        o.v.ekle('sayim', no=no, raf=r['no'], birim=r['birim'], tarih=o.bugun, kim=o.kim, beklenen=bek, eksik=eksik, fazla=fazla); o.iz('Raf', r['no'], f'Sayım {no}: {len(bek)} beklenen, {len(eksik)} eksik, {len(fazla)} fazla', r['birim'])
        for e in eksik: o.iz('Arşiv sandığı', e, f"Sayım {no}: {r['no']} rafında bulunamadı", r['birim'])
        return f'{no} kaydedildi: {len(eksik)} eksik, {len(fazla)} fazla', [no]

    def sayim_tasi(self, o, d):
        o.iste('sayim', arsiv=True); s, r = o.kayit('sandik', d.get('sandik')), o.kayit('raf', d.get('raf'))
        if s['birim'] != r['birim']: raise Invalid(f"{s['no']} {o.bad(s['birim'])} birimine, {r['no']} {o.bad(r['birim'])} birimine ait")
        if s['raf'] == r['no']: raise Conflict(f"{s['no']} zaten {r['no']} rafında")
        o.v.degis('sandik', s['no'], raf=r['no']); o.iz('Arşiv sandığı', s['no'], f"Sayım sonucu {s['raf'] + ' rafından ' if s['raf'] else ''}{r['no']} rafına alındı", s['birim']); o.iz('Raf', r['no'], s['no'] + ' eklendi (sayım)', s['birim']); return f"{s['no']} kaydı {r['no']} rafına alındı"

    # ---- saklama süresi ve imha
    def _imhalik(self, o, p):
        s = o.turler[p['tur']]['saklama']
        if not s or K.yil_son(p) + s >= o.bugun.year or not o.bitti(p): raise Conflict(p['no'] + ' için saklama süresi dolmamış')
        if p['imha']: raise Conflict(f"{p['no']} zaten {p['imha']} listesinde")
        if self._suren(o, p['no']): raise Conflict(p['no'] + ': süren talep veya dışarıda belge var')

    def imha_ac(self, o, d):
        o.iste('imha', arsiv=True); L = [o.kayit('paket', no) for no in nolar(d, 'kayitlar')]; ids = []
        for p in L: self._imhalik(o, p)
        for b in dict.fromkeys(p['birim'] for p in L):
            no = o.sira_no('imha', 'İM'); x = {'no': no, 'birim': b, 'asama': 1, 'onaylar': [], 'yalniz_son': o.kural['imha'] == 'son', 'tarih': o.bugun, 'kim': o.kim}; o.v.ekle('imha', **x); ids.append(no); P = [p for p in L if p['birim'] == b]
            for p in P: o.v.ekle('imha_paket', imha=no, paket=p['no']); o.v.degis('paket', p['no'], imha=no); o.piz(p, no + ' imha listesine alındı')
            n = o.adim(x); o.iz('İmha', no, f'{o.ozet(P)} için imha listesi onaya gönderildi', b); o.bildir('imha', n, b, 'İmha onayı bekliyor: ' + no, o.ozet(P), 'imha', no)
        return f"{', '.join(ids)} onaya gönderildi · Bildirim: {n}", ids

    @staticmethod
    def _imhada(o, x): return o.v.liste('paket', 'no IN (SELECT paket FROM aidexa_people.arsiv_imha_paket WHERE imha=%s)', x['no'])

    def imha_onay(self, o, d):
        x = o.kayit('imha', d.get('no')); n = o.adim(x)
        if d.get('asama') != x['asama'] or x['geri'] or x['bitis']: raise Conflict(ESKIDI)
        if not o.onaylar(x): raise Forbidden(YETKI_YOK)
        kk = o.adim_kim(n, x['birim']); x['asama'] += 1; o.v.degis('imha', x['no'], asama=x['asama'], onaylar=x['onaylar'] + [{'kim': kk, 'kisi': o.sub, 'tarih': iso(o.bugun)}]); P = self._imhada(o, x); o.iz('İmha', x['no'], n + ' onayı verildi', x['birim'], kk)
        for p in P: o.piz(p, f"{x['no']} imha onayı: {n}", kk)
        s = o.adim(x); o.bildir('imha', s or K.AY, x['birim'], ('İmha onayı bekliyor: ' if s else 'İmhaya hazır: ') + x['no'], o.ozet(P), 'imha', x['no']); return f"{x['no']} {n} onayı tamam · Bildirim: {s}" if s else x['no'] + ' için tüm onaylar verildi'

    def imha_geri(self, o, d):
        x = o.kayit('imha', d.get('no')); n = o.adim(x); ac = metin(d, 'neden', 500, 'Açıklama zorunlu.')
        if d.get('asama') != x['asama'] or x['geri'] or x['bitis']: raise Conflict(ESKIDI)
        if not o.onaylar(x): raise Forbidden(YETKI_YOK)
        kk = o.adim_kim(n, x['birim']); o.v.degis('imha', x['no'], geri={'kim': kk, 'neden': ac, 'tarih': iso(o.bugun)}); o.iz('İmha', x['no'], 'Geri gönderildi: ' + ac, x['birim'], kk)
        for p in self._imhada(o, x): o.v.degis('paket', p['no'], imha=None); o.piz(p, f"{x['no']} imha listesi geri gönderildi: {ac}", kk)
        o.bildir('imha', K.AY, x['birim'], 'İmha listesi geri gönderildi: ' + x['no'], ac, 'imha', x['no']); return x['no'] + ' geri gönderildi'

    def imha_bitir(self, o, d):
        o.iste('imha', arsiv=True); x = o.kayit('imha', d.get('no')); g = gunu(d, 'tarih', 'İmha tarihi GG.AA.YYYY biçiminde olmalı.'); y, t = metin(d, 'yontem', 200, 'İmha yöntemi zorunlu.'), metin(d, 'taniklar', 300, 'Tanıklar zorunlu.')
        if x['geri'] or x['bitis'] or not o.bitti(x): raise Conflict(x['no'] + ' imhaya hazır değil')
        if g > o.bugun: raise Invalid('İmha tarihi bugünden sonra olamaz.')
        if g < x['tarih']: raise Invalid('İmha tarihi listenin tarihinden önce olamaz.')
        P = self._imhada(o, x); yer = Konum(o)
        for p in P:
            if self._suren(o, p['no']): raise Conflict(p['no'] + ': süren talep veya dışarıda belge var')
            o.c.execute('UPDATE aidexa_people.arsiv_imha_paket SET yer=%s WHERE imha=%s AND paket=%s', (yer.yaz(p)[:500], x['no'], p['no'])); o.v.degis('paket', p['no'], imha_tarih=g); o.piz(p, f"{x['no']} ile imha edildi · {y}")
        o.v.degis('imha', x['no'], bitis=g, yontem=y, taniklar=t); o.iz('İmha', x['no'], f'İmha edildi · {y} · tanıklar: {t}', x['birim']); return x['no'] + ' imha edildi olarak kaydedildi, tutanak hazır', [x['no']]

    # ---- depo, oda, raf
    def depo(self, o, d):
        o.iste('t-depo', 'raf', 'olustur', arsiv=True); i = tam(d, 'id', 'Depo geçersiz', bos=True); L = o.v.liste('depo'); e = next((x for x in L if x['id'] == i), None); b = o.birim_sec(d) if i is None else None
        if i is not None and not e: raise Missing('Depo bulunamadı')
        if e: o.icinde(e['birim'])
        ad, kod, ac = metin(d, 'ad', 120, 'Depo adı zorunlu.'), buyuk(metin(d, 'kod', 20)), metin(d, 'aciklama', 200)
        if any(x['id'] != i and x['ad_anahtar'] == K.sade(ad) for x in L): raise Conflict('Bu adla bir depo zaten tanımlı.')
        if kod and any(x['id'] != i and x['kod'] == kod for x in L): raise Conflict('Bu depo kodu kullanılıyor.')
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'kod': kod, 'aciklama': ac}
        if e: o.v.degis('depo', i, **r); o.iz('Depo', i, 'Depo düzenlendi · ' + ad, e['birim']); return 'Depo kaydedildi'
        i = o.v.ekle('depo', birim=b, **r); oda = metin(d, 'oda', 120) or 'Oda 1'; o.v.ekle('oda', depo=i, ad=oda, ad_anahtar=K.sade(oda)); o.iz('Depo', i, f'Depo tanımlandı · {ad} · {oda}', b); return ad + ' tanımlandı; raf tanımlarken seçilebilir'

    def oda(self, o, d):
        o.iste('t-depo', 'raf', 'olustur', arsiv=True); i = tam(d, 'id', 'Oda geçersiz', bos=True); e = next(iter(o.v.liste('oda', 'id=%s', i)), None) if i is not None else None
        if i is not None and not e: raise Missing('Oda bulunamadı')
        dp = next(iter(o.v.liste('depo', 'id=%s', e['depo'] if e else tam(d, 'depo', 'Depo seçin'))), None)
        if not dp: raise Missing('Depo bulunamadı')
        o.icinde(dp['birim']); ad, kod = metin(d, 'ad', 120, 'Oda adı zorunlu.'), buyuk(metin(d, 'kod', 20)); L = [x for x in o.v.liste('oda', 'depo=%s', dp['id']) if x['id'] != i]
        if any(x['ad_anahtar'] == K.sade(ad) for x in L): raise Conflict('Bu depoda aynı adla oda var.')
        if kod and any(x['kod'] == kod for x in L): raise Conflict('Bu depoda aynı kodla oda var.')
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'kod': kod}
        if e: o.v.degis('oda', i, **r)
        else: i = o.v.ekle('oda', depo=dp['id'], **r)
        o.iz('Oda', i, f"Oda {'düzenlendi' if e else 'tanımlandı'} · {dp['ad']} · {ad}", dp['birim']); return 'Oda kaydedildi'

    def raf(self, o, d):
        o.iste('t-depo', 'raf', 'olustur', arsiv=True); eski = o.kayit('raf', d['eski']) if d.get('eski') is not None else None; ad = metin(d, 'ad', 120); no = metin(d, 'no', 20).upper()
        oda = o.v.bir('SELECT a.id,a.ad,d.ad AS depo,d.birim FROM aidexa_people.arsiv_oda a JOIN aidexa_people.arsiv_depo d ON d.id=a.depo WHERE a.id=%s', eski['oda'] if eski else tam(d, 'oda', 'Bu birim için önce depo ve oda tanımlayın'))
        if not oda: raise Missing('Oda bulunamadı')
        o.icinde(oda['birim']); no = no or (eski['no'] if eski else o.yeni_no('raf', oda['birim']))
        if not re.fullmatch(r'[A-Z0-9][A-Z0-9./-]{0,19}', no) and not (eski and no == eski['no']): raise Invalid('Raf kodu en çok 20 karakter olmalı; harf (A-Z), rakam, tire, nokta ve eğik çizgi kullanılabilir.')
        if not (eski and no == eski['no']) and o.v.no_var(no): raise Conflict(no + ' kodu başka bir kayıtta kullanılmış.')
        if not eski: o.v.ekle('raf', no=no, ad=ad, oda=oda['id'], birim=oda['birim'], tarih=o.bugun); o.iz('Raf', no, f"Raf tanımlandı · {oda['depo']} · {oda['ad']}", oda['birim']); return no + ' tanımlandı, raf etiketi hazır', [no]
        if no != eski['no']:
            if o.v.liste('sandik', 'raf=%s', eski['no']) or o.v.liste('sayim', 'raf=%s', eski['no']): raise Conflict('Bu rafta sandık veya sayım kaydı var; kod değişmez, yalnız ad değişir.')
            o.c.execute('UPDATE aidexa_people.arsiv_raf SET no=%s WHERE no=%s', (no, eski['no'])); o.iz('Raf', no, f"Raf kodu değişti: {eski['no']} → {no}", eski['birim'])
        o.v.degis('raf', no, ad=ad); return f'Raf {no} kaydedildi', [no]

    # ---- belge türü ve klasör
    def tur_ekle(self, o, d):
        o.iste('t-tur', arsiv=True); ad = metin(d, 'ad', 120, 'Belge türü adı zorunlu.'); nus = sec(d, 'nusha', ('Koçan seti', 'Asıl + suret', 'Tek nüsha')); koc = nus == 'Koçan seti'
        if any(t['ad_anahtar'] == K.sade(ad) for t in o.turler.values()): raise Conflict('Bu ad zaten tanımlı.')
        seri = d.get('seri')
        if type(seri) is not bool: raise Invalid('Seri-sıra numaralı mı sorusunu yanıtlayın.')
        kaynak = sec(d, 'kaynak', ('Otomatik', 'Manuel'))
        if kaynak == 'Otomatik' and not seri: raise Invalid('Belge Koçan Yönetimi’nden gelen tür seri-sıra numaralı olmalı.')
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'mudurluk': metin(d, 'mudurluk', 120, 'Müdürlük seçin.'), 'nusha': nus, 'kaynak': kaynak, 'seri': seri, 'yaprak': tam(d, 'yaprak', 'Koçan setinde yaprak sayısı zorunlu.', 1, 1000) if koc else None,
             'paket': tam(d, 'paket', 'Paket adedi zorunlu.', 1, 100000), 'olcu': 'koçan' if koc else sec(d, 'olcu', ('belge', 'sayfa'), 'Koçan birimi yalnız koçan setinde kullanılır.'), 'koli': tam(d, 'koli', 'Koli başına paket zorunlu.', 1, 1000), 'yil_ayri': evet(d, 'yil_ayri'), 'aktif': True}
        i = o.v.ekle('tur', **r); o.iz('Tanım', i, 'Belge türü tanımlandı · ' + ad, None); return ad + ' tanımlandı'

    def tur(self, o, d):
        """Tek alanın değişmesi; eski paketlerin kapasitesi değişmez."""
        t = o.tanim(o.turler, d, 'id', 'Belge türü bulunamadı'); a = sec(d, 'alan', ('paket', 'koli', 'yaprak', 'seri', 'aktif', 'yil_ayri', 'klasor', 'saklama')); o.iste('t-tur', 't-donem', arsiv=True); u = t['yaprak']; x = {'deger': d.get('deger')}
        if a in ('seri', 'aktif', 'yil_ayri'): v = evet(x, 'deger')
        elif a == 'klasor':
            v = None if x['deger'] in (None, 0) else o.tanim(o.klasorler, x, 'deger', 'Klasör bulunamadı')['id']
            k = o.klasorler.get(v)
            if k and k['kapasite'] and u and k['kapasite'] < u: raise Invalid(f"{k['ad']} {bin_(k['kapasite'])} belge alıyor; bir koçan {u} yaprak olduğu için sığmaz")
        elif a == 'saklama': v = tam(x, 'deger', 'Saklama süresi 1 ile 100 yıl arasında olmalı', 1, 100, True)
        else: v = tam(x, 'deger', 'Değer 1 veya daha büyük bir tam sayı olmalı', 1, {'paket': 100000, 'koli': 1000, 'yaprak': 1000}[a])
        if a == 'seri' and not v and t['kaynak'] == 'Otomatik': raise Invalid('Belge Koçan Yönetimi’nden gelen tür seri-sıra numaralı olmalı.')
        if a == 'yaprak':
            if u is None: raise Invalid('Yaprak sayısı yalnız koçan setinde vardır')
            k = o.klasorler.get(t['klasor'])
            if k and k['kapasite'] and k['kapasite'] < v: raise Invalid(f"{k['ad']} {bin_(k['kapasite'])} belge alıyor; koçan bundan büyük olamaz")
            if v != u and o.v.bir('SELECT 1 AS v FROM aidexa_people.arsiv_paket WHERE tur=%s AND iptal IS NULL LIMIT 1', t['id']): raise Conflict('Bu türde paket var; yaprak sayısı değişmez. Farklı koçan için yeni belge türü tanımlayın.')
        if v == t[a]: return 'Değişiklik yok'
        o.v.degis('tur', t['id'], **{a: v}); ad = {'paket': 'paket adedi', 'koli': 'koli kapasitesi', 'yaprak': 'koçan yaprak sayısı', 'seri': 'seri-sıra numarası', 'aktif': 'kullanım', 'yil_ayri': 'yıl ayrımı', 'klasor': 'klasör', 'saklama': 'saklama süresi'}[a]
        y = lambda q: 'açık' if q is True else 'kapalı' if q is False else 'yok' if q is None else o.klasorler[q]['ad'] if a == 'klasor' else str(q); o.iz('Tanım', t['id'], f"{t['ad']} · {ad}: {y(t[a])} yerine {y(v)}", None); return f"{t['ad']}: {ad} güncellendi"

    def klasor(self, o, d):
        o.iste('t-tur', arsiv=True); i = tam(d, 'id', 'Klasör geçersiz', bos=True); ad = metin(d, 'ad', 80, 'Klasör adı zorunlu.'); n = tam(d, 'kapasite', 'Belge sayısı 1 veya daha büyük bir tam sayı olmalı.', 1, 100000)
        if i is not None and i not in o.klasorler: raise Missing('Klasör bulunamadı')
        if any(k['id'] != i and k['ad_anahtar'] == K.sade(ad) for k in o.klasorler.values()): raise Conflict('Bu adla bir klasör zaten var.')
        c = next((t for t in o.turler.values() if i and t['klasor'] == i and t['yaprak'] and n < t['yaprak']), None)
        if c: raise Invalid(f"{c['ad']} bu klasörü kullanıyor ve bir koçanı {c['yaprak']} yaprak; sayı bundan küçük olamaz.")
        r = {'ad': ad, 'ad_anahtar': K.sade(ad), 'kapasite': n}
        if i: o.v.degis('klasor', i, **r)
        else: i = o.v.ekle('klasor', aktif=True, **r)
        o.iz('Tanım', i, f'Klasör: {ad}, en çok {bin_(n)} belge', None); return f'{ad}: en çok {bin_(n)} belge'

    def klasor_aktif(self, o, d):
        o.iste('t-tur', arsiv=True); k = o.tanim(o.klasorler, d, 'id', 'Klasör bulunamadı'); v = evet(d, 'aktif'); t = next((t for t in o.turler.values() if t['klasor'] == k['id']), None)
        if not v and t: raise Conflict(t['ad'] + ' bu klasörü kullanıyor; önce belge türünde değiştirin')
        o.v.degis('klasor', k['id'], aktif=v); o.iz('Tanım', k['id'], f"Klasör {k['ad']} {'açıldı' if v else 'kapatıldı'}", None); return f"{k['ad']} {'kullanımda' if v else 'kapatıldı'}"

    def eski(self, o, d):
        o.iste('r-birim', 'r-paket', 'entegre', 't-tur', arsiv=True); y = tam(d, 'yil', f'Yıl 1950 ile {o.bugun.year} arasında olmalı.', 1950, o.bugun.year); b, t, n = o.birim_sec(d), o.tanim(o.turler, d, 'belge_turu', 'Belge türü seçin'), tam(d, 'adet', 'Belge adedi en az 1 olmalı.', 1, 100_000_000)
        i = o.v.ekle('eski', yil=y, birim=b, tur=t['id'], adet=n, kim=o.kim); o.iz('Eski arşiv', i, f"{y} yılı için {bin_(n)} {t['ad']} eklendi", b); return f"{y} yılı için {bin_(n)} {t['ad']} eski arşiv kaydı eklendi"

    # ---- ayarlar
    def kural(self, o, d):
        o.iste('t-kural'); k = sec(d, 'kural', K.KURAL); v = sec(d, 'deger', K.KURAL[k]); n = metin(d, 'neden', 500); e = o.kural[k]
        if d.get('eski') != e: raise Conflict(ESKIDI)
        if e == v: return 'Değişiklik yok'
        o.v.ayar_yaz('kural', {**o.kural, k: v}, o.sub); o.c.execute('INSERT INTO aidexa_people.arsiv_kural_gecmis(kural,eski,yeni,neden,kim,kisi) VALUES(%s,%s,%s,%s,%s,%s)', (k, e, v, n, o.kim, o.sub)); return 'Kural değişti'

    def numara(self, o, d):
        o.iste('t-numara', arsiv=True); k = sec(d, 'kayit_turu', K.NUMARA); g = d.get('deger')
        if not isinstance(g, dict): raise Invalid('Numara düzeni geçersiz')
        t = {'pre': buyuk(metin(g, 'pre', 8, 'Ön ek zorunlu.')), 'sep': sec(g, 'sep', ('-', '/', '.', '')), 'yil': evet(g, 'yil'), 'birim': evet(g, 'birim'), 'hane': tam(g, 'hane', 'Hane sayısı 2 ile 8 arasında olmalı', 2, 8), 'bas': tam(g, 'bas', 'Başlangıç numarası 1 veya daha büyük olmalı', 1, 99_999_999)}
        if not re.fullmatch(r'[A-Z0-9ÇĞİÖŞÜ]{1,8}', t['pre']): raise Invalid('Ön ek yalnız harf ve rakamdan oluşabilir')
        if k == 'talep': t['sifirla'] = evet(g, 'sifirla')
        if any(x != k and y['pre'] == t['pre'] for x, y in o.nos.items()): raise Conflict(t['pre'] + ' ön eki başka bir kayıt türünde kullanılıyor')
        o.v.ayar_yaz('numara', {**o.ayar.get('numara', {}), k: t}, o.sub); o.iz('Tanım', 'numara', f"Numara düzeni: {k} · örnek {K.numara(t, t['bas'], 'GM', o.bugun.year)}", None); return 'Numara düzeni kaydedildi; yeni kayıtlarda geçerli'

    def bildirim(self, o, d):
        o.iste('t-bildirim', arsiv=True); k = sec(d, 'olay', K.BILDIRIM); v = evet(d, 'acik')
        if k in K.BILDIRIM_SABIT: raise Invalid('Bu bildirim zorunludur, kapatılamaz')
        o.v.ayar_yaz('bildirim', {**o.ayar.get('bildirim', {}), k: v}, o.sub); o.iz('Tanım', 'bildirim', f"Bildirim {k} {'açıldı' if v else 'kapatıldı'}", None); return 'Bildirim ' + ('açıldı' if v else 'kapatıldı')

    def donem(self, o, d):
        o.iste('t-donem', 't-tur', 't-bildirim', arsiv=True); k = sec(d, 'ad', K.DONEM); v = tam(d, 'deger', 'Değer geçersiz', 1, {'donem': 12, 'sandik': 1000, 'iade': 30}[k])
        if k == 'donem' and v not in (3, 6, 12): raise Invalid('Hatırlatma dönemi 3, 6 veya 12 ay olabilir')
        ad = {'donem': 'Hatırlatma dönemi (ay)', 'sandik': 'Sandık kapasitesi', 'iade': 'İade hatırlatması (gün önce)'}[k]; o.v.ayar_yaz('donem', {**o.donem, k: v}, o.sub); o.iz('Tanım', k, f'{ad}: {o.donem[k]} yerine {v}', None); return ad + ' güncellendi'

    def yetki(self, o, d):
        """degisen: {rol: {ekran: İ|G|-}}; varsayılandan ayrılan hücreler saklanır."""
        o.iste('t-yetki'); g = d.get('degisen')
        if not isinstance(g, dict) or not g: raise Invalid('Değişiklik yok')
        kayit = {r: dict(x) for r, x in o.ayar.get('yetki', {}).items()}; n = 0
        for r, x in g.items():
            if r not in K.ROL or not isinstance(x, dict): raise Invalid('Yetki değişikliği geçersiz')
            for p, v in x.items():
                if p not in K.EKRAN or v not in ('İ', 'G', '-'): raise Invalid('Yetki değişikliği geçersiz')
                if K.yetki_sabit(r, p) or v == 'İ' and p in K.ARSIV_EKRAN and not K.ROL[r]['w']: raise Invalid('Bu yetki kuralla sabittir, değiştirilemez')
                kayit.setdefault(r, {})[p] = v; n += 1; o.iz('Yetki', r + '/' + p, f"{K.ROL[r]['ad']} ({K.DUZEY.get(K.ROL[r]['duzey'], 'her birim')}) · {p}: {o.yetkiler[r][p]} yerine {v}", None)
        o.v.ayar_yaz('yetki', {r: {p: v for p, v in x.items() if v != K.yetki_varsayilan(r, p)} for r, x in kayit.items()}, o.sub); return f'{n} yetki değişikliği kaydedildi'

    def etiket(self, o, d):
        o.iste('t-etiket', arsiv=True); k = sec(d, 'etiket_turu', K.ETIKET); g = d.get('tasarim')
        if g is not None:
            g = tasarim(g)
            if not isinstance(g, dict) or not all(isinstance(g.get(x), (int, float)) and not isinstance(g[x], bool) and 10 <= g[x] <= 400 for x in ('w', 'h')) or not isinstance(g.get('el'), list) or not all(isinstance(x, dict) for x in g['el']): raise Invalid('Etiket tasarımı geçersiz')
        o.v.ayar_yaz('etiket', {**{x: y for x, y in o.ayar.get('etiket', {}).items() if x != k}, **({k: g} if g else {})}, o.sub); o.iz('Tanım', k, 'Etiket tasarımı ' + ('kaydedildi' if g else 'varsayılana döndü'), None); return 'Etiket tasarımı ' + ('kaydedildi' if g else 'varsayılana döndü')

    def form(self, o, d):
        o.iste('t-form', arsiv=True); k = sec(d, 'form', K.FORM); g = tasarim(d.get('tasarim'))
        if not isinstance(g, dict) or g.get('kagit') not in ('A4', 'A5') or len(json.dumps(g)) > 900_000: raise Invalid('Form tasarımı geçersiz')
        from .veri import jsonb
        n = o.v.bir('SELECT COALESCE(max(no),0)+1 AS n FROM aidexa_people.arsiv_form_surum WHERE form=%s', k)['n']; o.c.execute('INSERT INTO aidexa_people.arsiv_form_surum(form,no,tasarim,kim) VALUES(%s,%s,%s,%s)', (k, n, jsonb(g), o.kim)); o.iz('Tanım', k, f'Form tasarımı sürüm {n} kaydedildi', None); return f'Sürüm {n} kaydedildi'

    # ---- kişiler
    def rol(self, o, d):
        o.iste('t-kul'); self._kisi_izni(o); p = o.kisiler.get(d.get('kisi')) if isinstance(d.get('kisi'), str) else None
        if not p: raise Missing('Kişi İnsan Kaynakları kaydında bulunamadı')
        r = d.get('rol') or None
        if r is not None and (not isinstance(r, str) or r not in K.ROL): raise Invalid('Rol geçersiz')
        b = uuid(d['birim']) if d.get('birim') is not None else p['birim']
        if b not in o.birimler: raise Invalid('Birim tanımlarda yok')
        if r and K.ROL[r]['duzey'] == 'G' and b != o.merkez and d.get('birim') is None: b = o.merkez
        if r and K.DUZEY.get(K.ROL[r]['duzey'], o.tip(b)) != o.tip(b):
            if d.get('birim') is None or r != p['rol']: raise Invalid(f"{K.ROL[r]['ad']} rolü {K.DUZEY[K.ROL[r]['duzey']]} içindir; kişinin birimi {o.tip(b)}")
            r = None  # birim değişti, rol yeni birime uymuyor
        v = next((x for x in o.kisiler.values() if r in K.TEKIL and x is not p and x['rol'] == r and x['birim'] == b), None)
        if v and (d.get('birim') is None or r != p['rol']): raise Conflict(f"{o.bad(b)} için {K.ROL[r]['ad']} zaten {v['ad']}; önce onun rolünü kaldırın")
        if v: r = None
        if r in K.TEKIL: o.c.execute('UPDATE aidexa_people.arsiv_rol SET rol=NULL,updated_by=%s,updated_at=clock_timestamp() WHERE birim=%s AND rol=%s AND kisi<>%s', (o.sub, b, r, p['kisi']))  # yalnız işten ayrılmış kişide kalmış rol
        o.v.rol_yaz(p['kisi'], r, b, o.sub); ad = lambda x: K.ROL[x]['ad'] if x else 'Rol yok'; ek = f" · {ad(p['rol'])} rolü kaldırıldı" if p['rol'] and not r and b != p['birim'] else ''
        if b != p['birim']: o.iz('Kullanıcı', p['kisi'], f"{p['ad']}: yetki birimi {o.bad(p['birim'])} yerine {o.bad(b)}{ek}", b)
        if r != p['rol'] and not ek: o.iz('Kullanıcı', p['kisi'], f"{p['ad']}: {ad(p['rol'])} yerine {ad(r)}", b)
        return f"{p['ad']} · {ad(r)} · {o.bad(b)}{ek}"

    @staticmethod
    def _kisi_izni(o):
        if o.rol != 'admin': raise Forbidden('Rolleri yalnız Admin verir')

    def okundu(self, o, d):
        i = tam(d, 'bildirim', 'Bildirim geçersiz', bos=True); o.c.execute('UPDATE aidexa_people.arsiv_bildirim SET okundu_at=clock_timestamp() WHERE kisi=%s AND okundu_at IS NULL' + ('' if i is None else ' AND id=%s'), (o.sub,) if i is None else (o.sub, i)); return ''


class Konum:
    """Paketin arşivdeki yeri: depo › oda › raf › sandık › koli › paket."""
    def __init__(self, o):
        self.koli = {x['no']: x for x in o.v.liste('koli')}; self.sandik = {x['no']: x for x in o.v.liste('sandik')}; self.raf = {x['no']: x for x in o.v.liste('raf')}; self.oda = {x['id']: x for x in o.v.liste('oda')}; self.depo = {x['id']: x for x in o.v.liste('depo')}
    def yaz(self, p):
        k = self.koli.get(p['koli']); s = k and self.sandik.get(k['sandik']); r = s and self.raf.get(s['raf']); kod = lambda x: (x['kod'] + ' · ' if x['kod'] else '') + x['ad']; L = []
        if r: a = self.oda[r['oda']]; L = [kod(self.depo[a['depo']]), kod(a), 'Raf ' + r['no'] + (' · ' + r['ad'] if r['ad'] else '')]
        return ' › '.join([*(L or ['Rafa konmadı']), 'Sandık ' + s['no'] if s else 'Sandığa alınmadı', 'Koli ' + k['no'] if k else 'Koliye alınmadı', ('Klasör ' if p['klasor_ad'] else 'Paket ') + p['no']])


ISLEM = {k: getattr(Islemler(), k) for k in dir(Islemler) if not k.startswith('_')}


class Arsiv:
    def __init__(self, store): self.store = store

    def islem(self, sub, roller, k, d):
        ident, ad = uuid(d.get('islem')), d.get('tur')
        if not isinstance(ad, str) or ad not in ISLEM: raise Invalid('İşlem tanınmıyor')
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k); o.v.kilit()
            once = o.v.once(ident, sub)
            if once and once['ad'] != ad: raise Conflict('İşlem kimliği başka bir işlemde kullanılmış')
            if not once:
                if not o.r: raise Forbidden(ROL_YOK)
                if o.z.red: raise Forbidden(o.z.red)
                if o.z.kaynak: vekaleten.set({'kisiler': o.z.vekaleten(None), 'n': 0})
                o = Oturum(c, self.store, sub, roller, k)  # tanımlar kilit alındıktan sonra yeniden okunur
                o.islem = ident; s = ISLEM[ad](o, d); m, yeni = s if isinstance(s, tuple) else (s, []); once = {'sonuc': {'mesaj': m, 'yeni': yeni}}
                o.v.bitti(ident, sub, ad, once['sonuc'])
                if ad != 'okundu': self.store.audit(c, sub, 'arsiv:' + str(ident), 'arsiv.' + ad)
                o = Oturum(c, self.store, sub, roller, k)
            return {**once['sonuc'], 'durum': durum(o)}

    def oku(self, sub, roller, k):
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k)
            if o.ayar.get('gunluk', {}).get('gun') != iso(o.bugun): o.v.kilit(); gunluk(o)
            return durum(o)

    def denetle(self, sub, roller, k, d):
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k); o.iste('entegre', arsiv=True); return {'hatalar': [h for _, h in Islemler._satirlar(o, d)]}

    def hareket(self, sub, roller, k, a):
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k)
            if not o.r: raise Forbidden(ROL_YOK)
            kayit = a.get('kayit') or None
            if not kayit and not o.yetkili('gecmis', 'r-hrk', 't-durum', duzey='G'): raise Forbidden(YETKI_YOK)
            g = {x: gunu(a, x, 'Tarih geçersiz') if a.get(x) else None for x in ('bas', 'bit')}
            L = o.v.hareketler(o.gorulen, kayit and kayit[:128], (a.get('ara') or '')[:100], g['bas'], g['bit'], 1000)
            return {'satirlar': [{'t': saat(r['at']), 'tur': r['tur'], 'id': r['kayit'], 'o': r['islem'], 'birim': o.bad(r['birim']), 'k': r['kim']} for r in L], 'kesildi': len(L) == 1000}

    def form(self, sub, roller, k, form, no):
        with self.store.tx() as c:
            o = Oturum(c, self.store, sub, roller, k)
            if not o.yetkili('t-form', duzey='G'): raise Forbidden(YETKI_YOK)
            r = o.v.bir('SELECT tasarim FROM aidexa_people.arsiv_form_surum WHERE form=%s AND no=%s', form, no)
            if not r: raise Missing('Sürüm bulunamadı')
            return {'tasarim': r['tasarim']}


def gunluk(o):
    """Günde bir kez, modülü o gün ilk açan kişinin isteğinde: süresi yaklaşan ve geçen iadeler, dönem sonu ve paketlenebilir belgeler."""
    o.islem = 'gunluk'; g = o.bugun
    for t in o.v.liste('talep', 'teslim IS NOT NULL AND iade IS NULL'):
        n = (t['iade_plan'] - g).days; alan = t['teslim'].get('rol', K.SORUMLU); y = f"{t['belge']} · planlanan iade {K.gun(t['iade_plan'])}"
        if n < 0:
            for r in dict.fromkeys((alan, K.AY)): o.bildir('iade_gecikti', r, t['birim'], 'İade gecikti: ' + t['no'], y, 'talep', t['no'], f"gec:{t['no']}:{t['iade_plan']}:{r}")
        elif n <= o.donem['iade']: o.bildir('iade_yaklasti', alan, t['birim'], 'İade tarihi yaklaşıyor: ' + t['no'], y, 'talep', t['no'], f"yakin:{t['no']}:{t['iade_plan']}")
    S = o.v.liste('seri', 'NOT kapandi')
    for s in S: Islemler._seri_bildir(o, s, o.turler[s['tur']])
    d = o.donem['donem']; ay = -(-g.month // d) * d; bu = g.replace(month=ay, day=calendar.monthrange(g.year, ay)[1]); ilk = (g.year * 12 + ay - d) - 1; onceki = bu.replace(year=ilk // 12, month=ilk % 12 + 1, day=calendar.monthrange(ilk // 12, ilk % 12 + 1)[1])
    for s in (onceki, bu):
        if s - timedelta(7) <= g <= s + timedelta(30):
            for b in {x['birim'] for x in S if x['tarih'] <= s}: o.bildir('donem', K.AY, b, 'Dönem sonu: paketlenecek belgeler var', f"{K.gun(s)} dönem sonu · {sum(x['birim'] == b and x['tarih'] <= s for x in S)} seri bekliyor", 'gelen', '', f'donem:{s}:{b}')
    o.v.ayar_yaz('gunluk', {'gun': iso(g)}, 'sistem')


def durum(o):
    """Ekranın bütün verisi; kişi yalnız kendi biriminin kayıtlarını alır. Alan adları ekranın kullandığı kısa adlardır (portal/arsiv/temel.js)."""
    ben = {'kisi': o.sub, 'ad': o.ad, 'rol': o.rol, 'birim': o.bad(o.birim), 'odunc': o.odunc, 'vekil': [{'rolN': K.ROL[a['rol']]['ad'], 'birim': o.bad(o.merkez if K.ROL[a['rol']]['duzey'] == 'G' else a['birim']), 'asil': a['kisi'], 'asilAd': a['ad']} for a in o.vekil]}
    if not o.r: return {'bugun': iso(o.bugun), 'ben': ben, 'neden': ROL_YOK}
    G = o.gorulen; B = (lambda tablo, kosul='', *a: o.v.liste(tablo, kosul, *a)) if G is None else (lambda tablo, kosul='', *a: o.v.liste(tablo, 'birim=ANY(%s)' + (' AND ' + kosul if kosul else ''), G, *a))
    tur = lambda i: o.turler[i]['ad']; yer = Konum(o); im = lambda L: [{'k': x['kim'], 't': K.gun(day(x['tarih'])), **({'i': x['i']} if 'i' in x else {})} for x in L]
    klas = {}
    for x in o.v.hepsi('SELECT imha,paket,yer FROM aidexa_people.arsiv_imha_paket ORDER BY paket'): klas.setdefault(x['imha'], []).append(x)
    def paket(p):
        r = {'id': p['no'], 'tur': tur(p['tur']), 'kaynak': p['kaynak'], 'nusha': p['nusha'], 'koli': p['koli'], 'tarih': iso(p['tarih']), 'birim': o.bad(p['birim']), 'on': p['asama'], 'im': im(p['onaylar']), 'kapAd': p['klasor_ad'], 'kap': p['kapasite'], 'yarim': p['acik'], 'eksikNe': p['eksik'], 'acik': p['aciklama'], 'imha': p['imha'], 'imhaT': iso(p['imha_tarih']), 'gone': bool(p['imha_tarih'])}
        if p['on_ek'] is not None: r |= {'pre': p['on_ek'], 'ilk': p['ilk'], 'son': p['son']}
        if p['yillar']: r['yb'] = p['yillar']
        if p['yapraklar'] is not None: r['yk'] = p['yapraklar']
        if p['geri']: r['red'] = {'k': p['geri']['kim'], 'neden': p['geri']['neden'], 'tarih': p['geri']['tarih'], 'don': p['geri'].get('adim', 1), 'im': im(p['geri'].get('onaylar', []))}
        if p['kaynak'] == 'Manuel':
            r |= {'ilkT': iso(p['ilk_tarih']), 'sonT': iso(p['son_tarih']), 'adetN': p['adet']}
            if p['on_ek'] is not None: r |= {'seriIlk': p['on_ek'] + K.dort(p['ilk']), 'seriSon': p['on_ek'] + K.dort(p['son'])}
        return r
    P = B('paket', 'iptal IS NULL'); pk = {p['no']: p for p in P}; T = B('talep'); dis = {t['paket'] for t in T} - set(pk)
    if dis: pk |= {p['no']: p for p in o.v.liste('paket', 'no=ANY(%s)', list(dis))}
    def talep(t):
        return {'id': t['no'], 'birim': o.bad(t['birim']), 'tur': tur(t['tur']), 'belge': t['belge'], 'paket': t['paket'], 'nusha': t['nusha'], 'konum': yer.yaz(pk[t['paket']]), 'neden': t['neden'], 'tarih': iso(t['tarih']), 'iadePlan': iso(t['iade_plan']), 'on': t['asama'], 'im': im(t['onaylar']), 'sahip': t['sahip'], 'acan': t['acan_rol'], 'acanS': t['acan'],
                'teslim': t['teslim'] and {'alan': t['teslim']['alan'], 'tarih': t['teslim']['tarih']}, 'iade': iso(t['iade']), 'iadeDr': t['iade_durum'], 'iadeAc': t['iade_not'], 'red': t['ret'], 'geri': t['cekildi'], 'uz': t['uzatma'] and {'tarih': t['uzatma']['tarih'], 'neden': t['uzatma']['neden'], 'k': t['uzatma']['kim'], 'r': t['uzatma']['rol'], 'z': t['uzatma']['kural']}, 'log': t['kayit']}
    D = B('depo'); dad = {x['id']: x['ad'] for x in D}; O = [x for x in o.v.liste('oda') if x['depo'] in dad]; oad = {x['id']: x for x in O}
    gor = lambda b: G is None or b in G
    kisiler = [p for p in o.kisiler.values() if gor(p['birim']) or p['rol'] and K.ROL[p['rol']]['duzey'] == 'G'] if o.yetkili('t-kul', duzey='G') else [p for p in o.kisiler.values() if p['rol'] and (gor(p['birim']) or K.ROL[p['rol']]['duzey'] == 'G')]
    vek = {k: p['ad'] for k, p in o.kisiler.items()}
    formlar = o.v.hepsi('SELECT form,no,kim,at FROM aidexa_people.arsiv_form_surum ORDER BY no DESC'); son = o.v.hepsi('SELECT DISTINCT ON(form) form,tasarim FROM aidexa_people.arsiv_form_surum ORDER BY form,no DESC')
    return {'bugun': iso(o.bugun), 'ben': ben, 'neden': o.z.red or '', 'yetki': o.yetkiler, 'kural': o.kural, 'numara': o.nos, 'donem': o.donem, 'bildirimAyar': {k: k in K.BILDIRIM_SABIT or o.ayar.get('bildirim', {}).get(k) is not False for k in K.BILDIRIM}, 'bildirimSabit': sorted(K.BILDIRIM_SABIT), 'etiket': o.ayar.get('etiket', {}),
            'birimler': [{'id': str(b['id']), 'ad': b['ad'], 'tip': b['tip'], 'kod': b['kod']} for b in sorted(o.birimler.values(), key=lambda b: ((K.TEMSILCILIK, K.SUBE, K.MERKEZ).index(b['tip']), b['ad']))],
            'turler': [{'k': t['id'], 'ad': t['ad'], 'mud': t['mudurluk'], 'nusha': t['nusha'], 'ack': t['aciklama'], 'kaynak': t['kaynak'], 'seri': t['seri'], 'yaprak': t['yaprak'], 'paket': t['paket'], 'birim': t['olcu'], 'koli': t['koli'], 'kap': t['klasor'] or 0, 'yil': 'ayri' if t['yil_ayri'] else '', 'sak': t['saklama'], 'on': t['aktif']} for t in o.turler.values()],
            'klasorler': [{'id': k['id'], 'ad': k['ad'], 'n': k['kapasite'], 'on': k['aktif']} for k in o.klasorler.values()],
            'gelen': [{'id': s['id'], 'tur': tur(s['tur']), 'pre': s['on_ek'], 'ilk': s['ilk'], 'son': s['son'], 'birim': o.bad(s['birim']), 'tarih': iso(s['tarih']), 'yb': s['yillar'], 'durum': K.seri_durum(s, o.turler[s['tur']], o.klasor_of(o.turler[s['tur']]), o.bugun)} for s in B('seri', 'NOT kapandi')],
            'paket': [paket(p) for p in P], 'talep': [talep(t) for t in T],
            'koli': [{'id': x['no'], 'tur': tur(x['tur']), 'durum': x['durum'], 'sandik': x['sandik'], 'tarih': iso(x['tarih']), 'birim': o.bad(x['birim'])} for x in B('koli', 'iptal IS NULL')],
            'sandik': [{'id': x['no'], 'raf': x['raf'], 'tarih': iso(x['tarih']), 'birim': o.bad(x['birim'])} for x in B('sandik', 'iptal IS NULL')],
            'depo': [{'id': x['id'], 'ad': x['ad'], 'kod': x['kod'], 'birim': o.bad(x['birim']), 'ack': x['aciklama']} for x in D], 'oda': [{'id': x['id'], 'ad': x['ad'], 'kod': x['kod'], 'depo': dad[x['depo']]} for x in O],
            'raf': [{'id': x['no'], 'ad': x['ad'], 'oda': oad[x['oda']]['ad'], 'depo': dad[oad[x['oda']]['depo']], 'birim': o.bad(x['birim']), 'tarih': iso(x['tarih'])} for x in B('raf', 'iptal IS NULL') if x['oda'] in oad],
            'imha': [{'id': x['no'], 'birim': o.bad(x['birim']), 'pk': [y['paket'] for y in klas.get(x['no'], [])], 'yer': {y['paket']: y['yer'] for y in klas.get(x['no'], [])}, 'on': x['asama'], 'im': im(x['onaylar']), 'kz': 'son' if x['yalniz_son'] else 'sira', 'tarih': iso(x['tarih']), 'k': x['kim'], 'red': x['geri'] and {'k': x['geri']['kim'], 'neden': x['geri']['neden'], 'tarih': x['geri']['tarih']}, 'bitis': iso(x['bitis']), 'yon': x['yontem'], 'tan': x['taniklar']} for x in reversed(B('imha'))],
            'sayim': [{'id': x['no'], 'raf': x['raf'], 'birim': o.bad(x['birim']), 'tarih': iso(x['tarih']), 'k': x['kim'], 'bek': x['beklenen'], 'eksik': x['eksik'], 'fazla': x['fazla'], 'sonuc': 'Fark var' if x['eksik'] or x['fazla'] else 'Fark yok'} for x in reversed(B('sayim'))],
            'aktarim': [{'t': saat(x['at']), 'tip': x['tip'], 'kapsam': o.bad(x['birim']) if x['birim'] else 'Birden çok birim', 'turler': x['turler'], 'n': x['adet'], 'kul': x['kim']} for x in o.v.liste('aktarim', sira='id DESC LIMIT 100') if x['birim'] is None and G is None or x['birim'] is not None and gor(x['birim'])],
            'eski': [{'yil': x['yil'], 'birim': o.bad(x['birim']), 'tur': tur(x['tur']), 'adet': x['adet']} for x in B('eski')],
            'sonNo': {**{x: o.v.son_no(x) for x in ('koli', 'sandik', 'raf')}, 'paket': o.v.son_no('paket', "klasor_ad=''"), 'klasor': o.v.son_no('paket', "klasor_ad<>''")}, 'talepSay': {o.bad(r['birim']) + '|' + str(r['yil']): r['n'] for r in o.v.hepsi('SELECT birim,extract(year FROM tarih)::int AS yil,count(*) AS n FROM aidexa_people.arsiv_talep GROUP BY 1,2')},
            'kisiler': [{'s': p['kisi'], 'ad': p['ad'], 'unvan': p['unvan'], 'ikb': o.bad(p['ik']), 'birim': o.bad(o.merkez if p['rol'] and K.ROL[p['rol']]['duzey'] == 'G' else p['birim']), 'rol': p['rol'] or '', 'durum': 'İzinde' if p['izin'] else 'Çalışıyor', 'izin': p['izin'] and [iso(p['izin']['starts']), iso(p['izin']['ends'])]} for p in kisiler],
            'vekalet': [{'id': f"VK-{i + 1:02}", 'rolN': K.ROL[a['rol']]['ad'], 'birim': o.bad(o.merkez if K.ROL[a['rol']]['duzey'] == 'G' else a['birim']), 'asil': x['asil'], 'asilAd': a['ad'], 'vekil': x['vekil'], 'vekilAd': vek.get(x['vekil'], '—'), 'bas': iso(x['starts']), 'bit': iso(x['ends']), 'ac': VEKALET_NEDEN.get(x['neden'], x['neden'])} for i, x in enumerate(o.vekaletler) for a in (o.kisiler.get(x['asil']),) if a and a['rol'] and (gor(a['birim']) or a['kisi'] == o.sub or x['vekil'] == o.sub)],
            'kuralGecmis': [{'k': x['kural'], 'e': x['eski'], 'y': x['yeni'], 'n': x['neden'], 'kim': x['kim'], 't': saat(x['at'])} for x in o.v.hepsi('SELECT kural,eski,yeni,neden,kim,at FROM aidexa_people.arsiv_kural_gecmis ORDER BY id DESC LIMIT 200')] if o.yetkili('t-kural', duzey='G') else [],
            'form': {x['form']: x['tasarim'] for x in son}, 'formSurum': [{'form': x['form'], 'no': x['no'], 'k': x['kim'], 't': saat(x['at'])} for x in formlar],
            'kutu': [{'id': x['id'], 't': x['baslik'], 's': x['metin'], 'p': x['ekran'], 'kayit': x['kayit'], 'zaman': saat(x['at']), 'ok': x['okundu_at'] is not None} for x in o.v.hepsi('SELECT id,baslik,metin,ekran,kayit,at,okundu_at FROM aidexa_people.arsiv_bildirim WHERE kisi=%s ORDER BY okundu_at IS NOT NULL,id DESC LIMIT 50', o.sub)]}
