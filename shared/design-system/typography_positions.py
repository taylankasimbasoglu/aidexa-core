#!/usr/bin/env python3
"""KAR-020 tipografi konum tablosu: kapsam dosyalarındaki font-size bildirimlerini tarar,
docs/design-system/typography-positions.md tablosunu üretir ve --check ile doğrular.

Kullanım (repo kökünden):
  python3 shared/design-system/typography_positions.py --write   # tabloyu yeniden üret
  python3 shared/design-system/typography_positions.py --check   # üretilen tablo ve JSON uyumlu mu
Çıkış kodu: 0 uyumlu, 1 uyumsuz, 2 kullanım hatası.
"""
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / 'docs/design-system/typography-role-map.json'
TABLE_PATH = ROOT / 'docs/design-system/typography-positions.md'


def css_regions(path, text):
    if path.endswith('.html'):
        return [(m.start(1), m.end(1)) for m in re.finditer(r'<style[^>]*>(.*?)</style>', text, re.S)]
    return [(0, len(text))]


def scan_file(rel):
    """Bir dosyadaki her 'font-size:' değerinin (satır, sütun, ham değer) konumu; yorumlar boşlukla maskelenir."""
    text = (ROOT / rel).read_text(encoding='utf-8')
    clean = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)
    found = {}
    for a, b in css_regions(rel, clean):
        for m in re.finditer(r'(?<![-\w])font-size\s*:\s*', clean[a:b]):
            off = a + m.end()
            line = text.count('\n', 0, off) + 1
            col = off - (text.rfind('\n', 0, off) + 1) + 1
            val = re.match(r'[^;}!\s]+', text[off:]).group(0)
            found[(line, col)] = val
    return [(rel, l, c, v) for (l, c), v in found.items()]


def load_map():
    return json.loads(MAP_PATH.read_text(encoding='utf-8'))


def scope_files(m):
    return sorted({u['dosya'] for u in m['usages']} | {n['dosya'] for n in m['main_yeni_kullanimlar']})


def scan_all(m):
    rows = []
    for rel in scope_files(m):
        rows.extend(scan_file(rel))
    return sorted(rows, key=lambda r: (r[0], r[1], r[2]))


def render(rows):
    out = ['# KAR-020 tipografi konum tablosu', '',
           'Bu dosya `shared/design-system/typography_positions.py --write` ile üretilir; elle düzenlenmez.', '',
           f'Toplam font-size bildirimi: {len(rows)}', '',
           '| No | Dosya | Satır | Sütun | Ham değer |', '|---|---|---|---|---|']
    for i, (rel, l, c, v) in enumerate(rows, 1):
        out.append(f'| {i} | {rel} | {l} | {c} | {v} |')
    return '\n'.join(out) + '\n'


def json_positions(m):
    pos = {}
    for u in m['usages']:
        pos[(u['dosya'], u['satir'], u['sutun'])] = u['ham_deger']
    for n in m['main_yeni_kullanimlar']:
        pos[(n['dosya'], n['satir'], n['sutun'])] = n['ham_deger']
    return pos


def check():
    m = load_map()
    rows = scan_all(m)
    failed = False

    scanned = {(r[0], r[1], r[2]): r[3] for r in rows}
    recorded = json_positions(m)
    for k in sorted(set(recorded) - set(scanned)):
        print(f'JSON konumu kaynakta yok: {k}'); failed = True
    for k in sorted(set(scanned) - set(recorded)):
        print(f'Kaynakta JSON dışı font-size: {k} = {scanned[k]}'); failed = True
    for k in sorted(set(recorded) & set(scanned)):
        if recorded[k] != scanned[k]:
            print(f'Değer farkı {k}: JSON={recorded[k]} kaynak={scanned[k]}'); failed = True

    expected = render(rows)
    if not TABLE_PATH.exists():
        print(f'{TABLE_PATH.relative_to(ROOT)} yok; --write ile üretin'); failed = True
    else:
        committed = TABLE_PATH.read_text(encoding='utf-8')
        if committed != expected:
            diff = difflib.unified_diff(committed.splitlines(), expected.splitlines(),
                                        'commit', 'üretilen', lineterm='')
            print('\n'.join(list(diff)[:60])); failed = True

    if failed:
        print('KAR-020 konum kontrolü BAŞARISIZ')
        return 1
    print(f'KAR-020 konum kontrolü TAMAM: {len(rows)} font-size bildirimi, JSON ile birebir.')
    return 0


def write():
    rows = scan_all(load_map())
    TABLE_PATH.write_text(render(rows), encoding='utf-8')
    print(f'{TABLE_PATH.relative_to(ROOT)} yazıldı: {len(rows)} satır')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        sys.exit(check())
    if sys.argv[1:] == ['--write']:
        sys.exit(write())
    print(__doc__)
    sys.exit(2)
