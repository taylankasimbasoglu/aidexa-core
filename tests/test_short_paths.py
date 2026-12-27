"""A-69 / EXA-66: kisa Turkce sayfa adresleri, 301 yonlendirmeler ve guvenlik kapsamasi. Canli DB/Keycloak kullanilmaz."""
import importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'; STATIC = ROOT / 'aidexa_people' / 'static'
MISSING = [m for m in ('flask', 'flask_session', 'authlib', 'cachelib', 'requests', 'psycopg') if importlib.util.find_spec(m) is None]
P = '/panel/people-v1'
# Onayli tablo (18.12.2026); kaynaktan turetilmez, bilerek elle yazilidir.
MOVED = {P + '/me/home-ui': '/benim-sayfam', P + '/me/leave-ui': '/benim-sayfam/izinlerim', P + '/me/development-ui': '/benim-sayfam/gelisimim',
         P + '/me/support-ui': '/benim-sayfam/destek', P + '/me/feedback-ui': '/benim-sayfam/geri-bildirim', P + '/me/releases-ui': '/yenilikler',
         P + '/admin/training-ui': '/personel/egitim', P + '/admin/development-ui': '/personel/gelisim',
         P + '/admin/support-ui': '/personel/destek', P + '/admin/feedback-ui': '/personel/geri-bildirim', P + '/admin/content-ui': '/personel/icerik',
         P + '/admin/city-ui': '/personel/sehir', P + '/admin/calendar-ui': '/personel/takvim', P + '/admin/retention-ui': '/personel/saklama',
         P + '/admin/releases-ui': '/yenilikler/yonetim'}

# A-69 ek 2 (19.12.2026) onayli ana modul ozet adresleri: eski uzun adres -> yeni; bilerek elle yazilidir.
GROUPS = {'/kuresel-arastirma-ve-kaynak-gelistirme': '/kuresel-arastirma', '/proje-ve-kurumsal-gelisim': '/proje-gelisim', '/sosyal-yardim-hizmetleri': '/sosyal-yardim',
          '/giyim-yardimi-ve-magaza-operasyonlari': '/giyim-yardimi', '/kurumsal-uyum-kalite-ve-denetim': '/uyum-kalite', '/kurumsal-bilgi-belge-ve-arsiv-yonetimi': '/belge-arsiv',
          '/idari-isler-ve-kurumsal-varlik-yonetimi': '/idari-isler', '/afet-acil-durum-ve-saglik-operasyonlari': '/afet-acil-durum',
          '/egitim-ve-kurumsal-yetkinlik-gelistirme': '/egitim', '/mali-isler-bagis-ve-finansal-kontrol': '/mali-isler'}

# EXA-118 (kullanici karari 23.12.2026): tek uygulamali ana moduller; ozet adresi uygulamanin mevcut adresidir, yeni adres veya Nginx satiri yok.
SINGLE = {'/isg-yonetimi': '/isg', '/belge-kocan-yonetimi': '/belge-kocan', '/arsiv-yonetimi': '/arsiv'}

PROBE = r'''
import sys, tempfile, json
import cachelib.file as cf
_orig = cf.FileSystemCache
cf.FileSystemCache = lambda cache_dir, **kw: _orig(tempfile.mkdtemp(), **kw)
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import wsgi_secure, portal_backend
app = wsgi_secure.app
B = 'https://www.aidexacore.org.tr'
out = {'groups': [g['id'] for g in portal_backend.CATALOG], 'r': {}}
for path in json.loads(sys.argv[3]) + ['/' + g for g in out['groups']] + ['/panel/' + g for g in out['groups']] + ['/' + g['path'] for g in portal_backend.CATALOG]:
    r = app.test_client().get(path, base_url=B)
    out['r'][path] = [r.status_code, r.headers.get('Location'), r.headers.get('Cache-Control'), r.headers.get('X-Content-Type-Options'), r.headers.get('Content-Security-Policy')]
print(json.dumps(out))
'''


def probe(paths, **ek):
    env = {k: v for k, v in os.environ.items() if not k.startswith('AIDEXA_')}
    env.update({'OIDC_ISSUER': 'https://www.aidexacore.org.tr/auth/realms/aidexa', 'OIDC_CLIENT_ID': 'aidexa-portal', 'OIDC_CLIENT_SECRET': 'test-secret-not-real',
                'OIDC_REDIRECT_URI': 'https://www.aidexacore.org.tr/giris/dogrula', 'OIDC_POST_LOGOUT_REDIRECT_URI': 'https://www.aidexacore.org.tr/',
                'PORTAL_SECRET_KEY': 'k' * 40, 'AIDEXA_PEOPLE_DSN': 'postgresql://u:p@127.0.0.1:1/none', 'AIDEXA_ADMIN_ACR': 'aidexa-mfa', **ek})
    r = subprocess.run([sys.executable, '-I', '-c', PROBE, str(ROOT), str(PORTAL), json.dumps(paths)], env=env, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    if r.returncode: raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])

