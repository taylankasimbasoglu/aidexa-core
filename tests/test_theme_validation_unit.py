"""DS-07 / EXA-64: sunucu tema dogrulamasi (saf; veritabani ve Flask gerekmez).
Esdegerlik: tests/fixtures/design-system/theme-validator-vectors.json beklenen sonuclari JS dogrulayicidan
(shared/design-system/theme-color-validator.mjs, KAR-018 surumu) uretildi; Python sonucu alan alan ayni olmalidir.
Canli JS ile ayni vektorler tests/test_theme_validator_parity_browser.py'de Chromium icinde ayrica karsilastirilir."""
import json
import pathlib
import tempfile
import unittest

from aidexa_people import theme_validation as tv
from aidexa_people.domain import Invalid

ROOT = pathlib.Path(__file__).resolve().parents[1]
VECTORS = json.loads((ROOT / 'tests/fixtures/design-system/theme-validator-vectors.json').read_text(encoding='utf-8'))


def same(a, b):
    """JSON esitligi; bool ile sayi ayrilir (Python'da True==1), 1 ile 1.0 esittir (JS'de tek sayi tipi)."""
    if isinstance(a, bool) or isinstance(b, bool): return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return a == b
    if isinstance(a, dict) and isinstance(b, dict): return list(a) == list(b) and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def run(v, rules, factory):
    if v['kind'] == 'color': return tv.validate_candidate(factory, v['scope'], v['overrides'], rules)
    return tv.validate_typography(tv.TYPOGRAPHY_POLICY, v['overrides'])


class Rules(unittest.TestCase):
    def setUp(self): self.rules = tv.load_rules(); self.factory = tv.load_factory()

    def test_single_source_has_43_editable_fields_in_6_scopes(self):
        # KAR-031 (22.12.2026): Gece (11), Mor (10) ve Fluent gri (10) kapsamlari kaldirildi: 9 kapsam/74 alan -> 6 kapsam/43 alan
        self.assertEqual(len(self.rules), 6); self.assertEqual(sum(len(r['editable']) for r in self.rules.values()), 43)
        self.assertNotIn('login', self.rules)  # giris/marka korunur

    def test_every_editable_field_has_valid_factory_value(self):
        for scope, r in self.rules.items():
            for key in r['editable']: self.assertIsNotNone(tv.opaque_hex(self.factory['scopes'][scope][key]['value'], True), (scope, key))

    def test_malformed_rules_fail_closed(self):
        for src in ('', 'const RULES = {};\n', 'const RULES = {\n "x": {"editable": [], "pairs": []}\n};\n', 'const RULES = {\n "x": {"editable": ["a"], "pairs": [["a","url(x)"]]}\n};\n',
                    'const RULES = {\n "x": {"editable": ["a"], "pairs": [], "extra": 1}\n};\n', 'const RULES = {\n "x": nope\n};\n'):
            with self.assertRaises(tv.ThemeRulesUnavailable): tv.parse_rules(src)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(tv.ThemeRulesUnavailable): tv.load_rules(pathlib.Path(d) / 'yok.mjs')
            with self.assertRaises(tv.ThemeRulesUnavailable): tv.load_factory(pathlib.Path(d) / 'yok.json')

    def test_portal_image_ships_rule_sources(self):
        dockerfile = (ROOT / 'portal/Dockerfile').read_text(encoding='utf-8')
        self.assertIn('shared/design-system/theme-color-validator.mjs shared/design-system/factory-tokens.json shared/design-system/surface-rules.json /app/shared/design-system/', dockerfile)


