"""DS-07 / EXA-64: sunucu tarafi tema dogrulamasi (saf; veritabani ve Flask'tan bagimsiz).

Renk kurali shared/design-system/theme-color-validator.mjs ile BIREBIR aynidir: izinli alan listesi ve kontrast ciftleri
(RULES) o dosyadan okunur (tek kaynak; CC-1 sahibidir), fabrika degerleri factory-tokens.json'dan. Dosyalar okunamaz veya
bicim bozuksa ThemeRulesUnavailable yukselir (fail closed: dogrulama yapilmadan hicbir aday gecerli sayilmaz).
Tipografi (KAR-018 K3) validateTypography ile ayni kurali uygular; menu genislikleri (KAR-018 K4) yalniz tamsayi px.
Hicbir sonuc yayin yetkisi vermez (eligibleForPublish daima False); yayin karari theme.py'deki onay akisindadir."""
import json
import math
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DS_DIR = Path(__file__).resolve().parent.parent / 'shared' / 'design-system'
CONTRAST_MINIMUM = 4.5
CONTRAST_TARGET = 7
FOCUS_NON_TEXT_MINIMUM = 3   # EXA-59 / K-7: odak gostergesi non-text 3:1 (metin olarak kullanilirsa 4,5:1)

# KAR-018 K3 fabrika degeri (typography-menu-policy.json ile ayni). 18.12.2026 kullanici karari: V10 govde 14px/20px (line_height = 20/14 orani);
# onceki 13px/1,45 ve 'ilk yayinda gorunur degisiklik yok' hukmu bu kararla degisti.
TYPOGRAPHY_POLICY = {'typography': {'factory': {'font_family': "'Segoe UI',Arial,sans-serif", 'base_size_px': 14, 'line_height': 1.4286, 'line_height_px': 20},
                                    'publish_blocks': {'body_min_px': 12}}}
TYPOGRAPHY_FIELDS = ('font_family', 'base_size_px', 'line_height', 'role_scale')
FONT_FAMILY_RE = re.compile(r"[A-Za-z0-9 ',-]{1,120}")
# KAR-020 tipografi profili: rol boyutu = temel x oran; fabrika orani = fabrika px / 14 (V10 govde, 18.12.2026 karari); diger rollerin fabrika px degeri degismez.
TYPOGRAPHY_ROLES_FACTORY_PX = {'body': 14, 'small': 11, 'label': 11, 'button': 13, 'table': 12, 'card_title': 16, 'section_title': 18, 'page_title': 24, 'kpi': 24, 'menu': 13}
TYPOGRAPHY_BASE_PX = 14
TYPOGRAPHY_PROFILE_FIELDS = ('font_family', 'base_size_px', 'line_height', 'role_ratios')
BODY_MIN_PX = 12      # yayin engeli (KAR-018 K3 / KAR-020)
ROLE_MAX_PX = 32      # KAR-020 / K-T3 ust sinir
ROLE_FLOOR_PX = 8     # teknik alt sinir (mevcut en kucuk sabit kullanim 8px); kullanici karari bekliyor
# KAR-018 K4 fabrika degerleri (px). Masaustu ve mobil bagimsiz.
MENU_FACTORY = {'expanded': 248, 'expanded_max_1150': 220, 'collapsed_desktop': 72, 'compact_max_760': 64, 'mobile_expanded_max_760': 218}
MENU_MIN_PX = 40
MENU_MAX_PX = 400


class ThemeRulesUnavailable(RuntimeError):
    pass


_RULES_RE = re.compile(r'^const RULES = (\{.*?\n\});\s*$', re.S | re.M)
_FOCUS_RULES_RE = re.compile(r'^const FOCUS_RULES = (\{.*?\n\});\s*$', re.S | re.M)
_HEX6 = re.compile(r'#[0-9a-fA-F]{6}')
_HEX3 = re.compile(r'#[0-9a-fA-F]{3}')


