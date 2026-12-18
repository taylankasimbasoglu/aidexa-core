#!/usr/bin/env python3
"""EXA-61 / DS-04 / KAR-014: merkezi simge sözlüğü, tek SVG sprite ve katalog üreticisi.

Kaynaklar (icons.manifest.json):
  ui  -> shared/design-system/icons/src/ui/*.svg + aliases.json (V10 ortak icon() çizimleri)
  art -> portal/assets/*.svg (özgün renkli çizimler; dosya ve eski yollar yalnız okunur)

Tek çalıştırmada aynı sürüm kimliğiyle üretilenler:
  dist/icon-dictionary.json, dist/aidexa-icons.svg, dist/icon-catalog.json ve
  portal/portal.js içindeki AIDX-ICONS bölgesi (ortak icon() bileşeninin sözlüğü).

Kontroller (hepsi toplanır, biri bile varsa üretim yapılmaz):
  hatali-kaynak, yinelenen-anahtar, ayni-cizim, eksik-esleme, id-cakismasi

Kullanım:
  python3 shared/design-system/icons/build_icons.py            # üret
  python3 shared/design-system/icons/build_icons.py --check    # yalnız doğrula, kayıtlı çıktılar güncel mi
  --root DIR: depo kökü yerine başka bir kök (testlerde geçici kopya)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = 'http://www.w3.org/2000/svg'
XLINK_NS = 'http://www.w3.org/1999/xlink'
KEY_RE = re.compile(r'^[a-z][a-zA-Z0-9-]*$')
FORBIDDEN_TAGS = {'script', 'foreignObject', 'iframe', 'image', 'audio', 'video', 'style'}
REGION_BEGIN = '/* AIDX-ICONS:BEGIN'
REGION_END = '/* AIDX-ICONS:END */'
ROOT_DEFAULT = Path(__file__).resolve().parents[3]

# Katalog anahtarlarının V10'da göründüğü yüzeyler (portal.js'deki icon(g.icon)/icon(a.icon) çağrıları).
GROUP_SURFACES = ['sol menü modül düğmesi', 'flyout başlığı', 'genel arama sonucu']
APP_SURFACES = ['flyout uygulama satırı', 'uygulama kartı (pano/modül sayfası)', 'modül sekmesi menüsü', 'genel arama sonucu', 'bildirim listesi']


class IconError(Exception):
    def __init__(self, problems):
        self.problems = problems
        super().__init__('\n'.join(f'[{c}] {m}' for c, m in problems))


def local(tag):
    return tag.split('}', 1)[-1] if isinstance(tag, str) else ''


def no_dup_pairs(path, problems):
    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                problems.append(('yinelenen-anahtar', f'{path}: "{k}" anahtarı birden fazla tanımlı'))
            seen[k] = v
        return seen
    return hook


def parse_svg(path: Path, rel: str, problems):
    raw = path.read_text(encoding='utf-8')
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        problems.append(('hatali-kaynak', f'{rel}: XML çözümlenemedi ({e})'))
        return None, raw
    if root.tag != f'{{{SVG_NS}}}svg':
        problems.append(('hatali-kaynak', f'{rel}: kök öğe SVG ad alanında <svg> değil'))
        return None, raw
    for el in root.iter():
        name = local(el.tag)
        if name in FORBIDDEN_TAGS:
            problems.append(('hatali-kaynak', f'{rel}: izin verilmeyen öğe <{name}>'))
        for attr, val in el.attrib.items():
            a = local(attr)
            if a.lower().startswith('on'):
                problems.append(('hatali-kaynak', f'{rel}: olay özniteliği {a}'))
            if a == 'href' and not val.startswith('#'):
                problems.append(('hatali-kaynak', f'{rel}: dış bağlantı {val}'))
            if 'javascript:' in val.lower():
                problems.append(('hatali-kaynak', f'{rel}: javascript: içeriği'))
    return root, raw


def inner_markup(raw: str) -> str:
    start = re.search(r'<svg\b[^>]*>', raw)
    end = raw.rstrip().rfind('</svg>')
    return raw[start.end():end]


def ids_and_refs(root):
    ids, refs = [], set()
    for el in root.iter():
        for attr, val in el.attrib.items():
            a = local(attr)
            if a == 'id':
                ids.append(val)
            if a == 'href' and val.startswith('#'):
                refs.add(val[1:])
            refs.update(re.findall(r'url\(#([^)]+)\)', val))
    return ids, refs


def norm(markup: str) -> str:
    """Çizimin biçimden bağımsız kanonik biçimi: öğe ağacı, sıralı öznitelikler, boşluklar yok sayılır."""
    try:
        root = ET.fromstring(f'<g xmlns="{SVG_NS}" xmlns:xlink="{XLINK_NS}">{markup}</g>')
    except ET.ParseError:
        return re.sub(r'\s+', ' ', markup).strip()

    def canon(el):
        attrs = ','.join(f'{local(a)}={re.sub(chr(92) + "s+", " ", v).strip()}' for a, v in sorted(el.attrib.items()))
        return f'{local(el.tag)}[{attrs}]({"".join(canon(c) for c in el)}){(el.text or "").strip()}'
    return canon(root)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- JS kullanım tarayıcısı
def _skip_string(s, i):
    q = s[i]
    i += 1
    while i < len(s):
        c = s[i]
        if c == '\\':
            i += 2
            continue
        if q == '`' and s.startswith('${', i):
            i = _skip_balanced(s, i + 1, '{', '}')
            continue
        if c == q:
            return i + 1
        i += 1
    return i


def _skip_balanced(s, i, op, cl):
    """s[i]==op; kapanışın bir sonraki indeksini döndürür (dize ve şablonlar atlanır)."""
    depth = 0
    while i < len(s):
        c = s[i]
        if c in '\'"`':
            i = _skip_string(s, i)
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return i


def _split_top(s):
    parts, cur, i, depth = [], 0, 0, 0
    while i < len(s):
        c = s[i]
        if c in '\'"`':
            i = _skip_string(s, i)
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
        elif c == ',' and depth == 0:
            parts.append(s[cur:i].strip())
            cur = i + 1
        i += 1
    parts.append(s[cur:].strip())
    return parts


def _literals(expr):
    return re.findall(r"'([A-Za-z][A-Za-z0-9-]*)'", expr) if not expr.startswith('`') else []


def _array_items(expr):
    expr = expr.strip()
    if not expr.startswith('['):
        return []
    return _split_top(expr[1:_skip_balanced(expr, 0, '[', ']') - 1])


def scan_js(text: str, rel: str):
    """portal.js'te simge anahtarı geçen çağrı yerleri: (anahtar|None, bağlam, satır, ifade)."""
    out = []
    line = lambda i: text.count('\n', 0, i) + 1
    for m in re.finditer(r'(?<![\w.$])(icon|btn|panel|kpis)\(', text):
        if text[max(0, m.start() - 9):m.start()] == 'function ':
            continue
        start = m.end() - 1
        args = _split_top(text[start + 1:_skip_balanced(text, start, '(', ')') - 1])
        fn = m.group(1)
        if fn == 'icon':
            exprs = [(args[0], 'icon()')]
        elif fn in ('btn', 'panel'):
            exprs = [(args[1], f'{fn}() simgesi')] if len(args) > 1 else []
        else:
            exprs = [(item[2], 'kpis() kartı') for item in map(_array_items, _array_items(args[0])) if len(item) > 2]
        for expr, ctx in exprs:
            lits = _literals(expr)
            if lits:
                out += [(k, ctx, line(m.start()), expr) for k in lits]
            elif fn == 'icon':
                out.append((None, ctx, line(m.start()), expr))
    m = re.search(r'const tasks=\[', text)
    if m:
        for item in map(_array_items, _array_items(text[m.end() - 1:])):
            if len(item) > 1:
                out += [(k, 'görev satırı', line(m.start()), item[1]) for k in _literals(item[1])]
    for m in re.finditer(r'apps:\[\[', text):
        for item in map(_array_items, _array_items(text[m.end() - 2:])):
            if len(item) > 2:
                out += [(k, 'personel sanal modülü', line(m.start()), item[2]) for k in _literals(item[2])]
    return [dict(key=k, context=c, source=f'{rel}:{ln}', expr=e) for k, c, ln, e in out]