class JsEquivalence(unittest.TestCase):
    def test_vectors_match_js_validator(self):
        rules, factory = tv.load_rules(), tv.load_factory()
        self.assertGreaterEqual(len(VECTORS['vectors']), 100)
        kinds = {v['kind'] for v in VECTORS['vectors']}; self.assertEqual(kinds, {'color', 'typography'})
        for v in VECTORS['vectors']:
            with self.subTest(v=json.dumps({k: v[k] for k in v if k != 'expected'}, ensure_ascii=False)[:200]):
                self.assertTrue(same(run(v, rules, factory), v['expected']), (run(v, rules, factory), v['expected']))

    def test_vectors_cover_publish_block_and_warning(self):
        codes = {e['code'] for v in VECTORS['vectors'] for e in v['expected']['errors']}
        self.assertTrue({'LOW_CONTRAST', 'INVALID_COLOR', 'TOKEN_NOT_EDITABLE', 'UNKNOWN_SCOPE', 'INVALID_OVERRIDES', 'TOO_MANY_OVERRIDES', 'BELOW_MIN_FONT_SIZE', 'INVALID_FONT_FAMILY', 'INVALID_NUMBER', 'FIELD_NOT_EDITABLE'} <= codes, codes)
        self.assertTrue(any(w['code'] == 'BELOW_TARGET' for v in VECTORS['vectors'] for w in v['expected'].get('warnings') or []))


