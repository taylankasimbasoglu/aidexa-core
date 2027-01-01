"""KAR-037: eski renkleri canlı karşılıklarına çevirir; eşleme listesi central-tokens.json · KAR-037.

  python shared/design-system/renk_cevir.py                 # eski renk kalan dosyaları listeler (kalırsa çıkış kodu 1)
  python shared/design-system/renk_cevir.py --yaz           # kapsamdaki ekranları çevirir
  python shared/design-system/renk_cevir.py --yaz DOSYA...  # yeni gelen prototip dosyalarını çevirir
Yalnız renk değişir: #RRGGBB (saydamlık eki korunur), url içindeki %23RRGGBB ve rgb()/rgba() yazımı.
"""
import json
import re
import sys
from pathlib import Path

DS = Path(__file__).resolve().parent
KOK = DS.parents[1]
ESLESME = {k[1:]: v[1:] for k, v in json.loads((DS / 'central-tokens.json').read_text(encoding='utf-8'))['decisions']['KAR-037']['eslesme'].items()}
UZANTI = {'.html', '.css', '.js', '.mjs', '.py', '.json', '.svg'}
# Canlı renge geçen ekranlar (kullanıcı kararı 25.12.2026). Yeni prototip alınan modülün klasörü buraya eklenir.
KAPSAM = ('portal/insan_kaynaklari', 'portal/arsiv', 'portal/filo', 'portal/belge_stok')

HEX = re.compile(r'(#|%23)([0-9a-fA-F]{6})(?=(?:[0-9a-fA-F]{2})?(?![0-9a-zA-Z_]))')
RGB = re.compile(r'(rgba?\(\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(?=\s*[,)])')

# Sayfanın kendi zemini beyazdır (KAR-036); kutu içindeki açık gri alanlar değişmez.
SAYFA = re.compile(r'(--ds-bg\s*:\s*|min-height\s*:\s*(?:100vh|\{\{k\.minH\}\})[^"{}]*?background\s*:\s*|position\s*:\s*sticky[^"{}]*?background\s*:\s*)#f3f5f7\b', re.I)
BLOK = re.compile(r'[^{}"\'<>\n]+')
ACIK = re.compile(r'background(?:-color)?\s*:\s*#(?:dbe6fc|d3e1fd|bcd1fb)\b', re.I)
ANA_YAZI = re.compile(r'((?<![-\w])color\s*:\s*)#1d63ed\b', re.I)


def cevir(metin):
    """(yeni metin, değişen renk sayısı)"""
    n = 0

    def h(m):
        nonlocal n
        y = ESLESME.get(m[2].lower())
        if not y: return m[0]
        n += 1
        return m[1] + (y.upper() if m[2] == m[2].upper() and m[2] != m[2].lower() else y)

    def r(m):
        nonlocal n
        s = [int(m[i]) for i in (2, 4, 6)]
        y = ESLESME.get('%02x%02x%02x' % tuple(s)) if max(s) < 256 else None
        if not y: return m[0]
        n += 1
        a, b, c = (int(y[i:i + 2], 16) for i in (0, 2, 4))
        return f'{m[1]}{a}{m[3]}{b}{m[5]}{c}'
    metin, z = SAYFA.subn(r'\g<1>#ffffff', RGB.sub(r, HEX.sub(h, metin)))
    n += z

    def b(m):
        # Ana mavi yazı açık mavi zeminde 4,5 okunurluğun altında kalır; aynı bildirimdeki yazı seçili yazı rengine döner.
        nonlocal n
        if not ACIK.search(m[0]): return m[0]
        y, k = ANA_YAZI.subn(r'\g<1>#1147b8', m[0])
        n += k
        return y
    return BLOK.sub(b, metin), n


def dosyalar():
    for k in KAPSAM:
        for p in sorted((KOK / k).rglob('*')):
            if p.is_file() and p.suffix in UZANTI: yield p


def main(arg):
    yaz = '--yaz' in arg
    liste = [Path(x) for x in arg if x != '--yaz'] or list(dosyalar())
    toplam = 0
    for p in liste:
        with open(p, encoding='utf-8', newline='') as f: eski = f.read()
        yeni, n = cevir(eski)
        if not n: continue
        toplam += n
        print(p, n)
        if yaz:
            with open(p, 'w', encoding='utf-8', newline='') as f: f.write(yeni)
    print(('Çevrilen' if yaz else 'Kalan') + ' eski renk:', toplam)
    return 0 if yaz or not toplam else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
