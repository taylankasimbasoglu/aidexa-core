#!/usr/bin/env python3
"""EXA-121 / KAR-014: İnsan Kaynakları ekranlarındaki 24x24 çizgi simgelerin sözlüğü (ik seti).

Kaynak: shared/design-system/icons/src/ik/*.svg (V10 'ui' setinde aynısı bulunmayan çizimler).
Çıktı:  dist/ik-icon-dictionary.json, dist/ik-icons.svg ve bileşen kataloğunun simge listesi.
V10 sözlüğü (portal.js, aidx-icons.js) bu setten etkilenmez.

  python3 shared/design-system/icons/ik_icons.py            # üret
  python3 shared/design-system/icons/ik_icons.py --check    # çıktılar güncel mi, her ekran simgesi sözlükte mi
"""
import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import build_icons as B

ROOT = Path(__file__).resolve().parents[3]
SRC = 'shared/design-system/icons/src/ik'
OUT_DICT = 'shared/design-system/icons/dist/ik-icon-dictionary.json'
OUT_SPRITE = 'shared/design-system/icons/dist/ik-icons.svg'
CATALOG = 'aidexa_people/static/design-catalog.html'
BEGIN, END = '<!-- IK-ICONS:BEGIN (ik_icons.py üretir, elle düzenlemeyin) -->', '<!-- IK-ICONS:END -->'
FRAME = {'viewBox': '0 0 24 24', 'fill': 'none', 'stroke': 'currentColor', 'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}
SCREENS = 'portal/insan_kaynaklari'
# Örnek ekranlar kaldırılacak; mobil ekranlar Versiyon 3'te (A-258).
# renkli-simge.js: 64x64 renkli takım; renkli_simgeler.py üretir ve kendi kaynağıyla denetler (KAR-053).
SKIP = re.compile(r'^Mobil|Ornek\.dc\.html$|^renkli-simge\.js$')
NUM = re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?')
ARITY = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, A=7, Z=0)
PATH_LITERAL = re.compile(r'[Mm] ?[-\d.][MmLlHhVvCcSsQqTtAaZz\d\s.,-]*')


def fmt(x):
    return ('%.4f' % float(x)).rstrip('0').rstrip('.') if float(x) else '0'


def path_tokens(d):
    """Yol verisinin yazımdan bağımsız biçimi (3.500 = 3.5, bitişik yay bayrakları, örtük tekrarlar)."""
    out, i, cmd, first = [], 0, None, True
    d = d.strip()
    while True:
        m = re.compile(r'[\s,]*').match(d, i)
        i = m.end()
        if i >= len(d):
            return out
        if d[i].isalpha():
            cmd, i = d[i], i + 1
            if cmd.upper() not in ARITY:
                raise ValueError(d)
            if cmd in 'Zz':
                out.append('Z')
                continue
        elif cmd is None or cmd in 'Zz':
            raise ValueError(d)
        args = []
        for n in range(ARITY[cmd.upper()]):
            i = re.compile(r'[\s,]*').match(d, i).end()
            if cmd in 'Aa' and n in (3, 4):
                if d[i:i + 1] not in ('0', '1'):
                    raise ValueError(d)
                args.append(d[i])
                i += 1
                continue
            m = NUM.match(d, i)
            if not m:
                raise ValueError(d)
            args.append(fmt(m.group()))
            i = m.end()
        out.append(('M' if first and cmd == 'm' else cmd) + ' '.join(args))
        first = False
        cmd = {'M': 'L', 'm': 'l'}.get(cmd, cmd)


def canon(markup):
    """Çizimin kanonik anahtarı; ardışık sade <path> öğeleri tek yol sayılır."""
    out, run = [], []
    body = re.sub(r'></(?:path|circle|rect|line|polyline|polygon|ellipse)>', '/>', markup)
    if re.sub(r'<[^>]*/>', '', body).strip():
        raise ValueError(markup)
    for tag, attrs in re.findall(r'<(\w+)\s*([^>]*?)/>', body):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
        a.pop('class', None)
        if tag == 'path' and list(a) == ['d']:
            run += path_tokens(a['d'])
            continue
        if run:
            out.append(' '.join(run))
            run = []
        val = lambda k, v: ' '.join(path_tokens(v)) if k == 'd' else fmt(v) if NUM.fullmatch(v) else v
        out.append(tag + '(' + ','.join(f'{k}={val(k, a[k])}' for k in sorted(a)) + ')')
    if run:
        out.append(' '.join(run))
    return '|'.join(out)


