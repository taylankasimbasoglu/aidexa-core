"""A-23: GET /panel/people-v1/admin/directory-users ve make_directory_users / Keycloak.directory_users.

Veritabani ve Keycloak yok: register() sahte dogrulanmis kimlik fonksiyonlari ve sahte Store ile kurulur.
"""
import importlib.util, sys, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
URL = '/panel/people-v1/admin/directory-users'
ORIGIN = 'https://portal.example.test'
SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'
ACR = 'aidexa-mfa'


class FakeStore:
    def __init__(self, subjects=(), fail=False): self.subjects = list(subjects); self.fail = fail
    def list_people(self):
        if self.fail: raise RuntimeError('db down')
        return [{'subject': s} for s in self.subjects]


def make(roles=('portal-access', 'portal-admin'), listing=None, store=None, auth_age=10, with_directory=True):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}
    kw = {'verified_directory_users': listing} if with_directory else {}
    register(app, store or FakeStore(), lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN, **kw)
    c = app.test_client()
    with c.session_transaction() as s:
        s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


U = lambda i, **k: {'id': i, 'username': 'user' + i, 'firstName': 'Ad' + i, 'lastName': 'Soyad' + i, **k}


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class DirectoryUsersEndpointTests(unittest.TestCase):
    def test_admin_gets_users_and_linked_flag(self):
        c = make(listing=lambda: [U('a'), U('b')], store=FakeStore(['b']))
        r = c.get(URL)
        self.assertEqual(r.status_code, 200)
        items = r.get_json()['items']
        self.assertEqual([(i['id'], i['linked']) for i in items], [('a', False), ('b', True)])
        self.assertEqual(set(items[0]), {'id', 'username', 'firstName', 'lastName', 'linked'})
        self.assertIn('no-store', r.headers['Cache-Control'])

    def test_non_admin_forbidden(self):
        called = []
        c = make(roles=('portal-access',), listing=lambda: called.append(1) or [U('a')])
        self.assertEqual(c.get(URL).status_code, 403)
        self.assertEqual(called, [])

    def test_stale_mfa_forbidden(self):
        c = make(listing=lambda: [U('a')], auth_age=100000)
        self.assertEqual(c.get(URL).status_code, 403)

    def test_no_session_unauthorized(self):
        c = make(listing=lambda: [U('a')])
        with c.session_transaction() as s: s.clear()
        self.assertEqual(c.get(URL).status_code, 401)

    def test_directory_none_is_503_turkish(self):
        for c in (make(with_directory=False), make(listing=None)):
            r = c.get(URL)
            self.assertEqual(r.status_code, 503)
            self.assertEqual(r.get_json(), {'error': 'Yönetim dizini bağlı değil'})

    def test_no_email_or_extra_attributes_in_output(self):
        raw = U('a', email='gizli@example.test', enabled=True, attributes={'tc': '1'}, requiredActions=['X'])
        r = make(listing=lambda: [raw]).get(URL)
        body = r.get_data(as_text=True)
        self.assertNotIn('gizli@example.test', body); self.assertNotIn('email', body)
        self.assertNotIn('attributes', body); self.assertNotIn('requiredActions', body)

    def test_upstream_error_is_502_without_details(self):
        def boom(): raise RuntimeError('https://kc.internal/secret-token-123')
        r = make(listing=boom).get(URL)
        self.assertEqual(r.status_code, 502)
        self.assertNotIn('secret-token', r.get_data(as_text=True))
        self.assertIn('error', r.get_json())

    def test_store_error_is_502_without_details(self):
        r = make(listing=lambda: [U('a')], store=FakeStore(fail=True)).get(URL)
        self.assertEqual(r.status_code, 502)
        self.assertNotIn('db down', r.get_data(as_text=True))

    def test_malformed_entries_skipped(self):
        r = make(listing=lambda: [U('a'), {'id': '../x', 'username': 'bad'}, {'username': 'noid'}, 'str', U('b', firstName=None)]).get(URL)
        items = r.get_json()['items']
        self.assertEqual([i['id'] for i in items], ['a', 'b'])
        self.assertEqual(items[1]['firstName'], '')

    def test_post_not_allowed(self):
        self.assertEqual(make(listing=lambda: []).post(URL).status_code, 405)

    def test_non_callable_callback_rejected(self):
        with self.assertRaises(ValueError): make(listing='x')


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class DirectoryUsersMountTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PORTAL)); self.addCleanup(sys.path.remove, str(PORTAL))
        import people_mount, admin_backend
        self.pm, self.ab = people_mount, admin_backend

    def keycloak(self, pages):
        k = self.ab.Keycloak.__new__(self.ab.Keycloak); k.group = 'G1'; k.paths = []
        def call(path, *a, **kw):
            k.paths.append(path)
            first = int(path.split('first=')[1].split('&')[0])
            return pages[first // 100] if first // 100 < len(pages) else []
        k.call = call
        return k

    def test_none_directory_gives_none(self):
        self.assertIsNone(self.pm.make_directory_users(None))

    def test_delegates_to_directory(self):
        class D:
            def directory_users(self): return [{'id': 'a'}]
        self.assertEqual(self.pm.make_directory_users(D())(), [{'id': 'a'}])

    def test_upstream_error_propagates(self):
        class D:
            def directory_users(self): raise RuntimeError('down')
        with self.assertRaises(RuntimeError): self.pm.make_directory_users(D())()

    def test_keycloak_pagination_and_field_filter(self):
        full = [{'id': 'u%03d' % i, 'username': 'n%d' % i, 'firstName': 'A', 'lastName': 'B', 'email': 'x@y.z'} for i in range(100)]
        last = [{'id': 'z1', 'username': 'zz', 'firstName': 'Z', 'lastName': 'Y', 'email': 'z@y.z', 'enabled': True},
                {'id': 'svc', 'username': 'service-account-x', 'serviceAccountClientId': 'x'},
                {'id': 'fed', 'username': 'fed', 'federationLink': 'ldap'}]
        k = self.keycloak([full, last])
        out = k.directory_users()
        self.assertEqual(len(out), 101)
        self.assertEqual(len(k.paths), 2)
        self.assertTrue(all(p.startswith('/groups/G1/members?') for p in k.paths))
        self.assertTrue(all(set(u) == {'id', 'username', 'firstName', 'lastName'} for u in out))
        self.assertEqual(out[-1], {'id': 'z1', 'username': 'zz', 'firstName': 'Z', 'lastName': 'Y'})

    def test_keycloak_upstream_error(self):
        k = self.ab.Keycloak.__new__(self.ab.Keycloak); k.group = 'G1'
        def boom(p, *a, **kw): raise self.ab.UpstreamError('x')
        k.call = boom
        with self.assertRaises(self.ab.UpstreamError): k.directory_users()


if __name__ == '__main__':
    unittest.main()
