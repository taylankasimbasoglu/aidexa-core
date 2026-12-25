"""Oturum suresi karari (16.12.2026): portal oturumu ve yonetici MFA tekrar dogrulamasi KAYAN 120 dk (varsayilan),
yonetim panelinden 15-480 dk arasi ayarlanir; yalniz portal-admin + taze MFA + CSRF ile; her degisiklik denetim kaydinda.

Gercek Keycloak yok: introspection taklit edilir (test_admin_reverify.py ile ayni kalip). Oturum deposu gecici dizindedir.
"""
import importlib.util, os, sqlite3, sys, tempfile, time, unittest
from email.utils import parsedate_to_datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests', 'psycopg')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]

ISSUER = 'https://kc.example.test/realms/aidexa-test'
CLIENT = 'portal-test'
ACR = 'aidexa-mfa'
ORIGIN = 'https://portal.example.test'
ENV = {
    'OIDC_ISSUER': ISSUER, 'OIDC_CLIENT_ID': CLIENT, 'OIDC_CLIENT_SECRET': 'x',
    'OIDC_REDIRECT_URI': ORIGIN + '/giris/dogrula',
    'OIDC_POST_LOGOUT_REDIRECT_URI': ORIGIN + '/giris',
    'PORTAL_SECRET_KEY': 'test-secret-key', 'AIDEXA_PUBLIC_ORIGIN': ORIGIN, 'AIDEXA_ADMIN_ACR': ACR,
}
KW = {'base_url': ORIGIN}
ADMIN_ROLES = ['portal-access', 'portal-admin']
CSRF = 'c' * 32
PEOPLE_PAGES = ['/personel', '/personel/sehir']
ACIK = {'/personel': 301}  # EXA-121: eski adres aynı kapıdan geçer, sonra yeni ekrana yönlenir; diğerleri 200
MIN = 60


def load_policy():
    sys.path.insert(0, str(PORTAL)); sys.path.insert(0, str(ROOT))
    try:
        for m in ('mfa_policy', 'admin_backend', 'envconfig', 'portal_backend'):
            sys.modules.pop(m, None)
        import mfa_policy, admin_backend
        from aidexa_people import domain
    finally:
        sys.path.remove(str(PORTAL)); sys.path.remove(str(ROOT))
    return mfa_policy, admin_backend, domain


class Resp:
    def __init__(self, status, body=None):
        self.status_code = status; self._body = body if body is not None else {}

    def json(self):
        return self._body


def claims(roles=ADMIN_ROLES, **extra):
    d = {'active': True, 'sub': 'u1', 'iss': ISSUER, 'client_id': CLIENT, 'azp': CLIENT, 'aud': [CLIENT],
         'exp': time.time() + 300, 'nbf': 0, 'realm_access': {'roles': list(roles)},
         'acr': ACR, 'auth_time': time.time() - 10}
    d.update(extra)
    return d


class Fake:
    def __init__(self):
        self.introspect = {}

    def __call__(self, url, **kw):
        if url.endswith('/token/introspect'):
            return Resp(200, self.introspect.get(kw['data']['token'], {'active': False}))
        raise AssertionError('beklenmeyen istek: ' + url)


class FakeGateway:
    def users(self):
        return []


