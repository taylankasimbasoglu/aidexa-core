"""A-32: unvan uclari yalniz yonetici+MFA, yazma icin CSRF/Origin gerekir (veritabani yok; Titles metotlari taklit edilir)."""
import importlib.util, time, unittest
from unittest import mock
from uuid import uuid4

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}


def make(roles=('portal-access', 'portal-admin'), auth_age=10):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}
    register(app, object(), lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class TitleEndpoints(unittest.TestCase):
    P = '/panel/people-v1/admin/titles'

    def calls(self, c, i):
        return [lambda: c.get(self.P), lambda: c.post(self.P, json={'name': 'X', 'groupId': str(uuid4())}, headers=H), lambda: c.put(self.P + '/' + i, json={'version': 1}, headers=H),
                lambda: c.post(self.P + '/' + i + '/merge', json={'targetId': str(uuid4()), 'version': 1}, headers=H), lambda: c.delete(self.P + '/' + i, json={'version': 1}, headers=H)]

    def test_non_admin_and_stale_mfa_forbidden(self):
        with mock.patch('aidexa_people.titles.Titles.catalog') as cat, mock.patch('aidexa_people.titles.Titles.add') as add, mock.patch('aidexa_people.titles.Titles.update') as upd, mock.patch('aidexa_people.titles.Titles.merge') as mer, mock.patch('aidexa_people.titles.Titles.delete') as dele:
            for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
                c = make(**kw)
                for call in self.calls(c, str(uuid4())): self.assertEqual(call().status_code, 403)
            for m in (cat, add, upd, mer, dele): m.assert_not_called()

    def test_writes_need_csrf_and_origin(self):
        c = make(); i = str(uuid4())
        with mock.patch('aidexa_people.titles.Titles.add') as add, mock.patch('aidexa_people.titles.Titles.delete') as dele:
            self.assertEqual(c.post(self.P, json={'name': 'X', 'groupId': i}).status_code, 403)
            self.assertEqual(c.post(self.P, json={'name': 'X', 'groupId': i}, headers={**H, 'X-CSRF-Token': 'x' * 32}).status_code, 403)
            self.assertEqual(c.delete(self.P + '/' + i, json={'version': 1}, headers={'Origin': 'https://evil.test', 'X-CSRF-Token': 'c' * 32}).status_code, 403)
            add.assert_not_called(); dele.assert_not_called()

    def test_admin_calls_reach_titles(self):
        c = make(); i = str(uuid4())
        with mock.patch('aidexa_people.titles.Titles.catalog', return_value={'groups': [], 'items': []}) as cat, mock.patch('aidexa_people.titles.Titles.add', return_value={'created': True, 'id': i}) as add, \
             mock.patch('aidexa_people.titles.Titles.update', return_value={'id': i}) as upd, mock.patch('aidexa_people.titles.Titles.merge', return_value={'moved': 0}) as mer, mock.patch('aidexa_people.titles.Titles.delete', return_value={'deleted': True}) as dele:
            r = c.get(self.P + '?all=1'); self.assertEqual(r.status_code, 200); self.assertIn('no-store', r.headers['Cache-Control']); cat.assert_called_once_with(include_inactive=True)
            for call in self.calls(c, i)[1:]: self.assertEqual(call().status_code, 200)
            self.assertEqual(add.call_args.args[0], SUB); self.assertEqual(add.call_args.args[1]['name'], 'X'); self.assertEqual(upd.call_args.args[1], i); self.assertEqual(mer.call_args.args[1], i); self.assertEqual(dele.call_args.args[1], i)


if __name__ == '__main__': unittest.main()
