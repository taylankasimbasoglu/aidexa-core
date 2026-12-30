"""Proje Studyosu kimlik ucu: oturum, modul yetkisi ve imza."""
import base64, hashlib, hmac, importlib.util, json, os, sys, unittest
from pathlib import Path
from unittest import mock

PORTAL = Path(__file__).resolve().parents[1] / 'portal'
sys.path.insert(0, str(PORTAL))
import studio_identity  # noqa: E402
sys.path.remove(str(PORTAL))
SECRET = 's' * 43
URL = '/portal-v127/studyo-kimlik'


def decode(value):
    version, body, mac = value.split('.')
    expected = hmac.new(SECRET.encode(), (version + '.' + body).encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64encode(expected).rstrip(b'=').decode() == mac
    return version, json.loads(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)))


class Signature(unittest.TestCase):
    def test_format_matches_the_studio(self):
        # Ayni beklenen deger studyo deposundaki portal-identity testinde de denetlenir (iki dil, tek bicim).
        value = studio_identity.sign(SECRET, 'kisi-1', 'İpek Öğüt', False, now=1800000000)
        self.assertEqual(decode(value), ('v1', {'sub': 'kisi-1', 'name': 'İpek Öğüt', 'admin': False, 'iat': 1800000000, 'exp': 1800000060}))
        self.assertEqual(value, 'v1.eyJzdWIiOiJraXNpLTEiLCJuYW1lIjoixLBwZWsgw5bEn8O8dCIsImFkbWluIjpmYWxzZSwiaWF0IjoxODAwMDAwMDAwLCJleHAiOjE4MDAwMDAwNjB9.YjeKT7oLeXfz4bZOMSWpw32I6uYjGEztlC--U8By25A')

    def test_name_is_cleaned_and_bad_secret_is_refused(self):
        self.assertEqual(studio_identity.clean_name(' A\r\nB\x00  C '), 'A B C')
        self.assertEqual(studio_identity.clean_name(None), 'Kullanıcı')
        self.assertEqual(len(studio_identity.clean_name('a' * 500)), 200)
        for bad in ('', 'kisa', None, 's' * 42 + '\n'):
            with self.assertRaises(ValueError):
                studio_identity.sign(bad, 'u', 'A', False)


@unittest.skipIf(importlib.util.find_spec('flask') is None, 'bagimlilik eksik: flask')
class Endpoint(unittest.TestCase):
    def make(self, roles, secret=SECRET, login=True, liste=None):
        from flask import Flask
        sys.path.insert(0, str(PORTAL))
        try:
            sys.modules.pop('portal_backend', None)
            import portal_backend
        finally:
            sys.path.remove(str(PORTAL))
        app = Flask('t', template_folder=str(PORTAL)); app.secret_key = 'test'
        app.add_url_rule('/panel', 'panel', lambda: 'eski')
        with mock.patch.dict(os.environ, {'AIDEXA_STUDYO_SECRET': secret}):
            portal_backend.register(app, lambda: roles)
        if liste: app.extensions['aidexa_kisi_listesi'] = liste
        c = app.test_client()
        if login:
            with c.session_transaction() as s:
                s['sub'] = 'kisi-1'; s['access_token'] = 'at'; s['name'] = 'İpek Öğüt'; s['csrf'] = 'c' * 32
        return c

    def test_permitted_user_gets_signed_identity(self):
        r = self.make({'portal-access', 'access-project-proposal-studio'}).get(URL)
        self.assertEqual((r.status_code, r.headers['Cache-Control'], r.data), (204, 'no-store', b''))
        data = decode(r.headers['X-Aidexa-Identity'])[1]
        self.assertEqual((data['sub'], data['name'], data['admin'], data['exp'] - data['iat']), ('kisi-1', 'İpek Öğüt', False, 60))
        r = self.make({'portal-access', 'portal-admin', 'access-project-proposal-studio'}).get(URL)
        self.assertIs(decode(r.headers['X-Aidexa-Identity'])[1]['admin'], True)

    def test_others_are_refused_without_identity(self):
        for roles, login, want in ((set(), True, 403), ({'portal-access'}, True, 403), ({'portal-access', 'portal-admin'}, True, 403),
                                   ({'access-project-proposal-studio'}, True, 403), (None, True, 401), ({'portal-access', 'access-project-proposal-studio'}, False, 401)):
            r = self.make(roles, login=login).get(URL)
            self.assertEqual(r.status_code, want, (roles, login))
            self.assertNotIn('X-Aidexa-Identity', r.headers)

    def test_endpoint_is_absent_without_secret_and_bad_secret_stops_start(self):
        self.assertEqual(self.make({'portal-access', 'access-project-proposal-studio'}, secret='').get(URL).status_code, 404)
        with self.assertRaises(RuntimeError):
            self.make({'portal-access'}, secret='kisa')

    def test_people_list_uses_the_same_permission(self):
        """A-285: kişi listesi yalnız stüdyoyu açabilen kişiye verilir; personel modülü yoksa ya da okunamıyorsa 503."""
        adres = '/portal-v127/studyo-kisiler'; acik = {'portal-access', 'access-project-proposal-studio'}; soran = []
        def liste(sub): soran.append(sub); return {'ben': None, 'kisiler': []}
        r = self.make(acik, liste=liste).get(adres)
        self.assertEqual((r.status_code, r.headers['Cache-Control'], r.get_json(), soran), (200, 'no-store', {'ben': None, 'kisiler': []}, ['kisi-1']))
        for roles, login, want in (({'portal-access'}, True, 403), ({'portal-access', 'portal-admin'}, True, 403), (None, True, 401), (acik, False, 401)):
            self.assertEqual(self.make(roles, login=login, liste=liste).get(adres).status_code, want, (roles, login))
        self.assertEqual(len(soran), 1)
        self.assertEqual(self.make(acik).get(adres).status_code, 503)
        def bozuk(sub): raise RuntimeError('gizli ayrıntı')
        r = self.make(acik, liste=bozuk).get(adres); self.assertEqual(r.status_code, 503); self.assertNotIn('gizli', r.get_data(as_text=True))
        self.assertEqual(self.make(acik, secret='', liste=liste).get(adres).status_code, 404)


if __name__ == '__main__':
    unittest.main()
