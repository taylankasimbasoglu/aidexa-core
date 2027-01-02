"""EXA-114: veritabanına dokunmayan kurallar: 12 rol, ekran yetkileri, koçan numarası (K-04) ve belge numarası (K-29)."""
import re

from ..arsiv.kurallar import sade  # aynı adın ikinci kez girilmesini önleyen karşılık

YAPI = {'gm': 'Genel Merkez', 'sube': 'Şube', 'tem': 'Temsilcilik'}
ROL = {'gm.by': 'Belge Yöneticisi', 'gm.mud': 'İlgili müdürlük müdürü', 'gm.alt': 'Alt birim personeli', 'gm.den': 'Denetmen', 'gm.adm': 'Admin',
       'sube.sby': 'Şube Belge Yöneticisi', 'sube.bm': 'Şube birim müdürü', 'sube.sm': 'Şube Müdürü', 'sube.alt': 'Alt birim personeli',
       'tem.bs': 'Belge Sorumlusu', 'tem.tm': 'Temsilci', 'tem.alt': 'Alt birim personeli'}
KURUM = ('gm.den', 'gm.adm')             # birimi olmayan, bütün kurumu gören roller
YERLI = ('sube.sby', 'sube.sm', 'tem.bs', 'tem.tm')  # birimi şubenin ya da temsilciliğin kendisi olan roller
ALT = ('gm.alt', 'sube.alt', 'tem.alt')

# Ekranlar; varsayılan yetki prototipteki tablodur. i: işlem yapar, g: görür, '': göremez
_hepsi = tuple(ROL)
_ustler = tuple(r for r in ROL if r not in ALT)
_gs, _tem = tuple(r for r in ROL if not r.startswith('tem.')), ('gm.den', 'gm.adm', 'tem.bs', 'tem.tm', 'tem.alt')
DEPOCU = ('gm.by', 'sube.sby', 'tem.bs')
TALEP_ACAR = ('gm.by', 'gm.alt', 'sube.sby', 'sube.alt', 'tem.bs', 'tem.alt')
RAPOR = {'rapor-birim-bazli-stok': 'Birim bazlı stok', 'rapor-kocan-takip-listesi': 'Koçan Takip Listesi', 'rapor-stok-girisleri': 'Stok girişleri', 'rapor-stok-cikislari': 'Stok çıkışları', 'rapor-belge-kocan-kullanimi': 'Belge koçan kullanımı', 'rapor-iptal-ve-zayi': 'İptal ve zayi raporu',
         'rapor-alinan-zimmetler': 'Alınan zimmetler', 'rapor-iade-edilen-zimmetler': 'İade edilen zimmetler', 'rapor-zimmet-tutanaklari': 'Zimmet tutanakları', 'rapor-transfer': 'Transfer raporu', 'rapor-klasor': 'Klasör raporu', 'rapor-celiski': 'Çelişki raporu'}
HERKESE = ('rapor-zimmet-tutanaklari', 'rapor-klasor', 'rapor-celiski')
EKRAN = {'genel-durum': _ustler, 'gorevlerim': _hepsi, 'yeni-talep': TALEP_ACAR, 'taleplerim': _hepsi, 'gelen-talepler': _ustler,
         'kocan-belge-listesi': _ustler, 'zimmetli': _hepsi, 'zimmetsiz': _ustler, 'stok-girisi': ('gm.by', 'gm.mud', 'gm.den', 'sube.sby', 'sube.bm', 'gm.adm'), 'kullanimlar': _hepsi, 'iade-islemleri': _hepsi,
         'gelen-transferler': _gs, 'giden-transferler': tuple(r for r in _gs if r not in ALT), 'gelen-transferler-temsilcilik': _tem, 'giden-transferler-temsilcilik': tuple(r for r in _tem if r not in ALT), 'klasor-islemleri': _ustler,
         **{r: _hepsi if r in HERKESE else _ustler for r in RAPOR}, 'tanimlar': ('gm.adm',), 'rol-yetkileri': ('gm.adm',), 'ayarlar': ('gm.adm',), 'formlar': ('gm.adm',)}
