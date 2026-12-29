"""Raporlar: süre ve oranlar silinmeyen görev geçmişinden hesaplanır. Yalnız saf hesap; görevleri ve kişileri süzmek çağıranın işidir.

Görev satırı: id, title, birim, modul, assignee, atayan, status, priority, due, arsiv, kaynak, kabul, amir_onay, created_at.
Geçmiş satırı: gorev, olay, degisen, at (yazılma sırasıyla).
"""
from datetime import timedelta

from .temel import TZ, Invalid

ACIK = ('new', 'doing', 'blocked', 'review')
HAFTA_SINIR = 13
ADIM = {'kabul': 'kabul', 'amir_onay': 'amir', 'status': 'tamamlama'}  # alan: adım
gun = lambda t: t.astimezone(TZ).date()
yuvarla = lambda x: int(x * 10 + .5) / 10


def onceki(bas, son):
    """Hemen önceki, aynı uzunlukta dönem."""
    n = (son - bas).days + 1; return bas - timedelta(days=n), bas - timedelta(days=1)


def aralik(bas, son):
    if bas > son: bas, son = son, bas
    if (son - bas).days > 1100: raise Invalid('En çok üç yıllık dönem seçilebilir')
    return bas, son


def izle(g, gecmis):
    """Görevin açılış ve bitiş zamanı ile kabul ve onay adımlarının başlangıç ve bitişi. Dönüş: (açılış, bitiş ya da None, [adım kaydı]).

    Çöpten geri alınan görevin bitişi değişmez; yeniden açılıp bitirilen görevin son bitişi sayılır. Beklerken başkasına verilen görevde süre yeni kişiyle baştan başlar.
    """
    acildi = next((s['at'] for s in gecmis if s['olay'] == 'olusturuldu'), g['created_at']); bitti = None; acik = {}; adimlar = []
    def bas(ad, at): acik[ad] = at
    def bit(ad, at, sonuc):
        # Açılışta başlayan bekleme geçmişte ayrıca yazılmaz: ilk değişiklik onu bitiriyorsa başlangıcı görevin açılışıdır.
        adimlar.append({'adim': ad, 'bas': acik.pop(ad, acildi), 'bit': at, 'sonuc': sonuc})
    for s in gecmis:
        d = s['degisen']; cift = lambda k: d[k] if isinstance(d.get(k), list) and len(d[k]) == 2 else (None, None)
        for alan in ('kabul', 'amir_onay'):
            ad = ADIM[alan]; a, b = cift(alan)
            if a == 'bekliyor':
                if b: bit(ad, s['at'], 'olumlu')
                elif s['olay'] == ad + '_ret': bit(ad, s['at'], 'red')
                else: acik.pop(ad, None)  # başka kararla ya da yeniden atamayla düşen adım sonuçlanmış sayılmaz
            if b == 'bekliyor' or ('assignee' in d and s['olay'] != 'olusturuldu'): bas(ad, s['at'])
        a, b = cift('status')
        if a == 'review' and b != 'cancelled': bit('tamamlama', s['at'], 'olumlu' if b == 'done' else 'red')
        if b == 'review' and a != 'cancelled': bas('tamamlama', s['at'])
        if b == 'done' and a != 'cancelled': bitti = s['at']
    for alan, deger in (('kabul', 'bekliyor'), ('amir_onay', 'bekliyor'), ('status', 'review')):
        if g[alan] == deger: adimlar.append({'adim': ADIM[alan], 'bas': acik.get(ADIM[alan], acildi), 'bit': None, 'sonuc': None})
    return acildi, bitti if g['status'] == 'done' else None, adimlar


def hazirla(gorevler, gecmis, bugun):
    """Her görev için rapor satırı."""
    tarih = {}
    for s in gecmis: tarih.setdefault(s['gorev'], []).append(s)
    out = []
    for g in gorevler:
        acildi, bitti, adimlar = izle(g, tarih.get(g['id'], [])); acik = g['status'] in ACIK and not g['arsiv']; b = bitti and gun(bitti)
        out.append({'g': g, 'acildi': gun(acildi), 'bitti': b, 'acik': acik, 'gecikme': (bugun - g['due']).days if acik and g['due'] and g['due'] < bugun else 0, 'adimlar': adimlar,
                    'zamaninda': bool(b) and (not g['due'] or b <= g['due']), 'sure': b and max(0, (b - gun(acildi)).days)})
    return out


