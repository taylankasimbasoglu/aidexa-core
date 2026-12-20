"""DS-05 / EXA-62: Tema ve Renk Yönetimi sayfasında yöneticiye özel 'Bileşen kataloğu' bağlantısı.
Yeni public adres ve sol menü maddesi yoktur; bağlantı mevcut yönetici varlık yolunu gösterir. Veritabanı gerekmez."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = (ROOT / 'aidexa_people/static/theme-admin.html').read_text(encoding='utf-8')
API = (ROOT / 'aidexa_people/api.py').read_text(encoding='utf-8')
PAGE_PATHS = (ROOT / 'portal/page_paths.py').read_text(encoding='utf-8')
CATALOG = '/panel/people-v1/ui/design-catalog.html'


class DesignCatalogLinkTest(unittest.TestCase):
    def test_link_points_to_catalog_with_svg_icon(self):
        m = re.search(r'<a class="tp-link" href="([^"]+)">(.*?)</a>', THEME, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), CATALOG)
        self.assertRegex(m.group(2), r'<svg[^>]*aria-hidden="true"')
        self.assertIn('Bileşen kataloğu', m.group(2))

    def test_catalog_asset_is_allowed_for_admin_assets(self):
        block = re.search(r"if asset not in \(('management\.html'.*?)\): abort\(404\)", API, re.S)
        self.assertIsNotNone(block)
        self.assertIn("'design-catalog.html'", block.group(1))
        self.assertIn("'design-catalog.js'", block.group(1))

    def test_no_new_public_path_or_menu_entry(self):
        self.assertNotIn('design-catalog', PAGE_PATHS)
        self.assertNotIn('/personel/katalog', PAGE_PATHS)
        self.assertNotIn('/tasarim-yonetimi/', PAGE_PATHS)
        self.assertEqual(THEME.count('design-catalog.html'), 1)


if __name__ == '__main__':
    unittest.main()
