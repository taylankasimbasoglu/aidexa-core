"""DS-07 / EXA-64 (2dd514c2, 8db1b6ad): logo uclari. Veritabani yok; yukleme dogrulamasi veritabanindan once calisir.
Kabul: anahtar kapaliyken yonetici logo ucu 404; herkese acik logo anahtar kapaliyken fabrika logosu doner;
yukleme oturum, CSRF ve hata kodu (code) ister."""
import base64, importlib.util, io, os, time, unittest
from unittest import mock

MISSING = [m for m in ('flask', 'psycopg', 'PIL') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}
P = '/panel/people-v1'
ON = {'AIDEXA_THEME_ENABLED': '1'}


def make(flag=True):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - 10}
    env = ON if flag else {}
    with mock.patch.dict(os.environ, env, clear=False):
        if not flag: os.environ.pop('AIDEXA_THEME_ENABLED', None)
        register(app, object(), lambda: {'portal-access', 'portal-admin'}, lambda: claims, lambda s: False, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


@unittest.skipIf(MISSING, 'Flask, psycopg ve Pillow gerekli')
class LogoApi(unittest.TestCase):
    def test_admin_logo_is_404_when_flag_off(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('AIDEXA_THEME_ENABLED', None)
            c = make(flag=False)
            self.assertEqual(c.get(P + '/admin/theme/logo').status_code, 404)
            self.assertEqual(c.post(P + '/admin/theme/logo/revisions', json={'contentBase64': 'AAAA'}, headers=H).status_code, 404)

    def test_public_logo_falls_back_to_factory_when_flag_off(self):
        os.environ.pop('AIDEXA_THEME_ENABLED', None)
        c = make(flag=False)
        r = c.get(P + '/brand/logo.png')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, 'image/png')
        self.assertTrue(r.headers['ETag'].startswith('"'))
        self.assertIn('max-age=300', r.headers['Cache-Control'])

    def test_upload_requires_csrf(self):
        c = make()
        r = c.post(P + '/admin/theme/logo/revisions', json={'contentBase64': 'AAAA'})
        self.assertEqual(r.status_code, 403)

    def test_bad_base64_returns_code(self):
        c = make()
        r = c.post(P + '/admin/theme/logo/revisions', json={'contentBase64': '%%%'}, headers=H)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()['code'], 'LOGO_BAD_ENCODING')

    def test_jpeg_upload_rejected_with_code(self):
        from PIL import Image
        buf = io.BytesIO(); Image.new('RGB', (600, 600)).save(buf, 'JPEG')
        c = make()
        r = c.post(P + '/admin/theme/logo/revisions', json={'contentBase64': base64.b64encode(buf.getvalue()).decode(), 'name': 'Deneme'}, headers=H)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()['code'], 'LOGO_NOT_PNG')

    def test_opaque_png_rejected_with_code(self):
        from PIL import Image
        buf = io.BytesIO(); Image.new('RGB', (600, 600), (1, 2, 3)).save(buf, 'PNG')
        c = make()
        r = c.post(P + '/admin/theme/logo/revisions', json={'contentBase64': base64.b64encode(buf.getvalue()).decode()}, headers=H)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()['code'], 'LOGO_NOT_TRANSPARENT')


if __name__ == '__main__':
    unittest.main()
