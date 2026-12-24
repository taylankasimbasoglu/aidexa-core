"""EXA-72 canlı kabul bulgusu (22.12.2026): /admin arama kutusu kenarlığı #bcd1e6/#cdd4dd, 1,5:1 (WCAG 1.4.11, en az 3:1).

Portal alanları --field-line jetonunu kullanır; her tema için jeton, o temanın alan zeminine karşı en az 3:1 verir.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = (ROOT / 'portal/ui.css').read_text(encoding='utf-8')
ADMIN = (ROOT / 'portal/admin.css').read_text(encoding='utf-8')


def _lum(h):
    h = h.lstrip('#')
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def _ratio(a, b):
    x, y = _lum(a), _lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def _block(selector):
    out = {}
    for m in re.finditer(re.escape(selector) + r'\{([^}]*)\}', UI):
        out.update(re.findall(r'(--[\w-]+):(#[0-9a-fA-F]{6})', m.group(1)))
    assert out, selector
    return out


class PortalFieldBorderTest(unittest.TestCase):
    def test_each_theme_field_line_meets_3_to_1_on_surface_and_white(self):
        # KAR-031 (22.12.2026): tek acik tema; slate/night/violet tema bloklari kaldirildi.
        self.assertNotIn('[data-theme=', UI)
        for sel in (':root',):
            tokens = _block(sel)
            self.assertIn('--field-line', tokens, sel)
            self.assertGreaterEqual(_ratio(tokens['--field-line'], tokens['--surface']), 3.0, sel)
            self.assertGreaterEqual(_ratio(tokens['--field-line'], '#ffffff'), 3.0, sel)

    def test_field_rules_use_field_line_not_line(self):
        self.assertIn('.field input,.field select,.field textarea,.search{border-color:var(--field-line)}', UI.split('EXA-72')[-1])
        tail = ADMIN.split('EXA-72')[-1]
        self.assertIn('.adm-toolbar input', tail)
        self.assertIn('.adm-sess-row input[type=number]{border-color:var(--field-line)}', tail)


if __name__ == '__main__':
    unittest.main()
