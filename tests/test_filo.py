"""EXA-144: Araç ve Filo sayfası, giriş ve erişim. Canlı veritabanı ve Keycloak kullanılmaz."""
import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import filo as sayfa  # noqa: E402
import mfa_policy  # noqa: E402
from test_isg_page import MISSING  # noqa: E402

PROBE = r'''
import sys, tempfile, json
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
if sys.argv[4] == '1': app.extensions['aidexa_filo'] = lambda sub, roller, k: sub == 'surucu' or 'access-fleet-management' in roller
def get(roles, path, sub='u1'):
    c = app.test_client()
    if roles is not None:
        now['roles'] = roles
        with c.session_transaction(base_url=B) as s: s.update(sub=sub, access_token='t', name='Deneme', csrf='c')
    r = c.get(path, base_url=B)
    return {'code': r.status_code, 'loc': r.headers.get('Location'), 'type': r.headers.get('Content-Type'), 'govde': r.get_data().decode('utf-8', 'replace'), 'csp': r.headers.get('Content-Security-Policy'), 'cache': r.headers.get('Cache-Control')}
def filo(roles, sub='u1'):
    d = json.loads(get(roles, '/portal-v127/context', sub)['govde']); return next([a['access_granted'], a.get('workspace')] for g in d['catalog'] for a in g['apps'] if a['id'] == 'filo')
P, V, ok, duz = '/filo', '/portal-v127/filo/', ['portal-access', 'access-fleet-management'], ['portal-access']
print(json.dumps({'kilavuz': json.loads(get(ok, '/portal-v127/marka/kilavuz.json')['govde']), 'anon': [get(None, P + x)['loc'] for x in ('', '?telefon=12', '?telefon=12&x=//kotu')], 'tel': [get(None, P + x) for x in ('?telefon=', '?telefon=12')], 'tel_ust': get(None, P + '/bakim?telefon=1')['loc'], 'tel_dosya': [get(None, V + x)['code'] for x in ('ekran.css', 'telefon.js', 'simge-180.png', 'uygulama.webmanifest', 'simge-192.png', 'simge-512.png')], 'tel_post': [app.test_client().post('/panel/people-v1/filo' + y, json={}, base_url=B, headers=h).status_code for y in ('/telefon/kayit', '/islem') for h in ({'Origin': 'https://kotu.example'}, {'Origin': B})], 'ok': [get(ok, P + x) for x in ('', '/arac-kayitlari', '/bakim', '/gider')], 'surucu': get(duz, P, 'surucu'), 'baska': get(duz, P), 'grup': get(duz, '/idari-isler', 'surucu')['code'],
    'menu': [filo(ok), filo(duz, 'surucu'), filo(duz)], 'v_anon': get(None, V + 'temel.js')['code'], 'v_yok': [get(ok, V + x)['code'] for x in ('__init__.py', 'sayfa.html', '../index.html')], 'dosya': {x: [(r := get(ok, V + x))['code'], r['type']] for x in json.loads(sys.argv[3])}, 'diger': get(ok, '/panel')['csp']}))
'''


