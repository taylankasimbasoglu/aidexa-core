"""EXA-130: Giyim Performans kuralları, sayfası ve yetkisi. Canlı veritabanı ve Keycloak kullanılmaz."""
import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import giyim_performans as sayfa  # noqa: E402
from aidexa_people import giyim_performans as gp  # noqa: E402
from aidexa_people.domain import Forbidden, Invalid  # noqa: E402
from aidexa_people.yetki_kapi import Karar  # noqa: E402
from test_isg_page import MISSING  # noqa: E402

ROL = {'portal-access', 'access-clothing-performance'}
APP = 'app/clothing-performance/'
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
def get(roles, path):
    c = app.test_client()
    if roles is not None:
        now['roles'] = roles
        with c.session_transaction(base_url=B) as s: s.update(sub='u1', access_token='t', name='Deneme', csrf='c')
    r = c.get(path, base_url=B)
    return {'code': r.status_code, 'loc': r.headers.get('Location'), 'type': r.headers.get('Content-Type'), 'govde': r.get_data().decode('utf-8', 'replace'), 'csp': r.headers.get('Content-Security-Policy'), 'cache': r.headers.get('Cache-Control')}
P, V, ok = '/giyim-performans', '/portal-v127/giyim-performans/', ['portal-access', 'access-clothing-performance']
baska = ['portal-access', 'access-occupational-safety']
out = {'anon': get(None, P), 'baska': get(baska, P), 'alt_baska': get(baska, P + '/hedefler'), 'ok': get(ok, P), 'yok': get(ok, P + '/tatiller'), 'isg': get(baska, '/idari-isler/isg'),
       'alt': [get(ok, P + '/' + x) for x in ('hedefler', 'gerceklesme', 'performans')], 'v_anon': get(None, V + 'ana.js'), 'v_baska': get(baska, V + 'ana.js'), 'v_yok': [get(ok, V + x)['code'] for x in ('__init__.py', 'sayfa.html', '../index.html', 'management.js')],
       'dosya': {x: [(r := get(ok, V + x))['code'], r['type']] for x in json.loads(sys.argv[3])}}
