"""A-25/A-26/A-27: birim turu uclari ve put_unit dogrulamasi (veritabani yok; sahte Store ve sahte baglanti)."""
import importlib.util, time, unittest
from uuid import uuid4

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'
SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'
ACR = 'aidexa-mfa'


class FakeStore:
    def __init__(self): self.calls = []
    def list_unit_types(self): return [{'id': str(uuid4()), 'code': 'BIRIM', 'name': 'Birim', 'default_manager_title': 'Birim Sorumlusu', 'sort_order': 80, 'active': True, 'version': 1, 'unit_count': 0}]
    def put_unit_type(self, actor, ident, d): self.calls.append(('put', actor, ident, d)); return {'id': ident, 'version': 1}
    def delete_unit_type(self, actor, ident, d): self.calls.append(('delete', actor, ident, d)); return {'deleted': True}
    def list_units(self): return []


def make(roles=('portal-access', 'portal-admin'), auth_age=10):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}
    store = FakeStore()
    register(app, store, lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s:
        s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c, store


H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}
TYPE = dict(code='BIRIM', name='Birim', defaultManagerTitle='Birim Sorumlusu', sortOrder=80, active=True, version=None)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class UnitTypeEndpointTests(unittest.TestCase):
    def test_admin_lists_types(self):
        c, _ = make(); r = c.get('/panel/people-v1/admin/unit-types')
        self.assertEqual(r.status_code, 200); self.assertEqual(r.get_json()['items'][0]['default_manager_title'], 'Birim Sorumlusu')
        self.assertIn('no-store', r.headers['Cache-Control'])

    def test_non_admin_and_stale_mfa_forbidden_for_every_method(self):
        for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
            c, st = make(**kw); u = '/panel/people-v1/admin/unit-types'; i = u + '/' + str(uuid4())
            self.assertEqual(c.get(u).status_code, 403)
            self.assertEqual(c.put(i, json=TYPE, headers=H).status_code, 403)
            self.assertEqual(c.delete(i, json={'version': 1}, headers=H).status_code, 403)
            self.assertEqual(st.calls, [])

    def test_writes_need_csrf_and_origin(self):
        c, st = make(); i = '/panel/people-v1/admin/unit-types/' + str(uuid4())
        self.assertEqual(c.put(i, json=TYPE).status_code, 403)
        self.assertEqual(c.put(i, json=TYPE, headers={**H, 'X-CSRF-Token': 'x' * 32}).status_code, 403)
        self.assertEqual(c.delete(i, json={'version': 1}, headers={'Origin': 'https://evil.test', 'X-CSRF-Token': 'c' * 32}).status_code, 403)
        self.assertEqual(st.calls, [])

    def test_admin_write_and_delete_reach_store(self):
        c, st = make(); i = str(uuid4()); u = '/panel/people-v1/admin/unit-types/' + i
        self.assertEqual(c.put(u, json=TYPE, headers=H).status_code, 200)
        self.assertEqual(c.delete(u, json={'version': 1}, headers=H).status_code, 200)
        self.assertEqual([x[0] for x in st.calls], ['put', 'delete']); self.assertEqual(st.calls[0][1], SUB)


class FakeConn:
    """psycopg baglantisi taklidi: sorgu metnine gore hazir satir doner; yazma sorgularini kaydeder."""
    def __init__(self, rows): self.rows = rows; self.sql = []
    def execute(self, q, p=None):
        self.sql.append(q); outer = self
        class R:
            def fetchone(s):
                for k, v in outer.rows.items():
                    if k in q: return v
            def fetchall(s): return []
        return R()
    def __enter__(self): return self
    def __exit__(self, *a): return False


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class PutUnitValidationTests(unittest.TestCase):
    def store(self, rows):
        from aidexa_people.db import Store
        s = Store('unused'); conn = FakeConn(rows); s.tx = lambda: conn; return s, conn

    def unit(self, **kw): return dict(code='X1', name='Test', parentId=None, active=True, version=None, **kw)

    def test_legacy_payload_still_accepted(self):
        s, conn = self.store({'INSERT INTO aidexa_people.units': {'id': 1, 'version': 1}})
        self.assertEqual(s.put_unit('a', str(uuid4()), self.unit())['version'], 1)

    def test_unknown_field_rejected(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({})
        with self.assertRaises(Invalid): s.put_unit('a', str(uuid4()), self.unit(extra=1))

    def test_functional_unit_cannot_be_self(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({}); i = str(uuid4())
        with self.assertRaises(Invalid): s.put_unit('a', i, self.unit(functionalUnitId=i))

    def test_inactive_or_missing_type_rejected(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({})  # tur sorgusu satir donmez -> aktif tur yok
        with self.assertRaises(Invalid): s.put_unit('a', str(uuid4()), self.unit(typeId=str(uuid4())))

    def test_missing_functional_unit_and_manager_rejected(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({'FROM aidexa_people.unit_types WHERE id': {'x': 1}})
        with self.assertRaises(Invalid): s.put_unit('a', str(uuid4()), self.unit(typeId=str(uuid4()), functionalUnitId=str(uuid4())))
        s, _ = self.store({'FROM aidexa_people.person WHERE subject': None})
        with self.assertRaises(Invalid): s.put_unit('a', str(uuid4()), self.unit(managerSubject='yok'))

    def test_bad_values_rejected(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({})
        for bad in (dict(typeId='x'), dict(managerTitle=5), dict(managerTitle='a' * 101), dict(managerSubject='bad subject!'), dict(functionalUnitId='zz')):
            with self.subTest(bad=bad), self.assertRaises(Invalid): s.put_unit('a', str(uuid4()), self.unit(**bad))

    def test_unit_type_validation(self):
        from aidexa_people.domain import Invalid
        s, _ = self.store({}); base = dict(TYPE)
        for bad in (dict(code='kucuk'), dict(code=''), dict(name=' '), dict(defaultManagerTitle=''), dict(sortOrder=-1), dict(sortOrder='1'), dict(sortOrder=True), dict(active=1)):
            with self.subTest(bad=bad), self.assertRaises(Invalid): s.put_unit_type('a', str(uuid4()), {**base, **bad})

    def test_unit_row_effective_title(self):
        from aidexa_people.db import unit_row
        base = dict(id=1, code='c', name='n', parent_id=None, active=True, version=1, unit_type_id=None, manager_title_raw=None, manager_subject=None, functional_unit_id=None,
                    type_name=None, type_default_title=None, type_active=None, manager_first=None, manager_last=None, functional_code=None, functional_name=None, city_code=None, hazard_class=None)
        self.assertIsNone(unit_row(base)['manager_title']); self.assertIsNone(unit_row(base)['unit_type'])
        r = unit_row({**base, 'unit_type_id': 5, 'type_name': 'Müdürlük', 'type_default_title': 'Müdür', 'type_active': True})
        self.assertEqual((r['manager_title'], r['manager_title_raw'], r['unit_type']['name']), ('Müdür', None, 'Müdürlük'))
        r = unit_row({**base, 'unit_type_id': 5, 'type_name': 'Birim', 'type_default_title': 'Birim Sorumlusu', 'manager_title_raw': 'Danışman', 'manager_subject': 's', 'manager_first': 'Ay', 'manager_last': 'Ça', 'functional_unit_id': 9, 'functional_code': 'F', 'functional_name': 'Fon'})
        self.assertEqual((r['manager_title'], r['manager_title_raw'], r['manager_person']['name'], r['functional_unit']['code']), ('Danışman', 'Danışman', 'Ay Ça', 'F'))


if __name__ == '__main__': unittest.main()
