"""EXA-59 (18.12.2026 23:44 kararlari 2 ve 3): giris ekrani kontrasti ve merkezi durum tokenlari; veritabani/tarayici gerekmez."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DS = ROOT / 'shared/design-system'
STATUSES = ('success', 'warning', 'error', 'info')
PARTS = ('text', 'bg', 'border')


def lum(h):
    ch = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    ch = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
    return ch[0] * 0.2126 + ch[1] * 0.7152 + ch[2] * 0.0722


def ratio(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def read(path): return (ROOT / path).read_text(encoding='utf-8')


CENTRAL = json.loads((DS / 'central-tokens.json').read_text(encoding='utf-8'))['decisions']['K-8']['tokens']
FACTORY = json.loads((DS / 'factory-tokens.json').read_text(encoding='utf-8'))['scopes']
PORTAL = read('portal/portal.css')


class StatusTokens(unittest.TestCase):
    def test_twelve_tokens_defined(self):
        self.assertEqual(set(CENTRAL), {s + '-' + p for s in STATUSES for p in PARTS})
        for v in CENTRAL.values(): self.assertRegex(v, r'^#[0-9a-f]{6}$')

    def test_text_meets_4_5_on_own_background_and_white(self):
        for s in STATUSES:
            with self.subTest(s):
                self.assertGreaterEqual(ratio(CENTRAL[s + '-text'], CENTRAL[s + '-bg']), 4.5)
                self.assertGreaterEqual(ratio(CENTRAL[s + '-text'], '#ffffff'), 4.5)

    def test_all_sources_carry_the_same_values(self):
        self.assertEqual({k: v['value'] for k, v in FACTORY['status'].items()}, CENTRAL)
        for path in ('aidexa_people/static/ui-kit.css', 'portal/portal.css', 'shared/design-system/factory-tokens.css'):
            text = read(path)
            for k, v in CENTRAL.items():
                with self.subTest(path=path, token=k):
                    self.assertRegex(text, r'--aidx-' + k + r':\s*' + v + r'\b')

    def test_bound_selectors_use_token_with_matching_fallback(self):
        used = 0
        for path in list((ROOT / 'portal').glob('*.css')) + list((ROOT / 'aidexa_people/static').glob('*.css')):
            for name, fallback in re.findall(r'var\(--aidx-((?:success|warning|error|info)-(?:text|bg|border)),(#[0-9a-fA-F]{6})\)', path.read_text(encoding='utf-8')):
                used += 1
                with self.subTest(path=path.name, token=name): self.assertEqual(fallback.lower(), CENTRAL[name])
        self.assertEqual(used, 21)  # KAR-054: beyaz zemindeki 7 hata yazisi/kenari bu esleme yerine #dc2626 kullanir (once 28)


class LoginContrast(unittest.TestCase):
    def rule(self, selector, prop):
        m = re.search(r'(?:^|\n)' + re.escape(selector) + r'\s*\{([^}]*)\}', PORTAL)
        self.assertIsNotNone(m, selector)
        v = re.search(r'(?<![-\w])' + prop + r'\s*:\s*(#[0-9a-fA-F]{6})', m.group(1))
        self.assertIsNotNone(v, (selector, prop))
        return v.group(1).lower()

    def test_brand_small_on_white_header(self):
        self.assertGreaterEqual(ratio(self.rule('.brand small', 'color'), '#ffffff'), 4.5)

    def test_paragraph_and_login_small_on_all_login_backgrounds(self):
        for sel in ('p', '.login small'):
            for bg in ('#ffffff', '#f5fbf8', '#edf4f1'):
                with self.subTest(sel=sel, bg=bg): self.assertGreaterEqual(ratio(self.rule(sel, 'color'), bg), 4.5)

    def test_focus_ring_3_to_1_on_login_backgrounds(self):
        m = re.search(r'a:focus-visible,button:focus-visible,summary:focus-visible\s*\{[^}]*outline:\s*3px solid (#[0-9a-fA-F]{6})', PORTAL)
        ring = m.group(1).lower()
        for bg in ('#ffffff', '#f5fbf8', '#edf4f1', '#e7f6ef', '#f5fffa'):
            with self.subTest(bg=bg): self.assertGreaterEqual(ratio(ring, bg), 3)

    def test_login_icon_3_to_1_on_login_backgrounds(self):
        # EXA-64 (19.12.2026, karar aebf9bf0 ve ana sohbet onayi): .login-icon metin disi grafik, en az 3:1.
        icon = self.rule('.login-icon', 'color')
        for bg in ('#ffffff', '#f5fbf8', '#edf4f1'):
            with self.subTest(bg=bg): self.assertGreaterEqual(ratio(icon, bg), 3)

    def test_factory_login_tokens_match_css(self):
        lg = FACTORY['login']
        self.assertEqual(lg['brand-subtext']['value'], self.rule('.brand small', 'color'))
        self.assertEqual(lg['text-muted']['value'], self.rule('p', 'color'))
        self.assertEqual(lg['text-muted']['value'], self.rule('.login small', 'color'))
        self.assertIn('outline:3px solid ' + lg['focus']['value'], PORTAL)
        css = read('shared/design-system/factory-tokens.css')
        for k in ('brand-subtext', 'text-muted', 'focus'): self.assertIn('--aidx-' + k + ': ' + lg[k]['value'] + ';', css)


if __name__ == '__main__': unittest.main()
