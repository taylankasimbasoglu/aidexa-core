"""A-11: cikis onay penceresi sunucu tarafi (id_token saklama ve id_token_hint) testleri.

Gercek Keycloak/HTTP yok: authlib cagrisi taklit edilir, oturum deposu gecici dizindedir.
"""
import importlib.util, os, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]

ISSUER = 'https://kc.example.test/realms/aidexa-test'
ENV = {
    'OIDC_ISSUER': ISSUER, 'OIDC_CLIENT_ID': 'portal-test', 'OIDC_CLIENT_SECRET': 'x',
    'OIDC_REDIRECT_URI': 'https://portal.example.test/giris/dogrula',
    'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://portal.example.test/giris',
    'PORTAL_SECRET_KEY': 'test-secret-key', 'AIDEXA_PUBLIC_ORIGIN': 'https://portal.example.test',
}


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class LogoutHintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cachelib.file as cf
        cls.tmp = tempfile.TemporaryDirectory()
        real = cf.FileSystemCache
        cls._patches = [
            mock.patch.dict(os.environ, ENV),
            mock.patch.object(cf, 'FileSystemCache', lambda cache_dir, **kw: real(cls.tmp.name, **kw)),
            mock.patch.object(sys, 'path', [str(PORTAL)] + sys.path),
        ]
        for p in cls._patches:
            p.start()
        sys.modules.pop('app', None)
        spec = importlib.util.spec_from_file_location('app', PORTAL / 'app.py')
        cls.mod = importlib.util.module_from_spec(spec)
        sys.modules['app'] = cls.mod
        spec.loader.exec_module(cls.mod)

    @classmethod
    def tearDownClass(cls):
        sys.modules.pop('app', None)
        for p in reversed(cls._patches):
            p.stop()
        cls.tmp.cleanup()

    def client(self):
        return self.mod.app.test_client(), {'base_url': 'https://portal.example.test'}

    def login(self, c, kw, token):
        with mock.patch.object(self.mod.oauth.keycloak, 'authorize_access_token', return_value=token):
            return c.get('/giris/dogrula?code=c&state=s', **kw)

    def test_callback_stores_id_token_in_server_side_session(self):
        c, kw = self.client()
        r = self.login(c, kw, {'access_token': 'at', 'id_token': 'IDT', 'userinfo': {'sub': 'u1', 'name': 'Test'}})
        self.assertEqual(r.status_code, 302)
        with c.session_transaction(**kw) as s:
            self.assertEqual(s['id_token'], 'IDT')
            self.assertEqual(s['access_token'], 'at')
        # Tarayiciya giden cerezde id_token bulunmamali (sunucu tarafli oturum).
        self.assertNotIn('IDT', ''.join(r.headers.getlist('Set-Cookie')))

    def test_callback_without_id_token_still_logs_in(self):
        c, kw = self.client()
        r = self.login(c, kw, {'access_token': 'at', 'userinfo': {'sub': 'u1'}})
        self.assertEqual(r.status_code, 302)
        with c.session_transaction(**kw) as s:
            self.assertNotIn('id_token', s)

    def _logout(self, c, kw, csrf):
        return c.post('/cikis', data={'csrf': csrf}, **kw)

    def test_logout_adds_id_token_hint_and_clears_session(self):
        c, kw = self.client()
        self.login(c, kw, {'access_token': 'at', 'id_token': 'IDT', 'userinfo': {'sub': 'u1'}})
        with c.session_transaction(**kw) as s:
            csrf = s['csrf']
        r = self._logout(c, kw, csrf)
        self.assertEqual(r.status_code, 302)
        loc = urlsplit(r.headers['Location'])
        self.assertEqual(loc.scheme + '://' + loc.netloc + loc.path, ISSUER + '/protocol/openid-connect/logout')
        q = parse_qs(loc.query)
        self.assertEqual(q['id_token_hint'], ['IDT'])
        self.assertEqual(q['client_id'], ['portal-test'])
        self.assertEqual(q['post_logout_redirect_uri'], [ENV['OIDC_POST_LOGOUT_REDIRECT_URI']])
        with c.session_transaction(**kw) as s:
            self.assertNotIn('sub', s)
            self.assertNotIn('id_token', s)

    def test_logout_works_without_id_token(self):
        c, kw = self.client()
        with c.session_transaction(**kw) as s:
            s['csrf'] = 'tok'; s['sub'] = 'u1'
        r = self._logout(c, kw, 'tok')
        self.assertEqual(r.status_code, 302)
        q = parse_qs(urlsplit(r.headers['Location']).query)
        self.assertNotIn('id_token_hint', q)
        self.assertEqual(q['client_id'], ['portal-test'])
        self.assertEqual(q['post_logout_redirect_uri'], [ENV['OIDC_POST_LOGOUT_REDIRECT_URI']])

    def test_logout_without_or_wrong_csrf_is_403_and_keeps_session(self):
        c, kw = self.client()
        with c.session_transaction(**kw) as s:
            s['csrf'] = 'tok'; s['sub'] = 'u1'; s['id_token'] = 'IDT'
        self.assertEqual(c.post('/cikis', **kw).status_code, 403)
        self.assertEqual(self._logout(c, kw, 'yanlis').status_code, 403)
        with c.session_transaction(**kw) as s:
            self.assertEqual(s.get('sub'), 'u1')

    def test_logout_get_not_allowed(self):
        c, kw = self.client()
        self.assertEqual(c.get('/cikis', **kw).status_code, 405)


class OriginGuardUnchanged(unittest.TestCase):
    def test_cross_origin_logout_rejected(self):
        sys.path.insert(0, str(PORTAL))
        self.addCleanup(sys.path.remove, str(PORTAL))
        import security
        self.assertFalse(security.mutation_allowed('https://evil.example', 'tok', 'tok'))
        self.assertFalse(security.mutation_allowed(None, 'tok', 'tok'))


class FrontendContract(unittest.TestCase):
    """CSP 'self': satir ici betik/stil yok; onay penceresi A-14 sonrasi V10 kabugunda (profil menusu -> #logoutDialog).

    A-14 ile arayuz bilerek degisti: eski '#logoutBtn' dugmesi ve '$(\'dialog\')' ile kurulan onay penceresi yerine
    profil menusundeki 'Oturumu kapat' ogesi ayni metinli #logoutDialog'u acar (Benim Sayfam A-12 ile ayni).
    Guvenlik iddialari (POST /cikis, csrf, satir ici kod yok) korunur.
    """
    js = (PORTAL / 'portal.js').read_text(encoding='utf-8')
    html = (PORTAL / 'index.html').read_text(encoding='utf-8')

    def test_logout_menu_item_opens_confirm_first(self):
        self.assertIn("$('menuLogout').onclick=()=>{closeMenu(false);logoutDialog.showModal();$('logoutCancel').focus()}", self.js)
        for t in ('Oturumu kapat', 'Oturumu kapatmak istiyor musunuz?', 'Vazgeç'):
            self.assertIn(t, self.html)

    def test_confirm_posts_logout_with_csrf(self):
        self.assertIn("form.action='/cikis'", self.js)
        self.assertIn("input.name='csrf';input.value=context.csrf", self.js)

    def test_no_inline_code_in_html(self):
        self.assertNotRegex(self.html, r'<script(?![^>]*\bsrc=)')
        self.assertNotRegex(self.html, r'\sstyle=|\sonclick=')


if __name__ == '__main__':
    unittest.main()
