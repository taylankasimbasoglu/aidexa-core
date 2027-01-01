"""EXA-151: Arşiv Yönetimi'nin veritabanına dokunmayan kuralları. Ekrandaki karşılığı portal/arsiv/temel.js içindedir; karar her zaman buradakidir.

Düzen: belge → paket ya da klasör → koli → arşiv sandığı → raf → oda → depo (ARS-K22).
"""
import re
import unicodedata

from ..bordro import buyuk

TEMSILCILIK, SUBE, MERKEZ = 'Temsilcilik', 'Şube', 'Genel Merkez'
# ad: ekrandaki ad; duzey: T temsilcilik, Ş şube, G genel merkez, * her birim; w: arşiv işlemi yapar; ap: onay sırasındaki ad, '*' bütün adımlar
ROL = {k: dict(zip(('ad', 'duzey', 'w', 'ap'), v)) for k, v in {
    'ay_t': ('Arşiv Yöneticisi', 'T', True, ''), 'ay_s': ('Arşiv Yöneticisi', 'Ş', True, ''), 'ay_g': ('Arşiv Yöneticisi', 'G', True, ''),
    'temsilci': ('Temsilci', 'T', False, 'Temsilci'), 'subeidari': ('İdari İşler Müdürü', 'Ş', False, 'İdari İşler Müdürü'), 'subemud': ('Şube Müdürü', 'Ş', False, 'Şube Müdürü'),
    'subebsk': ('Şube Başkanı', 'Ş', False, 'Şube Başkanı'), 'idari': ('İdari İşler Müdürü', 'G', False, 'İdari İşler Müdürü'), 'yhd': ('Yönetim Hizmetleri Direktörü', 'G', False, 'Yönetim Hizmetleri Direktörü'),
    'gm': ('Genel Müdür', 'G', False, 'Genel Müdür'), 'denetmen': ('Denetmen', 'G', False, ''), 'birimsor': ('Birim Sorumlusu', '*', False, ''), 'birimmud': ('İlgili Birim Müdürü', '*', False, ''), 'admin': ('Admin', 'G', True, '*')}.items()}
DUZEY = {'T': TEMSILCILIK, 'Ş': SUBE, 'G': MERKEZ}
TEKIL = frozenset(('ay_t', 'temsilci', 'subeidari', 'subemud', 'subebsk', 'idari', 'yhd', 'gm'))
AY, SORUMLU = 'Arşiv Yöneticisi', 'Birim Sorumlusu'
ZINCIR = {TEMSILCILIK: ('Temsilci',), SUBE: ('İdari İşler Müdürü / Şube Müdürü', 'Şube Başkanı'), MERKEZ: ('İdari İşler Müdürü', 'Yönetim Hizmetleri Direktörü', 'Genel Müdür')}
TALEP_ZINCIR = {TEMSILCILIK: (AY, 'Temsilci'), SUBE: (AY, *ZINCIR[SUBE]), MERKEZ: ('İlgili Birim Müdürü', AY, *ZINCIR[MERKEZ])}
SAHIP = {TEMSILCILIK: ('Temsilci',), SUBE: ('İdari İşler Müdürü', 'Şube Müdürü', 'Şube Başkanı'), MERKEZ: ZINCIR[MERKEZ]}

# ---- ekran ve işlem yetkileri: İ işlem yapar, G görür, - menüde yok
EKRAN = tuple('durum gorev sorgu entegre mpaket gelen paket koli sandik raf olustur sayim imha ytalep talep onay gecmis r-birim r-paket r-koli r-sandik r-raf r-onay r-talep r-iade r-ent r-hrk '
              't-tur t-donem t-depo t-numara t-durum t-bildirim t-kural t-etiket t-form t-kul t-vek t-yetki t-rol a-talep a-tonay a-onay a-arsiv a-cikti'.split())
ARSIV_EKRAN = frozenset('sayim entegre mpaket gelen paket koli sandik raf olustur gecmis'.split())  # işlemi yalnız Arşiv Yöneticisi ve Admin yapar
_ONAYCI = frozenset(('olustur', 't-rol'))
GIZLI = {'ay_t': frozenset(('t-rol',)), 'ay_s': frozenset(('t-rol',)), 'ay_g': frozenset(('t-rol',)), 'denetmen': frozenset(('olustur',)), 'admin': frozenset(), 'birimmud': _ONAYCI,
         'birimsor': frozenset('olustur t-rol entegre mpaket gelen t-tur t-etiket t-donem t-depo t-numara t-form'.split())}


