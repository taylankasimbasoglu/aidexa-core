"""Personnel module mount into the portal: feature flag, landing redirect, subject directory deny."""
import contextlib, importlib.util, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests', 'psycopg')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]

ENV = {
    'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa',
    'OIDC_CLIENT_ID': 'aidexa-portal',
    'OIDC_CLIENT_SECRET': 'test-secret-not-real',
    'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula',
    'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/',
    'PORTAL_SECRET_KEY': 'k' * 40,
}

PROBE = r'''
import sys, tempfile, json
import cachelib.file as cf
_orig = cf.FileSystemCache
cf.FileSystemCache = lambda cache_dir, **kw: _orig(tempfile.mkdtemp(), **kw)
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import wsgi_secure
app = wsgi_secure.app
c = app.test_client()
B = 'https://www.aidexacore.org.tr'
with c.session_transaction(base_url=B) as s:
    s['sub'] = 'u1'; s['access_token'] = 't'; s['csrf'] = 'c' * 32
r = c.get('/giris',base_url=B)
root = c.get('/',base_url=B)
people = c.get('/benim-sayfam',base_url=B)
old = c.get('/panel/people-v1/me/home-ui',base_url=B)
print(json.dumps({'mounted': bool(app.extensions.get('aidexa_people_v1')), 'landing': r.headers.get('Location'), 'root': root.headers.get('Location'), 'people_status': people.status_code, 'old': [old.status_code, old.headers.get('Location')]}))
'''


def probe(extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update(ENV); env.update(extra)
    out = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL)], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    if out.returncode != 0:
        raise AssertionError(out.stderr[-1500:])
    return json.loads(out.stdout.strip().splitlines()[-1]), out


