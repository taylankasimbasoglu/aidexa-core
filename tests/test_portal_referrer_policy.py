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


class FormActionTests(unittest.TestCase):
    """Cikis sonrasi Keycloak'a yonlendirme CSP form-action ile engellenmemeli."""

    def _load(self, env):
        import importlib, os, sys
        sys.path.insert(0, str(ROOT))
        old = {k: os.environ.get(k) for k in env}
        try:
            os.environ.update(env)
            import security
            return importlib.reload(security)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_live_same_origin_keeps_self_only(self):
        s = self._load({"AIDEXA_PUBLIC_ORIGIN": "https://www.aidexacore.org.tr",
                        "OIDC_ISSUER": "https://www.aidexacore.org.tr/auth/realms/aidexa"})
        self.assertIn("form-action 'self';", s.CSP)

    def test_test_site_allows_issuer_origin(self):
        s = self._load({"AIDEXA_PUBLIC_ORIGIN": "https://test.aidexacore.org.tr",
                        "AIDEXA_TRUSTED_HOSTS": "test.aidexacore.org.tr",
                        "OIDC_ISSUER": "https://www.aidexacore.org.tr/auth/realms/aidexa-test"})
        self.assertIn("form-action 'self' https://www.aidexacore.org.tr;", s.CSP)
        self.assertNotIn("*", s.CSP)