def screen_icons(text):
    """Bir ekranın metnindeki simge çizimleri: (çizim, satır). Değişkenli çizimlerin değerleri dize olarak ayrıca bulunur."""
    flat = text.replace('\\"', '"').replace('\\/', '/')
    line = lambda i: flat.count('\n', 0, i) + 1
    found = []
    spans = []
    for m in re.finditer(r'<svg\b([^>]*)>(.*?)</svg>', flat, re.S):
        spans.append(m.span())
        if 'viewBox="0 0 24 24"' in m.group(1) and m.group(2).lstrip().startswith('<') and '{{' not in m.group(2) and '${' not in m.group(2):
            found.append((re.sub(r'\s+', ' ', m.group(2)).strip(), line(m.start())))
    for m in re.finditer(r'%3Csvg.*?%3C/svg%3E', flat):
        s = unquote(m.group()).replace("'", '"')
        if 'viewBox="0 0 24 24"' in s:
            found.append((B.inner_markup(s), line(m.start())))
    inside = lambda i: any(a <= i < b for a, b in spans)
    for m in re.finditer(r"(['\"`])((?:<(?:path|circle|rect)\b[^<>]*/>)+)\1", flat.replace("'\"'", '   ')):
        if '${' not in m.group(2) and not inside(m.start()):
            found.append((m.group(2), line(m.start())))
    for m in re.finditer(r"(?<![=\w])(['\"])([Mm] ?[-\d.][^'\"]*)\1", flat):
        if PATH_LITERAL.fullmatch(m.group(2)) and re.search(r'[A-Za-z]', m.group(2)[1:]):
            found.append((f'<path d="{m.group(2)}"/>', line(m.start())))
    return found


def bare_icons(text):
    """Çizimi <path> içinde olmayan (tarayıcıda boş görünen) simgelerin satırları."""
    flat = text.replace('\\"', '"').replace('\\/', '/')
    return [flat.count('\n', 0, m.start()) + 1 for m in re.finditer(r'<svg\b[^>]*viewBox="0 0 24 24"[^>]*>\s*[Mm] ?[-\d.]', flat)]


def screens(root=ROOT):
    base = root / SCREENS
    for p in sorted(base.glob('ekranlar/*.html')) + sorted(base.glob('*.js')) + sorted((root / 'portal/marka').glob('*.js')) + sorted((root / 'portal/filo').glob('*.js')):
        if not SKIP.search(p.name):
            yield p


def usage(root=ROOT):
    """{kanonik çizim: {'markup', 'screens'}}"""
    use = {}
    for p in screens(root):
        for markup, ln in screen_icons(p.read_text(encoding='utf-8')):
            e = use.setdefault(canon(markup), dict(markup=markup, screens={}))
            e['screens'].setdefault(p.name.replace('.dc.html', ''), ln)
    return use


