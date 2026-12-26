"""EXA-121: Bordro ve Puantaj. Dönem, gün kodları, puantaj onayı, ücret geçmişi, bordro kalemleri ve tahmini bordro.

Hesap prototipteki tahmindir; vergi ve SGK hesabı yapılmaz, sonuç resmî bordro değildir ve bankaya gitmez.
Puantaj izin, tatil ve onaylı fazla mesai kayıtlarından kurulur; kaydı olmayan iş günü 'Çalıştı' sayılır. Haftalık iş günü,
birime atanmış vardiyanın mesai şablonundan gelir; atama yoksa hafta içi beş gündür. Kart cihazı ve konum verisi kullanılmaz. Bordro hazırlanınca kişi satırı dondurulur ve borç taksitleri kesilir; 'yeniden aç' ikisini de geri alır.
"""
import re
from datetime import date, timedelta
from fractions import Fraction
from .borc import kalan, kapat, vadeli
from .domain import Conflict, Invalid, day
from .para import AYLAR, ay_ad, ay_no, dogru, donem_no, donem as donem_kod, govde, kimlik, kucuk, metin, secim, tahmini_net, tam, tutar, yuvarla

HAZIR = 4
RENK = ('C', 'I', 'R', 'M', 'H')
ADLAR = {'kalem': 'Bordro kalemi', 'kod': 'Puantaj kodu', 'kat': 'Katsayı', 'tav': 'Kıdem tavanı', 'donem': 'Dönem'}
BUYUK = str.maketrans({'i': 'İ', 'ı': 'I'})


def buyuk(s): return s.translate(BUYUK).upper()
def gun_ad(t): return '%d %s' % (t.day, AYLAR[t.month - 1])
def tr(t): return '%d %s %d' % (t.day, AYLAR[t.month - 1][:3], t.year)
def saat(dk): return ('%g' % (dk / 60)).replace('.', ',')


# ---------- Dönem
def donemler(d):
    """Dönem satırları, eskiden yeniye; durum: planli | acik | kapali. Açık dönem, bordrosu hazırlanmamış ilk başlamış dönemdir."""
    L = [{'id': r['id'], 'version': r['version'], **r['veri'], 'bas': date.fromisoformat(r['veri']['bas']), 'bit': date.fromisoformat(r['veri']['bit'])} for r in sorted(d.tanimlar('bordro', 'donem'), key=lambda r: r['id'])]
    B = [r for r in L if r['bas'] <= d.bugun]; acik = next((r for r in B if r['adim'] < HAZIR), B[-1] if B else None)
    for r in L: r['ad'] = ay_ad(donem_no(r['id'])); r['durum'] = 'acik' if r is acik else 'kapali' if r['adim'] >= HAZIR else 'planli'
    return L


def acik_donem(d): return next((r for r in donemler(d) if r['durum'] == 'acik'), None)


# ---------- Puantaj
def tanimlar(d, tur): return {r['id']: r['veri'] for r in d.tanimlar('bordro', tur)}


def kadro(d, dn): return [s for s, p in d.kisiler().items() if (p['active'] or p['cikis']) and (not p['giris'] or p['giris'] <= dn['bit']) and (not p['cikis'] or p['cikis'] >= dn['bas'])]


def say(gunler, KOD, KAT):
    """Gün listesinden toplamlar. Süreler dakika; ek = katsayıyla çarpılmış 'Fazla mesai' dışı ve tatil süresi (kesir metni)."""
    o = {'cal': 0, 'iz': 0, 'ra': 0, 'uz': 0, 'ms': 0, 'msM': 0}; ek = Fraction(0)
    for g in gunler:
        k = g['k']
        if not k: continue
        if g.get('uz'): o['uz'] += 1
        elif k == 'I': o['iz'] += 1
        elif k == 'R': o['ra'] += 1
        elif k not in 'HP': o['cal' if KOD.get(k, {}).get('ucretli', True) else 'uz'] += 1
        if g['dk']:
            o['ms'] += g['dk']; kat = g.get('kat') or KOD.get(k, {}).get('kat')
            if k == 'M' and not g.get('kat'): o['msM'] += g['dk']
            else: ek += g['dk'] * Fraction(str(KAT.get(kat, {}).get('deger', 1)))
    return {**o, 'ek': str(ek)}