def olc(l, bas, son):
    """Bir dönemin ölçüleri; ölçülemeyen değer None'dır."""
    ic = lambda t: bool(t) and bas <= t <= son; bit = [x for x in l if ic(x['bitti'])]
    return {'acilan': sum(ic(x['acildi']) for x in l), 'tamam': len(bit), 'zamaninda': int(sum(x['zamaninda'] for x in bit) / len(bit) * 100 + .5) if bit else None, 'sure': yuvarla(sum(x['sure'] for x in bit) / len(bit)) if bit else None}


def haftalar(l, bas, son):
    """Pazartesi başlayan haftalar; dönem uzunsa en son HAFTA_SINIR hafta."""
    out, b = [], bas - timedelta(days=bas.weekday())
    while b <= son: out.append(b); b += timedelta(days=7)
    say = lambda k, b: sum(bool(x[k]) and max(bas, b) <= x[k] <= min(son, b + timedelta(days=6)) for x in l)
    return [{'bas': b, 'acilan': say('acildi', b), 'tamam': say('bitti', b)} for b in out[-HAFTA_SINIR:]]


def _donem(l, bas, son):
    """Dönemin görevleri: son tarihi ya da bitişi dönemde olanlar ve geciken açık görevler."""
    ic = lambda t: bool(t) and bas <= t <= son; return [x for x in l if ic(x['g']['due']) or ic(x['bitti']) or x['gecikme']]


def moduller(l, bas, son):
    m = {}
    for x in _donem(l, bas, son): m.setdefault((x['g']['birim'], x['g']['modul']), []).append(x)
    out = []
    for (birim, modul), gs in m.items():
        bit = sum(bool(x['bitti']) and bas <= x['bitti'] <= son for x in gs); out.append({'birim': birim, 'modul': modul, 'gorev': len(gs), 'biten': bit, 'geciken': sum(bool(x['gecikme']) for x in gs), 'p': int(bit / len(gs) * 100 + .5)})
    return sorted(out, key=lambda x: (-x['p'], -x['gorev'], x['modul'], str(x['birim'])))


def kisiler(l, bas, son, kimler):
    out = []; l = _donem(l, bas, son)
    for k in kimler:
        gs = [x for x in l if x['g']['assignee'] == k]; bit = [x for x in gs if x['bitti'] and bas <= x['bitti'] <= son]
        out.append({'kim': k, 'atanan': len(gs), 'biten': len(bit), 'acik': sum(x['acik'] for x in gs), 'geciken': sum(bool(x['gecikme']) for x in gs), 'zamaninda': int(sum(x['zamaninda'] for x in bit) / len(bit) * 100 + .5) if bit else None})
    return out


def faaliyet(l, bas, son):
    ic = lambda t: bool(t) and bas <= t <= son; return [x for x in l if ic(x['g']['due']) or ic(x['bitti']) or ic(x['acildi'])]


def onaylar(l, bas, son, simdi):
    """(bekleyenler, dönemde sonuçlananların adıma göre özeti). Süreler saat olarak."""
    saat = lambda a, b: max(0, (b - a).total_seconds() / 3600); bek, biten = [], {}
    for x in l:
        for a in x['adimlar']:
            if a['bit'] is None:
                if x['acik']: bek.append({'x': x, 'adim': a['adim'], 'saat': yuvarla(saat(a['bas'], simdi))})
            elif bas <= gun(a['bit']) <= son: biten.setdefault(a['adim'], []).append((saat(a['bas'], a['bit']), a['sonuc']))
    return sorted(bek, key=lambda b: -b['saat']), [{'adim': ad, 'sayi': len(s), 'red': sum(r == 'red' for _, r in s), 'ort': yuvarla(sum(t for t, _ in s) / len(s)), 'enuzun': yuvarla(max(t for t, _ in s))} for ad in ADIM.values() if (s := biten.get(ad))]


def kaynaklar(l):
    m = {}
    for x in l:
        if x['g']['kaynak']: m.setdefault(x['g']['kaynak'], []).append(x)
    return [{'kaynak': k, 'acik': sum(x['acik'] for x in gs), 'toplam': len(gs)} for k, gs in sorted(m.items(), key=lambda t: (-len(t[1]), str(t[0])))]
