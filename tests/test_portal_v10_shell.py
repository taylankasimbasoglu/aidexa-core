"""A-14 sunucu tarafi ve kaynak sozlesmesi: V10 kabugu baglami, statik dosyalar, CSP uyumu, ornek veri yok."""
import importlib.util, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
MISSING = [m for m in ('flask',) if importlib.util.find_spec(m) is None]


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class ContextAndRoutes(unittest.TestCase):
    def make(self, roles, people=False):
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
        if people:
            app.extensions['aidexa_people_v1'] = True
        portal_backend.register(app, lambda: roles)
        c = app.test_client()
        with c.session_transaction() as s:
            s['sub'] = 'u1'; s['access_token'] = 'at'; s['name'] = 'Test Kullanıcı'; s['csrf'] = 'c' * 32
        return c, portal_backend

    def test_context_personal_available_follows_people_mount(self):
        c, _ = self.make({'portal-access'}, people=False)
        self.assertIs(c.get('/portal-v127/context').get_json()['personal_available'], False)
        c, _ = self.make({'portal-access'}, people=True)
        self.assertIs(c.get('/portal-v127/context').get_json()['personal_available'], True)

    def test_context_is_admin_follows_portal_admin_role(self):
        # A-17: YONETIM menusu gorunurlugu; yetki degil.
        c, _ = self.make({'portal-access'})
        self.assertIs(c.get('/portal-v127/context').get_json()['is_admin'], False)
        c, _ = self.make({'portal-access', 'portal-admin'})
        self.assertIs(c.get('/portal-v127/context').get_json()['is_admin'], True)

    def test_context_marks_only_granted_apps(self):
        c, mod = self.make({'portal-access', 'access-' + mod_slug()})
        data = c.get('/portal-v127/context').get_json()
        granted = [a['slug'] for g in data['catalog'] for a in g['apps'] if a['access_granted']]
        self.assertEqual(granted, [mod_slug()])
        for g in data['catalog']:
            for a in g['apps']:
                if not a['access_granted']:
                    self.assertNotIn('workspace', a)

    def test_static_files_served_and_vendor_is_allowlisted(self):
        c, _ = self.make({'portal-access'})
        self.assertEqual(c.get('/portal-v127/v10.css').status_code, 200)
        self.assertEqual(c.get('/portal-v127/vendor/bootstrap.min.css').status_code, 200)
        self.assertEqual(c.get('/portal-v127/vendor/bootstrap.bundle.min.js').status_code, 200)
        self.assertEqual(c.get('/portal-v127/vendor/LICENSE.txt').status_code, 404)
        self.assertEqual(c.get('/portal-v127/vendor/../app.py').status_code, 404)

    def test_panel_and_app_pages_serve_v10_shell(self):
        c, mod = self.make({'portal-access', 'access-' + mod_slug()})
        app_id = next(a['id'] for g in mod.CATALOG for a in g['apps'] if a['slug'] == mod_slug())
        body = c.get('/' + app_id).get_data(as_text=True)
        self.assertEqual(c.get('/' + app_id).status_code, 200)
        self.assertIn('id="shell"', body)
        self.assertIn('/portal-v127/v10.css', body)
        # Yetkisiz uygulama hala Turkce 403.
        other = next(a['id'] for g in mod.CATALOG for a in g['apps'] if a['slug'] != mod_slug())
        r = c.get('/' + other)
        self.assertEqual(r.status_code, 403)
        self.assertIn('Bu sayfaya erişim yetkiniz bulunmuyor.', r.get_data(as_text=True))

    def test_old_module_addresses_redirect_to_short_ones(self):
        # A-69: /panel/<modul> -> /<modul> (301, saklanmaz). Yetki yeni adreste denetlenir.
        c, mod = self.make({'portal-access'}, people=True)
        g, short = mod.CATALOG[0]['id'], '/' + mod.CATALOG[0]['path']
        for old, new in (('/panel/' + g, short), ('/' + g, short), ('/panel/' + g + '?a=1', short + '?a=1'), ('/' + g + '?a=1', short + '?a=1')):
            r = c.get(old)
            self.assertEqual((r.status_code, r.headers['Location'], r.headers['Cache-Control']), (301, new, 'no-store'), old)
        self.assertEqual(c.get(short).status_code, 403)
        self.assertEqual(c.get('/panel/yok-boyle-modul').status_code, 404)
        for people in (False, True):  # EXA-121: eski personel ekranının adresi yok
            c, _ = self.make({'portal-access', 'portal-admin'}, people=people)
            self.assertEqual(c.get('/panel/personel').status_code, 404)

    def test_clothing_module_owns_its_short_address(self):
        # A-69 ek 2: /giyim-yardimi modul ozetidir; Beden Olcu Talep /giyim-yardimi/beden-olculeri adresindedir, yetkisi degismez.
        c, mod = self.make({'portal-access', 'access-clothing-size-request'})
        self.assertEqual(c.get('/giyim-yardimi').status_code, 200)
        self.assertEqual(c.get('/giyim-yardimi/beden-olculeri').status_code, 200)
        c, _ = self.make({'portal-access', 'access-' + next(a['slug'] for g in mod.CATALOG for a in g['apps'] if a['id'] == 'magaza-randevu')})
        self.assertEqual(c.get('/giyim-yardimi').status_code, 200)
        self.assertEqual(c.get('/giyim-yardimi/beden-olculeri').status_code, 403)

    def test_module_and_notice_pages_serve_shell(self):
        c, mod = self.make({'portal-access', 'access-' + mod_slug()})
        for path in ('/bildirim', '/' + mod.CATALOG[2]['path']):
            r = c.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertIn('id="shell"', r.get_data(as_text=True))
            self.assertEqual(r.headers['Cache-Control'], 'no-store')
        c, _ = self.make(set())
        self.assertEqual(c.get('/bildirim').status_code, 403)

    def test_module_and_notice_pages_require_login(self):
        from flask import Flask
        sys.path.insert(0, str(PORTAL))
        try:
            sys.modules.pop('portal_backend', None)
            import portal_backend
        finally:
            sys.path.remove(str(PORTAL))
        app = Flask('t2', template_folder=str(PORTAL)); app.secret_key = 'test'
        app.add_url_rule('/panel', 'panel', lambda: 'eski')
        portal_backend.register(app, lambda: {'portal-access', 'portal-admin'})
        for path in ('/bildirim', '/' + portal_backend.CATALOG[0]['path']):
            r = app.test_client().get(path)
            self.assertEqual(r.status_code, 302, path)
            self.assertTrue(r.headers['Location'].endswith('/giris'))

    def test_section_pages_share_app_permission(self):
        # A-69 eki: alt menu adresi, uygulama kokuyle ayni yetki denetiminden gecer.
        c, mod = self.make({'portal-access', 'access-' + mod_slug()})
        for g in mod.CATALOG:
            for a in g['apps']:
                want = 200 if a['slug'] == mod_slug() else 403
                for s in a['workspace']['sections']:
                    path = '/%s/%s' % (a['id'], s['path']); r = c.get(path)
                    self.assertEqual(r.status_code, want, path)
                    self.assertEqual(r.status_code, c.get('/' + a['id']).status_code, path)
                    self.assertEqual(r.headers['Cache-Control'], 'no-store', path)
        self.assertEqual(c.get('/%s/yok' % mod.CATALOG[2]['apps'][0]['id']).status_code, 404)