CATALOG = json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8'))
APPS = [a for g in CATALOG for a in g['apps']]
SECTIONS = ['/%s/%s' % (a['id'], s['path']) for a in APPS for s in a['workspace']['sections']]


def short(title):
    """A-69 eki kurali: kucuk harf, Turkce karaktersiz, kelimeler tireli."""
    text = title.replace('İ', 'i').replace('I', 'ı').lower().translate(str.maketrans('çğıöşüâîû', 'cgiosuaiu'))
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class FullPortalTests(unittest.TestCase):
    """Gercek wsgi_secure uygulamasi: oturumsuz istekler."""
    @classmethod
    def setUpClass(cls):
        cls.out = probe(list(MOVED) + sorted(set(MOVED.values())) + ['/benim-sayfam/kartim', '/bildirim', '/personel/yok', '/benim-sayfam/yok', P + '/me'] + SECTIONS + ['/isg/yok', '/isg/risk-degerlendirme/yok', '/proje-studyosu/%C3%96neriler'])

    def test_old_addresses_redirect_permanently_without_store(self):
        self.assertEqual({'/' + g for g in self.out['groups']}, set(GROUPS) | set(SINGLE))
        for old, new in {**MOVED, **GROUPS, **{'/panel' + o: n for o, n in GROUPS.items()}}.items():
            code, loc, cache = self.out['r'][old][:3]
            self.assertEqual((code, loc), (301, new), old)
            self.assertIn('no-store', cache, old)

    def test_new_pages_require_login_and_carry_security_headers(self):
        for path in sorted(set(MOVED.values())) + ['/benim-sayfam/kartim', '/bildirim'] + sorted(GROUPS.values()) + SECTIONS:
            code, loc, cache, nosniff, csp = self.out['r'][path]
            self.assertEqual((code, loc), (302, '/giris'), path)
            self.assertIn('no-store', cache, path); self.assertEqual(nosniff, 'nosniff', path); self.assertTrue(csp, path)

    def test_unknown_subpages_are_404_and_api_is_unchanged(self):
        self.assertEqual(self.out['r']['/personel/yok'][0], 404); self.assertEqual(self.out['r']['/benim-sayfam/yok'][0], 404)
        self.assertEqual(self.out['r'][P + '/me'][0], 401)
        for path in ('/isg/yok', '/isg/risk-degerlendirme/yok', '/proje-studyosu/%C3%96neriler'):
            self.assertEqual(self.out['r'][path][0], 404, path)


ANA_PROBE = PROBE[:PROBE.index("out = {'groups'")] + r'''
import security
security.Identity.claims = lambda self, token, sub: {'sub': sub, 'realm_access': {'roles': ['portal-access']}}
out = {}
for path in ('/panel', '/panel?a=1', '/Anasayfa', '/anasayfa?a=1'):
    for kim in ('anon', 'uye'):
        c = app.test_client()
        if kim == 'uye':
            with c.session_transaction(base_url=B) as s: s.update(sub='u1', access_token='t', name='Deneme', csrf='c')
        r = c.get(path, base_url=B); out[kim + path] = [r.status_code, r.headers.get('Location'), 'id="nav"' in r.text]
print(json.dumps(out))
'''


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class AnasayfaTests(unittest.TestCase):
    """KAR-051: /Anasayfa her zaman acilir; /panel yalniz AIDEXA_ANASAYFA_ACIK=1 iken oraya yonlenir."""
    def al(self, **ek):
        global PROBE
        eski, PROBE = PROBE, ANA_PROBE
        try: return probe([], **ek)
        finally: PROBE = eski

    def test_switch_off_keeps_panel(self):
        o = self.al()
        self.assertEqual(o['uye/panel'], [200, None, True]); self.assertEqual(o['uye/Anasayfa'], [200, None, True])
        self.assertEqual(o['uye/anasayfa?a=1'][:2], [302, '/Anasayfa?a=1'])
        for y in ('/panel', '/Anasayfa'): self.assertEqual(o['anon' + y][:2], [302, '/giris'], y)

    def test_switch_on_moves_panel(self):
        o = self.al(AIDEXA_ANASAYFA_ACIK='1')
        self.assertEqual(o['uye/panel'][:2], [302, '/Anasayfa']); self.assertEqual(o['uye/panel?a=1'][:2], [302, '/Anasayfa?a=1'])
        self.assertEqual(o['uye/Anasayfa'], [200, None, True]); self.assertEqual((o['anon/panel'][:2], o['anon/Anasayfa'][:2]), ([302, '/Anasayfa'], [302, '/giris']))  # oturumsuz kisi yeni adresten girise gider


