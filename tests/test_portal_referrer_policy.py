"""Cikis (POST /cikis) Origin kontrolu icin Referrer-Policy regresyon testi.

Referrer-Policy 'no-referrer' iken tarayicilar ayni kaynaktan gelen form POST'unda
Origin basligini 'null' gonderir; portalin Origin kontrolu bu yuzden cikisi 403 ile reddeder.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "portal"


class ReferrerPolicyTests(unittest.TestCase):
    def test_app_does_not_send_no_referrer(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        values = re.findall(r'\["Referrer-Policy"\]\s*=\s*"([^"]+)"', src)
        self.assertTrue(values, "app.py Referrer-Policy basligini ayarlamali")
        self.assertNotIn("no-referrer", values)
        self.assertEqual(set(values), {"same-origin"})

    def test_security_headers_same_origin(self):
        src = (ROOT / "security.py").read_text(encoding="utf-8")
        self.assertIn("'Referrer-Policy':'same-origin'", src)


if __name__ == "__main__":
    unittest.main()
