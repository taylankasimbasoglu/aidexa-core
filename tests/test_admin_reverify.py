"""A-21: yonetici ekranlari MFA tazelik penceresi (varsayilan 7200 sn = 120 dk, KAYAN) ve sayfa isteklerinde yeniden dogrulama.

Gercek Keycloak yok: Identity._post (introspection) taklit edilir; authorize_redirect gercek authlib ile uretilir
(sunucu metaverisi onceden doldurulur), token degisimi taklit edilir. Oturum deposu gecici dizindedir.
"""
import importlib.util, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit, parse_qs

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
PEOPLE_PAGES = ['/organizasyon-yonetimi', '/personel/icerik', '/personel/sehir',
                '/personel/saklama', '/personel/takvim',
                '/personel/gelisim', '/personel/destek',
                '/personel/geri-bildirim']
STALE_MSG = 'iki adımlı doğrulama tamamlanamadı'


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
    """Keycloak admin gecidi taklidi: yalniz kullanici listesi bos doner."""
    def users(self):
        return []


class EqualConstants(unittest.TestCase):
    def test_window_constant_equal_in_both_modules(self):
        sys.path.insert(0, str(PORTAL)); sys.path.insert(0, str(ROOT))
        try:
            import mfa_policy
            from aidexa_people import domain
        finally:
            sys.path.remove(str(PORTAL)); sys.path.remove(str(ROOT))
        self.assertEqual(mfa_policy.ADMIN_MFA_MAX_AGE, 7200)
        self.assertEqual(domain.ADMIN_MFA_MAX_AGE, mfa_policy.ADMIN_MFA_MAX_AGE)

    def test_boundary_7199_7200_7201_in_domain(self):
        from aidexa_people.domain import admin_allowed
        c = dict(active=True, sub='abc', acr='mfa', auth_time=1000); r = {'portal-admin', 'portal-access'}
        self.assertTrue(admin_allowed(r, c, 'mfa', 'abc', 8199))
        self.assertTrue(admin_allowed(r, c, 'mfa', 'abc', 8200))
        self.assertFalse(admin_allowed(r, c, 'mfa', 'abc', 8201))
        self.assertFalse(admin_allowed(r, dict(c, auth_time=None), 'mfa', 'abc', 1100))
        self.assertFalse(admin_allowed(r, dict(c, acr='x'), 'mfa', 'abc', 1100))

    def test_boundary_7199_7200_7201_in_authorize(self):
        sys.path.insert(0, str(PORTAL))
        try:
            sys.modules.pop('admin_backend', None)
            import admin_backend as ab
        finally:
            sys.path.remove(str(PORTAL))
        c = dict(active=True, sub='abc', acr='mfa', auth_time=1000); r = {'portal-admin', 'portal-access'}
        self.assertTrue(ab.authorize(r, c, 'mfa', 'abc', 8199))
        self.assertTrue(ab.authorize(r, c, 'mfa', 'abc', 8200))
        self.assertFalse(ab.authorize(r, c, 'mfa', 'abc', 8201))
        self.assertFalse(ab.authorize(r, dict(c, auth_time=None), 'mfa', 'abc', 1100))
        self.assertFalse(ab.authorize({'portal-access'}, c, 'mfa', 'abc', 1100))
        self.assertFalse(ab.authorize(r, dict(c, sub='x'), 'mfa', 'abc', 1100))

    def test_claims_state_and_next_validation(self):
        sys.path.insert(0, str(PORTAL))
        try:
            import mfa_policy as m
        finally:
            sys.path.remove(str(PORTAL))
        c = dict(active=True, sub='abc', acr='mfa', auth_time=1000)
        self.assertEqual(m.admin_claims_state(c, 'mfa', 'abc', 8199), 'ok')
        self.assertEqual(m.admin_claims_state(c, 'mfa', 'abc', 8201), 'reverify')
        self.assertEqual(m.admin_claims_state(dict(c, acr='pwd'), 'mfa', 'abc', 1100), 'reverify')
        self.assertEqual(m.admin_claims_state({k: v for k, v in c.items() if k != 'auth_time'}, 'mfa', 'abc', 1100), 'reverify')
        self.assertEqual(m.admin_claims_state(dict(c, active=False), 'mfa', 'abc', 1100), 'deny')
        self.assertEqual(m.admin_claims_state(dict(c, sub='o'), 'mfa', 'abc', 1100), 'deny')
        self.assertEqual(m.admin_claims_state(c, '', 'abc', 1100), 'deny')
        for good in ['/admin', '/organizasyon-yonetimi', '/personel/sehir']:
            self.assertEqual(m.safe_admin_next(good), good)
        for bad in ['//evil', 'https://x', '/panel', '/panel/people-v1/admin/people', '/admin?x=1', '/admin/', '/admin#a',
                    '/panel/people-v1/admin/../me/leave-ui', '/panel/people-v1/admin/ui', '/personel', '/personel/', '/personel/yok', '/benim-sayfam', '/yenilikler', '\\evil', 'admin', '', None, '/panel/people-v1/ui/management.html']:
            self.assertIsNone(m.safe_admin_next(bad), bad)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class ReverifyTests(unittest.TestCase):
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
        cls.security = security
        cls._post = mock.patch.object(security.Identity, '_post', staticmethod(lambda *a, **k: cls.fake(*a, **k)))
        cls._post.start()
        store = admin_backend.Store(Path(cls.tmp.name) / 'admin.db')
        cls.service = admin_backend.Admin(FakeGateway(), store)
        security.mount(cls.mod, admin_service=cls.service, expected_acr=ACR, mfa_stepup_acr=ACR)
        ext = cls.mod.app.extensions['aidexa_identity_v1']
        from aidexa_people.api import register
        register(cls.mod.app, object(), ext['roles'], ext['claims'], lambda s: False, ACR, public_origin=ORIGIN)
        cls.mod.app.extensions['aidexa_yetki_v1'] = lambda sub: None  # yetki düzeni hazırlıkta (burada veritabanı yok)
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
        self.c = self.mod.app.test_client()

    def seed(self, token='at', sub='u1', **extra):
        with self.c.session_transaction(**KW) as s:
            s['sub'] = sub; s['name'] = 'Test Yonetici'; s['csrf'] = 'c' * 32; s['access_token'] = token
            s.update(extra)
            s.pop('admin_seen', None)  # seed = yeni giris: kayan pencere sifirlanir

    def session(self):
        with self.c.session_transaction(**KW) as s:
            return dict(s)

    def login(self, roles=ADMIN_ROLES, **extra):
        self.seed(); self.fake.introspect['at'] = claims(roles, **extra)

    # --- sayfa istekleri: pencere ve yonlendirme ---
    def test_fresh_admin_page_ok_at_7199_and_stale_at_7201(self):
        self.login(auth_time=time.time() - 7199)
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        self.login(auth_time=time.time() - 7201)
        r = self.c.get('/admin', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers['Location'], '/giris/yeniden-dogrula?next=/admin')

    def test_people_pages_fresh_ok_stale_redirects(self):
        for path in PEOPLE_PAGES:
            self.login(auth_time=time.time() - 7199)
            self.assertEqual(self.c.get(path, **KW).status_code, 200, path)
            self.login(auth_time=time.time() - 7201)
            r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 302, path)
            self.assertEqual(r.headers['Location'], '/giris/yeniden-dogrula?next=' + path)

    def test_wrong_or_missing_acr_and_missing_auth_time_redirect(self):
        for extra in ({'acr': 'pwd'}, {'acr': None}, {'auth_time': None}):
            self.login(**extra)
            self.assertEqual(self.c.get('/admin', **KW).status_code, 302, extra)
        self.seed(); c = claims(); del c['auth_time']; self.fake.introspect['at'] = c
        self.assertEqual(self.c.get('/admin', **KW).status_code, 302)

    def test_non_admin_gets_turkish_denied_never_reverify(self):
        for roles in (['portal-access'], []):
            for path in ['/admin', '/organizasyon-yonetimi']:
                self.login(roles)
                r = self.c.get(path, **KW)
                self.assertEqual(r.status_code, 403, (roles, path))
                body = r.get_data(as_text=True)
                self.assertIn('Erişim yetkiniz bulunmuyor', body)
                self.assertNotIn('Forbidden', body)
                self.assertNotIn('yeniden-dogrula', r.headers.get('Location', '') + body)

    def test_admin_without_portal_access_gets_denied_page(self):
        self.login(['portal-admin'])
        r = self.c.get('/organizasyon-yonetimi', **KW)
        self.assertEqual(r.status_code, 403)
        self.assertIn('Erişim yetkiniz bulunmuyor', r.get_data(as_text=True))

    def test_json_api_stays_json_403_no_redirect(self):
        self.login(auth_time=time.time() - 7201)
        r = self.c.get('/portal-admin-v128/api/context', **KW)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('Location', r.headers)
        r = self.c.get('/panel/people-v1/admin/people', **KW)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('Location', r.headers)
        # 7199 sn: API de gecer (pencere ayni)
        self.login(auth_time=time.time() - 7199)
        self.assertEqual(self.c.get('/portal-admin-v128/api/context', **KW).status_code, 200)

    def test_admin_menu_links_follow_enabled_modules(self):
        self.login()
        ext = self.mod.app.extensions
        def hrefs():
            return [x['href'] for x in self.c.get('/portal-admin-v128/api/context', **KW).get_json()['links']]
        with mock.patch.dict(ext):
            ext.pop('aidexa_people_theme', None)
            self.assertEqual(hrefs(), ['/yenilikler/yonetim'])
            ext['aidexa_people_theme'] = True
            self.assertEqual(hrefs(), ['/tasarim-yonetimi', '/yenilikler/yonetim'])
            ext.pop('aidexa_people_theme'); ext.pop('aidexa_people_v1')
            self.assertEqual(hrefs(), [])

    def test_people_static_asset_not_redirected(self):
        self.login(auth_time=time.time() - 7201)
        r = self.c.get('/panel/people-v1/ui/management.js', **KW)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('Location', r.headers)

    # --- yeniden dogrulama rotasi ---
    def test_reverify_builds_authorize_url_with_acr_and_max_age_zero(self):
        self.login(auth_time=time.time() - 7201)
        r = self.c.get('/giris/yeniden-dogrula?next=/admin', **KW)
        self.assertEqual(r.status_code, 302)
        u = urlsplit(r.headers['Location']); q = parse_qs(u.query)
        self.assertEqual(u.path, '/realms/aidexa-test/protocol/openid-connect/auth')
        self.assertEqual(q['acr_values'], [ACR]); self.assertEqual(q['max_age'], ['0'])
        self.assertEqual(q['client_id'], [CLIENT]); self.assertEqual(q['code_challenge_method'], ['S256'])
        self.assertIn('state', q); self.assertIn('nonce', q)
        s = self.session()
        self.assertEqual(s['reverify'], {'next': '/admin', 'sub': 'u1'})
        self.assertEqual(s['sub'], 'u1')  # oturum temizlenmedi

    def test_reverify_rejects_unsafe_next(self):
        self.login()
        for bad in ['//evil', 'https://x', '/panel', '/panel/people-v1/admin/people', '/admin?a=1', '']:
            r = self.c.get('/giris/yeniden-dogrula', query_string={'next': bad}, **KW)
            self.assertEqual(r.status_code, 400, bad)
            self.assertNotIn('Location', r.headers)
        self.assertEqual(self.c.get('/giris/yeniden-dogrula', **KW).status_code, 400)
        self.assertNotIn('reverify', self.session())

    def test_reverify_refused_for_non_admin_and_anonymous(self):
        self.login(['portal-access'])
        r = self.c.get('/giris/yeniden-dogrula?next=/admin', **KW)
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('Location', r.headers)
        self.assertNotIn('reverify', self.session())
        anon = self.mod.app.test_client()
        r = anon.get('/giris/yeniden-dogrula?next=/admin', **KW)
        self.assertEqual(r.status_code, 302); self.assertTrue(r.headers['Location'].endswith('/giris'))

    # --- EXA-121: Insan Kaynaklari modulu ---
    IK_ROLES = ['portal-access', 'access-human-resources']
    IK_PAGE = '/insan-kaynaklari/dijital-talimatlar'  # henüz yönetici API'sine bağlı olmayan modül sayfası
    IK_BAGLI = '/insan-kaynaklari/personel-listesi'  # mfa_policy.HR_PAGES içindeki sayfa

    def test_hr_reverify_only_for_module_pages_and_open_switch(self):
        url = '/giris/yeniden-dogrula?next='
        self.login(self.IK_ROLES, auth_time=time.time() - 7201)
        self.assertEqual(self.c.get(url + self.IK_PAGE, **KW).status_code, 400)  # modul kapali
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1'}):
            r = self.c.get(url + self.IK_PAGE, **KW); q = parse_qs(urlsplit(r.headers['Location']).query)
            self.assertEqual((r.status_code, q['acr_values'], q['max_age']), (302, [ACR], ['0']))
            self.assertEqual(self.session()['reverify'], {'next': self.IK_PAGE, 'sub': 'u1'})
            for path in ('/admin', '/organizasyon-yonetimi'): self.assertEqual(self.c.get(url + path, **KW).status_code, 403, path)
            for bad in ('/insan-kaynaklari/yok', '/insan-kaynaklari//x', '//insan-kaynaklari', self.IK_PAGE + '/', self.IK_PAGE + '%3Fa=1', '/insan-kaynaklari/Panel.dc.html'):
                self.assertEqual(self.c.get(url + bad, **KW).status_code, 400, bad)
            self.login(['portal-access']); self.assertEqual(self.c.get(url + self.IK_PAGE, **KW).status_code, 403)
            self.login(['access-human-resources']); self.assertEqual(self.c.get(url + self.IK_PAGE, **KW).status_code, 403)

    def test_hr_reverify_for_connected_page_needs_open_module_or_admin(self):
        url = '/giris/yeniden-dogrula?next=' + self.IK_BAGLI
        self.login(self.IK_ROLES, auth_time=time.time() - 7201)
        r = self.c.get(url, **KW); self.assertEqual(r.status_code, 403); self.assertNotIn('Location', r.headers)  # modul kapali
        self.assertNotIn('reverify', self.session())
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1'}):
            self.assertEqual(self.c.get(url, **KW).status_code, 302)
            self.assertEqual(self.session()['reverify'], {'next': self.IK_BAGLI, 'sub': 'u1'})
            for roles in (['portal-access'], ['access-human-resources']):
                self.login(roles); self.assertEqual(self.c.get(url, **KW).status_code, 403)

    def test_hr_callback_returns_to_module_page(self):
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1'}):
            for roles in (self.IK_ROLES, ADMIN_ROLES):
                r = self.reverify_callback(new_claims=claims(roles), next_path=self.IK_PAGE)
                self.assertEqual((r.status_code, r.headers['Location']), (302, self.IK_PAGE))

    def test_hr_login_requires_mfa_only_when_module_is_open(self):
        decide = self.mod.app.extensions['aidexa_mfa_stepup_v1']['decide']
        def outcome(roles, acr):
            self.fake.introspect['at'] = claims(roles, acr=acr)
            with self.mod.app.test_request_context():
                from flask import session
                session['access_token'] = 'at'; session['sub'] = 'u1'; return decide(0)
        self.assertEqual(outcome(self.IK_ROLES, 'pwd'), 'proceed')
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1'}):
            self.assertEqual(outcome(self.IK_ROLES, 'pwd'), 'retry'); self.assertEqual(outcome(self.IK_ROLES, ACR), 'proceed')
            self.assertEqual(outcome(['portal-access'], 'pwd'), 'proceed'); self.assertEqual(outcome(ADMIN_ROLES, 'pwd'), 'retry')

    # --- callback ---
    def reverify_callback(self, token_sub='u1', new_claims=None, next_path='/admin'):
        self.login(auth_time=time.time() - 7201)
        self.c.get('/giris/yeniden-dogrula?next=' + next_path, **KW)
        self.fake.introspect['new-at'] = new_claims or claims()
        tok = {'access_token': 'new-at', 'userinfo': {'sub': token_sub, 'name': 'T'}}
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            return self.c.get('/giris/dogrula?code=c&state=s', **KW)

    def test_callback_after_reverify_redirects_to_next_and_page_opens(self):
        r = self.reverify_callback()
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers['Location'], '/admin')
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        s = self.session()
        self.assertEqual(s['access_token'], 'new-at'); self.assertNotIn('reverify', s)

    def test_callback_after_reverify_people_page(self):
        r = self.reverify_callback(next_path='/personel/sehir')
        self.assertEqual(r.headers['Location'], '/personel/sehir')
        self.assertEqual(self.c.get('/personel/sehir', **KW).status_code, 200)

    def test_still_failing_after_reverify_shows_turkish_page_without_loop(self):
        r = self.reverify_callback(new_claims=claims(auth_time=time.time() - 8000))  # Keycloak auth_time'i yenilemedi
        self.assertEqual(r.status_code, 302)  # mfa step-up: yine de karar admin sayfa kapisindadir (acr dogru)
        page = self.c.get(r.headers['Location'], **KW)
        self.assertEqual(page.status_code, 403)
        body = page.get_data(as_text=True)
        self.assertIn(STALE_MSG, body)
        self.assertIn('telefonunuzdaki doğrulama uygulamasıyla', body)
        self.assertIn('href="/giris/yeniden-dogrula?next=/admin"', body)
        self.assertNotIn('Location', page.headers)
        # bayrak tuketildi: kullanici butona basmadan yeniden istek yine tek seferlik yonlendirme verir, dongu degil
        again = self.c.get('/admin', **KW)
        self.assertEqual(again.status_code, 302)

    def test_acr_not_returned_after_reverify_hits_stepup_fail_once_not_retry(self):
        r = self.reverify_callback(new_claims=claims(acr='pwd'))
        self.assertEqual(r.status_code, 403)  # mfa_policy.FAIL: tekrar 'retry' yonlendirmesi yok
        self.assertNotIn('/giris/baslat', r.headers.get('Location', ''))
        self.assertIn('İki adımlı doğrulama (MFA) tamamlanamadı', r.get_data(as_text=True))
        self.assertNotIn('sub', self.session())

    def test_different_user_after_reverify_is_not_sent_to_admin_page(self):
        r = self.reverify_callback(token_sub='u2', new_claims=claims(sub='u2'))
        self.assertEqual(r.status_code, 302)
        self.assertNotEqual(r.headers['Location'], '/admin')

    # --- /admin dogrudan yazilinca: giris, sonra yeniden /admin ---
    def login_from(self, start, token_claims):
        c = self.c = self.mod.app.test_client()
        r = c.get(start, **KW)
        if r.headers.get('Location', '').startswith('/giris/baslat'):
            r = c.get(r.headers['Location'], **KW)
        self.assertEqual(urlsplit(r.headers['Location']).path, '/realms/aidexa-test/protocol/openid-connect/auth')
        self.fake.introspect['ln-at'] = token_claims
        tok = {'access_token': 'ln-at', 'userinfo': {'sub': 'u1', 'name': 'T'}}
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            return c.get('/giris/dogrula?code=c&state=s', **KW)

    def test_anonymous_admin_goes_to_login_and_returns_to_admin(self):
        r = self.mod.app.test_client().get('/admin', **KW)
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/giris/baslat?next=/admin'))
        r = self.login_from('/admin', claims())
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/admin'))
        self.assertEqual(self.c.get('/admin', **KW).status_code, 200)
        self.assertNotIn('login_next', self.session())

    def test_expired_token_on_admin_goes_to_login(self):
        self.seed(); self.fake.introspect['at'] = {'active': False}
        r = self.c.get('/admin', **KW)
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/giris/baslat?next=/admin'))

    def test_mfa_retry_keeps_admin_target(self):
        r = self.login_from('/admin', claims(acr='pwd'))
        self.assertEqual(r.headers['Location'], '/giris/baslat?mfa=1&next=/admin')
        self.assertEqual(self.c.get(r.headers['Location'], **KW).status_code, 302)
        self.assertEqual(self.session()['login_next'], '/admin')

    def test_non_admin_login_from_admin_is_denied(self):
        r = self.login_from('/admin', claims(['portal-access']))
        self.assertEqual(r.headers['Location'], '/admin')
        self.assertEqual(self.c.get('/admin', **KW).status_code, 403)

    def test_login_next_rejects_unlisted_targets(self):
        for bad in ['//evil', 'https://x', '/admin%3Fa=1', '/panel/people-v1/admin/people']:
            r = self.login_from('/giris/baslat?next=' + bad, claims())
            self.assertTrue(r.headers['Location'].endswith('/panel'), bad)

    def test_admin_api_without_session_stays_401(self):
        r = self.mod.app.test_client().get('/portal-admin-v128/api/context', **KW)
        self.assertEqual(r.status_code, 401); self.assertNotIn('Location', r.headers)

    def test_normal_login_callback_unchanged(self):
        tok = {'access_token': 'at2', 'userinfo': {'sub': 'u1'}}
        self.fake.introspect['at2'] = claims(['portal-access'], acr='pwd')
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            r = self.c.get('/giris/dogrula?code=c&state=s', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers['Location'].endswith('/panel'))
        self.assertNotIn('reverify_done', self.session())


if __name__ == '__main__':
    unittest.main()