# --------------------------------------------------------------------------- üretim
def load(root: Path):
    problems = []
    manifest_path = root / 'shared/design-system/icons/icons.manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'), object_pairs_hook=no_dup_pairs('icons.manifest.json', problems))
    ui_cfg, art_cfg = manifest['sets']['ui'], manifest['sets']['art']
    frame = ui_cfg['frame']

    # ---- ui seti
    ui, lower = {}, {}
    for f in sorted((root / ui_cfg['dir']).glob('*.svg')):
        rel = f'{ui_cfg["dir"]}/{f.name}'
        key = f.stem
        if not KEY_RE.match(key):
            problems.append(('hatali-kaynak', f'{rel}: geçersiz anahtar adı "{key}"'))
            continue
        if key.lower() in lower:
            problems.append(('yinelenen-anahtar', f'{rel}: "{key}" anahtarı "{lower[key.lower()]}" ile çakışıyor (büyük/küçük harf)'))
            continue
        el, raw = parse_svg(f, rel, problems)
        if el is None:
            continue
        attrs = {local(a): v for a, v in el.attrib.items()}
        if attrs != frame:
            problems.append(('hatali-kaynak', f'{rel}: kök öznitelikleri ortak çerçeveyle aynı değil ({attrs})'))
            continue
        ids, _ = ids_and_refs(el)
        if ids:
            problems.append(('id-cakismasi', f'{rel}: satır içi ui simgesinde id kullanılamaz (aynı sayfada tekrarlanır): {ids}'))
            continue
        lower[key.lower()] = key
        body = inner_markup(raw)
        ui[key] = dict(key=key, markup=body, source=rel, sha256=sha(f.read_bytes()))
    alias_path = root / ui_cfg['aliases']
    aliases = json.loads(alias_path.read_text(encoding='utf-8'), object_pairs_hook=no_dup_pairs(ui_cfg['aliases'], problems))
    for a, t in sorted(aliases.items()):
        if not KEY_RE.match(a):
            problems.append(('hatali-kaynak', f'{ui_cfg["aliases"]}: geçersiz takma ad "{a}"'))
        if a.lower() in lower:
            problems.append(('yinelenen-anahtar', f'{ui_cfg["aliases"]}: takma ad "{a}" bir çizim anahtarıyla aynı'))
        if t not in ui:
            problems.append(('eksik-esleme', f'{ui_cfg["aliases"]}: "{a}" -> "{t}" hedef çizim yok'))
    if ui_cfg['fallback'] not in ui:
        problems.append(('eksik-esleme', f'varsayılan çizim "{ui_cfg["fallback"]}" yok'))
    seen = {}
    for k, v in ui.items():
        n = norm(v['markup'])
        if n in seen:
            problems.append(('ayni-cizim', f'ui: "{k}" ile "{seen[n]}" aynı çizim; ikinci anahtarı aliases.json ile tanımlayın'))
        else:
            seen[n] = k

    # ---- art seti (özgün dosyalar yalnız okunur)
    art, alower = {}, {}
    for f in sorted((root / art_cfg['dir']).glob('*.svg')):
        rel = f'{art_cfg["dir"]}/{f.name}'
        key = f.stem
        if not KEY_RE.match(key):
            problems.append(('hatali-kaynak', f'{rel}: geçersiz anahtar adı "{key}"'))
            continue
        if key.lower() in alower:
            problems.append(('yinelenen-anahtar', f'{rel}: "{key}" anahtarı "{alower[key.lower()]}" ile çakışıyor (büyük/küçük harf)'))
            continue
        el, raw = parse_svg(f, rel, problems)
        if el is None:
            continue
        vb = el.attrib.get('viewBox')
        if not vb or len(vb.split()) != 4:
            problems.append(('hatali-kaynak', f'{rel}: viewBox eksik veya hatalı'))
            continue
        ids, refs = ids_and_refs(el)
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            problems.append(('id-cakismasi', f'{rel}: simge içinde yinelenen id {dup}'))
            continue
        missing = sorted(refs - set(ids))
        if missing:
            problems.append(('hatali-kaynak', f'{rel}: tanımsız iç başvuru {missing}'))
            continue
        alower[key.lower()] = key
        data = f.read_bytes()
        art[key] = dict(key=key, markup=inner_markup(raw), viewBox=vb, ids=ids, source=rel,
                        legacy_url=art_cfg['legacy_url_prefix'] + f.name, sha256=sha(data), drawing=sha(norm(inner_markup(raw)).encode()))
    declared = {}
    for grp in art_cfg['same_drawing']:
        for k in grp:
            if k not in art:
                problems.append(('eksik-esleme', f'same_drawing: "{k}" kaynağı yok'))
            declared[k] = grp[0]
    by_drawing = {}
    for k, v in art.items():
        by_drawing.setdefault(v['drawing'], []).append(k)
    for keys in by_drawing.values():
        canon = {declared.get(k) for k in keys}
        if len(keys) > 1 and (None in canon or len(canon) != 1):
            problems.append(('ayni-cizim', f'art: aynı çizim {sorted(keys)} manifestte aynı grup olarak tanımlı değil'))
    for grp in art_cfg['same_drawing']:
        if all(k in art for k in grp) and len({art[k]['drawing'] for k in grp}) != 1:
            problems.append(('ayni-cizim', f'same_drawing {grp}: çizimler artık aynı değil'))

    # ---- katalog ve kullanım yerleri
    catalog = json.loads((root / manifest['catalog_source']).read_text(encoding='utf-8'))
    resolves = lambda k: k in ui or aliases.get(k) in ui
    fb_keys = manifest['default_fallbacks']['keys']
    records = []
    for g in catalog:
        records.append(dict(kind='modül', id=g['id'], code=g.get('code'), title=g['title'], icon=g['icon'], asset=g.get('asset'), surfaces=GROUP_SURFACES))
        for a in g['apps']:
            records.append(dict(kind='uygulama', id=a['id'], code=a.get('code'), title=a['title'], icon=a['icon'], asset=a.get('asset'), group=g['id'], surfaces=APP_SURFACES))
    used_fb = set()
    for r in records:
        if not resolves(r['icon']):
            if r['icon'] in fb_keys:
                used_fb.add(r['icon'])
            else:
                problems.append(('eksik-esleme', f'{manifest["catalog_source"]}: {r["id"]} "{r["icon"]}" anahtarının çizimi/takma adı yok ve onaylı varsayılan listesinde değil'))
        if r['asset'] and Path(r['asset']).stem not in art:
            problems.append(('eksik-esleme', f'{manifest["catalog_source"]}: {r["id"]} asset "{r["asset"]}" bulunamadı'))
    for k in fb_keys:
        if resolves(k):
            problems.append(('eksik-esleme', f'default_fallbacks: "{k}" artık çözümleniyor; onaylı varsayılan listesinden çıkarın'))
        elif k not in used_fb:
            problems.append(('eksik-esleme', f'default_fallbacks: "{k}" katalogda kullanılmıyor'))
    usages = []
    for src in manifest['usage_sources']:
        p = root / src
        if not p.exists():
            continue
        text = p.read_text(encoding='utf-8')
        if src.endswith('.js'):
            usages += scan_js(text, src)
        for m in re.finditer(r'data-icon="([^"]+)"', text):
            usages.append(dict(key=m.group(1), context='data-icon', source=f'{src}:{text.count(chr(10), 0, m.start()) + 1}', expr=m.group(0)))
        for m in re.finditer(re.escape(art_cfg['legacy_url_prefix']) + r'([\w.-]+)\.svg', text):
            usages.append(dict(key=m.group(1), set='art', context='eski yol', source=f'{src}:{text.count(chr(10), 0, m.start()) + 1}', expr=m.group(0)))
    for u in usages:
        if u['key'] is None:
            continue
        if u.get('set') == 'art':
            if u['key'] not in art:
                problems.append(('eksik-esleme', f'{u["source"]}: eski yol {u["expr"]} kaynağı yok'))
        elif not resolves(u['key']):
            problems.append(('eksik-esleme', f'{u["source"]}: "{u["key"]}" simgesi sözlükte yok ({u["context"]})'))
    if problems:
        raise IconError(problems)
    return manifest, ui, aliases, art, records, usages


