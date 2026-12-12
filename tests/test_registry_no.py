"""A-24: sicil numarasi bicim dogrulamasi, uc korumalari ve put_person/oneri sozlesmesi (veritabani yok)."""
import importlib.util, time, unittest
from uuid import uuid4
from aidexa_people.domain import Invalid, registry_no

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}


class FormatTests(unittest.TestCase):
    def test_valid(self):
        for v in ('P3407001', 'P0034999', ' P0034001 '): self.assertEqual(registry_no(v), v.strip())
    def test_invalid_format(self):
        for v in ('p3407001', 'P340700', 'P34070011', 'X3407001', 'P34O7001', 'P3407 01', 5, [], True):
            with self.subTest(v=v), self.assertRaises(Invalid) as e: registry_no(v)
            self.assertEqual(str(e.exception), 'Biçim P + 7 rakam olmalı (örn. P3407001)')
    def test_missing(self):
        for v in (None, '', '   '):
            with self.subTest(v=v), self.assertRaises(Invalid) as e: registry_no(v)
            self.assertEqual(str(e.exception), 'Personel Sicil Numarası zorunludur')
        self.assertIsNone(registry_no(None, required=False))


class FakeStore:
    def __init__(self): self.calls = []
    def put_person(self, actor, sub, d, require_registry_no=False): self.calls.append(('put', require_registry_no)); return {'version': 1}
    def suggest_registry_no(self, unit_id): self.calls.append(('suggest', unit_id)); return {'suggestion': 'P0034001', 'placeCode': '0034', 'warning': None}


def make(roles=('portal-access', 'portal-admin'), auth_age=10):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}; st = FakeStore()
    register(app, st, lambda: set(roles), lambda: claims, lambda s: True, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c, st


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class GuardTests(unittest.TestCase):
    URL = '/panel/people-v1/admin/registry-no/suggest?unit_id=' + str(uuid4())
    def test_admin_suggest(self):
        c, st = make(); r = c.get(self.URL); self.assertEqual(r.status_code, 200); self.assertEqual(r.get_json()['suggestion'], 'P0034001'); self.assertEqual(st.calls[0][0], 'suggest')
    def test_non_admin_and_stale_mfa_forbidden(self):
        for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
            c, st = make(**kw); self.assertEqual(c.get(self.URL).status_code, 403); self.assertEqual(st.calls, [])
    def test_person_write_requires_registry_and_admin(self):
        body = dict(first='A', last='B', title='', unitId=None, start=None, type='staff', active=True, version=None)
        c, st = make(); self.assertEqual(c.put('/panel/people-v1/admin/people/kc-1', json=body, headers=H).status_code, 200); self.assertEqual(st.calls, [('put', True)])
        for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
            c, st = make(**kw); self.assertEqual(c.put('/panel/people-v1/admin/people/kc-1', json=body, headers=H).status_code, 403); self.assertEqual(st.calls, [])


if __name__ == '__main__': unittest.main()