def mod_slug():
    import json
    return json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8'))[2]['apps'][0]['slug']


class SourceContract(unittest.TestCase):
    html = (PORTAL / 'index.html').read_text(encoding='utf-8')
    js = (PORTAL / 'portal.js').read_text(encoding='utf-8')
    css = (PORTAL / 'v10.css').read_text(encoding='utf-8')
    dockerfile = (PORTAL / 'Dockerfile').read_text(encoding='utf-8')

    def test_no_inline_code_and_strict_self_assets(self):
        self.assertNotRegex(self.html, r'<script(?![^>]*\bsrc=)')
        self.assertNotRegex(self.html, r'\sstyle=|\sonclick=')
        self.assertNotRegex(self.js, r'\sstyle="|setAttribute\(.style.')
        self.assertNotRegex(self.html, r'https?://')

    def test_no_sample_data_markers(self):
        for text in ('Örnek veri', 'Arayüz önizlemesi', 'Tasarım önizlemesi', 'Örnek görev', 'Örnek Personel', 'ARAYÜZ PROTOTİPİ', 'Canlı sisteme bağlı değil'):
            self.assertNotIn(text, self.html + self.js)
        self.assertNotIn('demoStatuses', self.js)
        self.assertNotIn('valueFor', self.js)

    def test_menu_sections_and_logout_dialog_texts(self):
        for t in ('ÇALIŞMA ALANI', 'MODÜLLER', 'Ana Sayfa', 'Bildirimler', 'Ayarlar', 'Benim Sayfam'):
            self.assertIn(t, self.html + self.js)
        for t in ('Oturumu kapat', 'Oturumu kapatmak istiyor musunuz?', 'Vazgeç'):
            self.assertIn(t, self.html)

    def test_a20_menu_skeleton_sources(self):
        # A-20: alt katman kabukta; Ayarlar ve YONETIM orta menude degil; Ortak Tanimlar icin arka uc yok, sahte oge yok.
        self.assertIn('id="navBottom"', self.html)
        self.assertIn('Kullanıcılar ve Roller', self.js)
        self.assertIn('YÖNETİM', self.js)
        self.assertNotIn('Yönetici Ayarlar', self.js)
        self.assertNotIn('Ortak Tanımlar', self.html + self.js)
        self.assertNotIn('yonetim-personel', self.js)

    def test_dockerfile_copies_v10_files(self):
        for f in ('portal/v10.css', 'portal/vendor/'):
            self.assertIn(f, self.dockerfile)

    def test_vendor_files_match_approved_ui_vendor(self):
        for f in ('bootstrap.min.css', 'bootstrap.bundle.min.js', 'LICENSE.txt'):
            self.assertEqual((PORTAL / 'vendor' / f).read_bytes(), (ROOT / 'ui' / 'vendor' / f).read_bytes())

    def test_protected_logo_unchanged(self):
        import hashlib
        self.assertEqual(hashlib.sha256((ROOT / 'ui/assets/logo.png').read_bytes()).hexdigest(), 'fd1133b4d1a9daf61df40ed309735c845b5a8823da31214ce33ff0157967946e')


if __name__ == '__main__':
    unittest.main()
