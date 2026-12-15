"""A-08: rol bazli MFA politikasi ve giriste MFA yukseltmesi (varsayilan KAPALI)."""
import importlib.util, json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
sys.path.insert(0, str(PORTAL))
import envconfig, mfa_policy

NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]
ACR = 'aidexa-mfa'


class Flag(unittest.TestCase):
    def test_default_off(self):
        self.assertFalse(envconfig.mfa_stepup_enabled({}))
        self.assertFalse(envconfig.mfa_stepup_enabled({'AIDEXA_MFA_STEPUP_ENABLED': '  '}))

    def test_values(self):
        for v in ('1', 'true', 'TRUE', 'yes', 'on'):
            self.assertTrue(envconfig.mfa_stepup_enabled({'AIDEXA_MFA_STEPUP_ENABLED': v}), v)
        for v in ('0', 'false', 'no', 'off'):
            self.assertFalse(envconfig.mfa_stepup_enabled({'AIDEXA_MFA_STEPUP_ENABLED': v}), v)

    def test_invalid_rejected(self):
        with self.assertRaises(ValueError):
            envconfig.mfa_stepup_enabled({'AIDEXA_MFA_STEPUP_ENABLED': 'maybe'})


class Decision(unittest.TestCase):
    req = mfa_policy.effective_required(())

    def d(self, roles, acr, attempt=0, required=None, expected=ACR):
        return mfa_policy.stepup_decision(roles, acr, self.req if required is None else required, expected, attempt)

    def test_defaults_only_admin(self):
        self.assertEqual(self.req, frozenset({'portal-admin'}))

    def test_personel_proceeds_without_mfa(self):
        self.assertEqual(self.d({'portal-access', 'access-x'}, None), mfa_policy.PROCEED)

    def test_admin_without_acr_retries_once(self):
        self.assertEqual(self.d({'portal-access', 'portal-admin'}, 'aidexa-pw'), mfa_policy.RETRY)

    def test_loop_guard_fails_after_one_attempt(self):
        self.assertEqual(self.d({'portal-admin'}, None, attempt=1), mfa_policy.FAIL)

    def test_admin_with_acr_proceeds(self):
        self.assertEqual(self.d({'portal-admin'}, ACR), mfa_policy.PROCEED)

    def test_any_required_role_triggers(self):
        req = mfa_policy.effective_required({'access-city'})
        self.assertEqual(self.d({'portal-access', 'access-city'}, None, required=req), mfa_policy.RETRY)
        self.assertEqual(self.d({'portal-access', 'access-other'}, None, required=req), mfa_policy.PROCEED)

    def test_locked_admin_cannot_be_dropped(self):
        self.assertIn('portal-admin', mfa_policy.effective_required({'access-city'}))

    def test_missing_expected_acr_fails_closed(self):
        self.assertEqual(self.d({'portal-access'}, ACR, expected=''), mfa_policy.FAIL)