class KartAdi(unittest.TestCase):
    """A-278: ekranda görünen ad personel kartından gelir; giriş hesabına dokunulmaz."""
    def setUp(self):
        sys.path.insert(0, str(PORTAL)); self.addCleanup(sys.path.remove, str(PORTAL))
        import people_mount
        self.m = people_mount; self.kart = {'k1': dict(first_name=' Ayşe ', last_name='Yeni  Soyad')}; self.sorgu = 0; self.bozuk = False; self.an = 0.0
        t = self

        class Store:
            @contextlib.contextmanager
            def tx(self):
                t.sorgu += 1
                if t.bozuk: raise OSError('kapalı')
                yield self
            def execute(self, q, p): self.p = t.kart.get(p[0]); return self
            def fetchone(self): return self.p
        self.oku = people_mount.make_kart_adi(Store(), lambda: self.an)

    def test_card_wins_and_refreshes(self):
        self.assertEqual(self.oku('k1'), 'Ayşe Yeni Soyad'); self.oku('k1'); self.assertEqual(self.sorgu, 1)
        self.kart['k1'] = dict(first_name='Ayşe', last_name='Son'); self.an = self.m.AD_SURESI + 1
        self.assertEqual(self.oku('k1'), 'Ayşe Son')
        self.assertIsNone(self.oku('kartsiz'))

    @unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
    def test_portal_uses_card_then_account(self):
        from flask import Flask
        app = Flask('ad')
        with app.app_context():
            o = {'sub': 'k1', 'name': 'Ayşe Eski'}
            self.assertEqual(self.m.gorunen_ad(o), 'Ayşe Eski')  # personel modülü bağlı değil
            app.extensions['aidexa_kart_adi'] = self.oku
            self.assertEqual(self.m.gorunen_ad(o), 'Ayşe Yeni Soyad'); self.assertEqual(o['name'], 'Ayşe Eski')
            self.assertEqual(self.m.gorunen_ad({'sub': 'kartsiz', 'name': 'Hesap Adı'}), 'Hesap Adı')
            self.bozuk = True
            self.assertEqual(self.m.gorunen_ad({'sub': 'k2', 'name': 'Hesap Adı'}), 'Hesap Adı')  # okunamadı: sayfa yine açılır
            n = self.sorgu; self.oku('k2'); self.assertEqual(self.sorgu, n)
            self.assertEqual(self.m.gorunen_ad({}, 'Yönetici'), 'Yönetici')
            import portal_backend
            self.assertEqual(portal_backend.portal_context(dict(o, csrf='c'), {'portal-access'})['name'], 'Ayşe Yeni Soyad')


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class WsgiMountTests(unittest.TestCase):
    def test_not_mounted_without_dsn(self):
        r, _ = probe({})
        self.assertFalse(r['mounted'])
        self.assertEqual(r['landing'], '/panel')
        self.assertEqual(r['people_status'], 404)

    def test_empty_dsn_is_not_mounted(self):
        r, _ = probe({'AIDEXA_PEOPLE_DSN': ''})
        self.assertFalse(r['mounted']); self.assertEqual(r['landing'], '/panel')

    def test_mounted_with_dsn_lands_on_panel(self):  # A-14 (25.12.2026): giris sonrasi /panel
        dsn = 'postgresql://runtime:SECRETPW@127.0.0.1:1/none'
        r, out = probe({'AIDEXA_PEOPLE_DSN': dsn, 'AIDEXA_ADMIN_ACR': 'aidexa-mfa'})
        self.assertTrue(r['mounted'])
        self.assertEqual(r['landing'], '/panel')
        self.assertEqual(r['root'], '/panel')  # aidexacore.org.tr acilinca dogrudan /panel
        self.assertEqual(r['old'], [301, '/benim-sayfam'])
        self.assertNotIn('SECRETPW', out.stdout + out.stderr)

    def test_dsn_without_acr_fails_closed(self):
        with self.assertRaises(AssertionError) as cm:
            probe({'AIDEXA_PEOPLE_DSN': 'postgresql://u:SECRETPW@h/d'})
        self.assertNotIn('SECRETPW', str(cm.exception))


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SubjectExistsTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PORTAL))
        self.addCleanup(sys.path.remove, str(PORTAL))
        import people_mount
        self.pm = people_mount

    def test_denies_without_directory(self):
        self.assertIs(self.pm.make_subject_exists(None)('abc'), False)

    def test_denies_non_true_values(self):
        class D:
            def subject_exists(self, s): return 'yes'
        self.assertIs(self.pm.make_subject_exists(D())('abc'), False)

    def test_exact_true_passes(self):
        class D:
            def subject_exists(self, s): return s == 'abc'
        f = self.pm.make_subject_exists(D())
        self.assertIs(f('abc'), True); self.assertIs(f('abcd'), False)

    def test_upstream_error_never_true(self):
        class D:
            def subject_exists(self, s): raise RuntimeError('down')
        with self.assertRaises(RuntimeError):
            self.pm.make_subject_exists(D())('abc')

    def test_keycloak_lookup(self):
        import admin_backend as ab
        k = ab.Keycloak.__new__(ab.Keycloak); k.group = 'G1'
        calls = []
        def call(path, *a, **kw):
            calls.append(path)
            if path.endswith('/groups'): return [{'id': 'G1'}]
            return {'id': 'u-1'}
        k.call = call
        self.assertTrue(k.subject_exists('u-1'))
        k.call = lambda p, *a, **kw: {'id': 'other'}
        self.assertFalse(k.subject_exists('u-1'))
        k.call = lambda p, *a, **kw: [{'id': 'X'}] if p.endswith('/groups') else {'id': 'u-1'}
        self.assertFalse(k.subject_exists('u-1'))
        k.call = lambda p, *a, **kw: {'id': 'u-1', 'serviceAccountClientId': 'svc'}
        self.assertFalse(k.subject_exists('u-1'))
        self.assertFalse(k.subject_exists('../x'))
        def boom(p, *a, **kw): raise ab.UpstreamError('x')
        k.call = boom
        with self.assertRaises(ab.UpstreamError): k.subject_exists('u-1')
        def notfound(p, *a, **kw):
            from urllib.error import HTTPError
            try: raise HTTPError('u', 404, 'nf', {}, None)
            except HTTPError as e:
                raise ab.UpstreamError('x') from e
        k.call = notfound
        self.assertFalse(k.subject_exists('u-1'))


if __name__ == '__main__':
    unittest.main()
