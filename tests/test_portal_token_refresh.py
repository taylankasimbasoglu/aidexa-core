"""A-13: access token suresi dolunca refresh token ile sessiz yenileme.

Gercek Keycloak yok: Identity._post (introspection + token uc noktasi) taklit edilir, oturum deposu gecici dizindedir.
"""
import importlib.util, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]

ISSUER = 'https://kc.example.test/realms/aidexa-test'
CLIENT = 'portal-test'
ENV = {
    'OIDC_ISSUER': ISSUER, 'OIDC_CLIENT_ID': CLIENT, 'OIDC_CLIENT_SECRET': 'x',
    'OIDC_REDIRECT_URI': 'https://portal.example.test/giris/dogrula',
    'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://portal.example.test/giris',
    'PORTAL_SECRET_KEY': 'test-secret-key', 'AIDEXA_PUBLIC_ORIGIN': 'https://portal.example.test',
}
KW = {'base_url': 'https://portal.example.test'}


class Resp:
    def __init__(self, status, body=None):
        self.status_code = status
        self._body = body if body is not None else {}

    def json(self):
        return self._body


def claims(**extra):
    d = {'active': True, 'sub': 'u1', 'iss': ISSUER, 'client_id': CLIENT, 'azp': CLIENT, 'aud': [CLIENT],
         'exp': time.time() + 300, 'nbf': 0, 'realm_access': {'roles': ['portal-access', 'access-grant-research']}}
    d.update(extra)
    return d