class StoreAndAdmin(unittest.TestCase):
    def setUp(self):
        import admin_backend as ab
        self.ab = ab
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / 'p'
        d.mkdir(mode=0o700)
        self.store = ab.Store(d / 'admin.db')
        self.admin = ab.Admin(None, self.store)

    def test_defaults(self):
        p = self.store.mfa_policy()
        self.assertEqual(len(p), 31)  # portal-access, portal-admin, 29 access-*
        self.assertEqual({r for r, v in p.items() if v['required']}, {'portal-admin'})
        self.assertTrue(p['portal-admin']['locked'])
        self.assertEqual(p['portal-access'], {'required': False, 'locked': False, 'version': 0})
        self.assertEqual(self.store.mfa_required_roles(), frozenset({'portal-admin'}))

    def test_toggle_and_version(self):
        self.admin.mutate('admin1', 'mfa_policy', {'changes': [{'role': 'portal-access', 'required': True, 'version': 0}]})
        p = self.store.mfa_policy()
        self.assertTrue(p['portal-access']['required'])
        self.assertEqual(p['portal-access']['version'], 1)
        self.assertIn('portal-access', self.store.mfa_required_roles())
        self.admin.mutate('admin1', 'mfa_policy', {'changes': [{'role': 'portal-access', 'required': False, 'version': 1}]})
        self.assertFalse(self.store.mfa_policy()['portal-access']['required'])
        self.assertEqual(self.store.mfa_policy()['portal-access']['version'], 2)

    def test_version_conflict_is_atomic(self):
        a = 'access-' + next(iter(self.ab.APPS))
        self.admin.mutate('x', 'mfa_policy', {'changes': [{'role': 'portal-access', 'required': True, 'version': 0}]})
        with self.assertRaises(self.ab.Conflict):
            self.admin.mutate('y', 'mfa_policy', {'changes': [
                {'role': a, 'required': True, 'version': 0},
                {'role': 'portal-access', 'required': False, 'version': 0}]})
        p = self.store.mfa_policy()
        self.assertFalse(p[a]['required'])          # hicbiri uygulanmadi
        self.assertTrue(p['portal-access']['required'])

    def test_portal_admin_cannot_be_turned_off(self):
        with self.assertRaises(self.ab.Rejected):
            self.admin.mutate('x', 'mfa_policy', {'changes': [{'role': 'portal-admin', 'required': False, 'version': 1}]})
        self.assertTrue(self.store.mfa_policy()['portal-admin']['required'])
        last = self.store.audit()[0]
        self.assertEqual((last['action'], last['outcome']), ('mfa_policy', 'rejected'))

    def test_invalid_input(self):
        bad = [None, [], 'x', [{'role': 'nope', 'required': True, 'version': 0}],
               [{'role': 'portal-access', 'required': 'yes', 'version': 0}],
               [{'role': 'portal-access', 'required': True, 'version': -1}],
               [{'role': 'portal-access', 'required': True}],
               [{'role': 'portal-access', 'required': True, 'version': 0}] * 2,
               [{'role': 'portal-access', 'required': True, 'version': 0, 'extra': 1}]]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(self.ab.Rejected):
                self.admin.mutate('x', 'mfa_policy', {'changes': changes})
        self.assertEqual(self.store.mfa_required_roles(), frozenset({'portal-admin'}))

    def test_audit_line(self):
        self.admin.mutate('adm-sub', 'mfa_policy', {'changes': [{'role': 'portal-access', 'required': True, 'version': 0}]})
        last = self.store.audit()[0]
        self.assertEqual((last['actor'], last['action'], last['target'], last['outcome']), ('adm-sub', 'mfa_policy', 'mfa:portal-access=on', 'success'))

    def test_seed_survives_reopen(self):
        self.admin.mutate('x', 'mfa_policy', {'changes': [{'role': 'portal-access', 'required': True, 'version': 0}]})
        again = self.ab.Store(self.store.path)
        self.assertTrue(again.mfa_policy()['portal-access']['required'])
        self.assertEqual(again.mfa_policy()['portal-admin']['version'], 1)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class AdminHttp(unittest.TestCase):
    """HTTP: yonetici + ACR + taze oturum + CSRF + Origin sartlari politika yazmasinda da gecerli."""
    def setUp(self):
        import admin_backend as ab
        from flask import Flask, session
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name) / 'p'; d.mkdir(mode=0o700)
        store = ab.Store(d / 'admin.db')
        class Gw:
            def users(self): return []
        self.svc = ab.Admin(Gw(), store)
        self.state = {'roles': {'portal-access', 'portal-admin'}, 'acr': ACR, 'auth_time': time.time()}
        app = Flask('t'); app.secret_key = 'k' * 32
        app.add_url_rule('/admin', 'admin', lambda: 'x')
        app.config.update(TESTING=True)
        st = self.state
        roles = lambda: st['roles']
        claims = lambda: {'active': True, 'sub': 'u1', 'acr': st['acr'], 'auth_time': st['auth_time']}
        ab.register_admin(app, roles, claims, self.svc, ACR, stepup_enabled=False)
        self.c = app.test_client()
        with self.c.session_transaction() as s:
            s['sub'] = 'u1'; s['access_token'] = 't'; s['csrf'] = 'c' * 32; s['name'] = 'Y'

    def post(self, changes, csrf='c' * 32):
        return self.c.post('/portal-admin-v128/api/mfa_policy', json={'changes': changes}, headers={'X-CSRF-Token': csrf})

    def test_context_has_policy(self):
        r = self.c.get('/portal-admin-v128/api/context')
        self.assertEqual(r.status_code, 200)
        mfa = r.get_json()['mfa']
        self.assertFalse(mfa['stepup_enabled'])
        self.assertTrue(mfa['roles']['portal-admin']['locked'])
        self.assertFalse(mfa['roles']['portal-access']['required'])

    def test_change_ok_then_409_on_stale_version(self):
        ch = [{'role': 'portal-access', 'required': True, 'version': 0}]
        self.assertEqual(self.post(ch).status_code, 200)
        self.assertEqual(self.post(ch).status_code, 409)

    def test_portal_admin_off_is_400(self):
        self.assertEqual(self.post([{'role': 'portal-admin', 'required': False, 'version': 1}]).status_code, 400)

    def test_csrf_required(self):
        ch = [{'role': 'portal-access', 'required': True, 'version': 0}]
        self.assertEqual(self.post(ch, csrf='x' * 32).status_code, 403)
        self.assertEqual(self.post(ch, csrf='').status_code, 403)
        self.assertFalse(self.svc.store.mfa_policy()['portal-access']['required'])

    def test_requires_mfa_acr_fresh_and_admin_role(self):
        ch = [{'role': 'portal-access', 'required': True, 'version': 0}]
        self.state['acr'] = 'aidexa-pw'
        self.assertEqual(self.post(ch).status_code, 403)
        self.state['acr'] = ACR; self.state['auth_time'] = time.time() - 8000
        self.assertEqual(self.post(ch).status_code, 403)
        self.state['auth_time'] = time.time(); self.state['roles'] = {'portal-access'}
        self.assertEqual(self.post(ch).status_code, 403)
        self.assertFalse(self.svc.store.mfa_policy()['portal-access']['required'])


