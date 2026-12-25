"""EXA-121 · İnsan Kaynakları Yönetimi modülü (Aşama 1): adresler, yetki, kapalı anahtar, CSP, menü bilgisi ve Nginx eki."""
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import insan_kaynaklari_fixture as fx  # noqa: E402

import insan_kaynaklari as ik  # noqa: E402

ROOT = fx.ROOT


class InsanKaynaklariTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop('AIDEXA_IK_ACIK', None)

    def get(self, app, path):
        return app.test_client().get(path, headers={'Host': 'portal.test'})

    def test_address_table_covers_every_screen_once(self):
        self.assertEqual(len(ik.ADRESLER), 35)
        self.assertEqual(len(ik.ADRES_DOSYA), 35)
        for e in ik.ADRESLER:
            self.assertRegex(e['adres'], r'^[a-z0-9]+(-[a-z0-9]+)*$')

    def test_closed_switch_changes_nothing(self):
        app = fx.make_app(fx.YONETICI, acik=False)
        for path in ('/insan-kaynaklari', '/insan-kaynaklari/ik-paneli', '/insan-kaynaklari/Panel.dc.html',
                     '/portal-v127/insan-kaynaklari/bky-runtime.js', '/portal-v127/insan-kaynaklari/ekran/Panel.html'):
            r = self.get(app, path)
            self.assertEqual(r.status_code, 404, path)
            self.assertIn('lang="tr"', r.get_data(as_text=True))
        self.assertIs(self.get(app, '/portal-v127/context').get_json()['hr_available'], False)

    def test_only_portal_admin_and_hr_role(self):
        paths = ['/insan-kaynaklari', '/insan-kaynaklari/personel-listesi', '/portal-v127/insan-kaynaklari/ekran/Panel.html',
                 '/portal-v127/insan-kaynaklari/gorsel/kisiler.png']
        for path in paths:
            r = self.get(fx.make_app(None), path)
            self.assertEqual(r.status_code, 302, path)
            self.assertTrue(r.headers['Location'].endswith('/giris'))
        for roles in ({'portal-access'}, {'portal-access', 'access-serial-document-control'}, {'portal-admin'}):
            app = fx.make_app(roles)
            for path in paths:
                self.assertEqual(self.get(app, path).status_code, 403, (roles, path))
        self.assertIs(self.get(fx.make_app({'portal-access'}), '/portal-v127/context').get_json()['hr_available'], False)
        for roles in (fx.YONETICI, {'portal-access', ik.ROL_IK}):
            app = fx.make_app(roles)
            self.assertEqual(self.get(app, '/insan-kaynaklari/personel-listesi').status_code, 200)
            self.assertIs(self.get(app, '/portal-v127/context').get_json()['hr_available'], True)

    def test_every_screen_is_served_and_only_sample_screens_carry_the_mark(self):
        app = fx.make_app(fx.YONETICI)
        for e in ik.ADRESLER:
            r = self.get(app, '/insan-kaynaklari/' + e['adres'])
            if e['dosya'] in ik.YONLENEN:  # modülde kopyası yok: test_real_page_replaces_the_module_copy
                continue
            body = r.get_data(as_text=True)
            self.assertEqual(r.status_code, 200, e['adres'])
            self.assertIn('data-bky-ekran="%s"' % e['dosya'], body)
            bagli = e['dosya'] in ik.BAGLI  # gerçek veriye bağlı ekranda işaret yerine ortak veri katmanı vardır
            self.assertEqual('Örnek veri · gerçek kayıt değildir' in body, not bagli, e['dosya'])
            self.assertEqual('insan-kaynaklari/gercek.js' in body, bagli, e['dosya'])
            self.assertEqual('data-bky-gercek=' in body, bagli, e['dosya'])
            self.assertNotIn('<style', body)
            self.assertEqual(r.headers['Cache-Control'], 'no-store')
        for dosya in ik.DOSYALAR:
            for tur, mime in (('js', 'text/javascript'), ('css', 'text/css'), ('html', 'text/plain')):
                r = self.get(app, '/portal-v127/insan-kaynaklari/ekran/%s.%s' % (dosya, tur))
                self.assertEqual((r.status_code, r.mimetype), (200, mime), dosya)

    def test_real_page_replaces_the_module_copy(self):
        self.assertEqual(ik.YONLENEN, {'BenimSayfam': '/benim-sayfam'})
        app = fx.make_app(fx.YONETICI)
        for path in ('/insan-kaynaklari/benim-sayfam', '/insan-kaynaklari/BenimSayfam.dc.html', '/insan-kaynaklari/BenimSayfam.dc.html?a=1'):
            r = self.get(app, path)
            self.assertEqual((r.status_code, r.headers['Location'], r.headers['Cache-Control']), (302, '/benim-sayfam', 'no-store'), path)
            self.assertEqual(self.get(fx.make_app({'portal-access'}), path).status_code, 403)  # modül kapısı yönlendirmeden önce gelir
            self.assertTrue(self.get(fx.make_app(None), path).headers['Location'].endswith('/giris'))
            app = fx.make_app(fx.YONETICI)
        for tur in ('js', 'css', 'html'):
            self.assertEqual(self.get(app, '/portal-v127/insan-kaynaklari/ekran/BenimSayfam.' + tur).status_code, 404)
        self.assertFalse((ik.EKRANLAR / 'BenimSayfam.dc.html').exists())
        self.assertIn('"BenimSayfam": "/benim-sayfam"', self.get(app, '/portal-v127/insan-kaynaklari/adresler.js').get_data(as_text=True))
        self.assertEqual(ik.donus_sayfasi('/insan-kaynaklari/gorevler'), '/insan-kaynaklari/gorevler')
        self.assertIsNone(ik.donus_sayfasi('/insan-kaynaklari/benim-sayfam'))

    def test_connected_screens_use_only_server_records(self):
        js = self.get(fx.make_app(fx.YONETICI), '/portal-v127/insan-kaynaklari/gercek.js')
        self.assertEqual((js.status_code, js.mimetype), (200, 'text/javascript'))
        self.assertEqual(self.get(fx.make_app({'portal-access'}), '/portal-v127/insan-kaynaklari/gercek.js').status_code, 403)
        kaynak = js.get_data(as_text=True)
        self.assertNotRegex(kaynak, r'(local|session)Storage[.\[]|innerHTML|eval\(|new Function')
        for dosya, (gerekenler, bos) in ik.BAGLI.items():
            text = (ik.EKRANLAR / (dosya + '.dc.html')).read_text(encoding='utf-8')
            self.assertIn('window.BKY_GERCEK', text, dosya)
            for eski in ('localStorage', 'sessionStorage', 'aidexa-prototip', 'Prototip', 'Sakura', 'örnek veri ·'):
                self.assertNotIn(eski, text, dosya)
            for k in gerekenler.split() + bos.split():
                self.assertRegex(kaynak, r'\b%s: \[' % k)

    def test_reverify_returns_only_to_connected_screens(self):
        import mfa_policy
        self.assertEqual(mfa_policy.HR_PAGES, {ik.TABAN + '/' + ik.DOSYA_ADRES[d] for d in ik.BAGLI})
        for path in mfa_policy.HR_PAGES:
            self.assertEqual(mfa_policy.safe_admin_next(path), path)
            self.assertFalse(mfa_policy.admin_page_path(path))  # sayfa kapısı değişmez
            for bad in (path + '/', path + '?x=1', path + '#a', '/' + path):
                self.assertIsNone(mfa_policy.safe_admin_next(bad))
        self.assertIsNone(mfa_policy.safe_admin_next('/insan-kaynaklari/ise-baslatma'))

    def test_redirects_and_unknown_paths(self):
        app = fx.make_app(fx.YONETICI)
        for path, hedef in (('/insan-kaynaklari', '/insan-kaynaklari/ik-paneli'),
                            ('/insan-kaynaklari/YeniPersonel.dc.html?a=1', '/insan-kaynaklari/yeni-personel?a=1')):
            r = self.get(app, path)
            self.assertEqual((r.status_code, r.headers['Location']), (302, hedef))
        for path in ('/insan-kaynaklari/yok', '/insan-kaynaklari/TalepMenu.dc.html', '/portal-v127/insan-kaynaklari/ekran/Yok.js',
                     '/portal-v127/insan-kaynaklari/adresler.json', '/portal-v127/insan-kaynaklari/gorsel/yok.png',
                     '/portal-v127/insan-kaynaklari/gorsel/../__init__.py', '/portal-v127/insan-kaynaklari/gorsel/../../catalog.txt'):
            self.assertEqual(self.get(app, path).status_code, 404, path)
        self.assertEqual(self.get(app, '/portal-v127/insan-kaynaklari/gorsel/logo.png').mimetype, 'image/png')

    def test_csp_only_adds_the_fixed_print_style(self):
        app = fx.make_app(fx.YONETICI)
        csp = self.get(app, '/insan-kaynaklari/calisan-karnesi').headers['Content-Security-Policy']
        self.assertEqual(csp, fx.CSP.replace("style-src 'self'", "style-src 'self' " + ik.STIL_OZETI))
        self.assertEqual(ik.csp_for('/benim-sayfam', fx.CSP), fx.CSP)
        self.assertIn('<style>' + ik.YAZDIRMA_STILI + '</style>', (ik.EKRANLAR / 'CalisanKarnesi.dc.html').read_text(encoding='utf-8'))

    def test_screens_have_no_outside_address_or_real_person(self):
        for p in ik.EKRANLAR.glob('*.dc.html'):
            text = p.read_text(encoding='utf-8')
            self.assertNotIn('claude.ai', text, p.name)
            self.assertNotIn('/_blob/', text, p.name)
            for mail in re.findall(r'[\w.-]+@[\w-]+\.[\w.-]+', text):
                self.assertRegex(mail, r'@(aidexa\.example|example\.org)$', p.name)
            for tc in re.findall(r'(?<![\d.])[1-9]\d{10}(?![\d.])', text):
                self.fail((p.name, 'TC biçiminde sayı', tc))

    def test_management_home_page_only_changes_its_name(self):
        static = ROOT / 'aidexa_people/static'
        old = (static / 'resources-home.html').read_text(encoding='utf-8')
        self.assertEqual((static / 'bilgi-haber-home.html').read_text(encoding='utf-8'),
                         old.replace('İnsan Kaynakları Yönetimi', 'Bilgi ve Haber Tanımları').replace('İNSAN KAYNAKLARI YÖNETİMİ', 'BİLGİ VE HABER TANIMLARI'))

    def test_nginx_addition_matches_the_address_table(self):
        conf = (ROOT / 'deploy/nginx/aidexa-portal-insan-kaynaklari.conf').read_text(encoding='utf-8')
        rules = re.findall(r'^location ~ (\S+) \{$', conf, re.M)
        self.assertEqual(len(rules), 2)
        self.assertIn('location = /insan-kaynaklari {', conf)
        for e in ik.ADRESLER:
            for path in ('/insan-kaynaklari/' + e['adres'], '/insan-kaynaklari/%s.dc.html' % e['dosya']):
                self.assertEqual(sum(bool(re.search(r, path)) for r in rules), 1, path)
        for path in ('/insan-kaynaklari/', '/insan-kaynaklari/yok', '/x/insan-kaynaklari/ik-paneli', '/insan-kaynaklari/ik-paneli/x'):
            self.assertFalse(any(re.search(r, path) for r in rules), path)


if __name__ == '__main__':
    unittest.main()