def version_of(root: Path, manifest, ui, aliases, art):
    h = hashlib.sha256()
    h.update(json.dumps(manifest, sort_keys=True, ensure_ascii=False).encode())
    h.update(json.dumps(aliases, sort_keys=True).encode())
    for k in sorted(ui):
        h.update(f'ui:{k}:{ui[k]["sha256"]}'.encode())
    for k in sorted(art):
        h.update(f'art:{k}:{art[k]["sha256"]}'.encode())
    return 'ds04-' + h.hexdigest()[:12]


def scope_ids(key, markup):
    pre = f'aidx-art-{key}--'
    markup = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{pre}{m.group(1)}"', markup)
    markup = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{pre}{m.group(1)})', markup)
    return re.sub(r'((?:xlink:)?href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{pre}{m.group(2)}"', markup)


def js_object(d):
    for k, v in d.items():
        if re.search(r"['\\\n]", k + v):
            raise IconError([('hatali-kaynak', f'"{k}": tek tırnak, ters bölü veya satır sonu içeremez')])
    return '{' + ','.join(f"'{k}':'{v}'" for k, v in d.items()) + '}'


def build(root: Path):
    manifest, ui, aliases, art, records, usages = load(root)
    ver = version_of(root, manifest, ui, aliases, art)
    ui_cfg, art_cfg = manifest['sets']['ui'], manifest['sets']['art']
    frame = ui_cfg['frame']
    canon = {k: grp[0] for grp in art_cfg['same_drawing'] for k in grp}

    # sözlük
    entries = []
    for k in sorted(ui):
        entries.append(dict(id=f'ui/{k}', set='ui', key=k, symbol=f'aidx-ui-{k}', source=ui[k]['source'], sha256=ui[k]['sha256']))
    for a in sorted(aliases):
        entries.append(dict(id=f'ui/{a}', set='ui', key=a, alias_of=aliases[a], symbol=f'aidx-ui-{aliases[a]}'))
    for k in sorted(art):
        c = canon.get(k, k)
        e = dict(id=f'art/{k}', set='art', key=k, symbol=f'aidx-art-{c}', source=art[k]['source'], legacy_url=art[k]['legacy_url'], viewBox=art[k]['viewBox'], sha256=art[k]['sha256'])
        if c != k:
            e['same_drawing_as'] = c
        entries.append(e)
    dictionary = dict(version=ver, generator='shared/design-system/icons/build_icons.py', fallback=f'ui/{ui_cfg["fallback"]}',
                      counts=dict(ui=len(ui), ui_aliases=len(aliases), art=len(art), art_unique=len({canon.get(k, k) for k in art})), entries=entries)

    # sprite (tek dosya, simge içi id'ler simge adıyla kapsamlanır)
    frame_attrs = ' '.join(f'{a}="{v}"' for a, v in frame.items())
    sym = [f'<symbol id="aidx-ui-{k}" {frame_attrs}>{ui[k]["markup"]}</symbol>' for k in sorted(ui)]
    sym += [f'<symbol id="aidx-art-{k}" viewBox="{art[k]["viewBox"]}">{scope_ids(k, art[k]["markup"])}</symbol>'
            for k in sorted(art) if canon.get(k, k) == k]
    sprite = (f'<svg xmlns="http://www.w3.org/2000/svg" data-aidx-icons-version="{ver}">'
              f'<!-- AIDEXA CORE simge sprite · {ver} · build_icons.py üretir, elle düzenlemeyin -->\n'
              + '\n'.join(sym) + '\n</svg>\n')

    # katalog
    resolve = lambda k: k if k in ui else aliases.get(k)
    fb = ui_cfg['fallback']
    by_key = {}
    for u in usages:
        if u['key'] is not None:
            by_key.setdefault(('art' if u.get('set') == 'art' else 'ui', u['key']), []).append(dict(source=u['source'], context=u['context']))
    for r in records:
        by_key.setdefault(('ui', r['icon']), []).append(dict(source=f'{manifest["catalog_source"]}#{r["id"]}', context=f'{r["kind"]}: ' + ', '.join(r['surfaces'])))
        if r['asset']:
            by_key.setdefault(('art', Path(r['asset']).stem), []).append(dict(source=f'{manifest["catalog_source"]}#{r["id"]}', context=f'{r["kind"]} asset alanı (V10 bugün göstermiyor)'))
    cat_entries = []
    for e in entries:
        ce = dict(e)
        ce['usages'] = by_key.get((e['set'], e['key']), [])
        cat_entries.append(ce)
    fallback_records = []
    for r in records:
        if resolve(r['icon']) is None:
            art_key = Path(r['asset']).stem if r['asset'] else None
            fallback_records.append(dict(
                kind=r['kind'], id=r['id'], code=r['code'], title=r['title'], icon=r['icon'],
                v10_render=f'ui/{fb} (varsayılan çizim)', rendered_symbol=f'aidx-ui-{fb}',
                art_same_key=f'art/{r["icon"]}' if r['icon'] in art else None,
                art_asset=f'art/{art_key}' if art_key else None,
                art_same_drawing=bool(art_key and r['icon'] in art and canon.get(art_key, art_key) == canon.get(r['icon'], r['icon'])),
                surfaces=r['surfaces'],
                result='Varsayılan çizim korunur; özel çizim için kullanıcı onayı bekleniyor (yeni simge/görünüm).'))
    unused_ui = sorted(k for k in ui if not by_key.get(('ui', k)) and not any(aliases[a] == k and by_key.get(('ui', a)) for a in aliases) and k != fb)
    catalog = dict(version=ver, generator='shared/design-system/icons/build_icons.py', fallback=f'ui/{fb}',
                   counts=dict(dictionary['counts'], catalog_records=len(records), default_fallback_records=len(fallback_records),
                               default_fallback_keys=len({r['icon'] for r in fallback_records})),
                   default_fallbacks=fallback_records,
                   art_same_drawing=art_cfg['same_drawing'],
                   ui_without_usage=unused_ui,
                   dynamic_call_sites=sorted({u['source'] + ' ' + u['expr'] for u in usages if u['key'] is None}),
                   entries=cat_entries)

    # çalışma zamanı bölgesi (ortak icon() bileşeninin sözlüğü)
    paths = {k: ui[k]['markup'] for k in sorted(ui)}
    region = (f'{REGION_BEGIN} sürüm {ver} · kaynak shared/design-system/icons · build_icons.py üretir, elle düzenlemeyin */\n'
              f"const ICON_VERSION='{ver}';\n"
              f'const paths={js_object(paths)};\n'
              f'const aliases={js_object(dict(sorted(aliases.items())))};\n'
              f'{REGION_END}')
    js_path = root / manifest['outputs']['runtime']
    js = js_path.read_text(encoding='utf-8')
    b, e = js.find(REGION_BEGIN), js.find(REGION_END)
    if b < 0 or e < b:
        raise IconError([('hatali-kaynak', f'{manifest["outputs"]["runtime"]}: AIDX-ICONS bölge işaretleri yok')])
    new_js = js[:b] + region + js[e + len(REGION_END):]

    # bağımsız çalışma zamanı modülü (portal.js yüklemeyen sayfalar için; aynı sözlük ve icon())
    frame_js = ''.join(f' {a}="{v}"' for a, v in frame.items() if a != 'viewBox')  # viewBox ayrıca yazılır
    module_js = (f'/* AIDX-ICONS module · sürüm {ver} · kaynak shared/design-system/icons · build_icons.py üretir, elle düzenlemeyin */\n'
                 f"(()=>{{'use strict';\n"
                 f"const ICON_VERSION='{ver}';\n"
                 f'const paths={js_object(paths)};\n'
                 f'const aliases={js_object(dict(sorted(aliases.items())))};\n'
                 f'function icon(k){{return `<svg viewBox="{frame["viewBox"]}"{frame_js} aria-hidden="true">${{paths[k]||paths[aliases[k]]||paths.file}}</svg>`}}\n'
                 f'window.AIDX_ICONS={{version:ICON_VERSION,icon}};\n}})();\n')

    dump = lambda o: json.dumps(o, ensure_ascii=False, indent=1) + '\n'
    return ver, {
        manifest['outputs']['dictionary']: dump(dictionary),
        manifest['outputs']['sprite']: sprite,
        manifest['outputs']['catalog']: dump(catalog),
        manifest['outputs']['runtime']: new_js,
        manifest['outputs']['runtime_module']: module_js,
        manifest['outputs']['people_runtime']: module_js,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', type=Path, default=ROOT_DEFAULT)
    ap.add_argument('--check', action='store_true', help='yalnız doğrula; kayıtlı çıktılar güncel değilse 1 döner')
    args = ap.parse_args(argv)
    try:
        ver, outputs = build(args.root)
    except IconError as e:
        print(e, file=sys.stderr)
        return 2
    stale = [p for p, c in outputs.items() if not (args.root / p).exists() or (args.root / p).read_text(encoding='utf-8') != c]
    if args.check:
        for p in stale:
            print(f'güncel değil: {p}', file=sys.stderr)
        print(f'{ver}: {"güncel" if not stale else str(len(stale)) + " çıktı güncel değil"}')
        return 1 if stale else 0
    for p in stale:
        (args.root / p).parent.mkdir(parents=True, exist_ok=True)
        (args.root / p).write_text(outputs[p], encoding='utf-8')
    print(f'{ver}: {len(stale)} çıktı yazıldı, {len(outputs) - len(stale)} zaten güncel')
    return 0


if __name__ == '__main__':
    sys.exit(main())