def calistir(acik):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update({'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa', 'OIDC_CLIENT_ID': 'aidexa-portal', 'OIDC_CLIENT_SECRET': 'test-secret-not-real',
                'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula', 'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/', 'PORTAL_SECRET_KEY': 'k' * 40})
    r = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL), json.dumps(sorted(sayfa.KENDI | sayfa.IK)), '1' if acik else '0'], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    if r.returncode: raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def test_acikken(self):
        o = calistir(True); self.assertEqual(o['anon'], ['/giris/baslat?next=/filo', None, '/giris/baslat?next=/filo'])
        # Telefon formu girişsiz açılır; yalnız iki yazma ucu oturum anahtarı istemez, onlar da başka siteden kabul edilmez (404: bu denemede uç bağlı değil).
        for r in o['tel']: self.assertEqual((r['code'], r['govde']), (200, sayfa.TELEFON)); self.assertIn("script-src 'self'", r['csp']); self.assertIn("manifest-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['tel_ust'], o['tel_dosya'], o['tel_post']), ('/giris/baslat?next=/filo', [200] * 6, [403, 404, 403, 403]))
        for r in (*o['ok'], o['surucu']): self.assertEqual((r['code'], r['govde']), (200, sayfa.SAYFA)); self.assertIn("script-src 'self'; style-src 'self'", r['csp']); self.assertIn("manifest-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['baska']['code'], o['grup'], o['v_anon'], o['v_yok']), (403, 200, 401, [404] * 3)); self.assertNotIn('filo/temel.js', o['baska']['govde']); self.assertNotIn('manifest-src', o['diger'])
        self.assertEqual([(a, (w or {}).get('sections')) for a, w in o['menu']], [(True, []), (True, []), (False, None)])
        self.assertEqual(o['kilavuz']['/filo'], sayfa.KILAVUZ)
        for ad, (kod, tur) in o['dosya'].items(): self.assertEqual(kod, 200, ad); self.assertTrue(tur.startswith({'js': 'text/javascript', 'css': 'text/css', 'png': 'image/png', 'svg': 'image/svg+xml', 'webmanifest': 'application/manifest+json'}[ad.rsplit('.', 1)[1]]), (ad, tur))

    def test_kapaliyken_eski_sayfa(self):
        o = calistir(False); self.assertNotIn('/filo', o['kilavuz']); eski = (PORTAL / 'index.html').read_text(encoding='utf-8'); self.assertEqual(o['anon'], ['/giris'] * 3)
        for r in o['ok']: self.assertEqual((r['code'], r['govde']), (200, eski))
        self.assertEqual((o['surucu']['code'], o['menu'][1][0], {k for k, _ in o['dosya'].values()}), (403, False, {404})); self.assertTrue(o['menu'][0][1]['sections'])


class Kaynak(unittest.TestCase):
    def test_giris_donusu(self):
        for y in ('/filo', '/filo?telefon=', '/filo?telefon=12'): self.assertEqual((mfa_policy.safe_admin_next(y), mfa_policy.filo_donus(y)), (y, y))
        for y in ('/filo/', '/filo?telefon=1&a=b', '/filo?telefon=x', '//filo', '/filo\n', '/filo?telefon=٣', None): self.assertIsNone(mfa_policy.safe_admin_next(y)); self.assertEqual(mfa_policy.filo_donus(y), '/filo')

    def test_sayfa_ve_betikler(self):
        for yol in re.findall(r'(?:src|href)="([^"]+)"', sayfa.SAYFA + sayfa.TELEFON):
            if yol.startswith(sayfa.VARLIK): self.assertIsNotNone(sayfa.klasor(yol[len(sayfa.VARLIK):]), yol)
            else: self.assertTrue(yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        # Telefon formu ana ekrandan uygulama gibi açılır (FLO-K30): tanım ve simgeleri girişsiz telefona da verilir.
        m = json.loads((sayfa.KOK / 'uygulama.webmanifest').read_text(encoding='utf-8')); simgeler = {i['src'].rsplit('/', 1)[1] for i in m['icons']}; self.assertEqual((m['start_url'], m['display'], {i['sizes'] for i in m['icons']}), ('/filo?telefon=', 'standalone', {'192x192', '512x512'}))
        self.assertEqual({y[len(sayfa.VARLIK):] for y in re.findall(r'(?:src|href)="([^"]+)"', sayfa.TELEFON) if y.startswith(sayfa.VARLIK)} | simgeler, sayfa.GIRISSIZ)
        for d in (sayfa.SAYFA, sayfa.TELEFON): self.assertIn('<link rel="manifest" href="/portal-v127/filo/uygulama.webmanifest"', d); self.assertIn('<meta name="apple-mobile-web-app-title" content="%s">' % m['short_name'], d)
        self.assertNotRegex(sayfa.SAYFA + sayfa.TELEFON, r'<style|style="|<script(?![^>]*src=)|\son\w+=')
        for f in sayfa.KOK.glob('*.js'):
            if f.name == 'qrcode.js': continue
            k = f.read_text(encoding='utf-8').replace('` style="${stn[j]}"`', '')  # Excel sütun biçimi, sayfa stili değil
            for y in ('style="', 'eval(', 'localStorage', 'claude.ai', 'Deniz Örnek', 'onclick='): self.assertNotIn(y, k, (f.name, y))
            if f.name not in ('temel.js', 'telefon.js'): self.assertNotIn('fetch(', k, f.name)
        self.assertEqual(simgeler - sayfa.KENDI, set())
        self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', (sayfa.KOK / 'ekran.css').read_text(encoding='utf-8')) if float(x) < 12])
        self.assertIn('COPY --chmod=755 portal/filo/ /app/filo/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))


if __name__ == '__main__': unittest.main()
