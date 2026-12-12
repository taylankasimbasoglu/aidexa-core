"""Yonetici servisi: varsayilan rol adi realm'den turetilir; AIDEXA_ADMIN_ENABLED siki okunur."""
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "portal"
sys.path.insert(0, str(ROOT))
_ENV = {"AIDEXA_PUBLIC_ORIGIN": "https://test.aidexacore.org.tr",
        "AIDEXA_TRUSTED_HOSTS": "test.aidexacore.org.tr"}
_old = {k: os.environ.get(k) for k in _ENV}
try:
    os.environ.update(_ENV)
    import envconfig  # noqa: E402
    import admin_backend  # noqa: E402
    from admin_backend import Keycloak, Rejected  # noqa: E402
finally:
    for _k, _v in _old.items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v

UID = "u-target"
ACTOR = "u-actor"
GID = "g-managed"


class FakeKeycloak(Keycloak):
    """HTTP katmani (request) sahte; safe_target/create mantigi gercek."""

    def __init__(self, realm, roles, client_mappings=None):
        super().__init__("https://kc.internal/auth", "svc-admin", "s", GID, "/managed",
                         realm=realm)
        self.fake_roles = roles
        self.fake_mappings = client_mappings or {}
        self.calls = []
        self.users_created = []

    def request(self, path, method="GET", data=None, token=None, form=False):
        self.calls.append((method, path))
        if path.endswith("/openid-connect/token"):
            return {"access_token": "t"}
        base = "/admin/realms/" + self.realm
        assert path.startswith(base), path
        p = path[len(base):]
        if p.startswith("/groups/" + GID + "/members"):
            return [{"id": UID, "username": "yeni.kisi"}]
        if p == "/users/" + UID:
            return {"id": UID, "enabled": False}
        if p == "/users/" + UID + "/role-mappings/realm/composite":
            return [{"name": r} for r in self.fake_roles]
        if p == "/users/" + UID + "/role-mappings":
            return {"clientMappings": self.fake_mappings}
        if p == "/users/" + UID + "/role-mappings/realm":
            if method == "POST":
                self.fake_assigned = [r["name"] for r in data]
                return None
            return [{"name": r} for r in getattr(self, "fake_assigned", [])]
        if p.startswith("/roles/"):
            name = p[len("/roles/"):]
            return {"name": name, "composite": False, "clientRole": False}
        if p == "/users" and method == "POST":
            self.users_created.append(data)
            return None
        raise AssertionError((method, path))


class SafeTargetRealmTest(unittest.TestCase):
    def test_default_role_of_each_realm_is_accepted(self):
        for realm in ("aidexa", "aidexa-test"):
            kc = FakeKeycloak(realm, ["default-roles-" + realm, "portal-access", "offline_access", "uma_authorization"])
            self.assertEqual(kc.safe_target(UID, ACTOR)["id"], UID, realm)

    def test_only_default_role(self):
        for realm in ("aidexa", "aidexa-test"):
            kc = FakeKeycloak(realm, ["default-roles-" + realm])
            self.assertEqual(kc.safe_target(UID, ACTOR)["id"], UID)

    def test_other_realm_default_role_rejected(self):
        kc = FakeKeycloak("aidexa-test", ["default-roles-aidexa"])
        with self.assertRaises(Rejected):
            kc.safe_target(UID, ACTOR)
        kc = FakeKeycloak("aidexa", ["default-roles-aidexa-test"])
        with self.assertRaises(Rejected):
            kc.safe_target(UID, ACTOR)

    def test_protected_roles_rejected(self):
        for realm in ("aidexa", "aidexa-test"):
            for bad in ("portal-admin", "admin", "realm-admin", "create-realm"):
                kc = FakeKeycloak(realm, ["default-roles-" + realm, bad])
                with self.assertRaises(Rejected, msg=(realm, bad)):
                    kc.safe_target(UID, ACTOR)

    def test_unexpected_client_mapping_rejected(self):
        kc = FakeKeycloak("aidexa-test", ["default-roles-aidexa-test"],
                          {"realm-management": {"mappings": [{"name": "manage-users"}]}})
        with self.assertRaises(Rejected):
            kc.safe_target(UID, ACTOR)

    def test_actor_rejected(self):
        kc = FakeKeycloak("aidexa", ["default-roles-aidexa"])
        with self.assertRaises(Rejected):
            kc.safe_target(ACTOR, ACTOR)

    def test_create_path_uses_realm_default_role(self):
        for realm in ("aidexa", "aidexa-test"):
            kc = FakeKeycloak(realm, ["default-roles-" + realm])
            data = {"firstName": "A", "lastName": "B", "email": "a@b.co", "username": "yeni.kisi", "apps": []}
            self.assertEqual(kc.create(data, ACTOR), UID)
            self.assertEqual(len(kc.users_created), 1)
            self.assertEqual(kc.fake_assigned, ["portal-access"])

    def test_realm_derived_from_issuer(self):
        old = os.environ.get("OIDC_ISSUER")
        os.environ["OIDC_ISSUER"] = "https://www.aidexacore.org.tr/auth/realms/aidexa-test"
        try:
            kc = Keycloak("https://kc.internal/auth", "svc-admin", "s", GID, "/managed")
            self.assertEqual(kc.realm, "aidexa-test")
        finally:
            if old is None:
                os.environ.pop("OIDC_ISSUER")
            else:
                os.environ["OIDC_ISSUER"] = old


class AdminEnabledFlagTest(unittest.TestCase):
    def test_default_off(self):
        self.assertFalse(envconfig.admin_enabled({}))
        self.assertFalse(envconfig.admin_enabled({"AIDEXA_ADMIN_ENABLED": ""}))
        self.assertFalse(envconfig.admin_enabled({"AIDEXA_ADMIN_ENABLED": "  "}))

    def test_on_values(self):
        for v in ("1", "true", "TRUE", "True", "yes", "on", " On "):
            self.assertTrue(envconfig.admin_enabled({"AIDEXA_ADMIN_ENABLED": v}), v)

    def test_off_values(self):
        for v in ("0", "false", "FALSE", "no", "off"):
            self.assertFalse(envconfig.admin_enabled({"AIDEXA_ADMIN_ENABLED": v}), v)

    def test_garbage_raises(self):
        for v in ("2", "enabled", "tru", "evet", "1 1"):
            with self.assertRaises(ValueError, msg=v):
                envconfig.admin_enabled({"AIDEXA_ADMIN_ENABLED": v})

    def test_reads_os_environ(self):
        old = os.environ.get("AIDEXA_ADMIN_ENABLED")
        try:
            os.environ["AIDEXA_ADMIN_ENABLED"] = "true"
            self.assertTrue(envconfig.admin_enabled())
            os.environ["AIDEXA_ADMIN_ENABLED"] = "bogus"
            with self.assertRaises(ValueError):
                envconfig.admin_enabled()
        finally:
            if old is None:
                os.environ.pop("AIDEXA_ADMIN_ENABLED", None)
            else:
                os.environ["AIDEXA_ADMIN_ENABLED"] = old


if __name__ == "__main__":
    unittest.main()