def yetki_varsayilan(rol, p):
    r = ROL[rol]
    if rol == 'admin' or p == 'a-cikti': return 'İ'
    if p == 'a-arsiv': return 'İ' if r['w'] else '-'
    if p == 'a-talep': return 'İ' if rol == 'birimsor' or r['w'] or r['ap'] else '-'
    if p == 'a-onay': return 'İ' if r['ap'] else '-'
    if p == 'a-tonay': return 'İ' if r['ad'] == AY or r['ap'] or rol == 'birimmud' else '-'
    if p == 't-yetki': return 'G' if rol == 'denetmen' else '-'
    if p in ('t-kul', 't-kural'): return 'G' if r['w'] or rol == 'denetmen' else '-'
    if p == 't-vek': return 'G'  # vekil İnsan Kaynakları'nda atanır (A-102); burada yalnız görülür
    if p in ('sayim', 'imha'):
        if rol in ('birimsor', 'birimmud'): return '-'
        return 'İ' if r['w'] or p == 'imha' and r['ap'] else 'G'
    if p in GIZLI.get(rol, _ONAYCI): return '-'
    if p == 'gorev': return 'G' if rol == 'denetmen' else 'İ'
    if r['w'] or p == 'onay' and r['ap'] or p == 'talep' and (r['ap'] or rol in ('birimmud', 'birimsor')) or p == 'ytalep' and (rol == 'birimsor' or r['ap']): return 'İ'
    return 'G'


def yetki_sabit(rol, p): return rol == 'admin' or p in ('durum', 'gorev', 't-yetki', 't-vek', 'a-cikti', 'a-arsiv')


def yetki_tablo(kayit=None):
    """Kayıtlı değişiklikler varsayılanın üstüne konur; sabit hücre kayıtla değişmez."""
    out = {r: {p: yetki_varsayilan(r, p) for p in EKRAN} for r in ROL}
    for r, d in (kayit or {}).items():
        for p, v in (d.items() if r in ROL else ()):
            if p in out[r] and not yetki_sabit(r, p) and v in ('İ', 'G', '-') and not (v == 'İ' and p in ARSIV_EKRAN and not ROL[r]['w']): out[r][p] = v
    return out


# ---- ayarların varsayılanı
KURAL = {'geri': ('bas', 'kal'), 'koli': ('yok', 'onay', 'hep'), 'uz': ('ay', 'ilk', 'yok'), 'imha': ('sira', 'son'), 'eksik': ('ack', 'yok', 'serbest')}  # ilk seçenek varsayılandır
NUMARA = {'talep': dict(pre='TL', sep='-', yil=False, birim=False, hane=3, bas=1, sifirla=True), 'paket': dict(pre='P', sep='-', yil=False, birim=False, hane=4, bas=1), 'klasor': dict(pre='KL', sep='-', yil=False, birim=False, hane=4, bas=1),
          'koli': dict(pre='K', sep='-', yil=False, birim=False, hane=3, bas=1), 'sandik': dict(pre='AS', sep='-', yil=False, birim=False, hane=3, bas=1), 'raf': dict(pre='R', sep='-', yil=False, birim=False, hane=2, bas=1)}
DONEM = {'donem': 12, 'sandik': 8, 'iade': 3}  # hatırlatma dönemi (ay), sandık başına koli, iade hatırlatması (gün önce)
# Ekran bildirimleri; sıra ekrandaki sıradır. Sabit olan kararla zorunludur, kapatılamaz.
BILDIRIM = ('paketlenebilir', 'donem', 'onaya_gonderildi', 'onay_adimi', 'geri_gonderildi', 'vekalet', 'uzatma', 'imha', 'son_onay', 'talep_acildi', 'talep_adimi', 'talep_ret', 'talep_son', 'teslim', 'iade_yaklasti', 'iade_gecikti', 'aktarim')
BILDIRIM_SABIT = frozenset(('paketlenebilir', 'onaya_gonderildi', 'onay_adimi', 'geri_gonderildi', 'son_onay', 'talep_ret'))
FORM = ('koli', 'sandik', 'raf', 'tutanak', 'talep', 'imha', 'liste')
ETIKET = ('belge', 'paket', 'koli', 'sandik', 'raf')


# ---- yazım
def sade(s):
    """Aynı adın ikinci kez girilmesini önleyen karşılık: küçük harf, Türkçe işaretsiz."""
    k = re.sub(r'\s+', ' ', s).strip().replace('I', 'ı').replace('İ', 'i').lower().replace('ı', 'i')
    return ''.join(c for c in unicodedata.normalize('NFD', k) if not 0x300 <= ord(c) < 0x370)