def parse_rules(source):
    """theme-color-validator.mjs icindeki RULES nesnesi (JSON bicimli) -> {scope:{editable:[..],pairs:[[fg,bg],..]}}."""
    m = _RULES_RE.search(source if isinstance(source, str) else '')
    if not m: raise ThemeRulesUnavailable('Renk kurallari bulunamadi')
    try: rules = json.loads(m.group(1))
    except ValueError: raise ThemeRulesUnavailable('Renk kurallari okunamadi') from None
    if not isinstance(rules, dict) or not rules: raise ThemeRulesUnavailable('Renk kurallari bos')
    for scope, r in rules.items():
        if not isinstance(scope, str) or not isinstance(r, dict) or set(r) != {'editable', 'pairs'}: raise ThemeRulesUnavailable('Renk kurali bicimi')
        ed, pairs = r['editable'], r['pairs']
        if not isinstance(ed, list) or not ed or any(not isinstance(k, str) or not k or k.startswith('#') for k in ed) or len(set(ed)) != len(ed): raise ThemeRulesUnavailable('Renk kurali alanlari')
        if not isinstance(pairs, list) or any(not isinstance(p, list) or len(p) != 2 or any(not isinstance(x, str) or not (x in ed or opaque_hex(x, True)) for x in p) for p in pairs): raise ThemeRulesUnavailable('Renk kurali ciftleri')
    return rules


def parse_focus_rules(source, rules):
    """theme-color-validator.mjs icindeki FOCUS_RULES (JSON bicimli) -> {scope:{key,backgrounds,textOn}}. Bicim bozuksa fail closed."""
    m = _FOCUS_RULES_RE.search(source if isinstance(source, str) else '')
    if not m: raise ThemeRulesUnavailable('Odak kurallari bulunamadi')
    try: fr = json.loads(m.group(1))
    except ValueError: raise ThemeRulesUnavailable('Odak kurallari okunamadi') from None
    if not isinstance(fr, dict) or not fr: raise ThemeRulesUnavailable('Odak kurallari bos')
    for scope, r in fr.items():
        if scope not in rules or not isinstance(r, dict) or set(r) != {'key', 'backgrounds', 'textOn'} or r['key'] not in rules[scope]['editable']: raise ThemeRulesUnavailable('Odak kurali bicimi')
        for name in ('backgrounds', 'textOn'):
            if not isinstance(r[name], list) or any(not isinstance(x, str) or not (x in rules[scope]['editable'] or opaque_hex(x, True)) for x in r[name]): raise ThemeRulesUnavailable('Odak kurali zeminleri')
        if not r['backgrounds']: raise ThemeRulesUnavailable('Odak kurali zeminleri')
    return fr


def load_focus_rules(path=None):
    p = Path(path or DS_DIR / 'theme-color-validator.mjs')
    try: src = p.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError): raise ThemeRulesUnavailable('Renk kurallari dosyasi okunamadi') from None
    return parse_focus_rules(src, parse_rules(src))


def load_rules(path=None):
    try: src = Path(path or DS_DIR / 'theme-color-validator.mjs').read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError): raise ThemeRulesUnavailable('Renk kurallari dosyasi okunamadi') from None
    return parse_rules(src)


def load_factory(path=None):
    try: data = json.loads(Path(path or DS_DIR / 'factory-tokens.json').read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError): raise ThemeRulesUnavailable('Fabrika tokenlari okunamadi') from None
    if not isinstance(data, dict) or not isinstance(data.get('scopes'), dict): raise ThemeRulesUnavailable('Fabrika tokenlari bicimi')
    return data


def opaque_hex(v, short=False):
    """JS opaqueHex: yalniz #RRGGBB (short=True iken #RGB de) kabul edilir, kucuk harfe cevrilir; diger her sey None."""
    if not isinstance(v, str): return None
    if _HEX6.fullmatch(v): return v.lower()
    if short and _HEX3.fullmatch(v): return '#' + ''.join(c * 2 for c in v[1:]).lower()
    return None


def luminance(v):
    h = opaque_hex(v, True)
    if not h: raise ValueError('INVALID_RGB')
    ch = []
    for i in (1, 3, 5):
        x = int(h[i:i + 2], 16) / 255
        ch.append(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4)
    return ch[0] * 0.2126 + ch[1] * 0.7152 + ch[2] * 0.0722


def contrast_ratio(fg, bg):
    a, b = luminance(fg), luminance(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def to_fixed4(x):
    """JS Number(x.toFixed(4)): ikili degerin tam ondalik karsiligi uzerinden yarim yukari yuvarlama."""
    return float(Decimal(x).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP))


_INDEX_KEY = re.compile(r'0|[1-9][0-9]*')


def own_keys(d):
    """JS Reflect.ownKeys sirasi: dizi indeksi gibi gorunen anahtarlar once (artan), sonra ekleme sirasi."""
    idx = sorted((k for k in d if _INDEX_KEY.fullmatch(k) and int(k) < 2 ** 32 - 1), key=int)
    return idx + [k for k in d if k not in idx]


