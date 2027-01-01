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

# 1. aşamada gerçek olan ekranlar; varsayılan yetki prototipteki tablodur. i: işlem yapar, g: görür, '': göremez
_hepsi = tuple(ROL)
_ustler = tuple(r for r in ROL if r not in ALT)
EKRAN = {'stok-girisi': ('gm.by', 'gm.mud', 'gm.den', 'sube.sby', 'sube.bm', 'gm.adm'), 'kocan-belge-listesi': _ustler, 'zimmetli': _hepsi, 'zimmetsiz': _ustler,
         'tanimlar': ('gm.adm',), 'rol-yetkileri': ('gm.adm',), 'ayarlar': ('gm.adm',)}
YONETIM = ('tanimlar', 'rol-yetkileri', 'ayarlar')  # yalnız Admin; tablodan değişmez


def sabit(ekran, rol):
    """Yetki tablosunda değiştirilemeyen hücre. Stok girişinde yer yalnız Genel Merkez ya da şubedir (K-05)."""
    return rol == 'gm.adm' or ekran in YONETIM or ekran == 'stok-girisi' and (rol in ALT or rol.startswith('tem.'))
def varsayilan(ekran, rol): return '' if rol not in EKRAN[ekran] else 'g' if rol == 'gm.den' else 'i'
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