class Fake:
    """Keycloak taklidi: introspection access token -> claims sozlugu; token uc noktasi -> refresh sonucu."""
    def __init__(self):
        self.introspect = {}
        self.refresh_result = Resp(400, {'error': 'invalid_grant'})
        self.refresh_calls = []
        self.introspect_error = None

    def __call__(self, url, **kw):
        if url.endswith('/token/introspect'):
            if self.introspect_error:
                raise self.introspect_error
            return Resp(200, self.introspect.get(kw['data']['token'], {'active': False}))
        if url.endswith('/protocol/openid-connect/token'):
            self.refresh_calls.append(kw)
            if isinstance(self.refresh_result, Exception):
                raise self.refresh_result
            return self.refresh_result
        raise AssertionError('beklenmeyen istek: ' + url)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class TokenRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cachelib.file as cf
        cls.tmp = tempfile.TemporaryDirectory()
        real = cf.FileSystemCache
        cls.fake = Fake()
        cls._patches = [
            mock.patch.dict(os.environ, ENV),
            mock.patch.object(cf, 'FileSystemCache', lambda cache_dir, **kw: real(cls.tmp.name, **kw)),
            mock.patch.object(sys, 'path', [str(PORTAL)] + sys.path),
        ]
        for p in cls._patches:
            p.start()
        for m in ('app', 'security', 'envconfig', 'portal_backend'):
            sys.modules.pop(m, None)
        spec = importlib.util.spec_from_file_location('app', PORTAL / 'app.py')
        cls.mod = importlib.util.module_from_spec(spec)
        sys.modules['app'] = cls.mod
        spec.loader.exec_module(cls.mod)
        import security
        cls.security = security
        cls._post = mock.patch.object(security.Identity, '_post', staticmethod(lambda *a, **k: cls.fake(*a, **k)))
        cls._post.start()
        security.mount(cls.mod)
        from flask import jsonify
        ext = cls.mod.app.extensions['aidexa_identity_v1']

        def people_like_api():
            # aidexa_people.api.actor ile ayni sozlesme: roles() None -> 401, hata -> 503
            from flask import abort
            try:
                roles = ext['roles']()
            except Exception:
                abort(503)
            if roles is None:
                abort(401)
            return jsonify(ok=True)
        cls.mod.app.add_url_rule('/panel/people-v1/me/test-api', 'test_people_api', people_like_api)

    @classmethod
    def tearDownClass(cls):
        cls._post.stop()
        for m in ('app', 'security', 'envconfig', 'portal_backend'):
            sys.modules.pop(m, None)
        for p in reversed(cls._patches):
            p.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.fake.introspect = {}
        self.fake.refresh_result = Resp(400, {'error': 'invalid_grant'})
        self.fake.refresh_calls = []
        self.fake.introspect_error = None
        self.c = self.mod.app.test_client()

    def seed(self, access='old-at', refresh='old-rt', sub='u1'):
        with self.c.session_transaction(**KW) as s:
            s['sub'] = sub; s['name'] = 'Test'; s['csrf'] = 'c' * 32; s['access_token'] = access
            if refresh:
                s['refresh_token'] = refresh

    def session(self):
        with self.c.session_transaction(**KW) as s:
            return dict(s)

    def new_tokens(self, **extra):
        body = {'access_token': 'new-at', 'refresh_token': 'new-rt', 'id_token': 'new-idt'}
        body.update(extra)
        self.fake.refresh_result = Resp(200, body)

    # --- callback ---
    def test_callback_stores_refresh_token_server_side_only(self):
        tok = {'access_token': 'at', 'refresh_token': 'RT-SECRET', 'userinfo': {'sub': 'u1', 'name': 'T'}}
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            r = self.c.get('/giris/dogrula?code=c&state=s', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.session()['refresh_token'], 'RT-SECRET')
        self.assertNotIn('RT-SECRET', ''.join(r.headers.getlist('Set-Cookie')))
        self.assertNotIn('RT-SECRET', r.get_data(as_text=True))

    def test_callback_without_refresh_token_still_logs_in(self):
        tok = {'access_token': 'at', 'userinfo': {'sub': 'u1'}}
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=tok):
            r = self.c.get('/giris/dogrula?code=c&state=s', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertNotIn('refresh_token', self.session())

    # --- eski giris sekmesi (state bu oturumda yok); authlib'in gercek state denetimi calisir, taklit edilmez ---
    def stale_callback(self):
        with mock.patch.object(self.mod.oauth.keycloak, 'fetch_access_token') as fetch:
            r = self.c.get('/giris/dogrula?code=eski-kod&state=eski-state', **KW)
        fetch.assert_not_called()
        return r

    def test_stale_tab_callback_keeps_valid_session(self):
        self.seed(); before = self.session()
        r = self.stale_callback()
        self.assertEqual((r.status_code, r.headers['Location']), (302, self.mod.landing_path()))
        self.assertEqual(self.session(), before)
        self.fake.introspect['old-at'] = claims()
        self.assertEqual(self.c.get('/panel', **KW).status_code, 200)

    def test_stale_tab_callback_does_not_revive_ended_session(self):
        self.seed(refresh=None); self.stale_callback()
        self.assertEqual(self.c.get('/panel', **KW).headers['Location'], '/giris')
        self.assertNotIn('access_token', self.session())

    def test_stale_tab_callback_keeps_pending_mfa_login(self):
        pending = {'data': {'nonce': 'n', 'code_verifier': 'v'}, 'exp': time.time() + 600}
        with self.c.session_transaction(**KW) as s:
            s['mfa_attempt'] = 1; s['_state_keycloak_suren'] = pending
        r = self.stale_callback()
        self.assertEqual(r.status_code, 400)
        s = self.session()
        self.assertEqual((s['mfa_attempt'], s['_state_keycloak_suren']), (1, pending))
        self.assertNotIn('sub', s)

    def test_stale_tab_callback_without_session_is_rejected(self):
        self.assertEqual(self.stale_callback().status_code, 400)
        self.assertNotIn('sub', self.session())

    def test_matching_state_but_failed_exchange_still_clears_session(self):
        self.seed()
        with self.c.session_transaction(**KW) as s:
            s['_state_keycloak_st'] = {'data': {'nonce': 'n'}, 'exp': time.time() + 600}
        with mock.patch.object(self.mod.oauth.keycloak, 'fetch_access_token', side_effect=RuntimeError('x')):
            r = self.c.get('/giris/dogrula?code=c&state=st', **KW)
        self.assertEqual(r.status_code, 400)
        self.assertNotIn('sub', self.session())

    # --- basarili yenileme ---
    def test_valid_access_token_does_not_refresh(self):
        self.seed(); self.fake.introspect['old-at'] = claims()
        self.assertEqual(self.c.get('/panel', **KW).status_code, 200)
        self.assertEqual(self.fake.refresh_calls, [])

    def test_expired_access_valid_refresh_panel_succeeds_and_session_updated(self):
        self.seed(); self.new_tokens(); self.fake.introspect['new-at'] = claims()
        for path in ('/panel', '/panel/' + self.group_id(), '/hibe-arastirma'):
            self.seed(); r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 200, path)
            s = self.session()
            self.assertEqual((s['access_token'], s['refresh_token'], s['id_token']), ('new-at', 'new-rt', 'new-idt'))
        call = self.fake.refresh_calls[0]
        self.assertEqual(call['data'], {'grant_type': 'refresh_token', 'refresh_token': 'old-rt'})
        self.assertEqual(call['auth'], (CLIENT, 'x'))
        self.assertIs(call['allow_redirects'], False)

    def test_context_and_people_api_refresh_silently(self):
        self.new_tokens(); self.fake.introspect['new-at'] = claims()
        for path in ('/portal-v127/context', '/panel/people-v1/me/test-api'):
            self.seed(); r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 200, path)
            self.assertEqual(self.session()['access_token'], 'new-at')

    def test_refresh_token_kept_when_not_rotated(self):
        self.seed(); self.fake.refresh_result = Resp(200, {'access_token': 'new-at'})
        self.fake.introspect['new-at'] = claims()
        self.assertEqual(self.c.get('/panel', **KW).status_code, 200)
        s = self.session()
        self.assertEqual((s['access_token'], s['refresh_token']), ('new-at', 'old-rt'))

    def test_second_request_uses_new_token_without_refreshing_again(self):
        self.seed(); self.new_tokens(); self.fake.introspect['new-at'] = claims()
        self.c.get('/panel', **KW); self.c.get('/panel', **KW)
        self.assertEqual(len(self.fake.refresh_calls), 1)

    # --- basarisiz yenileme ---
    def test_invalid_grant_clears_session_and_redirects_to_login_without_loop(self):
        self.seed()
        for path in ('/panel', '/panel/' + self.group_id()):
            self.seed(); r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 302, path)
            self.assertTrue(r.headers['Location'].endswith('/giris'))
            self.assertNotIn('access_token', self.session())
            self.assertNotIn('refresh_token', self.session())
        # temiz oturumla /giris'e donmek yeniden denemez
        n = len(self.fake.refresh_calls)
        self.assertEqual(self.c.get('/panel', **KW).status_code, 302)
        self.assertEqual(len(self.fake.refresh_calls), n)

    def test_invalid_grant_apis_return_401_and_clear_session(self):
        for path in ('/portal-v127/context', '/panel/people-v1/me/test-api'):
            self.seed(); r = self.c.get(path, **KW)
            self.assertEqual(r.status_code, 401, path)
            self.assertNotIn('refresh_token', self.session())

    def test_refreshed_token_with_different_sub_is_rejected(self):
        self.seed(); self.new_tokens(); self.fake.introspect['new-at'] = claims(sub='baska')
        r = self.c.get('/panel', **KW)
        self.assertEqual(r.status_code, 302)
        s = self.session()
        self.assertNotIn('access_token', s); self.assertNotIn('refresh_token', s)

    def test_refreshed_token_with_wrong_audience_azp_or_issuer_is_rejected(self):
        for bad in ({'aud': ['account']}, {'azp': 'baska', 'client_id': 'baska'}, {'iss': 'https://evil.test'},
                    {'active': False}, {'exp': time.time() - 5}):
            self.seed(); self.new_tokens(); self.fake.introspect['new-at'] = claims(**bad)
            self.assertEqual(self.c.get('/portal-v127/context', **KW).status_code, 401, bad)
            self.assertNotIn('access_token', self.session())

    def test_network_error_on_refresh_is_503_and_session_kept(self):
        self.seed(); self.fake.refresh_result = ConnectionError('ag')
        r = self.c.get('/panel', **KW)
        self.assertEqual(r.status_code, 503)
        self.assertEqual(self.session()['refresh_token'], 'old-rt')
        self.seed()
        self.assertEqual(self.c.get('/panel/people-v1/me/test-api', **KW).status_code, 503)

    def test_server_error_on_refresh_is_503(self):
        self.seed(); self.fake.refresh_result = Resp(502)
        self.assertEqual(self.c.get('/panel', **KW).status_code, 503)
        self.assertEqual(self.session()['refresh_token'], 'old-rt')

    def test_introspection_outage_does_not_trigger_refresh(self):
        self.seed(); self.fake.introspect_error = ConnectionError('ag')
        self.assertEqual(self.c.get('/panel', **KW).status_code, 503)
        self.assertEqual(self.fake.refresh_calls, [])

    def test_no_refresh_token_keeps_old_behaviour(self):
        self.seed(refresh=None)
        r = self.c.get('/panel', **KW)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.fake.refresh_calls, [])
        self.seed(refresh=None)
        self.assertEqual(self.c.get('/portal-v127/context', **KW).status_code, 401)

    def test_logout_clears_refresh_token(self):
        self.seed(); self.fake.introspect['old-at'] = claims()
        self.c.post('/cikis', data={'csrf': 'c' * 32}, headers={'Origin': 'https://portal.example.test'}, **KW)
        self.assertNotIn('refresh_token', self.session())

    def group_id(self):
        import portal_backend
        return portal_backend.CATALOG[0]['id']


if __name__ == '__main__':
    unittest.main()
