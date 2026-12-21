"""EXA-72 (madde 15) / EXA-61: alan kenarlığı, odak halkası ve .navlabel kontrastı; veritabanı gerekmez."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'aidexa_people/static'


def lum(h):
    ch = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    ch = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
    return ch[0] * 0.2126 + ch[1] * 0.7152 + ch[2] * 0.0722


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def read(p):
    return (ROOT / p).read_text(encoding='utf-8')


class AlanKenarligiTest(unittest.TestCase):
    def test_token_en_az_3_1(self):
        m = re.search(r'--ui-field-line:(#[0-9a-f]{6})', read('aidexa_people/static/ui-kit.css'))
        self.assertTrue(m)
        for zemin in ('#ffffff', '#fbfcfd'):
            self.assertGreaterEqual(ratio(m.group(1), zemin), 3.0)

    def test_alan_kenarliklari_token_kullanir(self):
        mgmt = read('aidexa_people/static/management.css')
        self.assertIn('input,select{width:100%;background:#fbfcfd;border:1px solid #526781', mgmt)
        self.assertIn('textarea{font:inherit;width:100%;border:1px solid #526781', mgmt)
        theme = read('aidexa_people/static/theme-admin.css')
        self.assertNotIn('#c9d4e5;border-radius:8px;font', theme)
        self.assertEqual(theme.count('#526781'), 3)
        self.assertNotIn('#c9d4e5;border-radius:8px;padding:6px', theme)

    def test_ui_kit_alan_ve_odak(self):
        kit = read('aidexa_people/static/ui-kit.css')
        self.assertIn('border:1px solid var(--ui-field-line);border-bottom-color', kit)
        self.assertIn('label>:is(input,select,textarea):focus-visible,header>a:focus-visible{outline:3px solid var(--ui-focus-strong);outline-offset:2px}', kit)

    def test_navlabel_en_az_4_8(self):
        m = re.search(r'\.navlabel\{font-size:10px;color:(#[0-9a-f]{6})', read('portal/v10.css'))
        self.assertTrue(m)
        self.assertGreaterEqual(ratio(m.group(1), '#ffffff'), 4.8)

    def test_gelisim_sekme_simgeleri(self):
        html = read('aidexa_people/static/development.html')
        self.assertLess(html.index('self-assets/aidx-icons.js'), html.index('self-assets/development.js'))
        js = read('aidexa_people/static/development.js')
        self.assertIn("[['learning','award'],['skill','star']]", js)


if __name__ == '__main__':
    unittest.main()
