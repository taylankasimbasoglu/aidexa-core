"""EXA-64 / DS-07 negatif kabul (DS-06 kapsamı): gerçek tema doğrulayıcısı, veritabanı yok.

Kapsam: geçersiz HEX, 4,5:1 altı renkle yayın kilidi (sunucu raporu ok=false), sağlam taslağın kabulü.
Yetki (403), anahtar kapalıyken 404, geri alma ve logo 413 kontrolleri mevcut birim testlerinde (test_theme_api.py,
test_theme_logo_api.py, test_theme_logo_validation.py); burada tekrar edilmez. Tarayıcı düzeyi publishBlockers
kontrolü theme-panel.test.mjs içindedir.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aidexa_people.theme import Theme  # noqa: E402


class ThemeNegativeCheck(unittest.TestCase):
    def setUp(self):
        self.theme = Theme(store=None)

    def test_valid_default_draft_is_publishable(self):
        r = self.theme.check('color', 'v10', {})
        self.assertTrue(r['ok'])

    def test_invalid_hex_blocks_publish(self):
        r = self.theme.check('color', 'v10', {'text': 'zzz'})
        self.assertFalse(r['ok'])
        self.assertIn('INVALID_COLOR', [e.get('code') for e in r['errors']])

    def test_below_4_5_contrast_blocks_publish(self):
        r = self.theme.check('color', 'v10', {'text': '#ffffff', 'page-bg': '#ffffff'})
        self.assertFalse(r['ok'])
        self.assertIn('LOW_CONTRAST', [e.get('code') for e in r['errors']])
        self.assertTrue(any(c.get('pass') is False for c in r['checks']))


if __name__ == '__main__':
    unittest.main()