YONETIM = ('tanimlar', 'rol-yetkileri', 'ayarlar', 'formlar')  # yalnız Admin; tablodan değişmez


def sabit(ekran, rol):
    """Yetki tablosunda değiştirilemeyen hücre. Stok girişinde yer yalnız Genel Merkez ya da şubedir (K-05)."""
    return rol == 'gm.adm' or ekran in (*YONETIM, 'gorevlerim') or ekran == 'yeni-talep' and rol not in TALEP_ACAR or ekran.endswith('-temsilcilik') and rol not in _tem or ekran.endswith('-transferler') and rol not in _gs or ekran == 'stok-girisi' and (rol in ALT or rol.startswith('tem.'))
def varsayilan(ekran, rol): return '' if rol not in EKRAN[ekran] else 'g' if rol == 'gm.den' or ekran == 'klasor-islemleri' and rol not in (*DEPOCU, 'gm.adm') or ekran in HERKESE[:2] and rol in ALT else 'i'
def tablo(fark=None):
    """Bütün ekran × rol tablosu. Kayıtta yalnız varsayılandan farklı hücreler durur."""
    f = fark or {}
    def hucre(e, r):
        v = f.get(e, {}).get(r) if not sabit(e, r) else None
        return v if v in ('', 'g', 'i') and not (v == 'i' and r == 'gm.den') else varsayilan(e, r)
    return {e: {r: hucre(e, r) for r in ROL} for e in EKRAN}


# ---- belge türü: bicim 'Cilt' koçan, 'A4' paket sayılır
NUSHA = {'Cilt': ('Asıl + koçan', '3 nüsha'), 'A4': ('Asıl + Suret',)}
def sayim(t): return 'koçan' if t['bicim'] == 'Cilt' else 'paket'


def numara(seri, n, hane): return seri + str(n).zfill(hane)


def aralik(t, ilk, son):
    """K-04: numaralar koçan ya da paket sınırında başlar ve biter. Aralıktaki koçan sayısını döndürür; olmazsa açıklaması ValueError'dur."""
    a, s = t['adet'], sayim(t)
    if son < ilk: raise ValueError(f'son {s} numarası ilk {s} numarasından küçük olamaz')
    if (ilk - 1) % a: raise ValueError(f'ilk numara bir {s} başlangıcı olmalı ({"…01 veya …51" if a == 50 else f"{a} sayısının katı + 1"})')
    if son % a: raise ValueError(f'son numara bir {s} bitişi olmalı ({"…50 veya …00" if a == 50 else f"{a} sayısının katı"})')
    return (son - ilk + 1) // a


def parcala(t, ilk, son): return [(x, x + t['adet'] - 1) for x in range(ilk, son + 1, t['adet'])]


# ---- belge numarası: harf + GGAAYY + dört hane
SAYAC = {'S': 'Stok Giriş Zimmet Belgesi', 'R': 'Talep numarası', 'T': 'Transfer numarası', 'Z': 'Belge Koçan Zimmet Transfer Tutanağı', 'İ': 'İade numarası', 'İZ': 'Belge Koçan Zimmet İade Tutanağı'}
def belge_no(harf, gun, n): return f'{harf}{gun:%d%m%y}{n:04d}'
SERI = re.compile(r'[A-ZÇĞİÖŞÜ]{0,10}')


def yaprak(t, k, yazilan):
    """Elle yazılan belge numarası: boşluk, küçük harf ya da eksik seri kabul edilir, farkı çelişki olarak saklanır (K-18). (numara, doğru yazım) döndürür."""
    y = re.sub(r'[\s\-./]', '', yazilan).replace('i', 'İ').upper(); m = re.fullmatch(r'([A-ZÇĞİÖŞÜ]*)(\d{1,15})', y)
    if not m: raise ValueError(f'{yazilan}: belge numarası harf ve rakamdan oluşur')
    n = int(m[2])
    if m[1] not in ('', k['seri']) or not k['ilk'] <= n <= k['son']: raise ValueError(f"{yazilan} bu {'koçanda' if t['bicim'] == 'Cilt' else 'pakette'} yok ({numara(k['seri'], k['ilk'], k['hane'])} – {numara(k['seri'], k['son'], k['hane'])})")
    return n, numara(k['seri'], n, k['hane'])