def _fail(code):
    return {'ok': False, 'eligibleForPublish': False, 'errors': [{'code': code}], 'warnings': [], 'colors': None, 'checks': []}


def _focus_checks(focus, backgrounds, as_text=False):
    required = CONTRAST_MINIMUM if as_text else FOCUS_NON_TEXT_MINIMUM
    out = []
    for bg in backgrounds:
        ratio = contrast_ratio(focus, bg)
        out.append({'foreground': focus, 'background': bg, 'usage': 'text' if as_text else 'non-text', 'required': required, 'ratio': to_fixed4(ratio), 'pass': ratio >= required})
    return out


SURFACE_RULES_FILE = DS_DIR / 'surface-rules.json'
_SURFACE_KEYS = {'gradient': {'kind', 'angle', 'stops'}, 'shadow': {'layers'}}
_STOP_KEYS = {'color', 'position'}
_LAYER_KEYS = {'x', 'y', 'blur', 'spread', 'color', 'opacity'}


def _check_surface(data, rules):
    """Tipli yuzey sozlesmesinin bicimi; bozuksa fail closed. Tipli alan, renk tek kaynagindaki bir alanla cakisamaz."""
    if not isinstance(data, dict) or data.get('schema_version') != 1: raise ThemeRulesUnavailable('Yuzey kurallari surumu')
    for kind in ('gradient', 'shadow'):
        if not isinstance(data.get(kind), dict): raise ThemeRulesUnavailable('Yuzey kurali bicimi')
    fields = data.get('fields')
    if not isinstance(fields, dict) or not fields: raise ThemeRulesUnavailable('Yuzey alanlari bos')
    for scope, keys in fields.items():
        if scope not in rules or not isinstance(keys, dict): raise ThemeRulesUnavailable('Yuzey alani kapsami')
        for key, f in keys.items():
            if key in rules[scope]['editable'] or not isinstance(f, dict) or f.get('type') not in ('gradient', 'shadow'):
                raise ThemeRulesUnavailable('Yuzey alani bicimi')
            if f['type'] == 'gradient':
                txt = f.get('text_on')
                if not isinstance(txt, list) or not txt or any(t not in rules[scope]['editable'] for t in txt): raise ThemeRulesUnavailable('Gradyan metin alani')
    return data


def load_surface_rules(path=None, rules=None):
    """Tipli yuzey sozlesmesi (degrade ve golge). Okunamaz veya bicimi bozuksa ThemeRulesUnavailable (fail closed)."""
    base = rules if rules is not None else load_rules()
    try: data = json.loads(Path(path or SURFACE_RULES_FILE).read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError): raise ThemeRulesUnavailable('Yuzey kurallari okunamadi') from None
    return _check_surface(data, base)


def typed_fields_for(scope, surface):
    """Kapsam icin tipli alanlar: {anahtar: {'type', 'text_on'}}; yoksa bos."""
    return dict((surface or {}).get('fields', {}).get(scope, {}))


def _int_in(v, lo, hi): return type(v) is int and lo <= v <= hi


def validate_surface_value(kind, value, bounds):
    """Tipli degeri dogrular ve normallestirir: (normal, None) veya (None, kod). Kabul: yalniz tanimli anahtarlar ve sinirlar."""
    bad = (None, 'INVALID_GRADIENT' if kind == 'gradient' else 'INVALID_SHADOW')
    if kind == 'gradient':
        if not isinstance(value, dict) or set(value) != _SURFACE_KEYS['gradient'] or value['kind'] != 'linear': return bad
        g = bounds['gradient']
        if not _int_in(value['angle'], *g['angle_deg']): return bad
        stops = value['stops']
        if not isinstance(stops, list) or not (g['stops'][0] <= len(stops) <= g['stops'][1]): return bad
        out = []
        for st in stops:
            if not isinstance(st, dict) or set(st) != _STOP_KEYS: return bad
            c = opaque_hex(st['color'])
            if c is None or not _int_in(st['position'], *g['position_pct']): return bad
            out.append({'color': c, 'position': st['position']})
        pos = [x['position'] for x in out]
        if pos[0] != 0 or pos[-1] != 100 or any(a >= b for a, b in zip(pos, pos[1:])): return bad
        return {'kind': 'linear', 'angle': value['angle'], 'stops': out}, None
    sh = bounds['shadow']
    if not isinstance(value, dict) or set(value) != {'layers'}: return bad
    layers = value['layers']
    if not isinstance(layers, list) or not (sh['layers'][0] <= len(layers) <= sh['layers'][1]): return bad
    out = []
    for L in layers:
        if not isinstance(L, dict) or set(L) != _LAYER_KEYS: return bad
        c = opaque_hex(L['color'])
        if c is None or not _int_in(L['x'], *sh['offset_px']) or not _int_in(L['y'], *sh['offset_px']) or not _int_in(L['blur'], *sh['blur_px'])\
           or not _int_in(L['spread'], *sh['spread_px']) or not _int_in(L['opacity'], *sh['opacity_pct']): return bad
        out.append({'x': L['x'], 'y': L['y'], 'blur': L['blur'], 'spread': L['spread'], 'color': c, 'opacity': L['opacity']})
    return {'layers': out}, None


