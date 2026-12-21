"""EXA-61 / DS-04 rol paneli yuvasi (karar 566ba920): statik birim kontrolleri.

Yuvanin modul ozetinin ilk ekraninda, bos / yetkisiz / veri durumlariyla ve SVG simgeli panel olarak
bulundugunu dogrular. Ag, sunucu, veritabani yok.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'portal/portal.js').read_text(encoding='utf-8')
CSS = (ROOT / 'portal/v10.css').read_text(encoding='utf-8')


class RolePanelStatic(unittest.TestCase):
    def render_group(self):
        return JS[JS.index('function renderGroup()'):JS.index('function renderMissing()')]

    def test_slot_is_first_on_summary_page(self):
        body = self.render_group()
        slot = body.index('data-role-slot')
        self.assertLess(slot, body.index("kpis([['Yetkili uygulama'"))
        self.assertLess(slot, body.index("class=\"homegrid\""))

    def test_three_states_and_data_contract(self):
        self.assertIn("statePanel('empty','Rol paneli henüz tanımlı değil.'", JS)
        self.assertIn("statePanel('denied','Bu rol panelini görüntüleme yetkiniz yok.'", JS)
        self.assertIn('rp.denied===true', JS)
        self.assertIn('rp.items||[]', JS)
        self.assertIn('const rp=g.role_panel', JS)

    def test_rolegrid_css_exists(self):
        self.assertIn('.rolegrid{', CSS)
        self.assertRegex(CSS, r'\.roleitem\{')

    def test_role_panel_has_svg_icon_via_shared_panel(self):
        self.assertRegex(JS, r"panel\(rp\?\.title\|\|'Rol paneli','shield',body\)")


if __name__ == '__main__':
    unittest.main()
