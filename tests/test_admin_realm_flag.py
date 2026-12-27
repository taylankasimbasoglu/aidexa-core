"""Yonetici servisi: varsayilan rol adi realm'den turetilir; AIDEXA_ADMIN_ENABLED siki okunur."""
import os
import pathlib
import sys
import tempfile
import unittest
from urllib.error import HTTPError

ROOT = pathlib.Path(__file__).resolve().parents[1] / "portal"
sys.path.insert(0, str(ROOT))
_ENV = {"AIDEXA_PUBLIC_ORIGIN": "https://test.aidexacore.org.tr",
        "AIDEXA_TRUSTED_HOSTS": "test.aidexacore.org.tr"}
_old = {k: os.environ.get(k) for k in _ENV}
try:
    os.environ.update(_ENV)
    import envconfig  # noqa: E402
    import admin_backend  # noqa: E402
    from admin_backend import Conflict, Incomplete, Keycloak, Rejected, UpstreamError  # noqa: E402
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
        self.mappable = sorted(admin_backend.ROLES)
        self.composites = set()
        self.create_status = None
        self.map_status = None  # kullanici uzerinde map-roles izni yoksa canlida 403

    @staticmethod
    def fail_http(code, method, path):
        error = UpstreamError("x")
        error.step = admin_backend.step_name(method, path)
        raise error from HTTPError("https://kc.internal", code, "x", {}, None)

    def request(self, path, method="GET", data=None, token=None, form=False):
        self.calls.append((method, path))
        if path.endswith("/openid-connect/token"):
            return {"access_token": "t"}
        base = "/admin/realms/" + self.realm
        assert path.startswith(base), path
        p = path[len(base):]
        if p.startswith("/groups/" + GID + "/members"):
            # Keycloak kullanici adini kucuk harfle saklar
            return [{"id": UID, "username": u["username"].lower()} for u in self.users_created] or [{"id": UID, "username": "yeni.kisi"}]
        if p == "/users/" + UID:
            return {"id": UID, "enabled": False}
        if p == "/users/" + UID + "/role-mappings/realm/composite":
            return [{"name": r} for r in self.fake_roles]
        if p == "/users/" + UID + "/role-mappings":
            return {"clientMappings": self.fake_mappings}
        if p == "/users/" + UID + "/role-mappings/realm":
            if method != "GET" and self.map_status:
                self.fail_http(self.map_status, method, path)
            have = getattr(self, "fake_assigned", [])
            names = [r["name"] for r in data or []]
            if method == "POST":
                self.fake_assigned = have + names
                return None
            if method == "DELETE":
                self.fake_assigned = [n for n in have if n not in names]
                return None
            return [{"name": r} for r in getattr(self, "fake_assigned", [])]
        if p == "/users/" + UID + "/role-mappings/realm/available":
            have = getattr(self, "fake_assigned", [])
            return [{"name": n, "composite": n in self.composites, "clientRole": False} for n in self.mappable if n not in have]
        if p.startswith("/roles/"):  # canlidaki gibi: hizmet hesabinda view-realm yok (EXA-116)
            self.fail_http(403, method, path)
        if p == "/users" and method == "POST":
            if self.create_status:
                self.fail_http(self.create_status, method, path)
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


