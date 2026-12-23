"""EXA-70 / EXA-61 (20.12.2026): portal/catalog.json'daki her simge anahtarı sözlükte çözülmeli.

Sol menü grupları ve uygulama kartları simgelerini catalog.json'dan alır. Bu test, her grup ve uygulama
anahtarının bir çizimi ya da takma adı olduğunu, grup simgelerinin sunucu CATEGORIES ile aynı ve birbirinden
farklı olduğunu denetler.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
sys.path.insert(0, str(PORTAL))
import aidx_icons  # noqa: E402
sys.path.remove(str(PORTAL))

GROUP_EXPECTED = ['globe', 'folder', 'heart', 'shirt', 'shield', 'file', 'building', 'alert', 'book', 'wallet',
                  'helmet', 'table', 'archive']  # EXA-118 (23.12.2026): İSG, Belge Koçan ve Arşiv ayrı ana modül


def resolves(key, paths, aliases):
    return key in paths or aliases.get(key) in paths


class CatalogIcons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8'))
        cls.paths, cls.aliases = aidx_icons._region()

    def test_every_group_and_app_icon_resolves(self):
        for g in self.catalog:
            with self.subTest(group=g['id'], icon=g['icon']):
                self.assertTrue(resolves(g['icon'], self.paths, self.aliases), g['icon'])
            for a in g['apps']:
                with self.subTest(app=a.get('id') or a.get('name'), icon=a['icon']):
                    self.assertTrue(resolves(a['icon'], self.paths, self.aliases), a['icon'])

    def test_group_icons_match_server_categories_in_order(self):
        self.assertEqual([g['icon'] for g in self.catalog], GROUP_EXPECTED)

    def test_group_icons_are_distinct(self):
        icons = [g['icon'] for g in self.catalog]
        self.assertEqual(len(set(icons)), len(icons))
        bodies = [self.paths.get(k) or self.paths.get(self.aliases.get(k)) for k in icons]
        self.assertEqual(len(set(bodies)), len(bodies))


if __name__ == '__main__':
    unittest.main()