def render_surface_css(kind, v):
    """Yalniz dogrulanmis tipli degerden CSS uretir (sunucu tarafli tek kaynak; istemci CSS'i kendisi yazmaz)."""
    if kind == 'gradient':
        return 'linear-gradient(%ddeg,%s)' % (v['angle'], ','.join('%s %d%%' % (st['color'], st['position']) for st in v['stops']))
    parts = []
    for L in v['layers']:
        r, g, b = (int(L['color'][i:i + 2], 16) for i in (1, 3, 5))
        alpha = ('%.2f' % (L['opacity'] / 100)).rstrip('0').rstrip('.') or '0'
        parts.append('%dpx %dpx %dpx %dpx rgba(%d,%d,%d,%s)' % (L['x'], L['y'], L['blur'], L['spread'], r, g, b, alpha))
    return ','.join(parts)


def validate_candidate(factory, scope, overrides, rules, focus='enforce', focus_rules=None, surface=None):
    """JS validateCandidate (KAR-018 + EXA-59 odak denetimi) birebir karsiligi. Odak denetimi her zaman calisir: varsayilan
    'enforce' (LOW_FOCUS_CONTRAST hata, ok=False -> yayin engeli); yalniz focus='report' ise engellemez. Baska deger enforce sayilir."""
    if not isinstance(scope, str) or scope not in rules: return _fail('UNKNOWN_SCOPE')
    if not isinstance(overrides, dict): return _fail('INVALID_OVERRIDES')
    r = rules[scope]; keys = own_keys(overrides)
    surf = surface if surface is not None else load_surface_rules(rules=rules)
    typed_fields = typed_fields_for(scope, surf)
    if len(keys) > len(r['editable']) + len(typed_fields): return _fail('TOO_MANY_OVERRIDES')
    colors = {}
    scopes = factory.get('scopes') if isinstance(factory, dict) else None
    for key in r['editable']:
        entry = scopes.get(scope) if isinstance(scopes, dict) else None
        entry = entry.get(key) if isinstance(entry, dict) else None
        value = opaque_hex(entry.get('value') if isinstance(entry, dict) else None, True)
        if value is None: return _fail('INVALID_FACTORY_TOKEN')
        colors[key] = value
    typed = {}
    for key in keys:
        if isinstance(key, str) and key in typed_fields:
            f = typed_fields[key]
            norm, code = validate_surface_value(f['type'], overrides[key], surf)
            if code: return _fail(code)
            typed[key] = norm
            continue
        if not isinstance(key, str) or key not in r['editable']: return _fail('TOKEN_NOT_EDITABLE')
        value = opaque_hex(overrides[key])
        if value is None: return _fail('INVALID_COLOR')
        colors[key] = value
    resolve = lambda k: k if k.startswith('#') else colors[k]
    checks = []
    for fg, bg in r['pairs']:
        ratio = contrast_ratio(resolve(fg), resolve(bg))
        checks.append({'foreground': fg, 'background': bg, 'ratio': to_fixed4(ratio), 'pass': ratio >= CONTRAST_MINIMUM, 'meetsTarget': ratio >= CONTRAST_TARGET})
    errors = [{'code': 'LOW_CONTRAST', 'foreground': c['foreground'], 'background': c['background']} for c in checks if not c['pass']]
    warnings = [{'code': 'BELOW_TARGET', 'foreground': c['foreground'], 'background': c['background'], 'ratio': c['ratio']} for c in checks if c['pass'] and not c['meetsTarget']]
    focus_checks = []
    fr = (focus_rules if focus_rules is not None else load_focus_rules()).get(scope)
    if fr and fr['key'] in colors:
        f = colors[fr['key']]
        focus_checks = _focus_checks(f, [resolve(b) for b in fr['backgrounds']]) + _focus_checks(f, [resolve(b) for b in fr['textOn']], True)
        if focus != 'report':
            errors += [{'code': 'LOW_FOCUS_CONTRAST', 'foreground': c['foreground'], 'background': c['background'], 'usage': c['usage'], 'required': c['required'], 'ratio': c['ratio']} for c in focus_checks if not c['pass']]
    if typed:
        typed_checks = []
        for key, norm in typed.items():
            f = typed_fields[key]
            if f['type'] != 'gradient': continue
            for tk in f['text_on']:
                for st in norm['stops']:
                    ratio = contrast_ratio(colors[tk], st['color'])
                    typed_checks.append({'key': key, 'foreground': tk, 'background': st['color'], 'ratio': to_fixed4(ratio), 'pass': ratio >= CONTRAST_MINIMUM, 'meetsTarget': ratio >= CONTRAST_TARGET})
        errors += [{'code': 'LOW_CONTRAST', 'key': c['key'], 'foreground': c['foreground'], 'background': c['background']} for c in typed_checks if not c['pass']]
        warnings += [{'code': 'BELOW_TARGET', 'key': c['key'], 'foreground': c['foreground'], 'background': c['background'], 'ratio': c['ratio']} for c in typed_checks if c['pass'] and not c['meetsTarget']]
        out_typed = {k: {'value': v, 'css': render_surface_css(typed_fields[k]['type'], v)} for k, v in typed.items()}
        return {'ok': not errors, 'eligibleForPublish': False, 'errors': errors, 'warnings': warnings, 'colors': dict(colors), 'checks': checks, 'focusChecks': focus_checks, 'typed': out_typed, 'typedChecks': typed_checks}
    return {'ok': not errors, 'eligibleForPublish': False, 'errors': errors, 'warnings': warnings, 'colors': dict(colors), 'checks': checks, 'focusChecks': focus_checks}