print(json.dumps(out))
'''


def calistir(acik):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update({'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa', 'OIDC_CLIENT_ID': 'aidexa-portal', 'OIDC_CLIENT_SECRET': 'test-secret-not-real',
                'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula', 'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/', 'PORTAL_SECRET_KEY': 'k' * 40, **({sayfa.ANAHTAR: '1'} if acik else {})})
    r = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL), json.dumps(sorted(sayfa.KENDI | sayfa.IK | sayfa.ORTAK | {sayfa.LOGO}))], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    if r.returncode: raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def test_acikken_giris_yetki_ve_dosyalar(self):
        o = calistir(True)
        self.assertEqual((o['anon']['code'], o['anon']['loc']), (302, '/giris')); self.assertEqual((o['v_anon']['code'], o['v_baska']['code']), (401, 403))
        for k in ('baska', 'alt_baska'): self.assertEqual(o[k]['code'], 403); self.assertNotIn('giyim-performans/ana.js', o[k]['govde'])
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, sayfa.SAYFA)); self.assertIn("script-src 'self'; style-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['yok']['code'], set(o['v_yok'])), (404, {404})); self.assertEqual(o['isg']['code'], 200)
        for ad, (kod, tur) in o['dosya'].items(): self.assertEqual(kod, 200, ad); self.assertTrue(tur.startswith({'js': 'text/javascript', 'css': 'text/css', 'svg': 'image/svg+xml', 'png': 'image/png'}[ad.rsplit('.', 1)[1]]), (ad, tur))

    def test_anahtar_yokken_eski_sayfa_surer(self):
        o = calistir(False); eski = (PORTAL / 'index.html').read_text(encoding='utf-8')
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, eski))
        self.assertEqual({k for k, _ in o['dosya'].values()}, {404})


class Kaynak(unittest.TestCase):
    def test_sayfa_yalniz_izinli_yerel_dosyalari_yukler(self):
        for yol in re.findall(r'(?:src|href)="([^"]+)"', sayfa.SAYFA):
            if yol.startswith(sayfa.VARLIK): self.assertIsNotNone(sayfa.klasor(yol[len(sayfa.VARLIK):]), yol)
            else: self.assertTrue(yol == '/bildirim' or yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        self.assertNotRegex(sayfa.SAYFA, r'<style|style="|<script(?![^>]*src=)')
        self.assertIn('COPY --chmod=755 portal/giyim_performans/ /app/giyim_performans/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))

    def test_betik_ve_stil_kurallari(self):
        for f in sorted((PORTAL / 'giyim_performans').glob('*.js')):
            k = f.read_text(encoding='utf-8')
            for yasak in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'http://', 'https://'): self.assertNotIn(yasak, k.replace('http://www.w3.org/2000/svg', ''), (f.name, yasak))
            if f.name != 'temel.js': self.assertNotIn('fetch(', k, f.name)
        css = (PORTAL / 'giyim_performans/ekran.css').read_text(encoding='utf-8')
        self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', css) if float(x) < 12])


class Kurallar(unittest.TestCase):
    def test_hafta_kodu(self):
        for g in ('2027-01-01', '2027-01-04', '2027-05-31', '2027-09-01'): self.assertEqual(gp.hafta_kodu(g).isoformat(), g)
        # 1 Ağustos 2027 Pazar: yalnız Pazar olan parça hafta değildir
        for g in ('2027-01-05', '2027-01-03', '2027-08-01', '2027-02-30', '20270104', None): self.assertRaises(Invalid, gp.hafta_kodu, g)

    def test_tatil_ve_ayar_dogrulama(self):
        L = gp.tatiller([{'t': '2027-08-30', 'ad': ' Zafer ', 'yarim': False}, {'t': '2027-01-01', 'ad': 'Yılbaşı', 'yarim': False}], 2027, True)
        self.assertEqual([(x['t'], x['ad']) for x in L], [('2027-01-01', 'Yılbaşı'), ('2027-08-30', 'Zafer')])
        for k in ([{'t': '2028-01-01', 'ad': 'x'}], [{'t': '2027-01-01', 'ad': ''}], [{'t': '2027-01-01', 'ad': 'x' * 81}], [{'t': '2027-01-01', 'ad': 'x', 'yarim': True}], [{'t': '2027-01-01', 'ad': 'x'}] * 101, None):
            self.assertRaises(Invalid, gp.tatiller, k, 2027, False)
        a = {'hedef': 9, 'arefe': True, 'ramazan': '2028-02-26', 'kurban': '2028-05-05'}; self.assertEqual(gp.ayar(a, 2028)['hedef'], 9)
        for d in ({'hedef': 0}, {'hedef': 9.0}, {'hedef': True}, {'arefe': 1}, {'ramazan': '2027-03-09'}): self.assertRaises(Invalid, gp.ayar, {**a, **d}, 2028)

    def test_renkler(self):
        self.assertEqual(gp.renkler({'hedef': '#6d28d9', 'verilen': '#c2410c'}), {'hedef': '#6d28d9', 'verilen': '#c2410c'})
        for d in ({'hedef': '#c2410c', 'verilen': '#c2410c'}, {'hedef': '#ffffff', 'verilen': '#c2410c'}, {'hedef': None, 'verilen': '#c2410c'}): self.assertRaises(Invalid, gp.renkler, d)
        ekran = (PORTAL / 'giyim_performans/ekranlar.js').read_text(encoding='utf-8')
        self.assertEqual(tuple(re.findall(r"'(#[0-9a-f]{6})': '", ekran.split('RENK = {')[1].split('}')[0])), gp.RENKLER)

    def test_yazma_yetkisi(self):
        Y = gp.GiyimPerformans._yazar
        Y(ROL, None); Y(ROL | {'portal-admin'}, None); Y(ROL, Karar('u', [({APP + 'hedefler': 2}, None, 'tam')]))
        for roller, k in (({'portal-access'}, None), (ROL, Karar('u', [({APP + 'hedefler': 1}, None, 'tam')])), (ROL, Karar('u', [({APP + 'hedefler': 2}, None, 'salt')])), (ROL, Karar('u', [({APP + 'hedefler': 2}, None, 'tanitim')])),
                          (ROL, Karar('u', [({'ik/ik-paneli': 3}, None, 'tam')])), (ROL, Karar('u', [({APP + 'hedefler': 2}, frozenset({'x'}), 'tam')]))): self.assertRaises(Forbidden, Y, roller, k)


if __name__ == '__main__':
    unittest.main()
