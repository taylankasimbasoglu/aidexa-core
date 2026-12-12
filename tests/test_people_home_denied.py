"""Benim Sayfam: yetkisiz veya oturumsuz sayfa istegi Ingilizce 403/401 yerine yonlendirilir.

Veritabani yok: register() sahte dogrulanmis kimlik fonksiyonlariyla kurulur; istek DB'ye ulasmadan biter.
"""
import importlib.util, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
HOME = '/panel/people-v1/me/home-ui'


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class HomeDeniedTests(unittest.TestCase):
    def make(self, roles, logged_in=True):
        from flask import Flask
        from aidexa_people.api import register
        app = Flask('t'); app.secret_key = 'test'
        state = {'roles': roles}
        def verified_roles():
            if isinstance(state['roles'], Exception): raise state['roles']
            return state['roles']
        register(app, object(), verified_roles, lambda: None, lambda s: False, 'aidexa-mfa', public_origin='https://portal.example.test')
        c = app.test_client()
        if logged_in:
            with c.session_transaction() as s:
                s['sub'] = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
        return c

    def test_no_portal_access_redirects_to_turkish_denied_page(self):
        r = self.make(set()).get(HOME)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers['Location'].endswith('/panel'))

    def test_no_session_redirects_to_login(self):
        r = self.make({'portal-access'}, logged_in=False).get(HOME)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers['Location'].endswith('/giris'))

    def test_expired_token_clears_session_to_avoid_redirect_loop(self):
        c = self.make(None)  # introspection: active=false -> roller None
        r = c.get(HOME)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers['Location'].endswith('/giris'))
        with c.session_transaction() as s:
            self.assertNotIn('sub', s)
            self.assertNotIn('access_token', s)

    def test_identity_unavailable_stays_503(self):
        r = self.make(RuntimeError('keycloak yok')).get(HOME)
        self.assertEqual(r.status_code, 503)

    def test_script_asset_without_access_stays_403(self):
        r = self.make(set()).get('/panel/people-v1/home-assets/live-home.js')
        self.assertEqual(r.status_code, 403)

    def test_portal_access_serves_page_with_csp(self):
        r = self.make({'portal-access'}).get(HOME)
        self.assertEqual(r.status_code, 200)
        self.assertIn("form-action 'self'", r.headers['Content-Security-Policy'])


if __name__ == '__main__':
    unittest.main()
