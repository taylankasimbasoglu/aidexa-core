"""EXA-121: Giriş-Çıkış; gerçek PostgreSQL (CI, tek kullanımlık veritabanı). Saat sabittir: 16 Aralık 2026 Çarşamba 14:20."""
import os, unittest
from datetime import date
from unittest import mock
from uuid import uuid4
import psycopg
from aidexa_people import attendance as at
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing
from test_attendance import NOW, duz, elle, mesai

GUN = date(2026, 12, 15)


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class AttendancePostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.a = at.Attendance(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id'])
        p = mock.patch.object(at, 'clock', lambda: NOW); p.start(); self.addCleanup(p.stop)
    def person(self, start='2020-01-01'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='Yui', last='Abe', title='', unitId=self.unit, start=start, type='staff', active=True, version=None)); return sub
    def put(self, fn, d, actor='test-hr'): i = str(uuid4()); fn(actor, i, d); return i
    def day(self, sub, d=GUN): return next((x for x in self.a.snapshot()['days'] if x['subject'] == sub and x['day'] == d), None)
    def row(self, k, i): return next(x for x in self.a.snapshot()[k] if str(x['id']) == i)

    def test_entry_history_and_undo(self):
        u = self.person(); E = self.a.put_entry; e = lambda **k: elle(subject=u, day='2026-12-15', **k)  # noqa: E731
        i = self.put(E, e(**{'in': '09:34'})); self.assertEqual((self.day(u)['in'], self.day(u)['version']), ('09:34', 1))
        with self.assertRaises(Conflict): self.put(E, e(**{'in': '09:00'}))           # sürüm verilmedi
        with self.assertRaises(Invalid): self.put(E, e(**{'in': None, 'out': '09:00'}, version=1))
        j = self.put(E, e(**{'in': None, 'out': '18:00'}, version=1)); self.assertEqual((self.day(u)['in'], self.day(u)['out']), ('09:34', '18:00'))
        with self.assertRaises(Conflict): E('test-hr', j, e(**{'in': None, 'out': '18:30'}, version=2))  # aynı kimlik ikinci kez yazılmaz
        self.assertEqual(self.day(u)['out'], '18:00')
        with self.assertRaises(Conflict): self.a.undo_entry('test-hr', i, dict(action='undo'))  # sonraki değişiklik duruyor
        self.a.undo_entry('test-hr', j, dict(action='undo')); self.assertIsNone(self.day(u)['out'])
        with self.assertRaises(Conflict): self.a.undo_entry('test-hr', j, dict(action='undo'))
        self.a.undo_entry('test-hr', i, dict(action='undo')); self.assertIsNone(self.day(u)); self.assertTrue(self.row('entries', i)['undone']); self.assertEqual(self.row('entries', j)['old']['in'], '09:34')
        with self.assertRaises(Forbidden): E(u, str(uuid4()), e(), own=False)
        with self.assertRaises(Missing): self.put(E, elle(subject='yok'))
        with self.assertRaises(Invalid): self.put(E, elle(subject=self.person('2026-12-16'), day='2026-12-15'))
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: self.assertLessEqual({'attendance.entry.add', 'attendance.entry.undo'}, {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (u,)).fetchall()})

    def test_leave_blocks_entry(self):
        u = self.person()
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,charged,status) VALUES(%s,%s,%s,%s,1,1,'approved')", (str(uuid4()), u, GUN, GUN))
        with self.assertRaises(Conflict): self.put(self.a.put_entry, elle(subject=u, day='2026-12-15'))
        with self.assertRaises(Conflict): self.put(self.a.put_correction, duz(subject=u, kind='no_record'))
        self.assertIn(u, [x['subject'] for x in self.a.snapshot()['leaves']])

    def test_correction_flow(self):
        u = self.person()
        with self.assertRaises(Conflict): self.put(self.a.put_correction, duz(subject=u))  # giriş yok
        self.put(self.a.put_entry, elle(subject=u, day='2026-12-15')); i = self.put(self.a.put_correction, duz(subject=u))
        with self.assertRaises(Conflict): self.put(self.a.put_correction, duz(subject=u))  # açık talep var
        act = lambda v, a='approve', who='test-hr', own=True: self.a.act_correction(who, i, dict(version=v, action=a), own=own)  # noqa: E731
        with self.assertRaises(Forbidden): act(1, who=u, own=False)
        act(1); self.assertIsNone(self.day(u)['out'])
        with self.assertRaises(Conflict): act(1)
        act(2); self.assertEqual((self.day(u)['out'], self.day(u)['source'], self.row('corrections', i)['status']), ('18:05', 'correction', 'approved'))
        with self.assertRaises(Conflict): act(3)
        j = self.put(self.a.put_correction, duz(subject=u, kind='wrong_in', time='08:48')); self.a.act_correction('test-hr', j, dict(version=1, action='reject')); self.assertEqual((self.day(u)['in'], self.row('corrections', j)['old']), ('09:00', '09:00'))

    def test_overtime_flow(self):
        u = self.person(); i = self.put(self.a.put_overtime, mesai(subject=u)); act = lambda v, a='approve', who='test-hr', own=True: self.a.act_overtime(who, i, dict(version=v, action=a), own=own)  # noqa: E731
        with self.assertRaises(Conflict): self.put(self.a.put_overtime, mesai(subject=u))
        with self.assertRaises(Conflict): act(1)  # kayıtla eşleşmiyor
        self.put(self.a.put_entry, elle(subject=u, day='2026-12-15', out='20:00')); self.assertEqual((self.row('overtime', i)['extra'], self.row('overtime', i)['match']), (120, True))
        with self.assertRaises(Forbidden): act(1, 'withdraw', 'baska')
        with self.assertRaises(Forbidden): act(1, who=u, own=False)
        act(1)
        with self.assertRaises(Conflict): act(2, 'withdraw')
        act(2); self.assertEqual(self.row('overtime', i)['status'], 'approved')
        w = self.person(); i = self.put(self.a.put_overtime, mesai(subject=w), w); act(1, 'withdraw', w, False); self.put(self.a.put_overtime, mesai(subject=w))  # geri çekilince yeniden açılabilir

    def test_week(self):
        u = self.person(); self.put(self.a.put_entry, elle(subject=u, day='2026-12-15')); w = self.a.week(u, '2026-12-14'); self.assertEqual([x['day'] for x in w['days']], [GUN])
        for bad in ('2026-12-15', '2026-12-21', 'x'):
            with self.assertRaises(Invalid): self.a.week(u, bad)
        self.assertIn(date(2026, 1, 1), self.a.week(u, '2025-12-29')['holidays']); self.assertEqual(self.a.snapshot()['from'], date(2026, 12, 1))


if __name__ == '__main__': unittest.main()
