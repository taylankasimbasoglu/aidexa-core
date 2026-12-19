"""DS-07 / EXA-64: tema uclari. Yonetici uclari yalniz portal-admin + taze MFA; yazmalar Origin + CSRF ister.
Tek rol (e77e398a): onay adimi ve portal-theme-approver rolu yoktur; onay ucu 410 doner.
Anahtar AIDEXA_THEME_ENABLED=1 degilse tum tema uclari 404 doner ve servise/veritabanina hic gidilmez (A-111).
Kisisel secim (KAR-019) yalniz oturumdaki kullanicinin kendi kaydina yazar. Veritabani yok; Theme metotlari taklit edilir."""
import importlib.util, os, time, unittest
from unittest import mock
from uuid import uuid4

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}
P = '/panel/people-v1'
T = 'aidexa_people.theme.Theme.'
ON = {'AIDEXA_THEME_ENABLED': '1'}
ADMIN_METHODS = ('admin_list', 'audit_list', 'admin_get', 'preview', 'create', 'update', 'validate', 'publish', 'withdraw', 'rollback')


def make(roles=('portal-access', 'portal-admin'), auth_age=10, sub=SUB, flag=True):
    """flag=True: AIDEXA_THEME_ENABLED=1 ile kaydet; flag=None: ortam degiskenine dokunma (anahtar testleri icin)."""
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': sub, 'acr': ACR, 'auth_time': time.time() - auth_age}
    with mock.patch.dict(os.environ, ON) if flag else mock.patch.dict(os.environ):
        register(app, object(), lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = sub; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


def admin_calls(c, i, headers=H):
    return [lambda: c.get(P + '/admin/theme'), lambda: c.get(P + '/admin/theme/audit'), lambda: c.get(P + '/admin/theme/revisions/' + i),
            lambda: c.post(P + '/admin/theme/preview', json={'area': 'color', 'scope': 'v10', 'overrides': {}}, headers=headers),
            lambda: c.post(P + '/admin/theme/revisions', json={'area': 'color', 'scope': 'v10', 'name': 'X'}, headers=headers),
            lambda: c.put(P + '/admin/theme/revisions/' + i, json={'version': 1, 'name': 'Y'}, headers=headers),
            lambda: c.post(P + '/admin/theme/revisions/' + i + '/validate', json={'version': 1}, headers=headers),
            lambda: c.post(P + '/admin/theme/revisions/' + i + '/publish', json={'version': 3, 'activeVersion': 0}, headers=headers),
            lambda: c.post(P + '/admin/theme/revisions/' + i + '/withdraw', json={'version': 4}, headers=headers),
            lambda: c.post(P + '/admin/theme/active/color/v10/rollback', json={'activeVersion': 1, 'to': 'factory'}, headers=headers)]


def patched(**ret):
    return [mock.patch(T + m, return_value=ret.get(m, {'ok': True})) for m in ADMIN_METHODS + ('me', 'choose')]


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class ThemeEndpoints(unittest.TestCase):
    def run_patched(self, fn):
        ps = patched(); ms = [p.start() for p in ps]
        env = mock.patch.dict(os.environ, ON); env.start()
        try: fn(dict(zip(ADMIN_METHODS + ('me', 'choose'), ms)))
        finally:
            env.stop()
            for p in ps: p.stop()

    def test_non_admin_and_stale_mfa_forbidden(self):
        def body(m):
            for kw in (dict(roles=('portal-access',)), dict(auth_age=100000), dict(roles=('portal-admin',)), dict(roles=())):
                c = make(**kw)
                for call in admin_calls(c, str(uuid4())): self.assertEqual(call().status_code, 403, kw)
            for name in ADMIN_METHODS: m[name].assert_not_called()
        self.run_patched(body)

    def test_unauthenticated_rejected(self):
        def body(m):
            from flask import Flask
            from aidexa_people.api import register
            app = Flask('t'); app.secret_key = 'test'
            register(app, object(), lambda: {'portal-access', 'portal-admin'}, lambda: {}, lambda s: False, ACR, public_origin=ORIGIN)
            c = app.test_client()
            for call in admin_calls(c, str(uuid4())): self.assertEqual(call().status_code, 401)
            self.assertEqual(c.get(P + '/me/theme').status_code, 401)
            self.assertEqual(c.put(P + '/me/theme/selection', json={'area': 'color', 'scope': 'v10', 'revisionId': None}, headers=H).status_code, 401)
            for name in m: m[name].assert_not_called()
        self.run_patched(body)

    def test_writes_need_csrf_and_origin(self):
        def body(m):
            c = make(); i = str(uuid4())
            for headers in ({}, {**H, 'X-CSRF-Token': 'x' * 32}, {'Origin': 'https://evil.test', 'X-CSRF-Token': 'c' * 32}, {**H, 'Sec-Fetch-Site': 'cross-site'}, {'X-CSRF-Token': 'c' * 32}):
                for call in admin_calls(c, i, headers)[3:]: self.assertEqual(call().status_code, 403, headers)
                self.assertEqual(c.put(P + '/me/theme/selection', json={'area': 'color', 'scope': 'v10', 'revisionId': None}, headers=headers).status_code, 403)
            for name in ADMIN_METHODS[3:] + ('choose',): m[name].assert_not_called()
        self.run_patched(body)

    def test_admin_calls_reach_service_with_verified_actor(self):
        def body(m):
            c = make(); i = str(uuid4())
            for call in admin_calls(c, i):
                r = call(); self.assertEqual(r.status_code, 200); self.assertIn('no-store', r.headers['Cache-Control'])
            self.assertEqual(m['create'].call_args.args[0], SUB); self.assertEqual(m['create'].call_args.args[1]['name'], 'X')
            self.assertEqual(m['update'].call_args.args[1:], (i, {'version': 1, 'name': 'Y'}))
            self.assertEqual(m['publish'].call_args.args, (SUB, i, {'version': 3, 'activeVersion': 0})); self.assertEqual(m['publish'].call_args.kwargs, {})
            self.assertEqual(m['rollback'].call_args.args, (SUB, 'color', 'v10', {'activeVersion': 1, 'to': 'factory'}))
            self.assertEqual(m['preview'].call_args.args, ({'area': 'color', 'scope': 'v10', 'overrides': {}},))
        self.run_patched(body)

    def test_single_role_publish_needs_no_approver_role(self):
        def body(m):
            i = str(uuid4())
            for roles in (('portal-access', 'portal-admin'), ('portal-access', 'portal-admin', 'portal-theme-approver')):
                c = make(roles=roles)
                self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/publish', json={'version': 3, 'activeVersion': 0}, headers=H).status_code, 200)
                self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/withdraw', json={'version': 4}, headers=H).status_code, 200)
                self.assertEqual(c.post(P + '/admin/theme/active/color/v10/rollback', json={'activeVersion': 1, 'to': 'factory'}, headers=H).status_code, 200)
                self.assertEqual(m['publish'].call_args.args[0], SUB)
            # yonetici olmayan veya taze MFA'si olmayan kullanici yayinlayamaz
            for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
                c = make(**kw); n = m['publish'].call_count
                self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/publish', json={'version': 3, 'activeVersion': 0}, headers=H).status_code, 403)
                self.assertEqual(m['publish'].call_count, n)
        self.run_patched(body)

    def test_approve_endpoint_is_gone_and_service_has_no_approve(self):
        from aidexa_people.theme import Theme
        self.assertFalse(hasattr(Theme, 'approve')); self.assertFalse(hasattr(Theme, 'approver'))
        def body(m):
            i = str(uuid4())
            for kw in ({}, dict(roles=('portal-access',)), dict(auth_age=100000)):
                r = make(**kw).post(P + '/admin/theme/revisions/' + i + '/approve', json={'version': 2}, headers=H)
                self.assertEqual(r.status_code, 410, kw); self.assertIn('onay yok', r.get_json()['error'])
        self.run_patched(body)

    def test_forbidden_from_service_is_403(self):
        from aidexa_people.domain import Forbidden
        c = make(); i = str(uuid4())
        with mock.patch(T + 'publish', side_effect=Forbidden('yetki')):
            self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/publish', json={'version': 3, 'activeVersion': 0}, headers=H).status_code, 403)


    def test_personal_selection_only_own_subject(self):
        def body(m):
            other = 'ffffffff-2222-4a3b-9c2d-123456789abc'
            c = make(roles=('portal-access',))  # yonetici olmayan kullanici kendi secimini yapabilir
            self.assertEqual(c.get(P + '/me/theme').status_code, 200); self.assertEqual(m['me'].call_args.args, (SUB,))
            d = {'area': 'color', 'scope': 'v10', 'revisionId': str(uuid4())}
            self.assertEqual(c.put(P + '/me/theme/selection', json=d, headers=H).status_code, 200); self.assertEqual(m['choose'].call_args.args, (SUB, d))
            # Baska kullaniciyi hedefleyen bir uc yoktur; govdede subject verilse bile servis oturumdaki subject ile cagrilir.
            for path in ('/me/theme/' + other, '/admin/theme/users/' + other, '/me/theme/selection/' + other):
                self.assertEqual(c.get(P + path).status_code, 404); self.assertEqual(c.put(P + path, json=d, headers=H).status_code in (404, 405), True)
            c.put(P + '/me/theme/selection', json={**d, 'subject': other}, headers=H)
            self.assertTrue(all(call.args[0] == SUB for call in m['choose'].call_args_list))
            # portal-access olmayan kullanici kendi secimini de yapamaz
            c2 = make(roles=())
            self.assertEqual(c2.get(P + '/me/theme').status_code, 403); self.assertEqual(c2.put(P + '/me/theme/selection', json=d, headers=H).status_code, 403)
        self.run_patched(body)

    def test_service_errors_map_to_status(self):
        from aidexa_people.domain import Invalid, Conflict, Missing
        from aidexa_people.theme_validation import ThemeRulesUnavailable
        c = make(); i = str(uuid4())
        for exc, code in ((Invalid('x'), 400), (Conflict('x'), 409), (Missing('x'), 404), (ThemeRulesUnavailable('x'), 503)):
            with mock.patch(T + 'publish', side_effect=exc):
                self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/publish', json={'version': 1, 'activeVersion': 0}, headers=H).status_code, code)

    def test_real_service_rejects_extra_fields_before_db(self):
        """Gercek Theme: shape kontrolu veritabanindan once; store=object() oldugu icin DB'ye ulasilirsa 500 olurdu."""
        c = make()
        r = c.put(P + '/me/theme/selection', json={'area': 'color', 'scope': 'v10', 'revisionId': None, 'subject': 'baska'}, headers=H); self.assertEqual(r.status_code, 400)
        r = c.put(P + '/me/theme/selection', json={'area': 'typography', 'scope': 'web', 'revisionId': None}, headers=H); self.assertEqual(r.status_code, 400)
        r = c.post(P + '/admin/theme/revisions', json={'area': 'color', 'scope': 'login', 'name': 'X'}, headers=H); self.assertEqual(r.status_code, 400)
        r = c.post(P + '/admin/theme/revisions', json={'area': 'color', 'scope': 'v10', 'name': 'X', 'css': 'body{}'}, headers=H); self.assertEqual(r.status_code, 400)
        r = c.post(P + '/admin/theme/preview', json={'area': 'color', 'scope': 'v10', 'overrides': {'text': 'url(x)'}}, headers=H)
        self.assertEqual(r.status_code, 200); self.assertEqual(r.get_json()['report']['errors'][0]['code'], 'INVALID_COLOR'); self.assertFalse(r.get_json()['publishable'])
        r = c.post(P + '/admin/theme/active/color/v10/rollback', json={'activeVersion': 1}, headers=H); self.assertEqual(r.status_code, 400)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class ThemeFeatureFlag(unittest.TestCase):
    """A-111: AIDEXA_THEME_ENABLED yalniz tam '1' iken tema uclari kayitlidir; degilse 404 ve servise hic gidilmez."""
    def test_disabled_for_every_value_except_one(self):
        ps = {m: mock.patch(T + m, return_value={'ok': True}) for m in ADMIN_METHODS + ('me', 'choose')}
        ms = {m: p.start() for m, p in ps.items()}
        try:
            for env in ({}, {'AIDEXA_THEME_ENABLED': ''}, {'AIDEXA_THEME_ENABLED': '0'}, {'AIDEXA_THEME_ENABLED': 'true'}, {'AIDEXA_THEME_ENABLED': 'yes'}, {'AIDEXA_THEME_ENABLED': ' 1'}):
                with mock.patch.dict(os.environ, env, clear=True):
                    c = make(flag=None); i = str(uuid4())
                    for call in admin_calls(c, i):
                        self.assertEqual(call().status_code, 404, env)
                    self.assertEqual(c.get(P + '/me/theme').status_code, 404, env)
                    self.assertEqual(c.put(P + '/me/theme/selection', json={'area': 'color', 'scope': 'v10', 'revisionId': None}, headers=H).status_code, 404, env)
                    self.assertEqual(c.post(P + '/admin/theme/revisions/' + i + '/approve', json={'version': 2}, headers=H).status_code, 404, env)
            for name, m in ms.items(): m.assert_not_called()
        finally:
            for p in ps.values(): p.stop()

    def test_enabled_only_with_exact_one(self):
        with mock.patch.dict(os.environ, ON, clear=True):
            with mock.patch(T + 'admin_list', return_value={'items': [], 'active': [], 'catalog': {}}) as lst:
                self.assertEqual(make(flag=None).get(P + '/admin/theme').status_code, 200); lst.assert_called_once()
            with mock.patch(T + 'me', return_value={'effective': [], 'options': []}):
                self.assertEqual(make(flag=None).get(P + '/me/theme').status_code, 200)


if __name__ == '__main__': unittest.main()