PROBE = r'''
import sys, tempfile, json, types
import cachelib.file as cf
_orig = cf.FileSystemCache
cf.FileSystemCache = lambda cache_dir, **kw: _orig(tempfile.mkdtemp(), **kw)
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import security
state = {'roles': ['portal-access'], 'acr': None}
def fake_post(*a, **k):
    now = __import__('time').time()
    data = {'active': True, 'sub': 'u1', 'iss': security.ISSUER_EXPECTED, 'azp': security.CLIENT_EXPECTED,
            'client_id': security.CLIENT_EXPECTED, 'aud': [security.CLIENT_EXPECTED], 'exp': now + 600,
            'realm_access': {'roles': state['roles']}}
    if state['acr']: data['acr'] = state['acr']
    return types.SimpleNamespace(status_code=200, json=lambda: data)
security.Identity._post = staticmethod(fake_post)
import wsgi_secure, app as legacy
from flask import redirect
app = wsgi_secure.app
seen = {}
def fake_redirect(cb, **kw):
    from flask import session
    seen['kw'] = sorted(k for k in kw if k != 'nonce'); seen['acr'] = kw.get('acr_values'); seen['attempt'] = session.get('mfa_attempt')
    return redirect('https://idp.example/auth')
legacy.oauth.keycloak.authorize_redirect = fake_redirect
legacy.oauth.keycloak.authorize_access_token = lambda: {'userinfo': {'sub': 'u1', 'name': 'T'}, 'access_token': 'tok'}
B = 'https://www.aidexacore.org.tr'
def cb(roles, acr, attempt=0):
    state['roles'] = roles; state['acr'] = acr
    c = app.test_client()
    if attempt:
        with c.session_transaction(base_url=B) as s: s['mfa_attempt'] = attempt
    r = c.get('/giris/dogrula?code=x&state=y', base_url=B)
    with c.session_transaction(base_url=B) as s: authed = bool(s.get('sub'))
    return {'status': r.status_code, 'location': r.headers.get('Location'), 'authed': authed, 'body': r.get_data(as_text=True)[:2000]}
out = {}
out['personel'] = cb(['portal-access'], None)
out['admin_noacr'] = cb(['portal-access', 'portal-admin'], 'aidexa-pw')
out['admin_noacr_retry'] = cb(['portal-access', 'portal-admin'], 'aidexa-pw', 1)
out['admin_acr'] = cb(['portal-access', 'portal-admin'], 'aidexa-mfa')
c = app.test_client()
c.get('/giris/baslat?mfa=1', base_url=B); out['baslat_mfa'] = dict(seen)
seen.clear(); c.get('/giris/baslat', base_url=B); out['baslat_plain'] = dict(seen)
print(json.dumps(out))
'''

