"""aidexa-core-v119: logodaki CORE mavisi, yazılar ve okunurluk (EXA-121, 27.12.2026).

Çalıştırma: python3 -m unittest identity/keycloak-theme/tests/test_contrast_v119.py
"""

import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_contrast import contrast  # noqa: E402

THEME = pathlib.Path(__file__).resolve().parents[1] / "aidexa-core-v119" / "login"
CORE = "#0481be"
INK = "#0b243b"


class V119Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (THEME / "resources" / "css" / "aidexa.css").read_text(encoding="utf-8").lower()
        cls.ftl = (THEME / "template.ftl").read_text(encoding="utf-8")

    def test_wording(self):
        self.assertIn("DİJİTAL İYİLİK PLATFORMU", self.ftl)
        self.assertIn("İyiliği veriye, veriyi güvene dönüştürür.", self.ftl)
        for word in ("İYİLİK</li>", "VERİ</li>", "GÜVEN</li>"):
            self.assertIn(word, self.ftl)
        self.assertNotIn("KURUMSAL ÇALIŞMA PLATFORMU", self.ftl)
        self.assertNotIn("Temsili çalışma alanı", self.ftl)

    def test_single_blue(self):
        self.assertIn(f"--teal:{CORE}", self.css)
        self.assertIn(f"background:{CORE}!important", self.css)
        for old in ("#006a72", "#00616a", "#00afb4", "#00b8b8", "#009da7", "#00d5d8", "#00c9d2", "#007e88"):
            self.assertNotIn(old, self.css)

    def test_core_blue_is_readable_as_large_text(self):
        # Büyük kalın yazı (>= 18,66px kalın): en az 3:1. Kaşe, slogan ve düğme en az 19px'tir.
        for bg in ("#ffffff", "#fbfdff", "#e6f4f9", "#edf5fb", "#dbe8f4"):
            self.assertGreaterEqual(contrast(CORE, bg), 3.0, bg)
        self.assertGreaterEqual(len(re.findall(r"font-size:max\(19px,", self.css)), 3)

    def test_small_links_use_ink(self):
        self.assertIn(".aidexa-reset-link{color:var(--ink)!important;}", self.css)
        for bg in ("#fbfdff", "#e6f4f9", "#d6e9f9"):
            self.assertGreater(contrast(INK, bg), 4.5)

    def test_templates_keep_login_form(self):
        old = THEME.parents[1] / "aidexa-core-v118" / "login"
        for name in ("login.ftl", "messages/messages_tr.properties", "resources/js/form-layout.js", "resources/js/short-address.js"):
            self.assertEqual((old / name).read_bytes(), (THEME / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