class HrRoleTest(unittest.TestCase):
    """A-262: İK yöneticisi rolü panelden tek tek verilir ve alınır; portal yöneticisi rolü kapsam dışı kalır."""
    ROL = admin_backend.ROL_IK

    def setUp(self):
        self.old = os.environ.get("AIDEXA_IK_ACIK")
        os.environ["AIDEXA_IK_ACIK"] = "1"

    def tearDown(self):
        os.environ.pop("AIDEXA_IK_ACIK") if self.old is None else os.environ.__setitem__("AIDEXA_IK_ACIK", self.old)

    def kc(self, var=True):
        kc = FakeKeycloak("aidexa", ["default-roles-aidexa", "portal-access"])
        if var:
            kc.mappable = sorted({*kc.mappable, self.ROL})
        return kc

    def test_grant_and_revoke(self):
        kc = self.kc()
        kc.role(UID, self.ROL, True, ACTOR)
        self.assertEqual(kc.fake_assigned, [self.ROL])
        kc.fake_roles.append(self.ROL)  # rolü olan hesap panelden yönetilebilir kalır
        self.assertEqual(kc.roles(UID, ACTOR), [self.ROL])
        kc.role(UID, self.ROL, False, ACTOR)
        self.assertEqual(kc.fake_assigned, [])

    def test_closed_module_only_revokes(self):
        kc = self.kc()
        kc.fake_assigned = [self.ROL]
        os.environ["AIDEXA_IK_ACIK"] = "0"
        self.assertNotIn(self.ROL, admin_backend.assignable())
        with self.assertRaises(Rejected):
            kc.role(UID, self.ROL, True, ACTOR)
        kc.role(UID, self.ROL, False, ACTOR)
        self.assertEqual(kc.fake_assigned, [])

    def test_missing_role_is_explained_and_nothing_is_written(self):
        kc = self.kc(False)
        with self.assertRaisesRegex(Incomplete, "henüz oluşturulmamış"):
            kc.role(UID, self.ROL, True, ACTOR)
        self.assertFalse([m for m, p in kc.calls if m == "POST" and "/role-mappings/" in p])

    def test_admin_role_self_grant_and_new_user_form_stay_closed(self):
        kc = self.kc()
        for role in ("portal-admin", "realm-admin", None):
            with self.assertRaises(Rejected):
                kc.role(UID, role, True, ACTOR)
        with self.assertRaises(Rejected):
            kc.role(ACTOR, self.ROL, True, ACTOR)
        with self.assertRaises(Rejected):
            kc.create({"firstName": "A", "lastName": "B", "email": "a@b.co", "username": "yeni.kisi", "apps": ["human-resources"]}, ACTOR)
        self.assertNotIn(self.ROL, admin_backend.MFA_ROLES)