class Rule(unittest.TestCase):
    """Saf kural: sinirlar ve kayan tazelik; portal ve aidexa_people kopyalari ayni davranir."""
    @classmethod
    def setUpClass(cls):
        cls.mp, cls.ab, cls.dom = load_policy()

    def test_defaults_and_bounds_constants(self):
        self.assertEqual((self.mp.DEFAULT_IDLE_MINUTES, self.mp.MIN_IDLE_MINUTES, self.mp.MAX_IDLE_MINUTES), (120, 15, 480))
        self.assertEqual(self.mp.ADMIN_MFA_MAX_AGE, 7200)
        self.assertEqual(self.dom.ADMIN_MFA_MAX_AGE, 7200)

    def test_valid_minutes_boundaries(self):
        for v in (15, 16, 120, 479, 480):
            self.assertTrue(self.mp.valid_idle_minutes(v), v)
        for v in (14, 481, 0, -1, True, False, 60.0, '60', None, [60], 10 ** 9):
            self.assertFalse(self.mp.valid_idle_minutes(v), v)

    def test_sliding_window_119_valid_121_reverify(self):
        t0 = 1_000_000.0
        for fn in self.fns():
            # giristen 5 saat sonra, son islem 119 dk once: gecerli; 121 dk once: yeniden dogrulama
            self.assertTrue(fn(t0, t0 + 5 * 3600 - 119 * MIN, t0 + 5 * 3600, 7200))
            self.assertTrue(fn(t0, t0 + 5 * 3600 - 120 * MIN, t0 + 5 * 3600, 7200))
            self.assertFalse(fn(t0, t0 + 5 * 3600 - 121 * MIN, t0 + 5 * 3600, 7200))
            # admin_seen yoksa pencere auth_time'dan olculur
            self.assertTrue(fn(t0, None, t0 + 119 * MIN, 7200))
            self.assertFalse(fn(t0, None, t0 + 121 * MIN, 7200))
            # admin_seen auth_time'dan eskiyse auth_time kullanilir (yeni giris daha tazedir)
            self.assertTrue(fn(t0, t0 - 9999, t0 + 100, 7200))
            # auth_time yoksa/gecersizse seen tek basina yetmez
            self.assertFalse(fn(None, t0, t0 + 1, 7200))
            self.assertFalse(fn('x', t0, t0 + 1, 7200))
            # gelecekteki zaman taze sayilmaz; bozuk seen yok sayilir
            self.assertFalse(fn(t0, t0 + 999, t0 + 10, 7200))
            self.assertTrue(fn(t0, 'bozuk', t0 + 100, 7200))
            self.assertTrue(fn(t0, True, t0 + 100, 7200))  # bool sayi sayilmaz: seen yok sayilir, auth_time'dan olculur
            self.assertFalse(fn(t0, True, t0 + 7201, 7200))

    def fns(self):
        roles = {'portal-access', 'portal-admin'}
        def via_policy(t, seen, now, max_age):
            c = {'active': True, 'sub': 's', 'acr': 'mfa', 'auth_time': t}
            return self.mp.admin_claims_state(c, 'mfa', 's', now, seen=seen, max_age=max_age) == 'ok'
        def via_authorize(t, seen, now, max_age):
            c = {'active': True, 'sub': 's', 'acr': 'mfa', 'auth_time': t}
            return self.ab.authorize(roles, c, 'mfa', 's', now, seen=seen, max_age=max_age)
        def via_domain(t, seen, now, max_age):
            c = {'active': True, 'sub': 's', 'acr': 'mfa', 'auth_time': t}
            return self.dom.admin_allowed(roles, c, 'mfa', 's', now, seen=seen, max_age=max_age)
        return via_policy, via_authorize, via_domain

    def test_wrong_acr_always_reverify_even_with_fresh_seen(self):
        roles = {'portal-access', 'portal-admin'}; now = 5000.0
        for acr in ('pwd', None, '', 'aidexa-mfa-x'):
            c = {'active': True, 'sub': 's', 'acr': acr, 'auth_time': now - 1}
            self.assertEqual(self.mp.admin_claims_state(c, 'mfa', 's', now, seen=now), 'reverify', acr)
            self.assertFalse(self.ab.authorize(roles, c, 'mfa', 's', now, seen=now))
            self.assertFalse(self.dom.admin_allowed(roles, c, 'mfa', 's', now, seen=now))

    def test_three_copies_agree_on_grid(self):
        fns = self.fns(); t0 = 10_000.0
        for auth in (None, t0, t0 - 50000):
            for seen in (None, t0 + 100, t0 + 7000, t0 + 20000, 'x'):
                for now in (t0 + 50, t0 + 7200, t0 + 7201, t0 + 20000, t0 + 27200, t0 + 27201, t0 - 5):
                    for max_age in (900, 7200, 28800):
                        results = {fn(auth, seen, now, max_age) for fn in fns}
                        self.assertEqual(len(results), 1, (auth, seen, now, max_age))

    def test_deny_cases_unchanged(self):
        c = {'active': True, 'sub': 's', 'acr': 'mfa', 'auth_time': 1}
        self.assertEqual(self.mp.admin_claims_state(dict(c, active=False), 'mfa', 's', 2, seen=2), 'deny')
        self.assertEqual(self.mp.admin_claims_state(dict(c, sub='o'), 'mfa', 's', 2, seen=2), 'deny')
        self.assertEqual(self.mp.admin_claims_state(c, '', 's', 2, seen=2), 'deny')


