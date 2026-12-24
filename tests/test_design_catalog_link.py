"""DS-05 / EXA-62: Tema ve Renk Yönetimi sayfasında yöneticiye özel 'Bileşen kataloğu' bağlantısı.
EXA-100 (KAR-031 işi, kullanıcı onayı): katalog kısa adresi /tasarim-yonetimi/bilesen-katalogu; eski dosya adresi
kalıcı yönlendirmeyle kısa adrese gider. Sol menüye yeni madde eklenmez. Veritabanı gerekmez."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = (ROOT / 'aidexa_people/static/theme-admin.html').read_text(encoding='utf-8')
API = (ROOT / 'aidexa_people/api.py').read_text(encoding='utf-8')
PAGE_PATHS = (ROOT / 'portal/page_paths.py').read_text(encoding='utf-8')
CATALOG = '/tasarim-yonetimi/bilesen-katalogu'
OLD = '/panel/people-v1/ui/design-catalog.html'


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

    def test_short_path_is_admin_page_and_old_address_moves(self):
        from portal.page_paths import ADMIN_PAGES, PEOPLE_ADMIN_PATHS
        self.assertEqual(ADMIN_PAGES['/admin/design-catalog-ui'], CATALOG)
        self.assertIn(CATALOG, PEOPLE_ADMIN_PATHS)  # yönetici sayfası: MFA ve yetki kuralı kısa adrese de uygulanır
        self.assertIn("prefix+'/ui/design-catalog.html','people_design_catalog_moved'", API)
        self.assertIn("moved(ADMIN_PAGES['/admin/design-catalog-ui'])", API)

    def test_no_menu_entry_and_single_link(self):
        self.assertNotIn('/personel/katalog', PAGE_PATHS)
        self.assertEqual(PAGE_PATHS.count('/tasarim-yonetimi/'), 1)
        self.assertEqual(THEME.count(CATALOG), 1)
        self.assertNotIn(OLD, THEME)


    def test_nginx_has_identical_block_for_short_path(self):
        conf = (ROOT / 'deploy/nginx/aidexa-portal-tasarim-yonetimi.conf').read_text(encoding='utf-8')
        blocks = dict(re.findall(r'location = (\S+) \{(.*?)\n\}', conf, re.S))
        self.assertEqual(set(blocks), {'/tasarim-yonetimi', CATALOG})
        self.assertEqual(blocks[CATALOG], blocks['/tasarim-yonetimi'])

if __name__ == '__main__':
    unittest.main()