# ---- onay akışları (K-49). Adım: taraf.görev; by: depodan sorumlu kişi, mud: yönetici. Admin sırayı değiştirebilir, adım çıkarabilir
AKIS = {'talep_ic': ('Kendi deposundan talep', ('veren.by', 'veren.mud')), 'talep_dis': ('Başka yapıdan talep', ('isteyen.mud', 'veren.by', 'veren.mud')), 'transfer': ('Dış transferin gönderimi', ('gonderen.mud',)), 'teslim': ('Dış transferin teslimi', ('alan.by', 'alan.mud')),
        'ic_transfer': ('İç transfer (zimmet)', ('alan.kisi',)), 'kullanim': ('Kullanım, iptal ve zayi kaydı', ('birim.by', 'birim.mud')), 'kullanim_sahip': ('Belge başka müdürlüğünse', ('sahip.by', 'sahip.mud')), 'iade_ic': ('Birim içi zimmet iadesi', ('alan.by',)), 'iade_dis': ('Birim dışına iadenin gönderimi', ('gonderen.mud',)), 'iade_teslim': ('Birim dışından gelen iadenin teslimi', ('alan.by', 'alan.mud'))}
AKIS_SABIT = ('teslim', 'ic_transfer', 'iade_ic', 'iade_teslim', 'kullanim_sahip')  # sayım yapan kişi değişmez
def akis(ad, kayit=None):
    v = (kayit or {}).get(ad); d = AKIS[ad][1]
    return tuple(v) if ad not in AKIS_SABIT and isinstance(v, list) and v and len(set(v)) == len(v) and set(v) <= set(d) else d


# ---- ayarlar: (varsayılan, en az, en çok) ya da aç/kapat
GENEL = {'gecikme_saat': (24, 1, 720), 'iade_son_gun': (5, 1, 28), 'iade_uyari_gun': (3, 0, 20), 'klasor_sinir': (220, 20, 1000), 'zimmetsiz_gun': (30, 1, 720), 'bos_iade': False, 'tarama': True, 'tarama_saat': (18, 0, 23)}
def genel(k): return {a: (k or {}).get(a, v[0] if isinstance(v, tuple) else v) for a, v in GENEL.items()}
OLAY = {'stok': 'Belgeler stoğa alındı', 'talep': 'Talep onay bekliyor', 'talep_sonuc': 'Talep onaylandı veya reddedildi', 'transfer': 'Transfer onay veya teslim bekliyor', 'transfer_sonuc': 'Transfer teslim alındı, eksik geldi veya reddedildi', 'kayit': 'Kullanım, iptal, zayi kaydı onay bekliyor', 'kayit_sonuc': 'Kullanım kaydı reddedildi',
        'iade': 'İade onay veya teslim bekliyor', 'iade_sonuc': 'İade teslim alındı, eksik geldi veya geri çevrildi', 'iade_donem': 'Dönemlik iade günü yaklaştı veya geçti', 'celiski': 'Çelişki raporu almalısınız', 'asgari': 'Stok asgari sayıya indi'}
KAYIT_TUR = {'Kullanım': 'Kullanıldı', 'İptal': 'İptal edildi', 'Zayi': 'Zayi edildi'}


def sira_disi(L):
    """L: [(no, tarih)] numara sırasıyla. Sırayı bozan en az sayıdaki kaydı bulur; {no: (en erken, en geç)} döndürür (K-22)."""
    uc, onceki = [], [None] * len(L); dizin = []
    from bisect import bisect_right
    for i, (_, t) in enumerate(L):
        j = bisect_right(uc, t); onceki[i] = dizin[j - 1] if j else None
        if j == len(uc): uc.append(t); dizin.append(i)
        else: uc[j] = t; dizin[j] = i
    i, dogru = dizin[-1] if dizin else None, set()
    while i is not None: dogru.add(i); i = onceki[i]
    out = {}
    for i, (n, _) in enumerate(L):
        if i not in dogru: out[n] = (next((L[j][1] for j in range(i, -1, -1) if j in dogru), None), next((L[j][1] for j in range(i, len(L)) if j in dogru), None))
    return out
