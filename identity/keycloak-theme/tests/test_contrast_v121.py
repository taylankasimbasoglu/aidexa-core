"""aidexa-core-v121: v120 ile aynı görünüm; tek fark, tek kullanımlık şifre ekranında da adresin kısalması (EXA-121).

Çalıştırma: python3 -m unittest identity/keycloak-theme/tests/test_contrast_v121.py
"""

import pathlib
import unittest

KOK = pathlib.Path(__file__).resolve().parents[1]
YENI, ESKI = KOK / "aidexa-core-v121" / "login", KOK / "aidexa-core-v120" / "login"
DEGISEN = {"theme.properties", "login-otp.ftl", "resources/js/short-address.js"}
SATIR = '        <script src="${url.resourcesPath}/js/short-address.js" defer></script>\n'


class V121Test(unittest.TestCase):
    def test_only_expected_files_differ(self):
        ad = lambda kok: {str(p.relative_to(kok)) for p in kok.rglob("*") if p.is_file()}
        self.assertEqual(ad(YENI), ad(ESKI))
        self.assertEqual({a for a in ad(YENI) if (YENI / a).read_bytes() != (ESKI / a).read_bytes()}, DEGISEN)

    def test_otp_page_only_gains_the_script(self):
        yeni = (YENI / "login-otp.ftl").read_text(encoding="utf-8")
        self.assertEqual(yeni.count(SATIR), 1)
        self.assertEqual(yeni.replace(SATIR, ""), (ESKI / "login-otp.ftl").read_text(encoding="utf-8"))

    def test_address_is_shortened_without_touching_form_values(self):
        js = (YENI / "resources/js/short-address.js").read_text(encoding="utf-8")
        for metin in ("kc-form-login", "kc-otp-login-form", "aidexa-portal", "history.replaceState(history.state,'','/auth')"):
            self.assertIn(metin, js)
        for yasak in (".value=", ".value =", "fetch(", "XMLHttpRequest", "localStorage", "sessionStorage", "document.cookie", "location.assign", "location.replace"):
            self.assertNotIn(yasak, js)


if __name__ == "__main__":
    unittest.main()