def _number(v):
    """JS typeof==='number' && Number.isFinite: bool sayi degildir; JS'de Infinity'ye tasan buyuk tamsayi da reddedilir."""
    if type(v) not in (int, float): return False
    try: return math.isfinite(float(v))
    except OverflowError: return False


def validate_typography(policy, overrides):
    """JS validateTypography birebir karsiligi (KAR-018 K3; govde en az body_min_px)."""
    fail = lambda code: {'ok': False, 'eligibleForPublish': False, 'errors': [{'code': code}], 'values': None}
    t = policy.get('typography') if isinstance(policy, dict) else None
    factory = t.get('factory') if isinstance(t, dict) else None
    pb = t.get('publish_blocks') if isinstance(t, dict) else None
    minimum = pb.get('body_min_px') if isinstance(pb, dict) else None
    if not isinstance(factory, dict) or not _number(minimum): return fail('INVALID_POLICY')
    if not isinstance(overrides, dict): return fail('INVALID_OVERRIDES')
    values = {'font_family': factory.get('font_family'), 'base_size_px': factory.get('base_size_px'), 'line_height': factory.get('line_height'), 'role_scale': 1}
    for key in own_keys(overrides):
        if key not in TYPOGRAPHY_FIELDS: return fail('FIELD_NOT_EDITABLE')
        values[key] = overrides[key]
    if not isinstance(values['font_family'], str) or not FONT_FAMILY_RE.fullmatch(values['font_family']): return fail('INVALID_FONT_FAMILY')
    for key in ('base_size_px', 'line_height', 'role_scale'):
        if not _number(values[key]) or values[key] <= 0: return fail('INVALID_NUMBER')
    errors = [{'code': 'BELOW_MIN_FONT_SIZE', 'minimum': minimum}] if values['base_size_px'] < minimum else []
    return {'ok': not errors, 'eligibleForPublish': False, 'errors': errors, 'values': values}


def factory_role_ratios():
    return {r: px / TYPOGRAPHY_BASE_PX for r, px in TYPOGRAPHY_ROLES_FACTORY_PX.items()}