class RoleLookupTest(unittest.TestCase):
    """EXA-116: hizmet hesabi GET /roles/{ad} cagiramaz (403); roller kullanicinin rol listesinden alinir."""
    app = sorted(admin_backend.APPS)[0]

    def kc(self):
        return FakeKeycloak("aidexa", ["default-roles-aidexa"])

    def data(self, **kw):
        return {"firstName": "A", "lastName": "B", "email": "a@b.co", "username": "yeni.kisi", "apps": [self.app], **kw}

    def test_create_assigns_roles_without_reading_realm_roles(self):
        kc = self.kc()
        self.assertEqual(kc.create(self.data(), ACTOR), UID)
        self.assertEqual(sorted(kc.fake_assigned), ["access-" + self.app, "portal-access"])
        self.assertFalse(kc.users_created[0]["enabled"])
        self.assertFalse([p for _, p in kc.calls if "/roles/" in p])

    def test_create_rejects_unknown_app_before_writing(self):
        kc = self.kc()
        with self.assertRaises(Rejected):
            kc.create(self.data(apps=["yok"]), ACTOR)
        self.assertEqual(kc.calls, [])

    def test_missing_or_composite_role_is_not_assigned(self):
        kc = self.kc()
        kc.mappable.remove("portal-access")
        with self.assertRaises(UpstreamError):
            kc.create(self.data(), ACTOR)
        self.assertFalse(hasattr(kc, "fake_assigned"))
        kc = self.kc()
        kc.composites.add("portal-access")
        with self.assertRaises(Incomplete):
            kc.create(self.data(), ACTOR)
        self.assertFalse(hasattr(kc, "fake_assigned"))

    def test_existing_username_is_a_clear_conflict(self):
        kc = self.kc()
        kc.create_status = 409
        with self.assertRaises(Conflict):
            kc.create(self.data(), ACTOR)

    def test_username_is_sent_in_lower_case(self):
        kc = self.kc()
        self.assertEqual(kc.create(self.data(username="Yeni.Kisi"), ACTOR), UID)
        self.assertEqual(kc.users_created[0]["username"], "yeni.kisi")

    def test_role_write_denied_leaves_disabled_account_and_says_so(self):
        kc = self.kc()
        kc.map_status = 403
        with tempfile.TemporaryDirectory() as d:
            store = admin_backend.Store(pathlib.Path(d) / "admin.db")
            with self.assertLogs("aidexa.admin", "WARNING") as logs, self.assertRaises(Incomplete) as e:
                admin_backend.Admin(kc, store).mutate(ACTOR, "create", self.data())
            self.assertEqual(store.audit()[0]["outcome"], "unconfirmed")
        self.assertIn("devre dışı olarak oluşturuldu", str(e.exception))
        self.assertIn("adim=POST /users/{id}/role-mappings/realm http=403", logs.output[0])
        self.assertEqual([u["enabled"] for u in kc.users_created], [False])
        self.assertFalse(hasattr(kc, "fake_assigned"))
        with self.assertRaises(UpstreamError):
            kc.role(UID, "portal-access", True, ACTOR)

    def test_no_answer_on_create_warns_that_account_may_exist(self):
        kc = self.kc()
        real = kc.request

        def request(path, method="GET", *a, **k):
            if path.endswith("/users") and method == "POST":
                raise UpstreamError("x") from TimeoutError()
            return real(path, method, *a, **k)
        kc.request = request
        with self.assertRaises(Incomplete) as e:
            kc.create(self.data(), ACTOR)
        self.assertIn("oluşmuş olabilir", str(e.exception))

    def test_role_grant_and_revoke(self):
        kc, role = self.kc(), "access-" + self.app
        kc.role(UID, role, True, ACTOR)
        kc.role(UID, role, True, ACTOR)
        self.assertEqual(kc.fake_assigned, [role])
        kc.role(UID, role, False, ACTOR)
        kc.role(UID, role, False, ACTOR)
        self.assertEqual(kc.fake_assigned, [])
        for bad in ("portal-admin", "realm-admin"):
            with self.assertRaises(Rejected):
                kc.role(UID, bad, True, ACTOR)

    def test_failure_log_has_step_and_code_but_no_personal_data(self):
        kc = self.kc()
        kc.create_status = 403
        with tempfile.TemporaryDirectory() as d:
            store = admin_backend.Store(pathlib.Path(d) / "admin.db")
            with self.assertLogs("aidexa.admin", "WARNING") as logs, self.assertRaises(UpstreamError):
                admin_backend.Admin(kc, store).mutate(ACTOR, "create", self.data())
            self.assertEqual(store.audit()[0]["outcome"], "unconfirmed")
        line = logs.output[0]
        self.assertIn("islem=create adim=POST /users http=403", line)
        for secret in ("yeni.kisi", "a@b.co", ACTOR, UID):
            self.assertNotIn(secret, line)

    def test_step_name_masks_ids(self):
        name = admin_backend.step_name("GET", "/admin/realms/aidexa/users/abc-1/role-mappings/realm?x=1")
        self.assertEqual(name, "GET /users/{id}/role-mappings/realm")
        self.assertEqual(admin_backend.step_name("GET", "/admin/realms/aidexa/groups/g1/members?first=0"), "GET /groups/{id}/members")

    def test_real_request_keeps_http_code(self):
        kc = Keycloak("https://kc.internal/auth", "svc-admin", "s", GID, "/managed", realm="aidexa")

        class Opener:
            def open(self, *a, **k):
                raise HTTPError("https://kc.internal", 403, "x", {}, None)
        kc.opener = Opener()
        with self.assertRaises(UpstreamError) as e:
            kc.request("/admin/realms/aidexa/users/abc", token="t")
        self.assertEqual((e.exception.code, e.exception.step), (403, "GET /users/{id}"))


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


class Access(unittest.TestCase):
    """A-263: karsilastirma ekrani bugunku rolleri yalniz okur; portal disi roller yanita girmez."""

    def test_reads_only_and_filters_foreign_roles(self):
        k = FakeKeycloak("deniz-feneri-test", ["portal-access", "access-fleet-management", "offline_access", "realm-ozel"])
        self.assertEqual(k.access("0"), {"items": [{"id": UID, "roles": ["access-fleet-management", "portal-access"]}], "next": None})
        self.assertEqual({m for m, p in k.calls if not p.endswith("/openid-connect/token")}, {"GET"})
        for bad in ("-1", "01", "a", "", None, "100000"):
            with self.assertRaises(admin_backend.Rejected): k.access(bad)

if __name__ == "__main__":
    unittest.main()