class SourceTests(unittest.TestCase):
    def test_client_code_has_no_old_page_addresses(self):
        old = re.compile(r'/(?:me|admin)/(?:[a-z]+-)?ui\b|/panel/(?!people-v1)')
        for f in [PORTAL / 'portal.js', *STATIC.glob('*.js'), *STATIC.glob('*.html')]:
            self.assertEqual(old.findall(f.read_text(encoding='utf-8')), [], f.name)

    def test_anasayfa_nginx_addition_is_separate(self):
        conf = (ROOT / 'deploy/nginx/aidexa-portal-anasayfa.conf').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^location = (\S+) \{$', conf, re.M), ['/Anasayfa', '/anasayfa'])

    def test_nginx_addition_covers_every_new_page(self):
        # Nginx yalniz tanimli adresleri gecirir: eksik satir canlida 404 demektir.
        conf = (ROOT / 'deploy/nginx/aidexa-portal-kisa-adresler.conf').read_text(encoding='utf-8')
        groups = {'/' + g['id'] for g in json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8')) if not g.get('single')}
        got = re.findall(r'^location = (\S+) \{$', conf, re.M)
        # EXA-121: /personel ve /panel/personel portalda kalktı (404); Nginx satırları onaylı bir Nginx değişikliğiyle silinir.
        self.assertEqual(sorted(got), sorted(set(MOVED.values()) | groups | {'/benim-sayfam/kartim', '/bildirim', '/personel', '/panel/personel', '/organizasyon-yonetimi', '/kaynak-yonetimi', '/kurumsal-bilgi-yonetimi'}))

    def test_module_addresses_match_the_decision_and_nginx(self):
        self.assertEqual({'/' + g['id']: '/' + g['path'] for g in CATALOG if not g.get('single')}, GROUPS)
        self.assertEqual({'/' + g['id']: '/' + g['path'] for g in CATALOG if g.get('single')}, SINGLE)
        for g in CATALOG:
            if g.get('single'): self.assertEqual([a['id'] for a in g['apps']], [g['path']])
        self.assertEqual({a['id']: a['path'] for a in APPS if 'path' in a}, {'giyim-yardimi': 'giyim-yardimi/beden-olculeri'})
        conf = (ROOT / 'deploy/nginx/aidexa-portal-modul-adresleri.conf').read_text(encoding='utf-8')
        # /giyim-yardimi canlida uygulama adresi olarak zaten tanimli (aidexa-portal.conf); ikinci tanim nginx -t hatasidir.
        self.assertEqual(sorted(re.findall(r'^location = (\S+) \{$', conf, re.M)), sorted(set(GROUPS.values()) - {'/giyim-yardimi'}))

    def test_section_paths_follow_the_approved_rule(self):
        # EXA-74 (kullanici karari 23.12.2026, T-26): Belge Kocan 3 alt menu yerine prototipin 8 ana grubu -> 87+5=92.
        self.assertEqual(len(SECTIONS), 92); self.assertEqual(len(set(SECTIONS)), 92)
        for a in APPS:
            for s in a['workspace']['sections']:
                self.assertEqual(s['path'], short(s['title']), a['id']); self.assertRegex(s['path'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
        # Kullanicinin karar metnindeki ornekler.
        self.assertLessEqual({'/proje-studyosu/oneriler', '/proje-studyosu/projeler', '/proje-studyosu/sablonlar'}, set(SECTIONS))

    def test_nginx_section_addition_matches_catalog(self):
        conf = (ROOT / 'deploy/nginx/aidexa-portal-alt-menu.conf').read_text(encoding='utf-8')
        rules = re.findall(r'^location ~ (\S+) \{$', conf, re.M)
        self.assertEqual(len(rules), len(APPS)); self.assertEqual(conf.count('location '), len(APPS))
        for path in SECTIONS: self.assertEqual(sum(bool(re.search(r, path)) for r in rules), 1, path)
        for path in ('/isg', '/isg/', '/isg/yok', '/isg/kontroller/x', '/x/isg/kontroller', '/panel/people-v1/me'):
            self.assertFalse(any(re.search(r, path) for r in rules), path)
        listed = sum(len(re.search(r'\(\?:(.*)\)', r).group(1).split('|')) for r in rules)
        self.assertEqual(listed, len(SECTIONS))

    def test_address_table_lists_every_section(self):
        table = (ROOT / 'docs/design-system/alt-menu-adresleri.md').read_text(encoding='utf-8')
        want = ['| %s | %s | `/%s#s%d` | `/%s/%s` |' % (a['short'], s['title'], a['id'], i, a['id'], s['path']) for a in APPS for i, s in enumerate(a['workspace']['sections'])]
        self.assertEqual([l for l in table.splitlines() if '#s' in l and l.startswith('| ')], want)

    def test_names_do_not_collide_with_modules_or_apps(self):
        catalog = json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8'))
        ids = [g['id'] for g in catalog] + [g['path'] for g in catalog if not g.get('single')] + [a['id'] for g in catalog for a in g['apps'] if 'path' not in a]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse(set(ids) & {'panel', 'giris', 'cikis', 'admin', 'auth', 'bildirim', 'personel', 'yenilikler', 'benim-sayfam'})


if __name__ == '__main__':
    unittest.main()