def dort(n, hane=4): return str(n).zfill(hane)
def aralik(x): return f"{x['on_ek']}{dort(x['ilk'])}–{x['on_ek']}{dort(x['son'])}"
def gun(t): return t.strftime('%d.%m.%Y') if t else '—'
def belge_no(s):
    """'a320' → ('A', 320); ön eki olmayan belgede ('', 320); biçim uymuyorsa None."""
    m = re.fullmatch(r'([A-ZÇĞİÖŞÜ]{0,12})([0-9]{1,15})', buyuk(s.strip()))
    return (m[1], int(m[2])) if m and int(m[2]) else None


def numara(t, n, birim_kod, yil): return t['sep'].join([t['pre'], *([str(yil)] if t['yil'] else []), *([birim_kod] if t['birim'] else []), dort(n, t['hane'])])


# ---- kapasite: t belge türü satırı, klasor: türün klasörü (yoksa None)
def birim_adet(t): return t['yaprak'] if t['olcu'] == 'koçan' else 1
def klasoru(t, klasorler):
    k = klasorler.get(t['klasor'])
    return k if k and k['aktif'] and k['kapasite'] and k['kapasite'] >= birim_adet(t) else None
def kap_adet(t, k): return (k['kapasite'] // t['yaprak'] if t['olcu'] == 'koçan' else k['kapasite']) if k else t['paket']
def kap_belge(t, k): return kap_adet(t, k) * birim_adet(t)


# ---- belge yılı: [{'y': yıl, 'son': o yılın son numarası}]
def yil_kes(x, a, b):
    out, onceki = [], x['ilk'] - 1
    for q in x['yillar']:
        if q['son'] >= a and onceki + 1 <= b: out.append({'y': q['y'], 'son': min(q['son'], b)})
        onceki = q['son']
    return out


def yil_ekle(a, b):
    L = [dict(q) for q in a]
    for q in b:
        if L and L[-1]['y'] == q['y']: L[-1]['son'] = q['son']
        else: L.append(dict(q))
    return L


def yil_son(p): return p['son_tarih'].year if p['son_tarih'] else max(q['y'] for q in p['yillar'])


def yil_ucu(g, t):
    """Yılı ayrılan türde ilk yılın biteceği numara. Koçan bölünmez: yıl koçanın ortasında değişirse koçan başladığı yılda kalır."""
    u, e = birim_adet(t), g['yillar'][0]['son']
    return min(g['son'], g['ilk'] - 1 + -(-(e - g['ilk'] + 1) // u) * u)


def yil_bitti(g, t, bugun): return t['yil_ayri'] and (g['yillar'][0]['y'] < bugun.year or yil_ucu(g, t) < g['son'])


def seri_durum(g, t, k, bugun):
    if g['hazir']: return 'Paketlemeye hazır'
    return 'Paketlenebilir' if g['son'] - g['ilk'] + 1 >= kap_belge(t, k) or yil_bitti(g, t, bugun) else 'Birikiyor'


# ---- onay sırası
def coz(adimlar, idari_var):
    """Şubede İdari İşler Müdürü rolünde kişi yoksa 1. onayı Şube Müdürü verir."""
    return [('İdari İşler Müdürü' if idari_var else 'Şube Müdürü') if ' / ' in a else a for a in adimlar]
def sira(tip, idari_var, yalniz_son=False):
    """Arşiv ve imha onayı; asama 1'den başlar."""
    c = coz(ZINCIR[tip], idari_var); return c[-1:] if yalniz_son else c
def talep_sira(tip, idari_var): return coz(TALEP_ZINCIR[tip], idari_var)
def adim_sayisi(tip, yalniz_son=False): return 1 if yalniz_son else len(ZINCIR[tip])
def bitti(x, tip): return x['asama'] > adim_sayisi(tip, x.get('yalniz_son', False))
def onayda(x, tip): return x['asama'] >= 1 and not bitti(x, tip)
def talep_bitti(t, tip): return not t['ret'] and not t['cekildi'] and t['asama'] >= len(TALEP_ZINCIR[tip])


def talep_durum(t, tip, bugun):
    if t['cekildi']: return 'Geri çekildi'
    if t['ret']: return 'Reddedildi'
    if t['iade']: return 'İade edildi'
    if t['teslim']: return 'İade gecikti' if t['iade_plan'] < bugun else 'Teslim edildi'
    return 'Teslime hazır' if talep_bitti(t, tip) else 'Onay bekliyor'
