"""DS-05 / EXA-62: yeni modül şablonu — statik kontroller (ağ, veritabanı ve tarayıcı gerekmez).
Kural: testler gevşetilmez; ağ çağrısı, yasak kalıp, yazı boyutu ve izin listesi burada denetlenir."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'aidexa_people/static'
HTML = (STATIC / 'module-template.html').read_text(encoding='utf-8')
JS = (STATIC / 'module-template.js').read_text(encoding='utf-8')
CSS = (STATIC / 'module-template.css').read_text(encoding='utf-8')
API = (ROOT / 'aidexa_people/api.py').read_text(encoding='utf-8')
CATALOG = (STATIC / 'design-catalog.html').read_text(encoding='utf-8')
GUIDE = (ROOT / 'docs/design-system/yeni-modul-rehberi.md').read_text(encoding='utf-8')
V10 = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')


class ModuleTemplateStaticTest(unittest.TestCase):
    def test_files_exist(self):
        for name in ('module-template.html', 'module-template.js', 'module-template.css'):
            self.assertTrue((STATIC / name).is_file(), name)

    def test_allowlist_serves_template_assets(self):
        block = re.search(r"if asset not in \(('management\.html'.*?)\): abort\(404\)", API, re.S)
        self.assertIsNotNone(block)
        for name in ('module-template.html', 'module-template.js', 'module-template.css'):
            self.assertIn(f"'{name}'", block.group(1), name)

    def test_catalog_links_to_template(self):
        self.assertIn('href="/panel/people-v1/ui/module-template.html"', CATALOG)

    def test_five_screens_present(self):
        for view in ('panel', 'liste', 'kayit', 'detay', 'yetkisiz'):
            self.assertIn(f'id="view-{view}"', HTML, view)

    def test_rol_paneli_is_first_menu_item(self):
        links = re.findall(r'<a href="#/(\w+)" data-route="(\w+)"', HTML)
        self.assertEqual(links[0], ('panel', 'panel'))
        self.assertEqual([r for _, r in links], ['panel', 'liste', 'kayit', 'detay'])

    def test_a69_short_addresses_shown(self):
        for addr in ('/ornek-modul', '/ornek-modul/liste', '/ornek-modul/kayit', '/ornek-modul/detay'):
            self.assertIn(addr, HTML, addr)

    def test_four_states_are_wired(self):
        for mode in ('normal', 'loading', 'empty', 'error', 'forbidden'):
            self.assertIn(f'data-mode="{mode}"', HTML, mode)
        for kind in ("'loading'", "'empty'", "'error'"):
            self.assertIn(kind, JS, kind)
        self.assertIn("mode === 'forbidden'", JS)

    def test_no_network_or_unsafe_dom_in_script(self):
        for forbidden in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'innerHTML'):
            self.assertNotIn(forbidden, JS, forbidden)

    def test_no_inline_script_or_style_in_html(self):
        self.assertNotRegex(HTML, r'<script(?![^>]*\bsrc=)')
        self.assertNotRegex(HTML, r'<style')
        self.assertNotRegex(HTML, r'\sstyle="')

    def test_minimum_text_size_is_12px(self):
        sizes = [float(m) for m in re.findall(r'font(?:-size)?:\s*(\d+(?:\.\d+)?)px', CSS)]
        self.assertTrue(sizes, 'CSS boyut bildirimi bulunamadı')
        self.assertGreaterEqual(min(sizes), 12.0, sizes)

    def test_body_font_matches_v10(self):
        v10_body = re.search(r'body\{[^}]*font:([^;}]+)', V10).group(1).strip()
        tpl_body = re.search(r'body\{[^}]*font:([^;}]+)', CSS).group(1).strip()
        self.assertEqual(tpl_body, v10_body)

    def test_focus_ring_is_three_pixels(self):
        self.assertIn('outline:3px solid var(--focus)', CSS)

    def test_guide_has_required_sections(self):
        for heading in ('## 1. Çerçeve kararı', '## 2. Dosya yapısı', '## 3. Token', '## 4. Simge',
                        '## 5. Düğme standardı', '## 6. Dört zorunlu durum', '## 7. Menü ve adresler',
                        '## 8. Test kuralları', '## 9. Kabul ve sınırlar'):
            self.assertIn(heading, GUIDE, heading)

    def test_guide_records_kar024_decisions(self):
        for token in ('KAR-024', 'KAR-021', 'KAR-014', '#315F97', '#3C6DA8', '12px'):
            self.assertIn(token, GUIDE, token)

    def test_sidebar_links_are_not_styled_as_buttons(self):
        # ui-kit.js, 'Yeni' ile başlayan her <a> öğesini btn-add yapar; kenar menü bağlantıları
        # bunu almamalı (EXA-62 kontrast düzeltmesi: 3,32:1 → menü stili korunur).
        nav = re.search(r'<nav aria-label="Modül sayfaları">(.*?)</nav>', HTML, re.S)
        self.assertIsNotNone(nav)
        links = re.findall(r'<a [^>]*>', nav.group(1))
        self.assertEqual(len(links), 4)
        for link in links:
            self.assertIn('data-ui="nav"', link, link)
            self.assertNotIn('btn-add', link, link)


if __name__ == '__main__':
    unittest.main()
