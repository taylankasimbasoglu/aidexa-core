"""A-30/A-37: katalog ve toplu egitim girisi uclari yalniz yonetici+MFA; yazma icin CSRF/Origin gerekir (veritabani yok; servis metotlari taklit edilir)."""
import importlib.util, time, unittest
from unittest import mock
from uuid import uuid4

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}
P = '/panel/people-v1/admin/'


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
class TrainingEndpoints(unittest.TestCase):
    def calls(self, c, i):
        out = []
        for name in ('trainings', 'competencies'):
            b = P + name
            out += [lambda b=b: c.get(b), lambda b=b: c.post(b, json={'name': 'X', 'groupId': str(uuid4())}, headers=H), lambda b=b: c.put(b + '/' + i, json={'version': 1}, headers=H),
                    lambda b=b: c.post(b + '/' + i + '/merge', json={'targetId': str(uuid4()), 'version': 1}, headers=H), lambda b=b: c.delete(b + '/' + i, json={'version': 1}, headers=H)]
        out += [lambda: c.get(P + 'training-sessions'), lambda: c.get(P + 'training-sessions/' + i), lambda: c.put(P + 'training-sessions/' + i, json={}, headers=H), lambda: c.get(P + 'training-report'),
                lambda: c.get(P + 'training-lookup/unit?unit_id=' + i), lambda: c.post(P + 'training-lookup/registry', json={'registryNos': 'P3407001'}, headers=H), lambda: c.get('/personel/egitim')]
        return out

    def patches(self):
        names = ['catalog', 'add', 'update', 'merge', 'delete']
        ps = [mock.patch('aidexa_people.catalog.Catalog.' + n) for n in names]
        ps += [mock.patch('aidexa_people.training_sessions.TrainingSessions.' + n) for n in ('list', 'get', 'put', 'report', 'unit_members', 'resolve_registry')]
        return ps

    def test_non_admin_and_stale_mfa_forbidden(self):
        mocks = [p.start() for p in self.patches()]; self.addCleanup(mock.patch.stopall)
        for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
            c = make(**kw)
            for call in self.calls(c, str(uuid4())):
                self.assertNotEqual(call().status_code, 200)
        for m in mocks: m.assert_not_called()

    def test_writes_need_csrf_and_origin(self):
        mocks = [p.start() for p in self.patches()]; self.addCleanup(mock.patch.stopall); c = make(); i = str(uuid4())
        for url, method in ((P + 'trainings', 'post'), (P + 'competencies', 'post'), (P + 'training-sessions/' + i, 'put'), (P + 'training-lookup/registry', 'post')):
            f = getattr(c, method)
            self.assertEqual(f(url, json={'a': 1}).status_code, 403)
            self.assertEqual(f(url, json={'a': 1}, headers={**H, 'X-CSRF-Token': 'x' * 32}).status_code, 403)
            self.assertEqual(f(url, json={'a': 1}, headers={'Origin': 'https://evil.test', 'X-CSRF-Token': 'c' * 32}).status_code, 403)
        for m in mocks: m.assert_not_called()

    def test_admin_calls_reach_services(self):
        i = str(uuid4()); c = make()
        with mock.patch('aidexa_people.catalog.Catalog.catalog', return_value={'groups': [], 'items': []}) as cat, mock.patch('aidexa_people.catalog.Catalog.add', return_value={'created': True, 'id': i}) as add, \
             mock.patch('aidexa_people.catalog.Catalog.update', return_value={'id': i}) as upd, mock.patch('aidexa_people.catalog.Catalog.merge', return_value={'moved': 0}) as mer, mock.patch('aidexa_people.catalog.Catalog.delete', return_value={'deleted': True}) as dele, \
             mock.patch('aidexa_people.training_sessions.TrainingSessions.put', return_value={'id': i}) as sput, mock.patch('aidexa_people.training_sessions.TrainingSessions.resolve_registry', return_value={'matched': []}) as reg, \
             mock.patch('aidexa_people.training_sessions.TrainingSessions.unit_members', return_value={'items': []}) as unit, mock.patch('aidexa_people.training_sessions.TrainingSessions.report', return_value={'items': []}) as rep, \
             mock.patch('aidexa_people.training_sessions.TrainingSessions.list', return_value={'items': []}) as lst:
            r = c.get(P + 'trainings?all=1'); self.assertEqual(r.status_code, 200); self.assertIn('no-store', r.headers['Cache-Control']); cat.assert_called_with(include_inactive=True)
            self.assertEqual(c.get(P + 'competencies').status_code, 200); cat.assert_called_with(include_inactive=False)
            for name in ('trainings', 'competencies'):
                b = P + name
                for call in (lambda: c.post(b, json={'name': 'X', 'groupId': i}, headers=H), lambda: c.put(b + '/' + i, json={'version': 1}, headers=H), lambda: c.post(b + '/' + i + '/merge', json={'targetId': i, 'version': 1}, headers=H), lambda: c.delete(b + '/' + i, json={'version': 1}, headers=H)):
                    self.assertEqual(call().status_code, 200)
            self.assertEqual(add.call_count, 2); self.assertEqual(add.call_args.args[0], SUB); self.assertEqual(upd.call_args.args[1], i); self.assertEqual(mer.call_args.args[1], i); self.assertEqual(dele.call_args.args[1], i)
            self.assertEqual(c.put(P + 'training-sessions/' + i, json={'x': 1}, headers=H).status_code, 200); self.assertEqual(sput.call_args.args[:2], (SUB, i))
            self.assertEqual(c.post(P + 'training-lookup/registry', json={'registryNos': 'P3407001\nP3407002'}, headers=H).status_code, 200); reg.assert_called_with('P3407001\nP3407002')
            self.assertEqual(c.post(P + 'training-lookup/registry', json={'registryNos': 'x', 'extra': 1}, headers=H).status_code, 400)
            self.assertEqual(c.get(P + 'training-lookup/unit?unit_id=%s&sub=1' % i).status_code, 200); unit.assert_called_with(i, True)
            self.assertEqual(c.get(P + 'training-report?from=2026-01-01').status_code, 200); self.assertEqual(rep.call_args.args[0]['from'], '2026-01-01')
            self.assertEqual(c.get(P + 'training-sessions?page=2').status_code, 200); self.assertEqual(lst.call_args.args[1], 2)

    def test_ui_page_served_with_csp(self):
        c = make(); r = c.get('/personel/egitim'); self.assertEqual(r.status_code, 200); self.assertIn(b'training.js', r.data); self.assertIn("script-src 'self'", r.headers['Content-Security-Policy'])
        for a in ('training.js', 'training.css'): self.assertEqual(c.get('/panel/people-v1/ui/' + a).status_code, 200, a)


if __name__ == '__main__': unittest.main()