ENV = {
    'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa', 'OIDC_CLIENT_ID': 'aidexa-portal',
    'OIDC_CLIENT_SECRET': 'test-secret-not-real', 'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula',
    'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/', 'PORTAL_SECRET_KEY': 'k' * 40,
}


def probe(extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update(ENV); env.update(extra)
    out = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL)], env=env, capture_output=True, text=True, timeout=90, cwd=tempfile.gettempdir())
    if out.returncode != 0:
        raise AssertionError(out.stderr[-2000:])
    return json.loads(out.stdout.strip().splitlines()[-1])


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class LoginStepUp(unittest.TestCase):
    def test_flag_off_login_unchanged(self):
        r = probe({})
        for k in ('personel', 'admin_noacr', 'admin_noacr_retry', 'admin_acr'):
            self.assertEqual((r[k]['status'], r[k]['location'], r[k]['authed']), (302, '/panel', True), k)
        self.assertEqual(r['baslat_mfa']['acr'], None)            # ?mfa=1 bayrak kapaliyken yok sayilir
        self.assertEqual(r['baslat_mfa']['attempt'], None)

    def test_flag_on(self):
        r = probe({'AIDEXA_MFA_STEPUP_ENABLED': '1', 'AIDEXA_ADMIN_ACR': ACR})
        self.assertEqual((r['personel']['status'], r['personel']['location']), (302, '/panel'))
        self.assertTrue(r['personel']['authed'])
        # gerekli rol + ACR yok -> oturum acilmadan bir kez MFA ile yeniden baslatilir
        self.assertEqual((r['admin_noacr']['status'], r['admin_noacr']['location']), (302, '/giris/baslat?mfa=1'))
        self.assertFalse(r['admin_noacr']['authed'])
        # dongu korumasi: ikinci denemede yonlendirme yok, acik hata, oturum yok
        self.assertEqual(r['admin_noacr_retry']['status'], 403)
        self.assertFalse(r['admin_noacr_retry']['authed'])
        self.assertIn('MFA', r['admin_noacr_retry']['body'])
        self.assertIsNone(r['admin_noacr_retry']['location'])
        # ACR geldiyse devam
        self.assertEqual((r['admin_acr']['status'], r['admin_acr']['location'], r['admin_acr']['authed']), (302, '/panel', True))
        # yetkilendirme istegi
        self.assertEqual(r['baslat_mfa']['acr'], ACR)
        self.assertEqual(r['baslat_mfa']['attempt'], 1)
        self.assertIsNone(r['baslat_plain']['acr'])
        self.assertIsNone(r['baslat_plain']['attempt'])

    def test_flag_on_requires_acr_env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
        env.update(ENV); env['AIDEXA_MFA_STEPUP_ENABLED'] = '1'
        out = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL)], env=env, capture_output=True, text=True, timeout=90, cwd=tempfile.gettempdir())
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('AIDEXA_ADMIN_ACR', out.stderr)


if __name__ == '__main__':
    unittest.main()
