"""EXA-61 / DS-04 modul ozet sayfalari (karar cd52fe0f, e8bb5656): statik birim kontrolleri.

Ag, sunucu, veritabani yok. Portal kaynaklarinda ad tiklamasi / ok ayrimi, ozet sayfasi gostergeleri,
bos-yukleniyor-hata-yetkisiz durum panelleri ve ana buton rengi dogrulanir.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'portal/portal.js').read_text(encoding='utf-8')
CSS = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')


class ModuleSummaryStatic(unittest.TestCase):
    def test_group_name_click_opens_module_page_and_chevron_opens_submenu(self):
        m = re.search(r"\$\('nav'\)\.addEventListener\('click'.*?\n", JS)
        self.assertIsNotNone(m, 'nav click handler yok')
        line = m.group(0)
        self.assertIn('toggleFlyout(id,b)', line)
        # A-18 (25.12.2026): modul adi da alt menuyu acar; sayfa degismez, yeni sekme acilmaz.
        self.assertIn('toggleAccordion(id)', line)
        self.assertNotIn('openModule(', line); self.assertNotIn('go(', line)

    def test_summary_page_has_indicators_and_apps(self):
        block = JS[JS.index('function renderGroup()'):JS.index('function renderMissing()')]
        self.assertIn("'Yetkili uygulama'", block)
        self.assertIn("'Çalışma bölümü'", block)
        self.assertIn("'Yayında'", block)
        self.assertIn("'Modül uygulamaları'", block)
        self.assertIn("'Son işlemler'", block)

    def test_all_four_states_are_defined_with_icons(self):
        self.assertRegex(JS, r"STATE_ICON=\{loading:'clock',empty:'folder',error:'alert',denied:'shield'\}")
        self.assertIn('function statePanel(kind,title,text)', JS)
        self.assertIn('role="${kind===\'error\'?\'alert\':\'status\'}"', JS)
        self.assertIn("statePanel('denied'", JS)
        self.assertIn("statePanel('empty'", JS)

    def test_primary_button_color_is_project_blue(self):
        self.assertRegex(CSS, r'\.btn-primary\{background:#315f97;border-color:#315f97\}')

    def test_state_css_exists(self):
        self.assertIn('.statebox{', CSS)
        self.assertIn('.state-error', CSS)


if __name__ == '__main__':
    unittest.main()
