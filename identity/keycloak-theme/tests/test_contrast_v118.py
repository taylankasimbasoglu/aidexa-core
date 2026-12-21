"""aidexa-core-v118: alt başlık ve destek metni kontrastı (EXA-72, karar 2b21e341).

Canlı ölçüm (v117): iki metin Keycloak taban temasından #72767b hesaplanıyordu.
v118'de bu iki öğe için yeterince özgül seçici ve #4f5a66 rengi tanımlıdır; test
renklerin iki zeminin en koyu ucunda da WCAG 4,5:1'i geçtiğini ve seçicilerin
CSS'te gerçekten bulunduğunu doğrular.

Çalıştırma: python3 -m unittest identity/keycloak-theme/tests/test_contrast_v118.py
"""

import pathlib
import re
import unittest

from test_contrast import contrast

THEME = pathlib.Path(__file__).resolve().parents[1] / "aidexa-core-v118" / "login"
CSS = THEME / "resources" / "css" / "aidexa.css"
PROPS = THEME / "theme.properties"

COLOR = "#4f5a66"
# (etiket, zemin) — kart degradesi uçları ve destek kutusu degradesi uçları
BACKGROUNDS = {
    "subtitle": [("kart başlangıcı", "#fbfdff"), ("kart ortası", "#edf6fc"), ("kart en koyu ucu", "#e6f4f9")],
    "support": [("destek başlangıcı", "#e6f8fa"), ("destek en koyu ucu", "#d3eff6")],
}
OLD_MEASURED = "#72767b"


def _block(css: str, selector: str) -> str:
    m = re.search(re.escape(selector) + r"\s*(?:,[^{]*)?\{([^}]*)\}", css)
    return m.group(1) if m else ""


class V118ContrastTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = CSS.read_text(encoding="utf-8").lower()

    def test_theme_properties_is_v118(self):
        text = PROPS.read_text(encoding="utf-8")
        self.assertIn("aidexa-core-v118", text)
        self.assertNotIn("aidexa-core-v117", text)
        self.assertIn("css/aidexa.css", text)

    def test_specific_selectors_set_color(self):
        for sel in (
            ".login-pf-page .card-pf p.aidexa-subtitle",
            ".login-pf-page #kc-form-wrapper p.aidexa-subtitle",
            ".login-pf-page .aidexa-support p",
            ".login-pf-page #aidexa-support p",
        ):
            body = _block(self.css, sel)
            self.assertIn(f"color:{COLOR}", body.replace(" ", ""), f"{sel} rengi {COLOR} değil")
            self.assertNotIn("!important", body, f"{sel} !important kullanmamalı")

    def test_old_measured_color_not_used(self):
        self.assertNotIn(f"color:{OLD_MEASURED}", self.css.replace(" ", ""))

    def test_contrast_on_darkest_ends(self):
        for name, bgs in BACKGROUNDS.items():
            for label, bg in bgs:
                ratio = contrast(COLOR, bg)
                self.assertGreater(ratio, 4.5, f"{name} / {label}: {ratio:.2f}")

    def test_old_color_failed_on_darkest_ends(self):
        # Canlı ölçümün (4,07 ve 3,80) yeniden üretildiğini doğrular.
        self.assertAlmostEqual(contrast(OLD_MEASURED, "#e6f4f9"), 4.07, places=2)
        self.assertAlmostEqual(contrast(OLD_MEASURED, "#d3eff6"), 3.80, places=2)

    def test_gradient_endpoints_exist_in_css(self):
        for hexv in ("#e6f4f9", "#d3eff6", "#e6f8fa"):
            self.assertIn(hexv, self.css)


if __name__ == "__main__":
    unittest.main()