def puantaj(d, dn, subs):
    """subject -> {gunler, toplamlar}. Elle düzeltme her kaynağın önündedir."""
    bas, bit, P = dn['bas'], dn['bit'], d.kisiler(); KOD, KAT = tanimlar(d, 'kod'), tanimlar(d, 'kat'); tatil = d.tatiller(bas, bit)
    izin, mesai, elle = {}, {(r['subject'], r['day']): r['dakika'] for r in d.mesailer(bas, bit)}, {(r['subject'], r['gun']): r for r in d.gunler(bas, bit)}
    for r in d.izinler(bas, bit): izin.setdefault(r['subject'], []).append(r)
    onay = d.onaylar(dn['id']); bekle = {}
    for r in d.bekleyenler(bas, bit): bekle[r['subject']] = max(r['created_at'], bekle.get(r['subject'], r['created_at']))
    T = [bas + timedelta(days=n) for n in range((bit - bas).days + 1)]; out = {}; plan = d.vardiyalar()
    for s in subs:
        p, G = P[s], []
        for t in T:
            g = {'t': t, 'k': '', 'dk': 0}; e = elle.get((s, t)); G.append(g)
            if (p['giris'] and t < p['giris']) or (p['cikis'] and t > p['cikis']): g['yok'] = 'işe girişten önce' if p['giris'] and t < p['giris'] else 'ayrılıştan sonra'; continue
            if e: g.update(k=e['kod'], dk=e['dakika'], elle=True); continue
            z = next((x for x in izin.get(s, ()) if x['starts'] <= t <= x['ends']), None); m = mesai.get((s, t), 0); v = plan(p['birim'], t); off = t in tatil or t.weekday() >= (v['gun'] if v else 5)
            if m: g.update(k='M', dk=m, **({'kat': 'rt' if t in tatil else 'hs'} if off and ('rt' if t in tatil else 'hs') in KAT else {}))
            elif off: g.update(k='H', **({'not': 'Resmî tatil'} if t in tatil else {}))
            elif z: g.update(k='R' if z['kind'] == 'sick' else 'I', **({} if z['paid'] else {'uz': True}), **({'not': z['ad']} if z['kind'] != 'sick' else {}))
            else: g['k'] = 'P' if t > d.bugun else 'C'
        pend = s in bekle and (s not in onay or bekle[s] > onay[s]) or any(g.get('elle') for g in G) and s not in onay
        out[s] = {'gunler': G, **say(G, KOD, KAT), 'pend': bool(pend)}
    return out


# ---------- Tahmini bordro (kuruş)
def ucret_gunu(gecmis, t):
    if not gecmis: return None
    L = [h for h in gecmis if h['tarih'] <= t]; return (L[-1] if L else gecmis[0])['brut']


def hesap(p, x, dn, brut, par, KOD, KAT, dig):
    """brut: dönem sonunda geçerli aylık brüt. Kesinti hariç satır."""
    g = 30
    if p['giris'] and p['giris'] > dn['bas']: g -= min(30, p['giris'].day) - 1
    if p['cikis'] and p['cikis'] < dn['bit']: g -= max(0, 30 - p['cikis'].day)
    b = yuvarla(brut * max(0, g - x['uz']), 30)
    fm = Fraction(str(KAT.get(KOD.get('M', {}).get('kat'), {}).get('deger', 1.5))) * x['msM'] + Fraction(x['ek'])
    y = Fraction(brut, par['bolen'] * 60) * fm; m = yuvarla(y.numerator, y.denominator)
    return {'brut': b, 'mesai': m, 'taban': tahmini_net(b) + yuvarla(m * 7, 10) + dig}


