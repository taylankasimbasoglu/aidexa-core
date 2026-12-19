"""DS-07 / EXA-64 (ce5263b9): Tasarim Yonetimi menu ogesi yalniz tema anahtari aciksa gorunur; bayrak kapaliyken uc kayitli degildir."""
import importlib.util, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
NEEDED = ('flask', 'flask_session', 'authlib', 'cachelib', 'requests', 'psycopg')
MISSING = [m for m in NEEDED if importlib.util.find_spec(m) is None]
DSN = 'postgresql://runtime:SECRETPW@127.0.0.1:1/none'
ACR = {'AIDEXA_ADMIN_ACR': 'aidexa-mfa'}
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
print(json.dumps({'mounted': bool(app.extensions.get('aidexa_people_v1')), 'theme': bool(app.extensions.get('aidexa_people_theme'))}))
'''


def probe(extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update(ENV); env.update(extra)
    out = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL)], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    if out.returncode != 0:
        raise AssertionError(out.stderr[-1500:])
    return json.loads(out.stdout.strip().splitlines()[-1])


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class ThemeMenuFlagTests(unittest.TestCase):
    def test_theme_flag_off_registers_nothing(self):
        r = probe({'AIDEXA_PEOPLE_DSN': DSN, **ACR})
        self.assertTrue(r['mounted'])
        self.assertFalse(r['theme'])

    def test_theme_flag_on_sets_menu_flag(self):
        r = probe({'AIDEXA_PEOPLE_DSN': DSN, 'AIDEXA_THEME_ENABLED': '1', **ACR})
        self.assertTrue(r['theme'])

    def test_menu_item_is_gated_on_theme_flag_and_admin(self):
        js = (PORTAL / 'portal.js').read_text(encoding='utf-8')
        line = next(l for l in js.splitlines() if "data-go=\"/tasarim-yonetimi\"" in l)
        self.assertIn('if(adminSettings&&context.theme_available===true)', line)
        backend = (PORTAL / 'portal_backend.py').read_text(encoding='utf-8')
        self.assertIn("data['theme_available']=bool(app.extensions.get('aidexa_people_theme'))", backend)
