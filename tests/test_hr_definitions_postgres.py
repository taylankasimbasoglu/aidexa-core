"""EXA-121 2. aşama: vekalet (049) ve İK tanımları (050); gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.delegations import Delegations
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.hr_definitions import HrDefinitions, RULE


def gun(n): return (today() + timedelta(days=n)).isoformat()


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class HrDefinitionsPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.h = HrDefinitions(self.s); self.v = Delegations(self.s)
        self.units = [u for u in self.s.list_units() if u['active']]; self.unit = next(u for u in self.units if u['parent_id'])
        self.temizle(); self.addCleanup(self.temizle)

    def temizle(self):
        with self.s.tx() as c: c.execute('DELETE FROM aidexa_people.hr_definition')

    def person(self, unit=None, typ='staff'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=str(unit or self.unit['id']) if typ == 'staff' else None, start='2020-01-01' if typ == 'staff' else None, type=typ, active=True, version=None))
        return sub

    def put(self, kind, data, ident=None, version=None, active=True):
        ident = ident or str(uuid4()); return ident, self.h.put('test-admin', kind, ident, dict(version=version, active=active, data=data))['version']

    def rows(self, kind): return [r for r in self.h.listing()['items'] if r['kind'] == kind]

    def test_worktime_shift_unit_chain(self):
        m = lambda ad, d=False: dict(name=ad, start='09:00', end='18:00', rest=60, tolerance=10, days=5, default=d)
        a, _ = self.put('worktime', m('Birinci'))
        self.assertTrue(self.rows('worktime')[0]['data']['default'])  # ilk şablon varsayılan olur
        with self.assertRaises(Conflict): self.put('worktime', m('BİRİNCİ'))
        b, _ = self.put('worktime', m('İkinci', True))
        self.assertEqual({r['id']: (r['data']['default'], r['version']) for r in self.rows('worktime')}, {a: (False, 2), b: (True, 1)})
        for f in (lambda: self.put('worktime', m('İkinci', True), b, 1, False), lambda: self.put('worktime', m('İkinci'), b, 1), lambda: self.h.delete('test-admin', 'worktime', b, {'version': 1}), lambda: self.put('worktime', m('Birinci'), a, 1)):
            with self.assertRaises(Conflict): f()
        s, _ = self.put('shift', dict(name='Gece', start='22:00', end='06:00', rest=60, worktimeId=a))
        with self.assertRaises(Invalid): self.put('shift', dict(name='Yok', start='22:00', end='06:00', rest=60, worktimeId=str(uuid4())))
        with self.assertRaises(Conflict): self.h.delete('test-admin', 'worktime', a, {'version': 2})
        with self.assertRaises(Conflict): self.put('worktime', m('Birinci'), a, 2, False)
        x, _ = self.put('shift_unit', dict(unitId=str(self.unit['id']), shiftId=s, starts=gun(0)))
        with self.assertRaises(Conflict): self.put('shift_unit', dict(unitId=str(self.unit['id']), shiftId=s, starts=gun(3)))
        with self.assertRaises(Invalid): self.put('shift_unit', dict(unitId=str(uuid4()), shiftId=s, starts=gun(0)))
        with self.assertRaises(Conflict): self.h.delete('test-admin', 'shift', s, {'version': 1})
        with self.assertRaises(Missing): self.h.delete('test-admin', 'shift', x, {'version': 1})
        for k, i, v in (('shift_unit', x, 1), ('shift', s, 1), ('worktime', a, 2)): self.h.delete('test-admin', k, i, {'version': v})
        with self.assertRaises(Conflict): self.put('worktime', m('Birinci'), a, 2)  # silinmiş kayıt
        log = self.h.listing()['log']; self.assertEqual([(l['kind'], l['action']) for l in log[:3]], [('worktime', 'delete'), ('shift', 'delete'), ('shift_unit', 'delete')])
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            self.assertEqual([r[0] for r in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s ORDER BY id', (s,)).fetchall()], ['hr_definition.shift.add', 'hr_definition.shift.delete'])

    def test_reader_deleted_only_when_off(self):
        d = dict(name='Ana kapı', unitId=str(self.unit['id']), state='on'); i, v = self.put('reader', d)
        with self.assertRaises(Conflict): self.h.delete('test-admin', 'reader', i, {'version': v})
        _, v = self.put('reader', dict(d, state='off'), i, v); self.h.delete('test-admin', 'reader', i, {'version': v}); self.assertEqual(self.rows('reader'), [])

    def test_component_audience_uses_parent_units(self):
        ic, dis = self.person(), self.person(next(u['id'] for u in self.units if not u['parent_id']))
        k = dict(name='support', on=True, hideable=False, ownerUnitId=None, all=False, unitIds=[str(self.unit['parent_id'])])
        i, v = self.put('component', k)
        if self.unit['parent_id'] != next(u['id'] for u in self.units if not u['parent_id']): self.assertEqual(self.h.cards(dis)['hidden'], ['support'])
        self.assertEqual(self.h.cards(ic), {'hidden': [], 'locked': ['support']})
        self.put('component', dict(k, on=False), i, v); self.assertEqual(self.h.cards(ic), {'hidden': ['support'], 'locked': []})
        self.assertEqual(self.s.snapshot(ic)['prefs'], {})

    def test_delegation(self):
        p, v, x = self.person(), self.person(), self.person(); yeni = lambda **k: dict(dict(principal=p, deputy=v, reason='assignment', starts=gun(0), ends=gun(5)), **k)
        i = str(uuid4()); self.v.create(p, i, yeni())
        r = next(r for r in self.v.listing()['items'] if r['id'] == i); self.assertEqual((r['source'], r['status'], r['version'], r['by_first']), ('manual', 'active', 1, 'T'))
        with self.assertRaises(Conflict): self.v.create('test-admin', str(uuid4()), yeni(deputy=x, starts=gun(5), ends=gun(9)))
        with self.assertRaises(Forbidden): self.v.create('test-admin', str(uuid4()), yeni(principal=x, deputy=self.person(typ='review')))
        with self.assertRaises(Conflict): self.v.create('test-admin', str(uuid4()), yeni(principal=v, deputy=x))  # vekil yeniden vekil gösteremez
        for kendi in (x, v):  # İK yöneticisi kendisinin geçtiği kaydı açamaz
            with self.assertRaises(Forbidden): self.v.create(kendi, str(uuid4()), yeni(principal=x), own=False)
        with self.assertRaises(Forbidden): self.v.cancel(v, i, {'version': 1, 'reason': 'Görev bitti'}, own=False)
        with self.assertRaises(Conflict): self.v.cancel('test-admin', i, {'version': 2, 'reason': 'Görev bitti'})
        with self.assertRaises(Invalid): self.v.cancel('test-admin', i, {'version': 1, 'reason': 'a'})
        self.v.cancel('test-admin', i, {'version': 1, 'reason': 'Görev bitti'})
        with self.assertRaises(Conflict): self.v.cancel('test-admin', i, {'version': 2, 'reason': 'Görev bitti'})
        self.put('delegation_rule', dict(RULE, maxDays=3, overLimit=False))
        with self.assertRaises(Invalid): self.v.create('test-admin', str(uuid4()), yeni())
        self.v.create('test-admin', str(uuid4()), yeni(ends=gun(2)))
        with self.s.tx() as c:  # vekalet hiçbir görev yetkisi oluşturmaz
            self.assertFalse(c.execute('SELECT 1 FROM aidexa_people.duty_assignment WHERE subject=ANY(%s)', ([p, v],)).fetchone())


if __name__ == '__main__': unittest.main()
