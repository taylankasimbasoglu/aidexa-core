"""EXA-105: izin türleri, amir onayı, vekil ve bildirim; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import date, timedelta
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Invalid, Missing, today
from aidexa_people.leave import LeaveWorkflow, deputy_ref, first_workday
from aidexa_people.personnel import Personnel


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class LeaveChainPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.l = LeaveWorkflow(self.s); self.p = Personnel(self.s); self.a = 'test-admin'
        self.units = [str(u['id']) for u in self.s.list_units() if u['active']][:2]
    def person(self, unit=0):
        sub = 'test-' + uuid4().hex
        self.s.put_person(self.a, sub, dict(first='T', last='P', title='Uzman', unitId=self.units[unit], start='2020-01-01', type='staff', active=True, version=None)); return sub
    def rev(self, sub): return self.s.snapshot(sub)['revision']
    def ask(self, sub, kind, start, days, **kw):
        a = today() + timedelta(days=start); b = a + timedelta(days=days - 1)
        return self.l.create(sub, str(uuid4()), dict(dict(version=self.rev(sub), kind=kind, start=a.isoformat(), end=b.isoformat(), days=days, returnDate=first_workday(b).isoformat()), **kw))
    def inbox(self, sub):
        with self.s.tx() as c: return [r['kind'] for r in c.execute('SELECT kind FROM aidexa_people.calendar_notification WHERE subject=%s', (sub,)).fetchall()]

    def test_types(self):
        t = {r['code']: r for r in self.l.types()['items']}
        self.assertEqual(set(t), {'annual', 'marriage', 'paternity', 'bereavement', 'child_care', 'unpaid', 'sick'})
        self.assertEqual((t['marriage']['fixed_days'], t['paternity']['fixed_days'], t['bereavement']['fixed_days']), (3, 10, 3))
        self.assertTrue(t['annual']['uses_balance']); self.assertFalse(t['unpaid']['paid'])

    def test_chain_manager_then_hr(self):
        boss, emp, dep, other = self.person(), self.person(), self.person(), self.person(1)
        self.p.put_manager(self.a, emp, dict(managerSubject=boss, starts=today().isoformat(), reason='Deneme'))
        refs = [x['ref'] for x in self.l.deputies(emp)['items']]
        self.assertIn(deputy_ref(dep), refs); self.assertNotIn(deputy_ref(other), refs); self.assertNotIn(deputy_ref(emp), refs)
        with self.assertRaises(Invalid): self.ask(emp, 'marriage', 10, 4)
        with self.assertRaises(Invalid): self.ask(emp, 'marriage', 10, 3, deputy=deputy_ref(other))
        with self.assertRaises(Conflict): self.ask(emp, 'annual', 10, 2)  # yıllık izin doğrulanmış bakiye ister
        r = self.ask(emp, 'marriage', 10, 3, deputy=deputy_ref(dep)); self.assertEqual(r['manager_status'], 'pending')
        seen = next(x for x in self.l.list() if x['id'] == r['id']); self.assertEqual((seen['kind_name'], seen['manager_first'], seen['manager_status']), ('Evlilik izni', 'T', 'pending'))
        seen = next(x for x in self.p.summary()['pending'] if x['id'] == r['id']); self.assertEqual((seen['kind_name'], seen['manager_status']), ('Evlilik izni', 'pending'))
        self.assertIn('leave_manager', self.inbox(boss)); self.assertIn('leave_deputy', self.inbox(dep))
        mine = next(x for x in self.l.list(emp) if x['id'] == r['id'])
        self.assertFalse({'subject', 'manager', 'deputy'} & set(mine)); self.assertEqual((mine['kind_name'], mine['manager_title'], mine['deputy_title']), ('Evlilik izni', 'Uzman', 'Uzman'))
        with self.assertRaises(Conflict): self.l.decide(self.a, emp, r['id'], dict(version=1, action='approve', charged=3))
        self.assertIn(r['id'], [x['id'] for x in self.l.approvals(boss)['items']]); self.assertEqual(self.l.approvals(dep)['items'], [])
        with self.assertRaises(Missing): self.l.manager_decide(dep, r['id'], dict(version=1, action='approve'))
        m = self.l.manager_decide(boss, r['id'], dict(version=1, action='approve')); self.assertEqual((m['status'], m['manager_status']), ('pending', 'approved'))
        self.assertEqual(self.l.approvals(boss)['items'], [])
        with self.assertRaises(Conflict): self.l.manager_decide(boss, r['id'], dict(version=2, action='approve'))
        self.assertEqual(self.l.decide(self.a, emp, r['id'], dict(version=2, action='approve', charged=3))['status'], 'approved')  # bakiye gerekmez

    def test_deputy_on_leave(self):
        """A-287: seçilen tarihlerde onaylı izni olan vekil olamaz; bekleyen ve reddedilen izin engel değildir. Yanıtta tarih ve tür yoktur."""
        emp, dep = self.person(), self.person(); g = lambda n: (today() + timedelta(days=n)).isoformat()  # noqa: E731
        bak = lambda a, b: next(x for x in self.l.deputies(emp, g(a), g(b))['items'] if x['ref'] == deputy_ref(dep))  # noqa: E731
        r = self.ask(dep, 'marriage', 20, 3); self.assertFalse(bak(20, 22)['izinli'])
        self.l.decide(self.a, dep, r['id'], dict(version=1, action='approve', charged=3))
        self.assertEqual(set(bak(20, 22)), {'izinli', 'ref', 'name', 'title'})
        self.assertEqual([bak(*x)['izinli'] for x in ((20, 22), (22, 25), (10, 20), (15, 30), (17, 19), (23, 25))], [True] * 4 + [False] * 2)
        with self.assertRaises(Conflict): self.ask(emp, 'marriage', 22, 3, deputy=deputy_ref(dep))
        self.assertEqual(self.l.list(emp), [])  # reddedilen talep kaydedilmez
        self.ask(emp, 'marriage', 23, 3, deputy=deputy_ref(dep)); self.ask(emp, 'marriage', 20, 3)  # öteki günler ve vekilsiz talep açık
        for a, b in ((g(5), g(4)), (g(5), None), ('x', g(5)), (g(0), g(400))):
            with self.assertRaises(Invalid): self.l.deputies(emp, a, b)

    def test_overview(self):
        """EXA-121 İzin Takvimi: bakiye yalnız yıllık izin rezerviyle, sürüm ve üç yılın resmî tatilleriyle gelir."""
        emp, other = self.person(), self.person()
        self.s.put_leave(self.a, emp, dict(version=self.rev(emp), carry=2, earned=14, used=1, pending=0, asOf=today().isoformat(), reference='Deneme'))
        r = self.ask(emp, 'annual', 10, 3); m = self.ask(emp, 'marriage', 20, 3); self.ask(emp, 'annual', 30, 2)
        for x in (r, m): self.l.decide(self.a, emp, x['id'], dict(version=1, action='approve', charged=3))
        o = self.l.overview(); p = {x['subject']: x for x in o['people']}
        self.assertEqual((p[emp]['carry'], p[emp]['earned'], p[emp]['used'], p[emp]['reserved'], p[emp]['requested'], p[emp]['version']), (2, 14, 1, 3, 2, self.rev(emp)))
        self.assertIsNone(p[other]['as_of']); self.assertEqual((p[other]['reserved'], p[other]['requested']), (0, 0))
        self.assertGreaterEqual(o['total'], 3); self.assertEqual(o['today'], today()); self.assertEqual({t['code'] for t in o['types']}, {t['code'] for t in self.l.types()['items']})
        y = today().year; nisan = [h['starts'] for h in o['holidays'] if h['starts'].month == 4 and h['starts'].day == 23 and h['title'].startswith('Ulusal')]
        self.assertEqual(nisan, [date(y + i, 4, 23) for i in (-1, 0, 1)])

    def test_backdated_sick(self):
        boss, emp = self.person(), self.person()
        self.p.put_manager(self.a, emp, dict(managerSubject=boss, starts=today().isoformat(), reason='Deneme'))
        with self.assertRaises(Invalid): self.ask(emp, 'unpaid', -1, 2)
        with self.assertRaises(Invalid): self.ask(emp, 'sick', -31, 2)
        r = self.ask(emp, 'sick', -10, 3)
        self.l.manager_decide(boss, r['id'], dict(version=1, action='approve'))
        self.assertEqual(self.l.decide(self.a, emp, r['id'], dict(version=2, action='approve', charged=3))['status'], 'approved')
        self.assertEqual(self.l.decide(self.a, emp, r['id'], dict(version=3, action='complete'))['status'], 'completed')

    def test_child_care_yearly_limit(self):
        emp = self.person(); a = date(today().year + 1, 3, 1)
        def ask(day, days): return self.l.create(emp, str(uuid4()), dict(version=self.rev(emp), kind='child_care', start=(a + timedelta(days=day)).isoformat(), end=(a + timedelta(days=day + days - 1)).isoformat(), days=days))
        ask(0, 6)
        with self.assertRaises(Invalid): ask(20, 5)
        ask(20, 4)
        with self.assertRaises(Invalid): ask(40, 1)
        a = date(a.year + 1, 3, 1); ask(0, 10)

    def test_manager_reject_and_no_manager(self):
        boss, emp = self.person(), self.person()
        self.p.put_manager(self.a, emp, dict(managerSubject=boss, starts=today().isoformat(), reason='Deneme'))
        r = self.ask(emp, 'unpaid', 30, 4)
        with self.assertRaises(Invalid): self.l.manager_decide(boss, r['id'], dict(version=1, action='reject'))
        m = self.l.manager_decide(boss, r['id'], dict(version=1, action='reject', note='Yoğun dönem')); self.assertEqual((m['status'], m['manager_status']), ('rejected', 'rejected'))
        got = next(x for x in self.l.list(emp) if x['id'] == r['id']); self.assertEqual(got['manager_note'], 'Yoğun dönem')
        solo = self.person()
        with self.s.tx() as c: has = self.l._manager(c, solo)
        r = self.ask(solo, 'sick', 5, 2); self.assertEqual(r['manager_status'], 'pending' if has else 'none')
