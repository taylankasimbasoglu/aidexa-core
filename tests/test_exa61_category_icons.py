"""EXA-61 / DS-04: panel kategori simgeleri sozluk anahtari olmali (SVG yol metni degil).

portal.html `aidx_icon(group.icon)` cagirir; anahtar bilinmezse simge 'file'a duser.
Bu test CATEGORIES ikinci degerlerinin ikon sozlugunde gercekten var oldugunu ve
10 grubun 10 farkli simge verdigini denetler. app.py ice aktarilmaz (ortam bagimliligi yok).
"""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
sys.path.insert(0, str(PORTAL))
import aidx_icons  # noqa: E402
sys.path.remove(str(PORTAL))

EXPECTED = {
    '01': 'globe', '02': 'folder', '03': 'heart', '04': 'shirt', '05': 'shield',
    '06': 'file', '07': 'building', '08': 'alert', '09': 'book', '10': 'wallet',
}


def load_categories():
    tree = ast.parse((PORTAL / 'app.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'CATEGORIES' for t in node.targets):
            return {k.value: v.elts[1].value for k, v in zip(node.value.keys, node.value.values)}
    raise AssertionError('CATEGORIES bulunamadi')


def resolve(key, paths, aliases):
    return paths.get(key) or paths.get(aliases.get(key))


class CategoryIcons(unittest.TestCase):
    def test_each_category_uses_the_expected_dictionary_key(self):
        self.assertEqual(load_categories(), EXPECTED)

    def test_every_category_key_exists_in_icon_dictionary(self):
        paths, aliases = aidx_icons._region()
        for code, key in load_categories().items():
            with self.subTest(code=code, key=key):
                self.assertIsNotNone(resolve(key, paths, aliases), f'{key} simge sozlugunde yok')

    def test_ten_groups_get_ten_distinct_icons(self):
        paths, aliases = aidx_icons._region()
        bodies = [resolve(key, paths, aliases) for key in load_categories().values()]
        self.assertEqual(len(set(bodies)), 10)

    def test_rendered_markup_is_not_the_file_fallback(self):
        fallback = aidx_icons.icon_markup('file')
        for code, key in load_categories().items():
            with self.subTest(code=code, key=key):
                if key == 'file':
                    continue
                self.assertNotEqual(str(aidx_icons.icon_markup(key)), str(fallback))


if __name__ == '__main__':
    unittest.main()