def tutarlar(d, dn, X, gecmis=None):
    """subject -> {brut,mesai,kes,net,ham,kesinti}; ücreti kayıtlı olmayan kişi None."""
    KOD, KAT, par = tanimlar(d, 'kod'), tanimlar(d, 'kat'), d.tanim('bordro', 'par', 'genel')['veri']; U = d.ucret_gecmisi() if gecmis is None else gecmis; P = d.kisiler()
    dig = sum(k['tutar'] * (1 if k['tur'] == 'ek' else -1) for k in tanimlar(d, 'kalem').values() if not k['sistem'] and k['aktif']); planlar = {}
    if dn['durum'] == 'acik':
        for r in reversed(d.kayitlar('plan')):
            if r['acik'] and r['veri']['mode'] == 'bordro' and vadeli(r['veri'], donem_no(dn['id'])): planlar.setdefault(r['subject'], []).append(r)
    out = {}
    for s, x in X.items():
        b = ucret_gunu(U.get(s), dn['bit'])
        if b is None: out[s] = None; continue
        o = hesap(P[s], x, dn, b, par, KOD, KAT, dig); L = [(r, sum(t['t'] for t in vadeli(r['veri'], donem_no(dn['id'])))) for r in planlar.get(s, ())]
        ham = sum(t for _, t in L); sinir = max(0, o['taban'] * par['kes'] // 100); kes = min(ham, sinir); kalan_ = kes; K = []
        for r, t in L: q = min(t, kalan_); kalan_ -= q; K.append((r, q))
        out[s] = {'brut': o['brut'], 'mesai': o['mesai'], 'kes': kes, 'net': o['taban'] - kes, 'ham': ham, 'kesinti': K}
    return out


class Bordro:
    def __init__(self, para): self.para = para

    def _donem(self, d, k, L=None):
        L = donemler(d) if L is None else L
        r = next((x for x in L if x['id'] == k), None) if k else next((x for x in L if x['durum'] == 'acik'), L[-1] if L else None)
        if k and not r: raise Invalid('Dönem bulunamadı')
        return r

    def _satirlar(self, d, dn, subs):
        """Hazırlanan dönemde dondurulmuş satır, öncesinde güncel puantaj."""
        if dn['adim'] < HAZIR: return puantaj(d, dn, subs)
        out = {}
        for r in d.kayitlar('bordro', donem=dn['id'], hepsi=True):
            v = r['veri']; out[r['subject']] = {**v['puantaj'], 'gunler': [{**g, 't': dn['bas'] + timedelta(days=n)} for n, g in enumerate(v['puantaj']['gunler'])], 'pend': False}
        return {s: out[s] for s in subs if s in out}

    def liste(self, actor, donem=None):
        with self.para.ac(actor, yaz=False) as d:
            neden = d.neden(); L = donemler(d); dn = self._donem(d, donem, L); K = d.kapsam()
            out = {'acik': not neden, 'neden': neden, 'bugun': d.bugun, 'kurum': not neden and d.kurum(), 'yetki': {'gor': bool(K['gor']), 'duz': bool(K['yaz']), 'onay': bool(K['onay']), 'kapat': K['kapat'] is True, 'bordro': K['yaz'] is True and K['onay'] is True},
                   'tanimlar': [r for r in d.tanimlar('bordro') if r['tur'] != 'donem'], 'donemler': L, 'donem': dn['id'] if dn else None, 'acikDonem': next((x['id'] for x in L if x['durum'] == 'acik'), None),
                   'satirlar': [], 'dusen': 0, 'ucretsiz': 0, 'ucretler': [], 'log': [] if neden else d.loglar('bordro')}
            if neden: return out
            P = d.kisiler(); U = d.ucret_gecmisi()
            for s, p in P.items():
                if not p['calisiyor'] or not d.izin(s): continue
                h = U.get(s, []); gec = [x for x in h if x['tarih'] <= d.bugun]; ileri = [x for x in h if x['tarih'] > d.bugun]
                out['ucretler'].append({'subject': s, 'ad': p['ad'], 'gecerli': gec[-1]['tarih'] if gec else None, 'plan': ileri[-1]['tarih'] if ileri else None, 'n': len(h), 'yaz': d.izin(s, 'yaz')})
            if dn and dn['durum'] != 'planli':
                X = self._satirlar(d, dn, [s for s in kadro(d, dn) if d.izin(s)])
                if dn['adim'] < HAZIR: T = tutarlar(d, dn, X, U); out['ucretsiz'] = sum(t is None for t in T.values()); out['dusen'] = sum(bool(t) and t['kes'] < t['ham'] for t in T.values())
                out['satirlar'] = [{'subject': s, 'ad': P[s]['ad'], 'onay': d.izin(s, 'onay'), 'yaz': d.izin(s, 'yaz'), **{k: x[k] for k in ('gunler', 'cal', 'iz', 'ra', 'uz', 'ms', 'pend')}} for s, x in X.items()]
        return out

    def tutar(self, actor, donem=None):
        """Açık tutarlar: yalnız 'Ücretleri göster' ile istenir; gösterilen herkes görüntüleme kaydına yazılır."""
        with self.para.ac(actor, yaz=False) as d:
            if neden := d.neden(): return {'donem': None, 'neden': neden, 'satirlar': {}, 'ucretler': {}}
            dn = self._donem(d, donem); P = d.kisiler(); U = {s: h for s, h in d.ucret_gecmisi().items() if s in P and d.izin(s)}; S = {}
            if dn and dn['durum'] != 'planli':
                subs = [s for s in kadro(d, dn) if d.izin(s)]
                if dn['adim'] < HAZIR: S = {s: {k: t[k] for k in ('brut', 'mesai', 'kes', 'net')} for s, t in tutarlar(d, dn, puantaj(d, dn, subs), U).items() if t}
                else: S = {r['subject']: {k: r['veri'][k] for k in ('brut', 'mesai', 'kes', 'net')} for r in d.kayitlar('bordro', donem=dn['id'], hepsi=True) if r['subject'] in subs}
            d.goruldu(S, 'bordro'); d.goruldu(U, 'ucretler')
        return {'donem': dn['id'] if dn else None, 'neden': '', 'satirlar': S, 'ucretler': {s: [{'tarih': h['tarih'], 'brut': h['brut'], 'gerekce': h['gerekce'], 'kim': d.ad(h['kim'])} for h in L] for s, L in U.items() if P[s]['calisiyor']}}

    def yaz(self, actor, b):
        f = getattr(self, '_' + b['islem'].replace('-', '_')) if isinstance(b, dict) and isinstance(b.get('islem'), str) and b['islem'] in ISLEMLER else None
        if not f: raise Invalid('Geçersiz işlem')
        with self.para.ac(actor) as d: return f(d, b) or {}

    # ---- puantaj
    def _acik(self, d, k, adim=None):
        dn = self._donem(d, k if isinstance(k, str) else '-')
        if dn['durum'] != 'acik' or adim is not None and dn['adim'] != adim: raise Conflict('Dönemin durumu değişti. Liste yenilendi, tekrar deneyin.')
        return dn

    def _gun_yaz(self, d, b):
        govde(b, 'donem', 'subject', 'gun', 'kod', 'dakika'); dn = self._acik(d, b['donem'], 1); sub = b['subject'] if isinstance(b['subject'], str) else ''; d.ister(sub); t = day(b['gun']); p = d.kisiler()[sub]
        if sub not in kadro(d, dn) or not dn['bas'] <= t <= min(dn['bit'], d.bugun) or p['giris'] and t < p['giris'] or p['cikis'] and t > p['cikis']: raise Invalid('Bu gün düzeltilemez.')
        if b['kod'] is None: d.gun_yaz(sub, t, None, 0); op = 'Puantaj günü ilk hâline döndü · ' + gun_ad(t)
        else:
            k = d.tanim('bordro', 'kod', kimlik(b['kod']), None, 'Puantaj kodu bulunamadı')['veri']; dk = 0
            if not k['aktif'] or b['kod'] == 'P': raise Invalid('Puantaj kodunu seçin.')
            if k['kat']: dk = tam(b['dakika'], 1, 720, 'Saat 0 ile 12 arasında olmalı (örn. 2,5).')
            d.gun_yaz(sub, t, b['kod'], dk); op = 'Puantaj günü düzeltildi · ' + gun_ad(t) + ' · ' + k['ad'] + (' ' + saat(dk) + ' saat' if dk else '')
        d.onay_yaz(dn['id'], sub, False); d.log('bordro', op, sub, 'gun')

    def _onay(self, d, b):
        govde(b, 'donem', 'subject'); dn = self._acik(d, b['donem'], 1); sub = b['subject'] if isinstance(b['subject'], str) else ''; d.ister(sub, 'onay')
        if sub not in kadro(d, dn): raise Invalid('Personel seçin.')
        d.onay_yaz(dn['id'], sub); d.log('bordro', 'Puantaj onaylandı', sub, 'onay')

    # ---- süreç
    def _adim(self, d, dn, adim, op):
        r = d.tanim('bordro', 'donem', dn['id']); d.tanim_yaz('bordro', r, {**r['veri'], 'adim': adim}); d.log('bordro', op + ': ' + dn['ad'], kod='adim')

    def _kapat(self, d, b):
        govde(b, 'donem'); d.kurum_ister('kapat'); dn = self._acik(d, b['donem'], 1); n = sum(x['pend'] for x in puantaj(d, dn, kadro(d, dn)).values())
        if n: raise Conflict('%d personelin puantajı onay bekliyor.' % n)
        self._adim(d, dn, 2, 'Puantaj kapatıldı')

    def _aktar(self, d, b): govde(b, 'donem'); d.kurum_ister('onay'); self._adim(d, self._acik(d, b['donem'], 2), 3, 'Onayla ve bordroya aktar')

    def _hazirla(self, d, b):
        govde(b, 'donem'); d.kurum_ister('onay'); d.kurum_ister('yaz'); dn = self._acik(d, b['donem'], 3); X = puantaj(d, dn, kadro(d, dn)); T = tutarlar(d, dn, X); yok = [d.ad(s) for s, t in T.items() if t is None]; ay = donem_no(dn['id'])
        if yok: raise Conflict('%d personelin brüt ücreti kayıtlı değil: %s%s. Önce ücretleri kaydedin (Tanımlar › Personel ücret kaydı).' % (len(yok), ', '.join(yok[:5]), ' …' if len(yok) > 5 else ''))
        for s, t in T.items():
            K = [self._kes(d, r, q, ay) for r, q in t['kesinti'] if q]; x = X[s]
            d.ekle('bordro', s, {**{k: t[k] for k in ('brut', 'mesai', 'kes', 'net')}, 'kesinti': K, 'puantaj': {**{k: x[k] for k in ('cal', 'iz', 'ra', 'uz', 'ms', 'msM', 'ek')}, 'gunler': [{k: v for k, v in g.items() if k != 't'} for g in x['gunler']]}}, donem=dn['id'])
        self._adim(d, dn, HAZIR, 'Bordroyu hazırla')

    def _kes(self, d, r, q, ay):
        """Vadesi gelen taksitlerden q kadarını keser; sınırı aşan kısım sonraki aya kayar."""
        v = r['veri']; once = [dict(t) for t in v['taksit']]; m = q
        for t in vadeli(v, ay):
            if m >= t['t']: m -= t['t']; t.update(d='kesildi', ay=ay); continue
            kay = t['t'] - m; sonra = next((x for x in v['taksit'] if x['d'] == 'acik' and x['ay'] > ay), None)
            if m: t.update(t=m, d='kesildi', ay=ay); m = 0
            else: t['ay'] = ay + 1; continue
            if sonra: sonra['t'] += kay
            else: v['taksit'].append({'ay': ay + 1, 't': kay, 'd': 'acik', 'mah': 0})
        if not kalan(v): kapat(d, r, 'Taksitlerle tamamlandı', 'g')
        d.yaz(r); return {'plan': str(r['id']), 'once': once, 'surum': r['version'], 'tutar': q}

    def _yeniden_ac(self, d, b):
        govde(b, 'donem'); d.kurum_ister('kapat'); dn = self._acik(d, b['donem'])
        if not 2 <= dn['adim'] <= HAZIR: raise Conflict('Dönemin durumu değişti. Liste yenilendi, tekrar deneyin.')
        for r in d.kayitlar('bordro', donem=dn['id'], hepsi=True):
            for k in r['veri']['kesinti']:
                p = d.kayit(k['plan'], None, 'plan')
                if p['version'] != k['surum']: raise Conflict(d.ad(p['subject']) + ' için borç planı bordro hazırlandıktan sonra değişti; puantaj yeniden açılamaz. Önce Personel Borçları ekranındaki son işlemi geri alın.')
                p['veri'].update(taksit=k['once'], kapali=None); p['acik'] = True; d.yaz(p)
            d.sil(r)
        self._adim(d, dn, 1, 'Puantaj yeniden açıldı')

    # ---- ücret
    def _ucret_ekle(self, d, b):
        govde(b, 'subject', 'brut', 'tarih', 'gerekce'); sub = d.calisan(b['subject']); d.ister(sub)
        x = tutar(b['brut'], 'Yeni brüt ücret için sıfırdan büyük bir tutar girin.', ust_ileti='Brüt ücret en çok ₺1.000.000 olabilir (örnek üst sınır).')
        try: t = day(b['tarih'])
        except Invalid: raise Invalid('Geçerlilik tarihini seçin.') from None
        dn = acik_donem(d); en = dn['bas'] if dn and dn['adim'] < HAZIR else dn['bit'] + timedelta(days=1) if dn else d.bugun.replace(day=1); L = d.ucret_gecmisi(sub).get(sub, [])
        if t < en: raise Invalid('Kapanmış dönemlere geriye dönük ücret değişikliği yapılamaz. En erken tarih: ' + tr(en) + '.')
        if L and L[0]['id'] is None: L[0]['tarih'] = min(L[0]['tarih'], en - timedelta(days=1))
        if L and t <= L[-1]['tarih']: raise Conflict('Bu personelin ' + tr(L[-1]['tarih']) + ' tarihli bir kaydı var; yeni kayıt daha ileri bir tarihte olmalı.')
        if L and ucret_gunu(L, t) == x: raise Invalid('Yeni ücret mevcut ücretle aynı; değişiklik yok.')
        g = metin(b['gerekce'], 5, 'Değişiklik gerekçesi en az 5 karakter olmalı.', 300)
        if L and L[0]['id'] is None: d.ekle('ucret', sub, {'brut': L[0]['brut'], 'gerekce': L[0]['gerekce']}, baslar=L[0]['tarih'], acik=False)
        d.ekle('ucret', sub, {'brut': x, 'gerekce': g}, baslar=t, acik=t > d.bugun)
        if t <= d.bugun: d.ucret_yaz(sub, x)
        d.log('bordro', 'Ücret değişikliği · geçerlilik ' + tr(t), sub, 'ucret')

    # ---- tanımlar
    def _bul(self, d, tur, b, ek=()):
        d.kurum_ister(); govde(b, 'id', 'version', *ek); return d.tanim('bordro', tur, b['id'], b['version'], ADLAR[tur] + ' bulunamadı') if b['id'] is not None else None

    def _tek(self, d, tur, r, ad, ileti):
        if any(x['id'] != (r and r['id']) and kucuk(x['veri']['ad']) == kucuk(ad) for x in d.tanimlar('bordro', tur)): raise Conflict(ileti)

    def _koy(self, d, tur, r, veri, ad, ident=None):
        if r: d.tanim_yaz('bordro', r, {**r['veri'], **veri}); i = r['id']
        else: i = d.tanim_ekle('bordro', tur, veri, ident)
        d.log('bordro', ADLAR[tur] + (' güncellendi: ' if r else ' eklendi: ') + ad, kod=tur); return {'id': i}

    @staticmethod
    def _veri(b, *alan):
        if not isinstance(b['veri'], dict) or set(b['veri']) != set(alan): raise Invalid('Eksik veya fazla alan')
        return b['veri']

    def _kalem_yaz(self, d, b):
        r = self._bul(d, 'kalem', b, ('veri',)); v = self._veri(b, 'kod', 'ad', 'tur', 'vergi', 'sgk', 'tutar'); sis = bool(r and r['veri']['sistem']); kod = buyuk(metin(v['kod'], 0, '', 20))
        if not re.fullmatch('[A-ZÇĞİÖŞÜ0-9]{2,5}', kod): raise Invalid('Kod 2–5 karakter olmalı; yalnız büyük harf ve rakam kullanın.')
        if any(x['id'] != (r and r['id']) and x['veri']['kod'] == kod for x in d.tanimlar('bordro', 'kalem')): raise Conflict('Bu kod başka bir kalemde kullanılıyor.')
        ad = metin(v['ad'], 3, 'Kalem adı en az 3 karakter olmalı.', 60); t = tutar(v['tutar'], (e := 'Kişi başı tutar 0 ile ₺100.000 arasında olmalı.'), 10_000_000, e, True); self._tek(d, 'kalem', r, ad, 'Aynı adla başka bir kalem var.'); secim(v['tur'], ('ek', 'kesinti'))
        return self._koy(d, 'kalem', r, {'ad': ad, 'vergi': dogru(v['vergi']), 'sgk': dogru(v['sgk']), **({} if sis else {'kod': kod, 'tur': v['tur'], 'tutar': t}), **({} if r else {'aktif': True, 'sistem': False})}, ad)

    def _kod_yaz(self, d, b):
        r = self._bul(d, 'kod', b, ('veri',)); v = self._veri(b, 'harf', 'ad', 'ucretli', 'kat', 'kalem', 'renk'); sis = bool(r and r['veri']['sistem']); harf = buyuk(metin(v['harf'], 0, '', 20))
        if not 1 <= len(harf) <= 2: raise Invalid('Gün harfi 1 veya 2 karakter olmalı.')
        if any(x['id'] != (r and r['id']) and x['veri']['harf'] == harf for x in d.tanimlar('bordro', 'kod')): raise Conflict('Bu harf başka bir kodda kullanılıyor.')
        ad = metin(v['ad'], 3, 'Kod adı en az 3 karakter olmalı.', 60); self._tek(d, 'kod', r, ad, 'Aynı adla başka bir kod var.')
        yeni = {'ad': ad, 'ucretli': dogru(v['ucretli']), 'kat': secim(v['kat'], ('', *tanimlar(d, 'kat'))), 'kalem': secim(v['kalem'], ('', *tanimlar(d, 'kalem')))}
        if not sis: yeni.update(harf=harf, renk=secim(v['renk'], RENK))
        return self._koy(d, 'kod', r, {**yeni, **({} if r else {'aktif': True, 'sistem': False})}, ad)

    def _kat_yaz(self, d, b):
        r = self._bul(d, 'kat', b, ('veri',)); v = self._veri(b, 'ad', 'deger'); ad = metin(v['ad'], 3, 'Katsayı adı en az 3 karakter olmalı.', 60); self._tek(d, 'kat', r, ad, 'Aynı adla başka bir katsayı var.')
        if type(v['deger']) not in (int, float) or not 1 <= v['deger'] <= 3: raise Invalid('Değer 1,0 ile 3,0 arasında olmalı.')
        x = round(v['deger'], 2); return self._koy(d, 'kat', r, {'ad': ad, 'deger': x}, ad + ' ×' + ('%g' % x).replace('.', ','))

    def _tav_yaz(self, d, b):
        r = self._bul(d, 'tav', b, ('veri',)); v = self._veri(b, 'bas', 'bit', 'tutar')
        try: bas, bit = day(v['bas']), day(v['bit'])
        except Invalid: raise Invalid('Dönem başı ve sonu tarihlerini seçin.') from None
        if bit < bas: raise Invalid('Dönem sonu, dönem başından önce olamaz.')
        x = tutar(v['tutar'], 'Tavan tutarı için sıfırdan büyük bir tutar girin.', 1_000_000_000, 'Tavan tutarı en çok ₺10.000.000 olabilir (örnek üst sınır).')
        for o in d.tanimlar('bordro', 'tav'):
            if o['id'] != (r and r['id']) and bas.isoformat() <= o['veri']['bit'] and bit.isoformat() >= o['veri']['bas']: raise Conflict('Dönem, ' + tr(day(o['veri']['bas'])) + ' – ' + tr(day(o['veri']['bit'])) + ' dönemiyle çakışıyor.')
        ad = tr(bas) + ' – ' + tr(bit); return self._koy(d, 'tav', r, {'ad': ad, 'bas': bas.isoformat(), 'bit': bit.isoformat(), 'tutar': x}, ad)

    def _par_yaz(self, d, b):
        govde(b, 'version', 'kes', 'bolen'); d.kurum_ister(); r = d.tanim('bordro', 'par', 'genel', b['version'])
        k = tam(b['kes'], 1, 50, 'Kesinti sınırı 1 ile 50 arasında tam sayı (%) olmalı.'); s = tam(b['bolen'], 100, 300, 'Aylık normal çalışma saati 100 ile 300 arasında tam sayı olmalı.')
        if (k, s) == (r['veri']['kes'], r['veri']['bolen']): raise Invalid('Değişiklik yok; mevcut değerlerle aynı.')
        d.tanim_yaz('bordro', r, {'kes': k, 'bolen': s}); d.log('bordro', 'Genel parametreler güncellendi: kesinti sınırı %%%d, aylık normal saat %d' % (k, s), kod='par')

    def _donem_yaz(self, d, b):
        """id None: yeni dönem (ay). Başlamış dönemde yalnız kapanış günü değişir."""
        d.kurum_ister(); govde(b, 'id', 'version', 'veri'); v = self._veri(b, 'ay', 'bas', 'bit', 'kap'); L = donemler(d); kap = tam(v['kap'], 1, 28, 'Kapanış günü 1 ile 28 arasında tam sayı olmalı.')
        if b['id'] is not None:
            r = d.tanim('bordro', 'donem', b['id'], b['version'], 'Dönem bulunamadı'); o = next(x for x in L if x['id'] == r['id'])
            if o['bas'] <= d.bugun: d.tanim_yaz('bordro', r, {**r['veri'], 'kap': kap}); d.log('bordro', 'Dönem kapanış günü güncellendi: ' + o['ad'], kod='donem'); return {'id': r['id']}
            k = r['id']
        else:
            r, k = None, v['ay']; n = ay_no(d.bugun)
            if k not in [donem_kod(n + i) for i in range(14)]: raise Invalid('Dönem ayını seçin.')
            if any(x['id'] == k for x in L): raise Conflict('Bu ay için dönem zaten var.')
        try: bas, bit = day(v['bas']), day(v['bit'])
        except Invalid: raise Invalid('Başlangıç ve bitiş tarihlerini seçin.') from None
        if bas.isoformat()[:7] != k: raise Invalid('Başlangıç tarihi seçilen dönemin ayında olmalı.')
        if bit < bas: raise Invalid('Bitiş tarihi başlangıçtan önce olamaz.')
        if (bit - bas).days > 45: raise Invalid('Dönem en çok 46 gün olabilir.')
        o = next((x for x in L if x['id'] != k and bas <= x['bit'] and bit >= x['bas']), None); ad = ay_ad(donem_no(k))
        if o: raise Conflict('Tarihler ' + o['ad'] + ' dönemiyle çakışıyor.')
        veri = {'bas': bas.isoformat(), 'bit': bit.isoformat(), 'kap': kap}
        if r: d.tanim_yaz('bordro', r, {**r['veri'], **veri}); d.log('bordro', 'Dönem güncellendi: ' + ad, kod='donem')
        else: d.tanim_ekle('bordro', 'donem', {**veri, 'adim': 1}, k); d.log('bordro', 'Dönem oluşturuldu: ' + ad, kod='donem')
        return {'id': k}

    def _aktif(self, d, b):
        tur = secim(b.get('tur'), ('kalem', 'kod')); r = self._bul(d, tur, b, ('tur',)); v = r['veri']; ad = v['ad']
        if v['sistem']: raise Conflict('"%s" sistem %s; pasife alınamaz.' % (ad, 'kalemidir' if tur == 'kalem' else 'kodudur'))
        if tur == 'kalem' and v['aktif']: self._bagli(d, 'kalem', r, True)
        d.tanim_yaz('bordro', r, {**v, 'aktif': not v['aktif']}); d.log('bordro', ('Kalem' if tur == 'kalem' else 'Kod') + (' pasife alındı: ' if v['aktif'] else ' etkinleştirildi: ') + ad, kod=tur)

    def _bagli(self, d, alan, r, aktif=False):
        U = [x['ad'] for x in tanimlar(d, 'kod').values() if x[alan] == r['id'] and (x['aktif'] or not aktif)]
        if U and alan == 'kalem': raise Conflict('"%s" kullanımda: %s kodu bu kaleme bağlı. Önce kodun bordro kalemini değiştirin.' % (r['veri']['ad'], ', '.join(U)))
        if U: raise Conflict('"%s" katsayısı kullanımda: %s kodu bu katsayıya bağlı. Önce kodun katsayısını değiştirin.' % (r['veri']['ad'], ', '.join(U)))

    def _sira(self, d, b):
        govde(b, 'tur', 'id', 'yon'); d.kurum_ister(); tur = secim(b['tur'], ('kalem', 'kod')); d.log('bordro', ('Kalem' if tur == 'kalem' else 'Kod') + ' sırası değişti: ' + d.tanim_tasi('bordro', tur, b['id'], b['yon'])['ad'], kod=tur)

    def _sil(self, d, b):
        tur = secim(b.get('tur'), tuple(ADLAR)); d.kurum_ister('sil'); r = self._bul(d, tur, b, ('tur',)); v = r['veri']; ad = v.get('ad', '')
        if tur in ('kalem', 'kod') and v['sistem']: raise Conflict('"%s" sistem %s; silinemez.%s' % (ad, *(('kalemidir', ' Yalnız adı değiştirilebilir.') if tur == 'kalem' else ('kodudur', ''))))
        if tur == 'kalem': self._bagli(d, 'kalem', r)
        if tur == 'kat': self._bagli(d, 'kat', r)
        if tur == 'kod' and (n := d.kod_kullanimi(r['id'])): raise Conflict('"%s" kullanımda (%d gün); silinemez. Pasife alabilirsiniz.' % (ad, n))
        if tur == 'tav' and v['bas'] <= d.bugun.isoformat() <= v['bit']: raise Conflict('Bugün geçerli olan tavan silinemez (kıdem tazminatı hesabında kullanılıyor). Önce yeni dönem tavanını ekleyin ya da bu kaydı düzenleyin.')
        if tur == 'donem':
            ad = ay_ad(donem_no(r['id']))
            if v['bas'] <= d.bugun.isoformat(): raise Conflict('"%s" dönemi açık ya da kapanmış; silinemez. Yalnız planlı (başlamamış) dönemler silinebilir.' % ad)
        d.tanim_sil('bordro', r); d.log('bordro', ADLAR[tur] + ' silindi: ' + ad, kod=tur)


ISLEMLER = ('gun-yaz', 'onay', 'kapat', 'aktar', 'hazirla', 'yeniden-ac', 'ucret-ekle', 'kalem-yaz', 'kod-yaz', 'kat-yaz', 'tav-yaz', 'par-yaz', 'donem-yaz', 'aktif', 'sira', 'sil')
