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

    def test_isg_group_move_keeps_app_role_and_route(self):
        old = 'kurumsal-uyum-kalite-ve-denetim'
        target = 'idari-isler-ve-kurumsal-varlik-yonetimi'
        c, mod = self.make({'portal-access', 'access-occupational-safety'})
        context = c.get('/portal-v127/context').get_json()
        self.assertEqual(context['catalog_count'], 29)
        self.assertEqual(context['app_count'], 1)
        self.assertEqual([g['id'] for g in mod.allowed_catalog({'portal-access', 'access-occupational-safety'})], [target])
        items = [(g['id'], a) for g in context['catalog'] for a in g['apps'] if a['slug'] == 'occupational-safety']
        self.assertEqual(len(items), 1)
        group, app = items[0]
        self.assertEqual(group, target)
        self.assertEqual((app['id'], app['code'], app['publication_state']), ('isg', 'MOD-05.01', 'unpublished'))
        self.assertTrue(app['access_granted'])
        self.assertEqual(c.get('/isg').status_code, 200)
        self.assertEqual(c.get('/panel/' + target).status_code, 200)
        self.assertEqual(c.get('/panel/' + old).status_code, 403)
        self.assertEqual(c.get('/filo').status_code, 403)
        for roles in ({'portal-access'}, {'portal-access', 'access-data-protection'}, {'portal-access', 'access-fleet-management'}, {'access-occupational-safety'}):
            with self.subTest(roles=roles):
                denied, _ = self.make(roles)
                self.assertEqual(denied.get('/isg').status_code, 403)
                if 'portal-access' in roles:
                    data = denied.get('/portal-v127/context').get_json()
                    locked = next(a for g in data['catalog'] for a in g['apps'] if a['slug'] == 'occupational-safety')
                    self.assertFalse(locked['access_granted'])
                    self.assertNotIn('workspace', locked)
                    self.assertNotIn('features', locked)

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

    def test_personel_module_shell_route_is_admin_and_people_gated(self):
        # A-17 (yenilendi): /panel/personel sanal modul kabugu; portal-access + portal-admin ve personel modulu bagli olmali.
        c, _ = self.make({'portal-access', 'portal-admin'}, people=True)
        r = c.get('/panel/personel')
        self.assertEqual(r.status_code, 200)
        self.assertIn('id="shell"', r.get_data(as_text=True))
        self.assertEqual(r.headers['Cache-Control'], 'no-store')
        # Yonetici degil: Turkce 403. Personel modulu bagli degil: Turkce 404. Portal erisimi yok: portal 403 sayfasi.
        c, _ = self.make({'portal-access'}, people=True)
        r = c.get('/panel/personel')
        self.assertEqual(r.status_code, 403)
        self.assertIn('Bu sayfaya erişim yetkiniz bulunmuyor.', r.get_data(as_text=True))
        c, _ = self.make({'portal-access', 'portal-admin'}, people=False)
        r = c.get('/panel/personel')
        self.assertEqual(r.status_code, 404)
        self.assertIn('Aradığınız sayfa bulunamadı.', r.get_data(as_text=True))
        c, _ = self.make({'portal-admin'}, people=True)
        self.assertEqual(c.get('/panel/personel').status_code, 403)
        # Katalogdaki gercek bir modul adresi davranisi degismedi: yetkisiz modul 403, olmayan modul 404.
        c, mod = self.make({'portal-access', 'portal-admin'}, people=True)
        self.assertEqual(c.get('/panel/' + mod.CATALOG[0]['id']).status_code, 403)
        self.assertEqual(c.get('/panel/yok-boyle-modul').status_code, 404)

    def test_personel_module_shell_requires_login(self):
        from flask import Flask
        sys.path.insert(0, str(PORTAL))
        try:
            sys.modules.pop('portal_backend', None)
            import portal_backend
        finally:
            sys.path.remove(str(PORTAL))
        app = Flask('t2', template_folder=str(PORTAL)); app.secret_key = 'test'
        app.add_url_rule('/panel', 'panel', lambda: 'eski')
        app.extensions['aidexa_people_v1'] = True
        portal_backend.register(app, lambda: {'portal-access', 'portal-admin'})
        r = app.test_client().get('/panel/personel')
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers['Location'].endswith('/giris'))


def mod_slug():
    import json
    return json.loads((PORTAL / 'catalog.json').read_text(encoding='utf-8'))[2]['apps'][0]['slug']


class SourceContract(unittest.TestCase):
    html = (PORTAL / 'index.html').read_text(encoding='utf-8')
    js = (PORTAL / 'portal.js').read_text(encoding='utf-8')
    css = (PORTAL / 'v10.css').read_text(encoding='utf-8')
    dockerfile = (PORTAL / 'Dockerfile').read_text(encoding='utf-8')

    def test_catalog_names_and_group_consistency(self):
        import ast, json
        raw = (PORTAL / 'catalog.json').read_bytes()
        self.assertEqual(raw, (ROOT / 'ui' / 'catalog.json').read_bytes())
        catalog = json.loads(raw)
        items = {a['slug']: (g['code'].removeprefix('MOD-'), a) for g in catalog for a in g['apps']}
        self.assertEqual(len(catalog), 10)
        self.assertEqual(len(items), 29)
        self.assertEqual(sum(len(a['workspace']['sections']) for _, a in items.values()), 87)
        rows = [line.split('|') for line in (PORTAL / 'catalog.txt').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(rows), 29)
        for code, slug, route, title in rows:
            category, a = items[slug]
            self.assertEqual((a['code'], a['id'], a['title']), ('MOD-' + code, route, title))
            self.assertEqual(category, '07' if slug == 'occupational-safety' else code[:2])
        # Execute just the real legacy project initialization, not OIDC setup.
        tree = ast.parse((PORTAL / 'app.py').read_text(encoding='utf-8'))
        start = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CATEGORIES' for t in n.targets))
        end = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.FunctionDef) and n.name == 'landing_path')
        namespace = {'BASE': PORTAL, 'json': json}
        exec(compile(ast.Module(body=tree.body[start:end], type_ignores=[]), 'portal/app.py:catalog', 'exec'), namespace)
        self.assertEqual(len(namespace['PROJECTS']), 29)
        for project in namespace['PROJECTS']:
            slug = project['role'].removeprefix('access-')
            group, a = items[slug]
            self.assertEqual((project['category'], project['code'], project['route'], project['name']), (group, a['code'].removeprefix('MOD-'), '/' + a['id'], a['title']))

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