class Behaviour(unittest.TestCase):
    def setUp(self): self.rules = tv.load_rules(); self.factory = tv.load_factory()

    # ---- EXA-59 karar 1 (18.12.2026 23:44): odak 3:1 yayin engeli, varsayilan enforce ----
    def test_focus_enforced_by_default(self):
        r = tv.validate_candidate(self.factory, 'ui-kit', {'focus': '#8ab4ec'}, self.rules)
        self.assertFalse(r['ok']); self.assertFalse(r['eligibleForPublish'])
        self.assertEqual([e['code'] for e in r['errors']], ['LOW_FOCUS_CONTRAST'] * 2); self.assertEqual(len(r['focusChecks']), 2)
        ok = tv.validate_candidate(self.factory, 'ui-kit', {'focus': '#3c6da8'}, self.rules)
        self.assertTrue(ok['ok']); self.assertTrue(all(c['pass'] for c in ok['focusChecks']))

    def test_focus_report_mode_does_not_block_and_junk_option_enforces(self):
        r = tv.validate_candidate(self.factory, 'ui-kit', {'focus': '#8ab4ec'}, self.rules, focus='report')
        self.assertTrue(r['ok']); self.assertEqual(r['errors'], []); self.assertTrue(all(not c['pass'] for c in r['focusChecks']))
        self.assertFalse(tv.validate_candidate(self.factory, 'ui-kit', {'focus': '#8ab4ec'}, self.rules, focus='x')['ok'])

    def test_focus_scope_without_focus_token_and_portal_factories(self):
        self.assertEqual(tv.validate_candidate(self.factory, 'v10', {}, self.rules)['focusChecks'], [])
        for scope in ('portal-blue',):
            r = tv.validate_candidate(self.factory, scope, {}, self.rules); self.assertTrue(r['ok'], scope); self.assertEqual(len(r['focusChecks']), 2)
        # KAR-031 (22.12.2026): Gece, Mor ve Fluent gri kapsamlari kaldirildi -> bilinmeyen kapsam, fabrikada yok
        for scope in ('portal-fluent-gray', 'portal-night', 'portal-violet'):
            r = tv.validate_candidate(self.factory, scope, {}, self.rules); self.assertFalse(r['ok'], scope); self.assertEqual([e['code'] for e in r['errors']], ['UNKNOWN_SCOPE']); self.assertNotIn(scope, self.factory['scopes'])
        self.assertFalse(tv.validate_candidate(self.factory, 'portal-blue', {'focus': '#cfe3f7'}, self.rules)['ok'])

    def test_focus_failure_blocks_publish_but_draft_tolerated(self):
        from aidexa_people.theme import Theme, DRAFT_TOLERATED
        from aidexa_people.domain import Conflict
        self.assertIn('LOW_FOCUS_CONTRAST', DRAFT_TOLERATED)
        t = Theme(None)
        self.assertEqual(t.clean_overrides('color', 'ui-kit', {'focus': '#8ab4ec'}), {'focus': '#8ab4ec'})  # taslakta kalabilir
        with self.assertRaises(Conflict): t._require_publishable({'area': 'color', 'scope': 'ui-kit', 'overrides': {'focus': '#8ab4ec'}, 'content_sha256': ''})
        self.assertFalse(t.preview({'area': 'color', 'scope': 'ui-kit', 'overrides': {'focus': '#8ab4ec'}})['publishable'])
        self.assertTrue(t.preview({'area': 'color', 'scope': 'ui-kit', 'overrides': {'focus': '#3c6da8'}})['publishable'])

    def test_focus_rules_parsed_from_single_source_and_fail_closed(self):
        src = (ROOT / 'shared/design-system/theme-color-validator.mjs').read_text(encoding='utf-8')
        fr = tv.parse_focus_rules(src, self.rules)
        self.assertEqual(set(fr), {'ui-kit', 'portal-blue'})  # KAR-031: koyu/ek portal temalari kaldirildi
        for bad in ('', src.replace('const FOCUS_RULES = {', 'const FOCUS_RULES = {{'), src.replace('"key": "focus"', '"key": "nope"')):
            with self.assertRaises(tv.ThemeRulesUnavailable): tv.parse_focus_rules(bad, self.rules)

    def test_contrast_thresholds(self):
        self.assertEqual(tv.contrast_ratio('#000', '#fff'), 21); self.assertEqual(tv.contrast_ratio('#abcdef', '#abcdef'), 1)
        r = tv.validate_candidate(self.factory, 'ui-kit', {'button-primary': '#315f97', 'button-primary-hover': '#315f97', 'focus': '#3c6da8'}, self.rules)
        self.assertTrue(r['ok']); self.assertEqual({w['code'] for w in r['warnings']}, {'BELOW_TARGET'}); self.assertFalse(r['eligibleForPublish'])  # 6,53: uyari, engel degil
        r = tv.validate_candidate(self.factory, 'v10', {'text': '#777777', 'page-bg': '#ffffff', 'surface': '#ffffff'}, self.rules)  # 4,48 < 4,5
        self.assertFalse(r['ok']); self.assertIn({'code': 'LOW_CONTRAST', 'foreground': 'text', 'background': 'page-bg'}, r['errors'])

    def test_no_css_js_html_url_values(self):
        for bad in ('red', 'url(javascript:alert(1))', '<b>', '#fff', '#ffffff;}', 'rgb(0,0,0)', '#ffffff\n', '\uff03ffffff'):
            self.assertEqual(tv.validate_candidate(self.factory, 'ui-kit', {'text': bad}, self.rules)['errors'][0]['code'], 'INVALID_COLOR', bad)

    def test_to_fixed_matches_js_rounding(self):
        # Beklenenler Node 22 Number(x.toFixed(4)) ciktisidir (Python round() bankaci yuvarlamasi bunlardan farkli sonuc verir).
        for x, want in ((1.00015, 1.0002), (1.00025, 1.0003), (2.00005, 2.0), (4.49995, 4.5), (6.53325, 6.5332), (0.00005, 0.0001), (1.23445, 1.2345)):
            self.assertEqual(tv.to_fixed4(x), want, x)
        self.assertEqual(tv.to_fixed4(6.53324), 6.5332); self.assertEqual(tv.to_fixed4(21.0), 21.0)

    def test_js_key_order(self):
        self.assertEqual(tv.own_keys({'b': 1, '10': 1, 'a': 1, '2': 1, '01': 1}), ['2', '10', 'b', 'a', '01'])

    def test_typography_minimum_and_types(self):
        P = tv.TYPOGRAPHY_POLICY
        self.assertEqual(tv.validate_typography(P, {})['values'], {'font_family': "'Segoe UI',Arial,sans-serif", 'base_size_px': 14, 'line_height': 1.4286, 'role_scale': 1})
        self.assertEqual(tv.validate_typography(P, {'base_size_px': 11.9})['errors'][0]['code'], 'BELOW_MIN_FONT_SIZE')
        self.assertTrue(tv.validate_typography(P, {'base_size_px': 12})['ok'])
        for bad in (True, '14', None, float('nan'), float('inf'), 10 ** 400, 0, -3):
            self.assertEqual(tv.validate_typography(P, {'line_height': bad})['errors'][0]['code'], 'INVALID_NUMBER', bad)
        self.assertEqual(tv.validate_typography(P, {'font_family': 'Arial;} body{x'})['errors'][0]['code'], 'INVALID_FONT_FAMILY')
        self.assertEqual(tv.validate_typography({'typography': {}}, {})['errors'][0]['code'], 'INVALID_POLICY')

    def test_typography_profile_kar020(self):
        r = tv.validate_typography_profile({})
        self.assertTrue(r['ok']); self.assertFalse(r['eligibleForPublish'])
        self.assertEqual(r['values']['role_sizes_px'], {k: float(v) for k, v in tv.TYPOGRAPHY_ROLES_FACTORY_PX.items()})  # fabrika birebir korunur
        self.assertEqual(len(r['values']['role_ratios']), 10); self.assertEqual(r['values']['role_ratios']['table'], 12 / 14)
        self.assertEqual([(w['code'], w['role']) for w in r['warnings']], [('BELOW_12_EXCEPTION', 'small'), ('BELOW_12_EXCEPTION', 'label')])  # engellemez
        self.assertTrue(tv.validate_typography_profile({'base_size_px': 18})['ok'])  # sayfa basligi 30,86px
        e = tv.validate_typography_profile({'base_size_px': 19})['errors']; self.assertEqual({(x['code'], x['role']) for x in e}, {('ROLE_ABOVE_MAX', 'page_title'), ('ROLE_ABOVE_MAX', 'kpi')})
        self.assertEqual(tv.validate_typography_profile({'base_size_px': 11.5})['errors'][0]['code'], 'BELOW_MIN_FONT_SIZE')
        self.assertEqual(tv.validate_typography_profile({'role_ratios': {'body': 0.8}})['errors'][0], {'code': 'BELOW_MIN_FONT_SIZE', 'role': 'body', 'size': 11.2, 'minimum': 12})
        self.assertEqual(tv.validate_typography_profile({'role_ratios': {'small': 0.5}})['errors'][0]['code'], 'ROLE_BELOW_FLOOR')
        self.assertEqual(tv.validate_typography_profile({'role_ratios': {'table': 11 / 14}})['warnings'][-1], {'code': 'BELOW_12_EXCEPTION', 'role': 'table', 'size': 11.0})
        for ov, code in (({'role_ratios': {'footer': 1}}, 'ROLE_NOT_EDITABLE'), ({'role_ratios': {'kpi': True}}, 'INVALID_NUMBER'), ({'role_ratios': {'kpi': 0}}, 'INVALID_NUMBER'),
                         ({'role_ratios': []}, 'INVALID_OVERRIDES'), ({'role_scale': 1}, 'FIELD_NOT_EDITABLE'), ({'font_family': 'x;}'}, 'INVALID_FONT_FAMILY'),
                         ({'line_height': '1.4'}, 'INVALID_NUMBER'), ({'base_size_px': float('nan')}, 'INVALID_NUMBER'), (None, 'INVALID_OVERRIDES')):
            self.assertEqual(tv.validate_typography_profile(ov)['errors'][0]['code'], code, ov)

    def test_menu_widths(self):
        self.assertEqual(tv.validate_menu({})['values'], {'expanded': 248, 'expanded_max_1150': 220, 'collapsed_desktop': 72, 'compact_max_760': 64, 'mobile_expanded_max_760': 218})
        self.assertTrue(tv.validate_menu({'collapsed_desktop': 64, 'compact_max_760': 72})['ok'])  # masaustu ve mobil bagimsiz
        for ov in ({}, {'gap': 1}): self.assertEqual(tv.validate_menu(ov)['warnings'], [])  # rapor bicimi tum alanlarda ayni
        for ov, code in (({'expanded': 248.0}, 'INVALID_NUMBER'), ({'expanded': True}, 'INVALID_NUMBER'), ({'expanded': '248'}, 'INVALID_NUMBER'), ({'gap': 1}, 'FIELD_NOT_EDITABLE'),
                         ({'expanded': 39}, 'OUT_OF_RANGE'), ({'expanded': 401}, 'OUT_OF_RANGE'), ({'collapsed_desktop': 230}, 'INCONSISTENT_WIDTHS'),
                         ({'expanded_max_1150': 250}, 'INCONSISTENT_WIDTHS'), ({'compact_max_760': 218}, 'INCONSISTENT_WIDTHS'), ([], 'INVALID_OVERRIDES')):
            self.assertEqual(tv.validate_menu(ov)['errors'][0]['code'], code, ov)


