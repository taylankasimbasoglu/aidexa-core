"""A-12: Benim Sayfam CSP form-action, POST /cikis ve Keycloak yonlendirmesine izin verir (portal/security.py ile ayni kural)."""
import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'portal'))
sys.path.insert(0, str(root))

from aidexa_people.api import home_form_action  # noqa: E402

PUBLIC = 'https://www.aidexacore.org.tr'


class HomeFormActionTest(unittest.TestCase):
    def test_same_origin_issuer(self):
        env = {'OIDC_ISSUER': PUBLIC + '/auth/realms/aidexa'}
        self.assertEqual(home_form_action(PUBLIC, env), "'self'")

    def test_other_origin_issuer_is_added(self):
        env = {'OIDC_ISSUER': 'https://kc.example.org/auth/realms/aidexa'}
        self.assertEqual(home_form_action(PUBLIC, env), "'self' https://kc.example.org")

    def test_never_none(self):
        self.assertNotIn("'none'", home_form_action(PUBLIC, {'OIDC_ISSUER': 'gecersiz'}))


if __name__ == '__main__':
    unittest.main()
