"""Yetkisiz kullaniciya Turkce 'erisim yok' sayfasi (Werkzeug'un Ingilizce 403 sayfasi degil).

Gercek Keycloak yok: dogrulanmis roller fonksiyonu taklit edilir. Durum kodlari degismez.
"""
import importlib.util, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
MISSING = [m for m in ('flask',) if importlib.util.find_spec(m) is None]


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class DeniedPageTests(unittest.TestCase):
    def make(self, roles):
        from flask import Flask
        sys.path.insert(0, str(PORTAL))
        try:
            sys.modules.pop('portal_backend', None)
            import portal_backend
        finally:
            sys.path.remove(str(PORTAL))
        app = Flask('t', template_folder=str(PORTAL))
        app.secret_key = 'test'
        app.add_url_rule('/panel', 'panel', lambda: 'eski')
        state = {'roles': roles}

        def verified():
            if isinstance(state['roles'], Exception):
                raise state['roles']
            return state['roles']
        portal_backend.register(app, verified)
        c = app.test_client()
        with c.session_transaction() as s:
            s['sub'] = 'u1'; s['access_token'] = 'at'; s['name'] = 'Test Yetkisiz'; s['csrf'] = 'c' * 32
        return c, portal_backend

    def test_no_portal_access_shows_turkish_denied_page_with_logout(self):
        c, _ = self.make(set())
        r = c.get('/panel')
        self.assertEqual(r.status_code, 403)
        body = r.get_data(as_text=True)
        self.assertIn('Erişim yetkiniz bulunmuyor', body)
        self.assertNotIn('Forbidden', body)
        self.assertIn('action="/cikis"', body)
        self.assertIn('c' * 32, body)  # csrf, cikis formu icin
        self.assertEqual(r.headers['Cache-Control'], 'no-store')

    def test_group_page_without_portal_access_is_also_turkish(self):
        c, mod = self.make(set())
        r = c.get('/panel/' + mod.CATALOG[0]['id'])
        self.assertEqual(r.status_code, 403)
        self.assertIn('Erişim yetkiniz bulunmuyor', r.get_data(as_text=True))

    def test_unknown_group_is_turkish_404(self):
        c, _ = self.make({'portal-access'})
        r = c.get('/panel/olmayan-grup')
        self.assertEqual(r.status_code, 404)
        body = r.get_data(as_text=True)
        self.assertIn('Aradığınız sayfa bulunamadı.', body)
        self.assertNotIn('Not Found', body)

    def test_app_without_role_is_turkish_403(self):
        c, mod = self.make({'portal-access'})
        app_id = mod.CATALOG[0]['apps'][0]['id']
        r = c.get('/' + app_id)
        self.assertEqual(r.status_code, 403)
        self.assertIn('Bu sayfaya erişim yetkiniz bulunmuyor.', r.get_data(as_text=True))

    def test_identity_unavailable_is_turkish_503(self):
        c, _ = self.make(RuntimeError('keycloak yok'))
        r = c.get('/panel')
        self.assertEqual(r.status_code, 503)
        self.assertIn('Erişim yetkileri şu anda doğrulanamıyor', r.get_data(as_text=True))

    def test_api_context_still_plain_403(self):
        c, _ = self.make(set())
        self.assertEqual(c.get('/portal-v127/context').status_code, 403)

    def test_portal_access_still_serves_index(self):
        c, _ = self.make({'portal-access'})
        r = c.get('/panel')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('Erişim yetkiniz bulunmuyor', r.get_data(as_text=True))


if __name__ == '__main__':
    unittest.main()
