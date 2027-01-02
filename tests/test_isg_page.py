"""EXA-117: /idari-isler/isg girisi, yetkisi, guvenlik kurali ve Nginx eki. Canli DB/Keycloak kullanilmaz."""
import hashlib, importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
MISSING = [m for m in ('flask', 'flask_session', 'authlib', 'cachelib', 'requests') if importlib.util.find_spec(m) is None]
URL = '/idari-isler/isg'
SHA = '0ed574043fa269c30878d25fb139a0b482dae7674bec9c23926ad41de531c562'  # onayli dosya (23.12.2026); İSG-K11: kisi ve birim İK'dan, kayitlar saklanir (kullanici onayi 30.12.2026); A-286: bugun izinli sorumlu ve vekili (kullanici onayi 30.12.2026); KAR-056: ayarlar satirinin simgesi ve adi (kullanici onayi 01.01.2027); KAR-066: yardim ve muayene kutusu kutuphane simgesi (kullanici onayi 01.01.2027); KAR-069: menu renkleri ortak degiskenden (kullanici onayi 02.01.2027)
sys.path.insert(0, str(PORTAL))
import isg_modulu  # noqa: E402

PROBE = r'''
import sys, tempfile, json, hashlib
import cachelib.file as cf
_orig = cf.FileSystemCache
cf.FileSystemCache = lambda cache_dir, **kw: _orig(tempfile.mkdtemp(), **kw)
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import security
now = {}
security.Identity.claims = lambda self, token, sub: {'sub': sub, 'realm_access': {'roles': now['roles']}}
import wsgi_secure
app = wsgi_secure.app
B = 'https://www.aidexacore.org.tr'
def get(roles, path):
    c = app.test_client()
    if roles is not None:
        now['roles'] = roles
        with c.session_transaction(base_url=B) as s: s.update(sub='u1', access_token='t', name='Deneme', csrf='c')
    r = c.get(path, base_url=B)
    return {'code': r.status_code, 'loc': r.headers.get('Location'), 'type': r.headers.get('Content-Type'), 'sha': hashlib.sha256(r.data).hexdigest(), 'h': dict(r.headers)}
P = '/idari-isler/isg'
ok = ['portal-access', 'access-occupational-safety']
print(json.dumps({'anon': get(None, P), 'noportal': get(['access-occupational-safety'], P), 'other': get(['portal-access', 'access-serial-document-control'], P),
                  'kayit': get(ok, '/portal-v127/marka/isg-kayit.js'), 'ok': get(ok, P), 'panel': get(ok, '/panel'), 'sub': get(ok, P + '/yok')}))
'''


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class IsgPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
        env.update({'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa', 'OIDC_CLIENT_ID': 'aidexa-portal', 'OIDC_CLIENT_SECRET': 'test-secret-not-real',
                    'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula', 'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/', 'PORTAL_SECRET_KEY': 'k' * 40})
        r = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL)], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
        if r.returncode: raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_login_and_isg_permission_are_required(self):
        self.assertEqual((self.out['anon']['code'], self.out['anon']['loc']), (302, '/giris'))
        for who in ('noportal', 'other'):
            self.assertEqual(self.out[who]['code'], 403, who); self.assertNotEqual(self.out[who]['sha'], SHA, who)
        self.assertEqual(self.out['sub']['code'], 404)

    def test_approved_file_is_served_with_only_the_fixed_logo_added(self):
        # KAR-051: onayli dosya depoda degismez; sunulurken basliga yalniz ortak logo dosyalari ve kayit bagi (İSG-K11) eklenir.
        self.assertEqual(hashlib.sha256(isg_modulu.HTML).hexdigest(), SHA)
        self.assertEqual(isg_modulu.SAYFA.replace(isg_modulu.MARKA, b''), isg_modulu.HTML)
        self.assertEqual((self.out['ok']['code'], self.out['ok']['sha']), (200, hashlib.sha256(isg_modulu.SAYFA).hexdigest()))
        self.assertIn(b'<script src="/portal-v127/marka/isg-kayit.js"></script>', isg_modulu.MARKA)
        self.assertEqual((self.out['kayit']['code'], self.out['kayit']['sha']), (200, hashlib.sha256((PORTAL / 'marka/isg-kayit.js').read_bytes()).hexdigest()))
        self.assertTrue(self.out['ok']['type'].startswith('text/html'))

    def test_only_this_page_gets_its_own_policy(self):
        h = self.out['ok']['h']; csp = dict(d.strip().split(' ', 1) for d in h['Content-Security-Policy'].split(';'))
        self.assertRegex(csp['script-src'], r"^'self' 'sha256-[A-Za-z0-9+/]{43}='$")
        self.assertEqual((csp['style-src'], csp['connect-src'], csp['form-action'], csp['frame-ancestors']), ("'self' 'unsafe-inline'", "'self'", "'none'", "'none'"))
        self.assertIn('no-store', h['Cache-Control']); self.assertEqual((h['X-Frame-Options'], h['X-Content-Type-Options']), ('DENY', 'nosniff'))
        for who in ('panel', 'anon', 'other'):
            self.assertIn("script-src 'self'; style-src 'self'", self.out[who]['h']['Content-Security-Policy'], who)


class SourceTests(unittest.TestCase):
    def test_file_nginx_and_image(self):
        self.assertEqual(hashlib.sha256((PORTAL / 'isg_modulu/index.html').read_bytes()).hexdigest(), SHA)
        conf = (ROOT / 'deploy/nginx/aidexa-portal-isg.conf').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^location (.+) \{$', conf, re.M), ['= ' + URL])
        self.assertIn('COPY --chmod=755 portal/isg_modulu/ /app/isg_modulu/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
