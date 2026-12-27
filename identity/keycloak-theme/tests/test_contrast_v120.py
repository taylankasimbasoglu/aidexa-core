"""aidexa-core-v120: marka rengi, okunurluk ve giriş etkisinin sınırları (EXA-121, KAR-048 ve KAR-049).

Çalıştırma: python3 -m unittest identity/keycloak-theme/tests/test_contrast_v120.py
"""

import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_contrast import contrast  # noqa: E402

THEME = pathlib.Path(__file__).resolve().parents[1] / "aidexa-core-v120" / "login"
MARKA = "#1d63ed"


def oku(ad):
    return (THEME / ad).read_text(encoding="utf-8")


class V120Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = oku("resources/css/aidexa.css").lower()
        cls.js = oku("resources/js/giris-etkisi.js")
        cls.sablon = oku("template.ftl")
        cls.giris = oku("login.ftl")
        cls.otp = oku("login-otp.ftl")
        cls.gorsel = oku("gorsel.ftl")

    def test_brand_colour(self):
        self.assertIn(f"--marka:{MARKA}", self.css)
        for metin in (self.css, self.gorsel, self.sablon):
            self.assertNotIn("#0481be", metin.lower())

    def test_text_is_readable(self):
        for yazi, zemin in (
            (MARKA, "#ffffff"), (MARKA, "#f5f8ff"), ("#ffffff", MARKA), ("#ffffff", "#1550cf"),
            ("#0b1f3a", "#ffffff"), ("#4a5672", "#ffffff"), ("#4a5672", "#f5f8ff"), ("#b42318", "#ffffff"),
            ("#5b6780", "#ffffff"), ("#0b1f3a", "#fdf0ee"), ("#0b1f3a", "#fff6e5"), ("#1550cf", "#e6eefe"),
        ):
            self.assertGreaterEqual(contrast(yazi, zemin), 4.5, (yazi, zemin))
        # Kutu ve boş kalp çerçevesi yazı değildir; en az 3:1.
        self.assertGreaterEqual(contrast("#8191b4", "#ffffff"), 3)

    def test_wording_and_removed_parts(self):
        for metin in ("DİJİTAL İYİLİK PLATFORMU", "Tek Merkezde.", "İyiliği veriye, veriyi güvene dönüştürür."):
            self.assertIn(metin, self.sablon)
        for metin in ("İYİLİK", "VERİ", "GÜVEN"):
            self.assertIn(f">{metin}</text>", self.gorsel)
        self.assertNotIn("dashboard.webp", self.sablon)
        self.assertNotIn("kc-locale", self.sablon)
        self.assertFalse((THEME / "resources/img/dashboard.webp").exists())

    def test_login_form_contract_is_unchanged(self):
        for metin in ('id="kc-form-login"', 'action="${url.loginAction}"', 'id="username"', 'id="password"', 'name="credentialId"', 'id="kc-login"'):
            self.assertIn(metin, self.giris)
        for metin in ('id="kc-otp-login-form"', 'action="${url.loginAction}"', 'id="otp" name="otp"', 'autocomplete="one-time-code"', 'name="selectedCredentialId"', 'id="kc-login"'):
            self.assertIn(metin, self.otp)
        eski = THEME.parents[1] / "aidexa-core-v119" / "login"
        for ad in ("resources/js/form-layout.js", "resources/js/short-address.js"):
            self.assertEqual((eski / ad).read_bytes(), (THEME / ad).read_bytes(), ad)

    def test_effect_only_counts_password_characters(self):
        self.assertEqual(set(re.findall(r"sifre\.value\b[^\s|)]*", self.js)), {"sifre.value.length"})
        for yasak in ("fetch(", "XMLHttpRequest", "sendBeacon", "localStorage", "sessionStorage", "document.cookie", "console.", "innerHTML", "eval("):
            self.assertNotIn(yasak, self.js)

    def test_no_outside_addresses(self):
        for metin in (self.css, self.gorsel, self.js):
            self.assertEqual([a for a in re.findall(r"https?://[^\s\"')]+", metin) if "w3.org" not in a], [])
        for ad in re.findall(r"url\('\.\./([^']+)'\)", oku("resources/css/aidexa.css")):
            self.assertTrue((THEME / "resources" / ad).is_file(), ad)

    def test_reduced_motion(self):
        self.assertIn("prefers-reduced-motion:reduce", self.css)
        self.assertIn("prefers-reduced-motion: reduce", self.js)

    def test_turkish_for_every_browser_language(self):
        for dil in ("tr", "en"):
            metin = oku(f"messages/messages_{dil}.properties")
            for satir in ("doLogIn=Giriş Yap", "loginOtpOneTime=Tek kullanımlık şifre", "invalidTotpMessage=Şifre yanlış, yeniden deneyin."):
                self.assertIn(satir, metin)


if __name__ == "__main__":
    unittest.main()