class ThemeServicePure(unittest.TestCase):
    """Theme sinifinin veritabanina dokunmayan kisimlari (store=None: herhangi bir DB cagrisi hata verir)."""
    def setUp(self):
        from aidexa_people.theme import Theme
        self.t = Theme(None)

    def test_area_scope(self):
        self.assertEqual(self.t.area_scope('color', 'v10'), ('color', 'v10')); self.assertEqual(self.t.area_scope('menu', 'web'), ('menu', 'web'))
        for a, s in (('color', 'login'), ('color', 'web'), ('typography', 'v10'), ('css', 'web'), (None, 'web'), ('color', None)):
            with self.assertRaises(Invalid): self.t.area_scope(a, s)

    def test_clean_overrides_rejects_types_but_keeps_draft_contrast(self):
        self.assertEqual(self.t.clean_overrides('color', 'ui-kit', {'text': '#ABCDEF'}), {'text': '#abcdef'})
        self.assertEqual(self.t.clean_overrides('color', 'ui-kit', {'button-primary': '#ffffff'}), {'button-primary': '#ffffff'})  # dusuk kontrast taslakta kalabilir
        self.assertEqual(self.t.clean_overrides('typography', 'web', {'base_size_px': 14, 'role_ratios': {'kpi': 2}}), {'base_size_px': 14, 'role_ratios': {'kpi': 2}})
        for area, scope, ov in (('color', 'ui-kit', {'text': 'red'}), ('color', 'ui-kit', {'x': '#ffffff'}), ('color', 'ui-kit', []), ('typography', 'web', {'font_family': 'a;b'}),
                                ('typography', 'web', {'x': 1}), ('menu', 'web', {'expanded': 10}), ('menu', 'web', {'expanded': '248'}),
                                ('typography', 'web', {'base_size_px': 11}), ('typography', 'web', {'base_size_px': 19}), ('typography', 'web', {'role_ratios': {'kpi': 3}}),
                                ('typography', 'web', {'role_scale': 1.2})):  # KAR-020: sinir disi deger kaydedilmez
            with self.assertRaises(Invalid, msg=ov): self.t.clean_overrides(area, scope, ov)

    def test_every_area_report_has_ok_errors_warnings(self):
        for area, scope, ov in (('color', 'v10', {}), ('color', 'nope', {}), ('typography', 'web', {}), ('typography', 'web', {'x': 1}), ('menu', 'web', {}), ('menu', 'web', {'x': 1})):
            try: area_scope = self.t.area_scope(area, scope)
            except Invalid: area_scope = (area, scope)
            r = self.t.check(*area_scope, ov); self.assertTrue({'ok', 'errors', 'warnings'} <= set(r), (area, r))

    def test_preview_never_publishes(self):
        r = self.t.preview({'area': 'color', 'scope': 'ui-kit', 'overrides': {'button-primary': '#ffffff'}})
        self.assertFalse(r['publishable']); self.assertFalse(r['report']['eligibleForPublish'])
        with self.assertRaises(Invalid): self.t.preview({'area': 'color', 'scope': 'ui-kit', 'overrides': {}, 'apply': True})

    def test_catalog(self):
        c = self.t.catalog(); self.assertEqual(sum(len(v) for v in c['editable']['color'].values()), 43);  # KAR-031
        self.assertEqual(c['personalAreas'], ['color'])
        self.assertEqual(c['limits']['contrastMinimum'], 4.5); self.assertEqual(c['limits']['bodyMinPx'], 12); self.assertEqual(c['limits']['roleMaxPx'], 32); self.assertEqual(len(c['editable']['typographyRoles']), 10); self.assertNotIn('approverRole', c)
        self.assertEqual(c['factory']['menu']['collapsed_desktop'], 72)

    def test_content_hash_stable(self):
        from aidexa_people.theme import content_hash
        self.assertEqual(content_hash('color', 'v10', {'a': '#000000', 'b': '#ffffff'}), content_hash('color', 'v10', {'b': '#ffffff', 'a': '#000000'}))
        self.assertNotEqual(content_hash('color', 'v10', {}), content_hash('color', 'ui-kit', {}))


if __name__ == '__main__': unittest.main()