def validate_typography_profile(overrides):
    """KAR-020 tipografi profili (sunucunun kullandigi kural). Alanlar: font_family, base_size_px, line_height ve 10 rol icin
    role_ratios (kismi override). Rol boyutu = temel x oran (4 haneye yuvarlanir).
    Hatalar: govde < 12px (BELOW_MIN_FONT_SIZE), herhangi bir rol > 32px (ROLE_ABOVE_MAX), rol < 8px (ROLE_BELOW_FLOOR).
    Govde disi rolde 12px alti: kayitli istisna uyarisi (BELOW_12_EXCEPTION), engellemez.
    Not: JS validateTypography (KAR-018) yalniz tek role_scale bilir; validate_typography onun birebir karsiligidir."""
    fail = lambda code: {'ok': False, 'eligibleForPublish': False, 'errors': [{'code': code}], 'warnings': [], 'values': None}
    if not isinstance(overrides, dict): return fail('INVALID_OVERRIDES')
    f = TYPOGRAPHY_POLICY['typography']['factory']
    values = {'font_family': f['font_family'], 'base_size_px': f['base_size_px'], 'line_height': f['line_height'], 'role_ratios': factory_role_ratios()}
    for key in own_keys(overrides):
        if key not in TYPOGRAPHY_PROFILE_FIELDS: return fail('FIELD_NOT_EDITABLE')
        if key == 'role_ratios':
            ratios = overrides[key]
            if not isinstance(ratios, dict): return fail('INVALID_OVERRIDES')
            for role in own_keys(ratios):
                if role not in TYPOGRAPHY_ROLES_FACTORY_PX: return fail('ROLE_NOT_EDITABLE')
                if not _number(ratios[role]) or ratios[role] <= 0: return fail('INVALID_NUMBER')
                values['role_ratios'][role] = ratios[role]
        else:
            values[key] = overrides[key]
    if not isinstance(values['font_family'], str) or not FONT_FAMILY_RE.fullmatch(values['font_family']): return fail('INVALID_FONT_FAMILY')
    for key in ('base_size_px', 'line_height'):
        if not _number(values[key]) or values[key] <= 0: return fail('INVALID_NUMBER')
    sizes = {r: to_fixed4(values['base_size_px'] * values['role_ratios'][r]) for r in TYPOGRAPHY_ROLES_FACTORY_PX}
    errors, warnings = [], []
    if sizes['body'] < BODY_MIN_PX: errors.append({'code': 'BELOW_MIN_FONT_SIZE', 'role': 'body', 'size': sizes['body'], 'minimum': BODY_MIN_PX})
    for r, px in sizes.items():
        if px > ROLE_MAX_PX: errors.append({'code': 'ROLE_ABOVE_MAX', 'role': r, 'size': px, 'maximum': ROLE_MAX_PX})
        elif px < ROLE_FLOOR_PX: errors.append({'code': 'ROLE_BELOW_FLOOR', 'role': r, 'size': px, 'minimum': ROLE_FLOOR_PX})
        elif r != 'body' and px < BODY_MIN_PX: warnings.append({'code': 'BELOW_12_EXCEPTION', 'role': r, 'size': px})
    return {'ok': not errors, 'eligibleForPublish': False, 'errors': errors, 'warnings': warnings, 'values': {**values, 'role_sizes_px': sizes}}


def validate_menu(overrides):
    """KAR-018 K4 menu genislikleri: yalniz bilinen alanlar, tamsayi px, MENU_MIN_PX..MENU_MAX_PX.
    Iliskiler: daraltilmis < acik (masaustu, <=1150 acik <= genis acik); mobil daraltilmis < mobil acik."""
    fail = lambda code: {'ok': False, 'eligibleForPublish': False, 'errors': [{'code': code}], 'warnings': [], 'values': None}
    if not isinstance(overrides, dict): return fail('INVALID_OVERRIDES')
    values = dict(MENU_FACTORY)
    for key in own_keys(overrides):
        if key not in MENU_FACTORY: return fail('FIELD_NOT_EDITABLE')
        v = overrides[key]
        if type(v) is not int: return fail('INVALID_NUMBER')
        values[key] = v
    if any(not MENU_MIN_PX <= v <= MENU_MAX_PX for v in values.values()): return fail('OUT_OF_RANGE')
    if not (values['collapsed_desktop'] < values['expanded_max_1150'] <= values['expanded']) or not values['compact_max_760'] < values['mobile_expanded_max_760']:
        return fail('INCONSISTENT_WIDTHS')
    return {'ok': True, 'eligibleForPublish': False, 'errors': [], 'warnings': [], 'values': values}


def editable_color_fields(rules):
    return {s: list(r['editable']) for s, r in rules.items()}
