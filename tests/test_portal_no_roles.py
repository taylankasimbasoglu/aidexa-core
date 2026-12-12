"""Portal rolu olmayan kullanici (test.yetkisiz) yonlendirme dongusune girmemeli.

Keycloak, istemcinin kapsamindaki rollerden hicbirine sahip olmayan kullanicinin token'ina
realm_access eklemez. check_claims bunu gecersiz token sayinca oturum silinip girise
donuluyor, Keycloak oturumu acik oldugu icin de sonsuz yonlendirme olusuyordu.
"""
import importlib
import os
import pathlib
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "portal"
ENV = {"AIDEXA_PUBLIC_ORIGIN": "https://test.aidexacore.org.tr",
       "AIDEXA_TRUSTED_HOSTS": "test.aidexacore.org.tr",
       "OIDC_ISSUER": "https://www.aidexacore.org.tr/auth/realms/aidexa-test",
       "OIDC_CLIENT_ID": "aidexa-portal-test"}


def load():
    sys.path.insert(0, str(ROOT))
    old = {k: os.environ.get(k) for k in ENV}
    try:
        os.environ.update(ENV)
        import security
        return importlib.reload(security)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def token(**extra):
    now = time.time()
    data = {"active": True, "sub": "u1", "iss": ENV["OIDC_ISSUER"], "client_id": ENV["OIDC_CLIENT_ID"],
            "azp": ENV["OIDC_CLIENT_ID"], "aud": [ENV["OIDC_CLIENT_ID"]], "exp": now + 300, "nbf": 0}
    data.update(extra)
    return data


class NoRoleUserTests(unittest.TestCase):
    def setUp(self):
        self.s = load()

    def test_missing_realm_access_means_no_roles(self):
        data = self.s.check_claims(token(), "u1")
        self.assertIsNotNone(data)
        self.assertEqual(data["realm_access"]["roles"], [])

    def test_roles_kept_when_present(self):
        data = self.s.check_claims(token(realm_access={"roles": ["portal-access"]}), "u1")
        self.assertEqual(data["realm_access"]["roles"], ["portal-access"])

    def test_other_checks_still_enforced(self):
        self.assertIsNone(self.s.check_claims(token(active=False), "u1"))
        self.assertIsNone(self.s.check_claims(token(), "baska"))
        self.assertIsNone(self.s.check_claims(token(aud=["account"]), "u1"))
        self.assertIsNone(self.s.check_claims(token(realm_access="x"), "u1"))
        self.assertIsNone(self.s.check_claims(token(realm_access={"roles": [1]}), "u1"))


if __name__ == "__main__":
    unittest.main()