def load(root=ROOT):
    problems, ik, seen = [], {}, {}
    ui = {f.stem: dict(markup=B.inner_markup(f.read_text(encoding='utf-8'))) for f in sorted((root / 'shared/design-system/icons/src/ui').glob('*.svg'))}
    ui_by = {canon(v['markup']): k for k, v in ui.items()}
    for f in sorted((root / SRC).glob('*.svg')):
        rel = f'{SRC}/{f.name}'
        el, raw = B.parse_svg(f, rel, problems)
        if not B.KEY_RE.match(f.stem):
            problems.append(('hatali-kaynak', f'{rel}: geçersiz anahtar adı'))
        if el is None:
            continue
        if {B.local(a): v for a, v in el.attrib.items()} != FRAME:
            problems.append(('hatali-kaynak', f'{rel}: kök öznitelikleri ik çerçevesiyle aynı değil'))
        if B.ids_and_refs(el)[0]:
            problems.append(('id-cakismasi', f'{rel}: simgede id kullanılamaz'))
        body = B.inner_markup(raw)
        c = canon(body)
        if c in ui_by:
            problems.append(('ayni-cizim', f'{rel}: ui/{ui_by[c]} ile aynı çizim; ui simgesi kullanılmalı'))
        if c in seen:
            problems.append(('ayni-cizim', f'{rel}: ik/{seen[c]} ile aynı çizim'))
        seen[c] = f.stem
        ik[f.stem] = dict(markup=body, canon=c, sha256=B.sha(f.read_bytes()))
    use = usage(root)
    for c, e in use.items():
        if c not in seen and c not in ui_by:
            where = ', '.join(f'{k}:{ln}' for k, ln in e['screens'].items())
            problems.append(('eksik-esleme', f'{where}: simge sözlükte yok: {e["markup"][:160]}'))
    for p in screens(root):
        for ln in bare_icons(p.read_text(encoding='utf-8')):
            problems.append(('hatali-kaynak', f'{p.name}:{ln}: çizim <path> içinde değil, simge boş görünür'))
    for k, v in ik.items():
        if v['canon'] not in use:
            problems.append(('eksik-esleme', f'{SRC}/{k}.svg: hiçbir İnsan Kaynakları ekranında kullanılmıyor'))
    if problems:
        raise B.IconError(problems)
    return ik, {ui_by[c]: ui[ui_by[c]] for c in use if c in ui_by}, use, seen, ui_by


def build(root=ROOT):
    ik, shared, use, seen, ui_by = load(root)
    h = hashlib.sha256(''.join(f'{k}:{ik[k]["sha256"]};' for k in sorted(ik)).encode())
    ver = 'ik-' + h.hexdigest()[:12]
    entries = []
    for c, e in use.items():
        key = seen.get(c)
        ref = f'ik/{key}' if key else f'ui/{ui_by[c]}'
        entries.append(dict(id=ref, symbol='aidx-' + ref.replace('/', '-'), source=f'{SRC}/{key}.svg' if key else f'shared/design-system/icons/src/ui/{ui_by[c]}.svg', screens=sorted(e['screens'])))
    entries.sort(key=lambda e: e['id'])
    dictionary = dict(version=ver, generator='shared/design-system/icons/ik_icons.py', frame=FRAME,
                      note='stroke-width ekranda yerine göre 1.65-3 arasında verilir; sözlük çizimi tutar.',
                      counts=dict(ik=len(ik), ui_shared=len(shared)), entries=entries)
    attrs = ' '.join(f'{a}="{v}"' for a, v in FRAME.items())
    sprite = (f'<svg xmlns="http://www.w3.org/2000/svg" data-aidx-icons-version="{ver}"><!-- ik_icons.py üretir, elle düzenlemeyin -->\n'
              + '\n'.join(f'<symbol id="aidx-ik-{k}" {attrs}>{ik[k]["markup"]}</symbol>' for k in sorted(ik)) + '\n</svg>\n')
    drawings = {**{f'ik/{k}': v['markup'] for k, v in ik.items()}, **{f'ui/{k}': v['markup'] for k, v in shared.items()}}
    items = ''.join(f'<li><svg {attrs} aria-hidden="true">{drawings[e["id"]]}</svg><code>{html.escape(e["id"])}</code></li>\n' for e in entries)
    page = (root / CATALOG).read_text(encoding='utf-8')
    a, b = page.index(BEGIN), page.index(END)
    page = page[:a] + BEGIN + '\n' + items + page[b:]
    return ver, {OUT_DICT: json.dumps(dictionary, ensure_ascii=False, indent=1) + '\n', OUT_SPRITE: sprite, CATALOG: page}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--root', type=Path, default=ROOT)
    a = ap.parse_args(argv)
    try:
        ver, out = build(a.root)
    except B.IconError as e:
        print(e, file=sys.stderr)
        return 2
    stale = [p for p, c in out.items() if not (a.root / p).exists() or (a.root / p).read_text(encoding='utf-8') != c]
    if not a.check:
        for p in stale:
            (a.root / p).write_text(out[p], encoding='utf-8')
    print(f'{ver}: {len(stale)} çıktı ' + ('güncel değil' if a.check else 'yazıldı'))
    return 1 if a.check and stale else 0


if __name__ == '__main__':
    sys.exit(main())
