"""EXA-74 · Belge Koçan Yönetimi canlı modülü (Aşama 1, arayüz): adresler, yetki, kapalı anahtar, CSP ve Nginx eki.

Kararlar: T-26 (portal içinde, /belge-kocan/<ekran>, demo veri canlıya aktarılmaz: anahtar kapalıyken 404),
K-94 (tuvaldeki prototip birebir, tam sayfa), KAR-034.
"""
import json
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import belge_kocan_fixture as fx  # noqa: E402

import belge_kocan  # noqa: E402

ROOT = fx.ROOT
ADRESLER = json.loads((ROOT / 'portal/belge_kocan/adresler.json').read_text(encoding='utf-8'))
CATALOG = json.loads((ROOT / 'portal/catalog.json').read_text(encoding='utf-8'))
APP = next(a for g in CATALOG for a in g['apps'] if a['id'] == 'belge-kocan')


class BelgeKocanTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop('AIDEXA_BELGE_KOCAN_ACIK', None)

    def get(self, app, path):
        return app.test_client().get(path, headers={'Host': 'portal.test'})

    def test_address_table_covers_all_66_screens_once(self):
        files = {p.name[:-len('.dc.html')] for p in (ROOT / 'portal/belge_kocan/ekranlar').glob('*.dc.html')}
        self.assertEqual(len(ADRESLER), 66)
        self.assertEqual({e['dosya'] for e in ADRESLER}, files)
        self.assertEqual(len({e['adres'] for e in ADRESLER}), 66)
        for e in ADRESLER:
            self.assertRegex(e['adres'], r'^[a-z0-9]+(-[a-z0-9]+)*$')

    def test_catalog_menu_is_the_prototype_menu(self):
        self.assertEqual([s['title'] for s in APP['workspace']['sections']],
                         ['Görevlerim', 'Genel Durum', 'Talep', 'Belge Stoğu', 'İşlemler', 'Klasör İşlemleri', 'Raporlar',
                          'Ayarlar ve Tanımlar'])

    def test_closed_switch_keeps_todays_portal_page_and_hides_the_module(self):
        app = fx.make_app(fx.GRANTED, acik=False)
        # Kök ve 8 menü grubu: bugünkü portal sayfası (index.html; "veri kaynağı bağlı değil" portal.js'te).
        for path in ['/belge-kocan'] + ['/belge-kocan/' + s['path'] for s in APP['workspace']['sections']]:
            r = self.get(app, path)
            self.assertEqual(r.status_code, 200, path)
            body = r.get_data(as_text=True)
            self.assertIn('/portal-v127/portal.js', body, path); self.assertNotIn('data-bky-ekran', body, path)
        # Prototip ekranları, dosyaları ve bağlantıları: Türkçe 404 (demo veri canlıya aktarılmaz).
        for path in ['/belge-kocan/taleplerim', '/belge-kocan/yop-giris', '/belge-kocan/Kullanimlar.dc.html',
                     '/portal-v127/belge-kocan/bky-runtime.js', '/portal-v127/belge-kocan/ekran/Kullanimlar.js',
                     '/portal-v127/belge-kocan/ekran/Kullanimlar.html', '/portal-v127/belge-kocan/adresler.js']:
            r = self.get(app, path)
            self.assertEqual(r.status_code, 404, path); self.assertIn('lang="tr"', r.get_data(as_text=True))
        # Eski 3 alt menü adresi kapalıyken de Belge Stoğu grubuna yönlenir.
        r = self.get(app, '/belge-kocan/zimmet')
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/belge-kocan/belge-stogu'))

    def test_session_and_app_permission_are_required(self):
        anon = fx.make_app(None)
        r = self.get(anon, '/belge-kocan/taleplerim')
        self.assertEqual(r.status_code, 302); self.assertTrue(r.headers['Location'].endswith('/giris'))
        self.assertEqual(self.get(anon, '/portal-v127/belge-kocan/ekran/Kullanimlar.js').status_code, 302)
        no_app = fx.make_app({'portal-access'})
        for path in ('/belge-kocan', '/belge-kocan/kullanimlar', '/portal-v127/belge-kocan/ekran/Kullanimlar.html',
                     '/portal-v127/belge-kocan/bky.css'):
            self.assertEqual(self.get(no_app, path).status_code, 403, path)

    def test_every_screen_address_serves_the_full_page_shell(self):
        app = fx.make_app(fx.GRANTED)
        for e in ADRESLER:
            r = self.get(app, '/belge-kocan/' + e['adres'])
            self.assertEqual(r.status_code, 200, e['adres'])
            body = r.get_data(as_text=True)
            self.assertIn('data-bky-ekran="%s"' % e['dosya'], body)
            self.assertIn('Örnek veri', body)
            self.assertNotIn('<style', body); self.assertNotRegex(body, r'<script>(?!</script>)')  # satır içi yok
            self.assertEqual(r.headers['Cache-Control'], 'no-store')
        self.assertIn('data-bky-ekran="gorevlerim"', self.get(app, '/belge-kocan/gorevlerim').get_data(as_text=True))
        # Kök Görevlerim'e yönlenir: ekranların göreli bağlantıları (Baslangic_X.dc.html) /belge-kocan/ altında çözülür.
        r = self.get(app, '/belge-kocan')
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/belge-kocan/gorevlerim'))

    def test_menu_groups_and_prototype_links_redirect_to_short_addresses(self):
        app = fx.make_app(fx.GRANTED)
        for group, target in belge_kocan.GRUPLAR.items():
            r = self.get(app, '/belge-kocan/' + group)
            self.assertEqual((r.status_code, r.headers['Location']), (302, '/belge-kocan/' + target))
        r = self.get(app, '/belge-kocan/Kullanimlar.dc.html?rol=gm.by')
        self.assertEqual((r.status_code, r.headers['Location']), (302, '/belge-kocan/kullanimlar?rol=gm.by'))
        self.assertEqual(self.get(app, '/belge-kocan/Yok.dc.html').status_code, 404)
        for old in ('seri-numarasi', 'kocan', 'zimmet'):
            r = self.get(app, '/belge-kocan/' + old)
            self.assertEqual((r.status_code, r.headers['Location']), (302, '/belge-kocan/belge-stogu'), old)
        self.assertEqual(self.get(app, '/belge-kocan/yok-boyle-ekran').status_code, 404)

    def test_screen_files_are_split_without_runtime_code_compilation(self):
        app = fx.make_app(fx.GRANTED)
        runtime = self.get(app, '/portal-v127/belge-kocan/bky-runtime.js').get_data(as_text=True)
        self.assertNotIn('new Function(', runtime); self.assertNotRegex(runtime, r'\beval\(')
        for e in ADRESLER:
            js = self.get(app, '/portal-v127/belge-kocan/ekran/%s.js' % e['dosya'])
            self.assertEqual((js.status_code, js.mimetype), (200, 'text/javascript'))
            self.assertIn('window.BKY_TANIM', js.get_data(as_text=True))
            css = self.get(app, '/portal-v127/belge-kocan/ekran/%s.css' % e['dosya'])
            self.assertEqual((css.status_code, css.mimetype), (200, 'text/css'))
            html = self.get(app, '/portal-v127/belge-kocan/ekran/%s.html' % e['dosya'])
            self.assertEqual((html.status_code, html.mimetype), (200, 'text/plain'))
        self.assertEqual(self.get(app, '/portal-v127/belge-kocan/ekran/Yok.js').status_code, 404)
        self.assertEqual(self.get(app, '/portal-v127/belge-kocan/../catalog.json').status_code, 404)
        self.assertEqual(self.get(app, '/portal-v127/belge-kocan/fonts/yok.woff2').status_code, 404)
        self.assertEqual(self.get(app, '/portal-v127/belge-kocan/' + 'a' * 5000 + '.js').status_code, 404)  # denetim 3

    def test_csp_is_unchanged_except_two_fixed_print_page_hashes(self):
        app = fx.make_app(fx.GRANTED)
        csp = self.get(app, '/belge-kocan/kullanimlar').headers['Content-Security-Policy']
        self.assertEqual(csp, fx.CSP.replace("style-src 'self'", "style-src 'self' " + ' '.join(belge_kocan.STYLE_HASHES)))
        self.assertNotIn('unsafe', csp)
        self.assertEqual(len(belge_kocan.STYLE_HASHES), 2)
        self.assertEqual(belge_kocan.csp_for('/benim-sayfam', fx.CSP), fx.CSP)
        # Ekranların ürettiği yazdırma stili tam olarak bu iki metindir.
        src = (ROOT / 'portal/belge_kocan/ekranlar/Rapor_Kocan.dc.html').read_text(encoding='utf-8')
        self.assertIn("'@page{size:A4 ' + (land ? 'landscape' : 'portrait') + ';margin:0}'", src)

    def test_no_external_resources_are_loaded(self):
        css = (ROOT / 'portal/belge_kocan/static/bky.css').read_text(encoding='utf-8')
        self.assertNotIn('http', css)
        for w in (400, 500, 600, 700):
            for s in ('latin', 'latin-ext'):
                self.assertTrue((ROOT / ('portal/belge_kocan/static/fonts/inter-%s-%d-normal.woff2' % (s, w))).is_file())

    def test_nginx_addition_matches_the_address_table(self):
        conf = (ROOT / 'deploy/nginx/aidexa-portal-belge-kocan.conf').read_text(encoding='utf-8')
        rules = re.findall(r'^location ~ (\S+) \{$', conf, re.M)
        self.assertEqual(len(rules), 2)
        sections = {s['path'] for s in APP['workspace']['sections']}
        for e in ADRESLER:
            path = '/belge-kocan/' + e['adres']
            self.assertEqual(sum(bool(re.search(r, path)) for r in rules), 0 if e['adres'] in sections else 1, path)
        for old in ('seri-numarasi', 'kocan', 'zimmet'):
            self.assertTrue(re.search(rules[0], '/belge-kocan/' + old), old)
            self.assertTrue(re.search(rules[1], '/belge-kocan/%s.dc.html' % e['dosya']), e['dosya'])
        for path in ('/belge-kocan', '/belge-kocan/', '/belge-kocan/x', '/x/belge-kocan/taleplerim', '/belge-kocan/taleplerim/x'):
            self.assertFalse(any(re.search(r, path) for r in rules), path)


if __name__ == '__main__':
    unittest.main()
