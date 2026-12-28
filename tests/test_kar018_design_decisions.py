"""KAR-018 (KAR-016 Faz 1.1) kaynak ve politika tutarlılığı; veritabanı gerekmez."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DS = ROOT / 'shared/design-system'
ROLES = json.loads((DS / 'module-color-roles.json').read_text(encoding='utf-8'))
POLICY = json.loads((DS / 'typography-menu-policy.json').read_text(encoding='utf-8'))
FACTORY = json.loads((DS / 'factory-tokens.json').read_text(encoding='utf-8'))
HEX = re.compile(r'^#[0-9a-f]{6}([0-9a-f]{2})?$')


def norm(value):
    value = value.lower()
    return '#' + ''.join(c * 2 for c in value[1:]) if len(value) == 4 else value


def ratio(fg, bg):
    def lum(h):
        h = norm(h)
        ch = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        ch = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
        return ch[0] * 0.2126 + ch[1] * 0.7152 + ch[2] * 0.0722
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def value_at(role):
    line = (ROOT / role['source']).read_text(encoding='utf-8').split('\n')[role['line'] - 1]
    start = role['column'] - 1
    full = line[start:start + 9].lower()
    if HEX.match(full):
        return full
    full = line[start:start + 7].lower()
    return full if HEX.match(full) and not re.match(r'[0-9a-f]', line[start + 7:start + 8], re.I) else norm(line[start:start + 4])


class ColorRoleMapTest(unittest.TestCase):
    def test_counts(self):
        roles = ROLES['roles']
        self.assertEqual(len(roles), 160)
        self.assertEqual(len({r['key'] for r in roles}), 156)
        states = [r['state'] for r in roles]
        # K-7 (18.12.2026): 8 ölçüm bekleyen sınır satırı ve Yenilikler tablo başlığı uygulandı.
        self.assertEqual(states.count('applied'), 43)
        self.assertEqual(states.count('measure-required'), 0)
        self.assertEqual(states.count('kept'), 91)
        self.assertEqual((ROLES['counts']['applied'], ROLES['counts']['measure_required'], ROLES['counts']['kept']), (43, 0, 91))
        # KAR-054 (28.12.2026): düğme, seçili sekme ve hata yazısı renkleri kullanıcı kararıyla değişti.
        self.assertEqual((states.count('kar-054'), ROLES['counts']['kar_054']), (26, 26))
        self.assertEqual(ROLES['counts']['admin_editable_fields'], 73)

    def test_every_role_matches_source(self):
        for role in ROLES['roles']:
            with self.subTest(no=role['source_no'], key=role['key']):
                self.assertTrue(HEX.match(role['factory_value']))
                self.assertEqual(value_at(role), role['factory_value'])

    def test_applied_changes_only_where_decided(self):
        for role in ROLES['roles']:
            with self.subTest(no=role['source_no'], key=role['key']):
                if role['state'] == 'kar-054':
                    self.assertIn(role['factory_value'], ('#1d63ed', '#dc2626', '#ffffff'))
                    self.assertNotEqual(role['factory_value'], role['source_value'])
                elif role['state'] == 'applied':
                    self.assertNotEqual(role['factory_value'], role['source_value'])
                    self.assertNotEqual(role['recommendation'], 'Yalnız sınır gerekliyse')
                else:
                    self.assertEqual(role['factory_value'], role['source_value'])

    def test_measured_borders_applied(self):
        # K-7 (18.12.2026): canlı ölçüm sonrası 8 sınır satırı #526781 olarak uygulandı.
        borders = [r for r in ROLES['roles'] if r['candidate_value'] == '#526781']
        self.assertEqual(len(borders), 8)
        self.assertEqual(sorted({r['source_no'] for r in borders}), [21, 72, 83, 94, 115, 121])
        for role in borders:
            self.assertEqual(role['state'], 'applied')
            self.assertEqual(role['factory_value'], '#526781')
            self.assertTrue(role['key'].endswith('.border'))
            self.assertGreaterEqual(ratio(role['factory_value'], '#ffffff'), 3)

    def test_primary_and_focus_values(self):
        by_no = {}
        for role in ROLES['roles']:
            by_no.setdefault(role['source_no'], []).append(role)
        for no in (7, 8, 46, 47, 116):
            self.assertEqual({r['factory_value'] for r in by_no[no]}, {'#1d63ed'})
        for no in (12, 88, 96, 132):
            self.assertEqual({r['factory_value'] for r in by_no[no]}, {'#3c6da8'})
            self.assertGreaterEqual(ratio('#3c6da8', '#f3f5f7'), 3)
        self.assertEqual(by_no[26][0]['factory_value'], '#44546a')
        self.assertEqual(by_no[131][0]['factory_value'], '#34475d')

    def test_preserved_groups_unchanged(self):
        for role in ROLES['roles']:
            if role['source_no'] in (10, 11, 30, 120):  # KAR-054: Sil düğmesi ve hata yazısı kırmızısı
                self.assertEqual(role['state'], 'kar-054')
            elif role['group'] in ('D', 'JS') or role['source_no'] in (18, 35, 36, 51):
                with self.subTest(no=role['source_no']):
                    self.assertEqual(role['state'], 'kept')


class ContrastPolicyTest(unittest.TestCase):
    def test_policy(self):
        policy = ROLES['contrast_policy']
        self.assertEqual((policy['minimum'], policy['target'], policy['focus_minimum']), (4.5, 7, 3))

    def test_fifteen_registered_exceptions(self):
        items = ROLES['contrast_exceptions']
        self.assertEqual(len(items), 15)
        for item in items:
            with self.subTest(item['scenario']):
                value = ratio(item['foreground'], item['background'])
                self.assertAlmostEqual(value, item['ratio'], places=4)
                self.assertGreaterEqual(value, 4.5)
                self.assertLess(value, 7)
                self.assertEqual(item['status'], 'registered-exception')

    def test_primary_on_white(self):
        self.assertAlmostEqual(ratio('#ffffff', '#315f97'), 6.5332, places=4)
        self.assertGreaterEqual(ratio('#ffffff', '#1d63ed'), 4.5)


class TypographyMenuPolicyTest(unittest.TestCase):
    def test_typography_factory_matches_v10(self):
        typo = POLICY['typography']
        # 18.12.2026 kullanıcı kararı: V10 gövde 14/20; önceki 13px/1,45 ve 'ilk yayında görünür değişiklik yok' hükmü bu kararla değişti.
        self.assertTrue(typo['first_release_visible_change'])
        self.assertIn('18.12.2026 kullanıcı kararı: V10 gövde 14/20', typo['decision_note'])
        font = FACTORY['scopes']['v10']['font']['value']
        f = typo['factory']
        self.assertEqual(font, f"{f['base_size_px']}px/{f['line_height_px']}px {f['font_family']}")
        self.assertEqual((f['base_size_px'], f['line_height_px']), (14, 20))
        self.assertAlmostEqual(f['line_height'], 20 / 14, places=4)
        self.assertIn('font:' + font, (ROOT / 'portal/v10.css').read_text(encoding='utf-8'))
        self.assertEqual(typo['publish_blocks']['body_min_px'], 12)
        b = typo['bindings']
        self.assertEqual(b['edit_candidate'] + b['geometry_review_measure_only'] + sum(b['preserved'].values()), b['total'])

    def test_menu_factory_matches_tokens(self):
        menu = POLICY['menu']
        self.assertTrue(menu['desktop_and_mobile_independent'])
        self.assertFalse(menu['desktop_collapse_preference_applies_to_mobile'])
        v10 = FACTORY['scopes']['v10']
        px = menu['factory_px']
        pairs = {'sidebar-width': 'expanded', 'sidebar-tablet-width': 'expanded_max_1150',
                 'sidebar-collapsed-width': 'collapsed_desktop', 'sidebar-mobile-width': 'compact_max_760',
                 'sidebar-mobile-expanded-width': 'mobile_expanded_max_760'}
        for token, key in pairs.items():
            self.assertEqual(v10[token]['value'], f'{px[key]}px')

    def test_mobile_collapsed_rule_present(self):
        css = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')
        self.assertIn('@media(max-width:760px){.shell.collapsed:not(.mobileExpanded){--nav:64px}}', css)


if __name__ == '__main__':
    unittest.main()