class SingleSourceTests(unittest.TestCase):
    """A-17 guncellemesi (16.12.2026): yonetici ekranlarinin dogrulama suresi tek ayara baglidir; kodda baska
    (ornegin 5 dk = 300 sn veya 15 dk = 900 sn) sabit bir tazelik/yeniden dogrulama kontrolu kalmamistir."""
    def test_no_other_hardcoded_freshness_window(self):
        import re
        for rel in ('portal/mfa_policy.py', 'portal/admin_backend.py', 'portal/security.py', 'aidexa_people/domain.py', 'aidexa_people/api.py'):
            code = '\n'.join(l.split('#')[0] for l in (ROOT / rel).read_text(encoding='utf-8').splitlines())
            self.assertIsNone(re.search(r'(?<![\w.])(300|900)(?![\w.])', code), rel)
            self.assertIsNone(re.search(r'\b5\s*\*\s*60\b|\b15\s*\*\s*60\b', code), rel)

    def test_admin_js_text_has_no_fixed_minutes(self):
        js = (PORTAL / 'admin.js').read_text(encoding='utf-8')
        self.assertNotIn('son 15 dakika', js); self.assertNotIn('son 5 dakika', js)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.mp, self.ab, _ = load_policy()
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / 'p'; d.mkdir(mode=0o700)
        self.path = d / 'admin.db'
        self.store = self.ab.Store(self.path)
        self.svc = self.ab.Admin(FakeGateway(), self.store)
        self.P, self.A = 'portal_session_idle_minutes', 'admin_reverify_idle_minutes'

    def test_defaults_when_no_record(self):
        self.assertEqual(self.store.session_minutes(self.P), 120)
        self.assertEqual(self.store.session_minutes(self.A), 120)
        s = self.store.session_settings()
        self.assertEqual(s[self.P], {'minutes': 120, 'default': 120, 'min': 15, 'max': 480, 'version': 0})
        with self.assertRaises(KeyError):
            self.store.session_minutes('baska')

    def test_bounds_14_15_480_481(self):
        for bad in (14, 481, 0, -5, True, '60', 60.5, None):
            with self.assertRaises(self.ab.Rejected, msg=bad):
                self.store.set_session_settings('u1', [{'key': self.P, 'minutes': bad, 'version': 0}])
        self.assertEqual(self.store.session_minutes(self.P), 120)
        self.store.set_session_settings('u1', [{'key': self.P, 'minutes': 15, 'version': 0}])
        self.assertEqual(self.store.session_minutes(self.P), 15)
        self.store.set_session_settings('u1', [{'key': self.P, 'minutes': 480, 'version': 1}])
        self.assertEqual(self.store.session_minutes(self.P), 480)

    def test_invalid_shapes_rejected(self):
        for bad in (None, [], {}, 'x', [{'key': 'yok', 'minutes': 60, 'version': 0}],
                    [{'key': self.P, 'minutes': 60}], [{'key': self.P, 'minutes': 60, 'version': -1}],
                    [{'key': self.P, 'minutes': 60, 'version': 0, 'x': 1}],
                    [{'key': self.P, 'minutes': 60, 'version': 0}, {'key': self.P, 'minutes': 70, 'version': 0}]):
            with self.assertRaises(self.ab.Rejected, msg=bad):
                self.store.set_session_settings('u1', bad)

    def test_version_conflict_is_atomic(self):
        self.store.set_session_settings('u1', [{'key': self.P, 'minutes': 60, 'version': 0}])
        with self.assertRaises(self.ab.Conflict):
            self.store.set_session_settings('u2', [{'key': self.A, 'minutes': 30, 'version': 0},
                                                   {'key': self.P, 'minutes': 90, 'version': 0}])
        self.assertEqual(self.store.session_minutes(self.A), 120)  # hicbiri uygulanmadi
        self.assertEqual(self.store.session_minutes(self.P), 60)

    def test_corrupt_or_missing_table_falls_back_to_default(self):
        with sqlite3.connect(self.path) as db:
            db.execute('PRAGMA ignore_check_constraints=ON')
            db.execute("INSERT INTO session_settings VALUES(?,?,?,?,1)", (self.P, 99999, 'x', 0))
        self.assertEqual(self.store.session_minutes(self.P), 120)
        with sqlite3.connect(self.path) as db:
            db.execute('DROP TABLE session_settings')
        self.assertEqual(self.store.session_minutes(self.P), 120)

    def test_schema_idempotent_and_existing_tables_preserved(self):
        self.store.set_session_settings('u1', [{'key': self.P, 'minutes': 45, 'version': 0}])
        self.store.set_mfa_policy('u1', [{'role': 'portal-access', 'required': True, 'version': 0}])
        slug = next(iter(self.ab.APPS)); self.store.set_publication(slug, 'in_development')
        again = self.ab.Store(self.path)  # yeniden acilis: tablolar korunur, veri silinmez
        self.assertEqual(again.session_minutes(self.P), 45)
        self.assertTrue(again.mfa_policy()['portal-access']['required'])
        self.assertTrue(again.mfa_policy()['portal-admin']['required'])
        self.assertEqual(again.publication()[slug], 'in_development')

    def test_legacy_database_without_table_is_upgraded(self):
        legacy = Path(self.tmp.name) / 'p' / 'legacy.db'
        with sqlite3.connect(legacy) as db:
            db.executescript('CREATE TABLE audit(id TEXT PRIMARY KEY,ts INTEGER,actor TEXT,action TEXT,target TEXT,outcome TEXT);'
                             'CREATE TABLE publication(slug TEXT PRIMARY KEY,state TEXT NOT NULL);'
                             'CREATE TABLE mfa_policy(role TEXT PRIMARY KEY,required INTEGER NOT NULL CHECK(required IN (0,1)),updated_by TEXT NOT NULL,updated_at INTEGER NOT NULL,version INTEGER NOT NULL);'
                             "INSERT INTO audit VALUES('k',1,'u0','publication','x','success');")
        os.chmod(legacy, 0o600)
        st = self.ab.Store(legacy)
        self.assertEqual(st.session_minutes(self.P), 120)
        self.assertEqual(st.audit()[0]['id'], 'k')

    def test_mutate_writes_audit_old_to_new_with_actor_and_time(self):
        before = int(time.time())
        self.svc.mutate('kim-1', 'session_settings', {'changes': [{'key': self.P, 'minutes': 90, 'version': 0}]})
        self.svc.mutate('kim-2', 'session_settings', {'changes': [{'key': self.P, 'minutes': 30, 'version': 1},
                                                                  {'key': self.A, 'minutes': 240, 'version': 0}]})
        rows = [r for r in self.store.audit() if r['action'] == 'session_settings']
        self.assertEqual(len(rows), 2)
        new, old = rows[0], rows[1]
        self.assertEqual((old['actor'], old['outcome']), ('kim-1', 'success'))
        self.assertEqual(old['target'], 'oturum:portal_session_idle_minutes=120->90')
        self.assertEqual(new['actor'], 'kim-2')
        self.assertEqual(new['target'], 'oturum:portal_session_idle_minutes=90->30,admin_reverify_idle_minutes=120->240')
        self.assertGreaterEqual(old['ts'], before)

    def test_mutate_rejected_attempt_is_audited_and_not_applied(self):
        with self.assertRaises(self.ab.Rejected):
            self.svc.mutate('kim-1', 'session_settings', {'changes': [{'key': self.P, 'minutes': 481, 'version': 0}]})
        with self.assertRaises(self.ab.Rejected):
            self.svc.mutate('kim-1', 'session_settings', {'changes': 'x'})
        rows = [r for r in self.store.audit() if r['action'] == 'session_settings']
        self.assertEqual([r['outcome'] for r in rows], ['rejected', 'rejected'])
        self.assertEqual(self.store.session_minutes(self.P), 120)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cachelib.file as cf
        cls.tmp = tempfile.TemporaryDirectory()
        real = cf.FileSystemCache
        cls.fake = Fake()
        cls._patches = [
            mock.patch.dict(os.environ, ENV),
            mock.patch.object(cf, 'FileSystemCache', lambda cache_dir, **kw: real(cls.tmp.name, **kw)),
            mock.patch.object(sys, 'path', [str(PORTAL), str(ROOT)] + sys.path),
        ]
        for p in cls._patches:
            p.start()
        for m in ('app', 'security', 'envconfig', 'portal_backend', 'admin_backend', 'mfa_policy'):
            sys.modules.pop(m, None)
        spec = importlib.util.spec_from_file_location('app', PORTAL / 'app.py')
        cls.mod = importlib.util.module_from_spec(spec)
        sys.modules['app'] = cls.mod
        spec.loader.exec_module(cls.mod)
        import security, admin_backend
        cls.ab = admin_backend
        cls._post = mock.patch.object(security.Identity, '_post', staticmethod(lambda *a, **k: cls.fake(*a, **k)))
        cls._post.start()
        cls.store = admin_backend.Store(Path(cls.tmp.name) / 'admin.db')
        cls.service = admin_backend.Admin(FakeGateway(), cls.store)
        security.mount(cls.mod, admin_service=cls.service, expected_acr=ACR, mfa_stepup_acr=ACR)
        ext = cls.mod.app.extensions['aidexa_identity_v1']
        from aidexa_people.api import register
        register(cls.mod.app, object(), ext['roles'], ext['claims'], lambda s: False, ACR, public_origin=ORIGIN)
        cls.mod.oauth.keycloak.server_metadata = {
            'issuer': ISSUER, 'authorization_endpoint': ISSUER + '/protocol/openid-connect/auth',
            'token_endpoint': ISSUER + '/protocol/openid-connect/token', '_loaded_at': time.time()}

    @classmethod
    def tearDownClass(cls):
        cls._post.stop()
        for m in ('app', 'security', 'envconfig', 'portal_backend', 'admin_backend', 'mfa_policy'):
            sys.modules.pop(m, None)
        for p in reversed(cls._patches):
            p.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.fake.introspect = {}
        with self.store.db() as db:
            db.execute('DELETE FROM session_settings'); db.execute('DELETE FROM audit')
        self.c = self.mod.app.test_client()

    def login(self, roles=ADMIN_ROLES, seen=None, **extra):
        """Yeni giris: oturum + (istege bagli) admin_seen; introspection taklidi."""
        with self.c.session_transaction(**KW) as s:
            s.clear(); s['_permanent'] = True
            s['sub'] = 'u1'; s['name'] = 'Test Yonetici'; s['csrf'] = CSRF; s['access_token'] = 'at'
            if seen is not None:
                s['admin_seen'] = seen
        self.fake.introspect['at'] = claims(roles, **extra)

    def session(self):
        with self.c.session_transaction(**KW) as s:
            return dict(s)

    def api_post(self, changes, csrf=CSRF):
        return self.c.post('/portal-admin-v128/api/session_settings', json={'changes': changes},
                           headers={'X-CSRF-Token': csrf, 'Origin': ORIGIN}, **KW)

    @staticmethod
    def cookie_expiry(resp):
        for h in resp.headers.getlist('Set-Cookie'):
            if h.startswith('__Host-aidexa-portal='):
                for part in h.split(';'):
                    if part.strip().lower().startswith('expires='):
                        return parsedate_to_datetime(part.split('=', 1)[1].strip()).timestamp()
        return None

    # --- 1) varsayilan ve ayar deposu ---
    def test_default_120_and_context_exposes_settings(self):
        self.login()
        r = self.c.get('/portal-admin-v128/api/context', **KW)
        self.assertEqual(r.status_code, 200)
        s = r.get_json()['session']
        self.assertEqual(s['portal_session_idle_minutes']['minutes'], 120)
        self.assertEqual(s['admin_reverify_idle_minutes']['minutes'], 120)
        self.assertEqual((s['admin_reverify_idle_minutes']['min'], s['admin_reverify_idle_minutes']['max']), (15, 480))

    # --- 2) portal oturumu: kayan sure ---
    def test_portal_session_default_two_hours_sliding_cookie(self):
        self.login()
        for _ in range(2):  # her istekte cerez yeniden yazilir (kayan sure)
            r = self.c.get('/panel', **KW)
            exp = self.cookie_expiry(r)
            self.assertIsNotNone(exp, 'cerez her istekte yenilenmeli')
            self.assertAlmostEqual(exp - time.time(), 120 * MIN, delta=30)
        self.assertEqual(self.mod.app.config['PERMANENT_SESSION_LIFETIME'].total_seconds(), 120 * MIN)
        self.assertIs(self.mod.app.config['SESSION_REFRESH_EACH_REQUEST'], True)

    def test_portal_session_lifetime_follows_setting_and_back(self):
        self.login()
        self.assertEqual(self.api_post([{'key': 'portal_session_idle_minutes', 'minutes': 30, 'version': 0}]).status_code, 200)
        exp = self.cookie_expiry(self.c.get('/panel', **KW))
        self.assertAlmostEqual(exp - time.time(), 30 * MIN, delta=30)
        self.assertEqual(self.mod.app.config['PERMANENT_SESSION_LIFETIME'].total_seconds(), 30 * MIN)
        self.assertEqual(self.api_post([{'key': 'portal_session_idle_minutes', 'minutes': 480, 'version': 1}]).status_code, 200)
        exp = self.cookie_expiry(self.c.get('/panel', **KW))
        self.assertAlmostEqual(exp - time.time(), 480 * MIN, delta=30)

    def test_expired_session_behaviour_kept_login_required(self):
        # Sunucu tarafi oturum yok (suresi dolmus / silinmis): yonetici sayfasi yine giris ister (mevcut davranis)
        anon = self.mod.app.test_client()
        r = anon.get('/admin', **KW)
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/giris/baslat?next=/admin'))

    # --- 3) yonetici tekrar dogrulama: kayan pencere ---
    def test_admin_page_sliding_119_valid_121_reverify(self):
        old_login = time.time() - 5 * 3600  # giris 5 saat once (sabit pencerede cok eski)
        self.login(auth_time=old_login, seen=time.time() - 119 * MIN)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        self.login(auth_time=old_login, seen=time.time() - 121 * MIN)
        r = self.c.get('/admin', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers['Location'], '/giris/yeniden-dogrula?next=/admin')

    def test_activity_extends_window(self):
        self.login(auth_time=time.time() - 7000)  # giris ~117 dk once, seen yok
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        seen = self.session()['admin_seen']
        self.assertAlmostEqual(seen, time.time(), delta=5)
        # zaman ilerledi: token auth_time artik 125 dk once, ama son islem az once: hala gecerli
        self.fake.introspect['at'] = claims(auth_time=time.time() - 7500)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        self.assertEqual(self.c.get('/portal-admin-v128/api/context', **KW).status_code, 200)

    def test_without_activity_window_closes(self):
        self.login(auth_time=time.time() - 7500)  # seen yok, 125 dk once girildi
        self.assertEqual(self.c.get('/admin', **KW).status_code, 302)

    def test_failed_check_does_not_touch_admin_seen(self):
        old = time.time() - 121 * MIN
        self.login(seen=old, auth_time=time.time() - 9000)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 302)
        self.assertEqual(self.session()['admin_seen'], old)
        self.assertEqual(self.c.get('/portal-admin-v128/api/context', **KW).status_code, 403)
        self.assertEqual(self.session()['admin_seen'], old)

    def test_wrong_acr_reverify_regardless_of_fresh_seen(self):
        for extra in ({'acr': 'pwd'}, {'acr': None}, {'auth_time': None}):
            now = time.time()
            self.login(seen=now, **extra)
            self.assertEqual(self.c.get('/admin', **KW).status_code, 302, extra)
            self.assertEqual(self.c.get('/portal-admin-v128/api/context', **KW).status_code, 403, extra)
            r = self.c.get('/personel', **KW)
            self.assertEqual((r.status_code, r.headers['Location']), (302, '/giris/yeniden-dogrula?next=/personel'), extra)
            self.assertEqual(self.session()['admin_seen'], now)  # basarisiz kontrol seen'i degistirmez

    def test_non_admin_never_touches_seen_or_gets_access(self):
        self.login(['portal-access'])
        self.assertEqual(self.c.get('/admin', **KW).status_code, 403)
        self.assertNotIn('admin_seen', self.session())

    def test_people_admin_pages_share_the_sliding_rule(self):
        for path in PEOPLE_PAGES:
            old = time.time() - 5 * 3600
            self.login(auth_time=old, seen=time.time() - 119 * MIN)
            self.assertEqual(self.c.get(path, **KW).status_code, ACIK.get(path, 200), path)
            self.assertAlmostEqual(self.session()['admin_seen'], time.time(), delta=5)  # aidexa_people istegi de uzatir
            self.login(auth_time=old, seen=time.time() - 121 * MIN)
            r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 302, path)
            self.assertEqual(r.headers['Location'], '/giris/yeniden-dogrula?next=' + path)

    def test_people_and_portal_requests_extend_each_other(self):
        self.login(auth_time=time.time() - 7000)
        self.assertEqual(self.c.get('/personel', **KW).status_code, 301)
        self.fake.introspect['at'] = claims(auth_time=time.time() - 7500)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)

    def test_admin_window_follows_setting(self):
        self.login(auth_time=time.time() - 5 * 3600, seen=time.time() - 20 * MIN)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        self.assertEqual(self.api_post([{'key': 'admin_reverify_idle_minutes', 'minutes': 15, 'version': 0}]).status_code, 200)
        with self.c.session_transaction(**KW) as s:
            s['admin_seen'] = time.time() - 14 * MIN
        self.assertEqual(self.c.get('/personel', **KW).status_code, 301)
        with self.c.session_transaction(**KW) as s:
            s['admin_seen'] = time.time() - 16 * MIN
        self.fake.introspect['at'] = claims(auth_time=time.time() - 5 * 3600)
        self.assertEqual(self.c.get('/personel', **KW).status_code, 302)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 302)

    def test_new_login_resets_admin_seen(self):
        self.login(auth_time=time.time() - 8000, seen=time.time() - 60)
        self.c.get('/giris/yeniden-dogrula?next=/admin', **KW)  # seen hala oturumda
        self.fake.introspect['new-at'] = claims()
        tok = {'access_token': 'new-at', 'userinfo': {'sub': 'u1', 'name': 'T'}}
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            r = self.c.get('/giris/dogrula?code=c&state=s', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertNotIn('admin_seen', self.session())  # yeni giris: pencere auth_time'dan baslar
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)

    # --- 4) ayar degisikligi: yetki, CSRF, taze MFA, denetim ---
    def test_change_requires_csrf(self):
        self.login()
        ch = [{'key': 'portal_session_idle_minutes', 'minutes': 60, 'version': 0}]
        self.assertEqual(self.api_post(ch, csrf='x' * 32).status_code, 403)
        self.assertEqual(self.api_post(ch, csrf='').status_code, 403)
        self.assertEqual(self.store.session_minutes('portal_session_idle_minutes'), 120)

    def test_change_requires_portal_admin_and_fresh_mfa(self):
        ch = [{'key': 'portal_session_idle_minutes', 'minutes': 60, 'version': 0}]
        self.login(['portal-access'])
        self.assertEqual(self.api_post(ch).status_code, 403)
        self.login(['portal-admin'])  # portal-access yok
        self.assertEqual(self.api_post(ch).status_code, 403)
        self.login(acr='pwd')
        self.assertEqual(self.api_post(ch).status_code, 403)
        self.login(auth_time=time.time() - 8000)
        self.assertEqual(self.api_post(ch).status_code, 403)
        anon = self.mod.app.test_client()
        self.assertIn(anon.post('/portal-admin-v128/api/session_settings', json={'changes': ch}, headers={'X-CSRF-Token': CSRF, 'Origin': ORIGIN}, **KW).status_code, (401, 403))
        self.assertEqual(self.store.session_minutes('portal_session_idle_minutes'), 120)
        self.assertEqual([r for r in self.store.audit() if r['action'] == 'session_settings'], [])

    def test_change_ok_audited_and_bounds_over_http(self):
        self.login()
        for bad in (14, 481, True, '60', 60.5):
            r = self.api_post([{'key': 'admin_reverify_idle_minutes', 'minutes': bad, 'version': 0}])
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(self.api_post([{'key': 'admin_reverify_idle_minutes', 'minutes': 15, 'version': 0}]).status_code, 200)
        self.assertEqual(self.api_post([{'key': 'admin_reverify_idle_minutes', 'minutes': 15, 'version': 0}]).status_code, 409)
        self.assertEqual(self.api_post([{'key': 'admin_reverify_idle_minutes', 'minutes': 480, 'version': 1}]).status_code, 200)
        rows = [r for r in self.store.audit() if r['action'] == 'session_settings']
        outcomes = sorted(r['outcome'] for r in rows)
        self.assertEqual(outcomes.count('success'), 2); self.assertEqual(outcomes.count('rejected'), 6)
        ok = [r for r in rows if r['outcome'] == 'success']
        self.assertTrue(all(r['actor'] == 'u1' for r in ok))
        self.assertEqual({r['target'] for r in ok}, {'oturum:admin_reverify_idle_minutes=120->15', 'oturum:admin_reverify_idle_minutes=15->480'})
        audit = self.c.get('/portal-admin-v128/api/audit', **KW).get_json()
        self.assertTrue(any(a['action'] == 'session_settings' and '120->15' in a['target'] for a in audit))

    def test_get_method_cannot_change_settings(self):
        self.login()
        r = self.c.get('/portal-admin-v128/api/session_settings', **KW)
        self.assertEqual(r.status_code, 404)

    def test_session_view_is_readonly_and_portal_admin_only(self):
        """EXA-121: Sistem Ayarları ekranı süreleri kullanıcı listesi çekilmeden okur; İK yöneticisi göremez."""
        yol = '/portal-admin-v128/api/session_view'
        self.login()
        r = self.c.get(yol, **KW)
        self.assertEqual((r.status_code, r.get_json()), (200, {'session': self.store.session_settings()}))
        self.assertEqual(self.c.post(yol, json={}, headers={'X-CSRF-Token': CSRF, 'Origin': ORIGIN}, **KW).status_code, 400)
        for ek in (dict(acr='pwd'), dict(auth_time=time.time() - 8000)):
            self.login(**ek)
            self.assertEqual(self.c.get(yol, **KW).status_code, 403)
        for roller in (['portal-access'], ['portal-access', 'access-human-resources']):
            self.login(roller)
            for y in (yol, '/portal-admin-v128/api/audit'):
                self.assertEqual(self.c.get(y, **KW).status_code, 403, (roller, y))


if __name__ == '__main__':
    unittest.main()
