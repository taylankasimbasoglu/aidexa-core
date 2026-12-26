"""EXA-121: izin tanımlarının kuralları (kanuni alt sınırlar, kıdem hakkı, devir) ve gerçek PostgreSQL akışı."""
import os, unittest
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.leave import LeaveWorkflow, check_limits, deputy_ref, first_workday
from aidexa_people.leave_admin import LeaveAdmin, carry_due, entitlement, setting_values, type_code, type_values
from aidexa_people.personnel import Personnel

YOK = {'b1': 0, 'b2': 0, 'b3': 0}


def tur(**k):
    return dict(dict(version=None, name='Taşınma izni', hint='', duration='workday', days=2, pay='paid', noticeDays=0, maxRun=0, approval='manager_hr', document=''), **k)


class Kurallar(unittest.TestCase):
    def test_tur_alanlari(self):
        v = type_values(tur()); self.assertEqual((v['duration_kind'], v['max_days'], v['fixed_days'], v['paid'], v['sgk'], v['uses_balance']), ('workday', 2, None, True, False, False))
        v = type_values(tur(duration='week', days=16, pay='sgk')); self.assertEqual((v['fixed_days'], v['max_days'], v['paid'], v['sgk']), (112, None, False, True))
        self.assertIsNone(type_values(tur(duration='request', days=None))['max_days'])
        self.assertTrue(type_values(tur(duration='tenure', days=None))['uses_balance']); self.assertEqual(type_values(tur(duration='report'))['backdate_days'], 30)
        for k in (dict(name='A'), dict(days=0), dict(days=366), dict(days=None), dict(days='2'), dict(duration='week', days=53), dict(duration='fixed'), dict(pay='x'), dict(approval='x'), dict(noticeDays=91), dict(maxRun=-1),
                  dict(duration='report', noticeDays=1), dict(duration='tenure', pay='unpaid'), dict(duration='week', days=2, maxRun=13), dict(fazla=1)):
            with self.assertRaises(Invalid, msg=k): type_values(tur(**k))

    def test_kanuni_tur(self):
        yillik = dict(locked=True, uses_balance=True, fixed_days=None, yearly_days=None); evlilik = dict(yillik, uses_balance=False, fixed_days=3)
        rapor, cocuk = dict(evlilik, fixed_days=None), dict(evlilik, fixed_days=None, yearly_days=10)
        v = type_values(tur(name='Başka', days=1, pay='unpaid', noticeDays=30, maxRun=10), yillik)
        self.assertEqual(set(v), {'hint', 'notice_days', 'max_run', 'approval', 'document_name'})  # ad, süre ve ücret yazılmaz
        for eski, k in ((yillik, dict(maxRun=9)), (evlilik, dict(noticeDays=1)), (evlilik, dict(maxRun=2)), (rapor, dict(maxRun=5)), (rapor, dict(noticeDays=1)), (cocuk, dict(maxRun=9))):
            with self.assertRaises(Invalid, msg=k): type_values(tur(**k), eski)
        type_values(tur(maxRun=3, document='Evlilik belgesi'), evlilik); type_values(tur(maxRun=10), cocuk)

    def test_sinirlar(self):
        t = dict(name='X', max_days=5, max_run=3, notice_days=7); g = date(2030, 5, 6)
        check_limits(t, g, Decimal(3), g - timedelta(days=7))
        for n, once in ((6, 7), (4, 7), (3, 6)):
            with self.assertRaises(Invalid): check_limits(t, g, Decimal(n), g - timedelta(days=once))
        check_limits(dict(t, max_days=None, max_run=0, notice_days=0), g, Decimal(300), g + timedelta(days=90))

    def test_kidem_hakki(self):
        b = date(2026, 12, 26)
        for bas, gun in ((None, None), (date(2027, 1, 1), None), (date(2025, 12, 27), 0), (date(2025, 12, 26), 14), (date(2021, 12, 26), 14), (date(2021, 12, 25), 20), (date(2011, 12, 27), 20), (date(2011, 12, 26), 26)):
            self.assertEqual(entitlement(bas, None, YOK, b), gun, bas)
        for dogum, gun in ((date(2007, 12, 27), 20), (date(2007, 12, 26), 14), (date(1976, 12, 27), 14), (date(1976, 12, 26), 20)): self.assertEqual(entitlement(date(2024, 1, 1), dogum, YOK, b), gun, dogum)
        self.assertEqual(entitlement(date(2010, 1, 1), None, dict(YOK, b3=4), b), 30); self.assertEqual(entitlement(date(2024, 2, 29), None, dict(YOK, b1=2), date(2025, 2, 28)), 0)

    def test_devir(self):
        b, kural = date(2026, 12, 26), {'on': True, 'when': 'year_end', 'max': 5}; bk = dict(carry=2, earned=14, used=8, as_of=date(2025, 12, 1)); g = date(2020, 6, 1)
        self.assertEqual(carry_due(kural, bk, g, b), 5); self.assertEqual(carry_due(dict(kural, max=20), bk, g, b), 8)
        self.assertIsNone(carry_due(kural, dict(bk, as_of=date(2026, 1, 1)), g, b)); self.assertIsNone(carry_due(dict(kural, on=False), bk, g, b)); self.assertIsNone(carry_due(None, bk, g, b)); self.assertIsNone(carry_due(kural, dict(bk, as_of=None), g, b))
        y = dict(kural, when='anniversary'); self.assertEqual(carry_due(y, dict(bk, as_of=date(2026, 5, 31)), g, b), 5); self.assertIsNone(carry_due(y, dict(bk, as_of=date(2026, 6, 1)), g, b)); self.assertIsNone(carry_due(y, bk, None, b))

    def test_ayarlar(self):
        self.assertEqual(setting_values('tenure', dict(b1=0, b2=2, b3=30)), dict(b1=0, b2=2, b3=30))
        for k, d in (('tenure', dict(b1=-1, b2=0, b3=0)), ('tenure', dict(b1=0, b2=0)), ('carry', dict(on=True, when='x', max=1)), ('carry', dict(on=True, when='year_end', max=61)), ('threshold', dict(limit=0)), ('threshold', dict(limit=51)), ('threshold', None)):
            with self.assertRaises(Invalid, msg=d): setting_values(k, d)
        self.assertRegex(type_code(str(uuid4())), '^[a-z_]{32}$')


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class IzinYonetimiPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.l = LeaveWorkflow(self.s); self.m = LeaveAdmin(self.s); self.p = Personnel(self.s); self.a = 'test-admin'
        self.birim = next(str(u['id']) for u in self.s.list_units() if u['active'])
        self.addCleanup(self.temizle); self.yeni = []
    def temizle(self):
        """Diğer testler tür listesini ve kuralsız varsayılanı bekler: açılan tür ve ayarlar geri alınır."""
        for k, r in self.m.overview()['settings'].items():
            if k not in ('tenure', 'carry'): self.m.put_setting(self.a, k, dict(version=r['version'], data=None))
        for k in self.yeni:
            t = self.tip(k)
            if t and t['used']:
                if t['active']: self.m.set_active(self.a, k, dict(version=t['version'], active=False))
            elif t: self.m.delete_type(self.a, k, dict(version=t['version']))
    def kisi(self, giris='2020-01-01'):
        sub = 'test-' + uuid4().hex
        self.s.put_person(self.a, sub, dict(first='T', last='P', title='Uzman', unitId=self.birim, start=giris, type='staff', active=True, version=None)); return sub
    def rev(self, sub): return self.s.snapshot(sub)['revision']
    def tip(self, kod): return next((t for t in self.m.overview()['allTypes'] if t['code'] == kod), None)
    def ekle(self, **k):
        r = self.m.put_type(self.a, str(uuid4()), tur(**dict(dict(name='Tür ' + uuid4().hex[:8]), **k))); self.yeni.append(r['code']); return r['code']
    def govde(self, sub, kod, bas, gun, **k):
        a = today() + timedelta(days=bas); b = a + timedelta(days=gun - 1)
        return dict(dict(version=self.rev(sub), kind=kod, start=a.isoformat(), end=b.isoformat(), days=gun, returnDate=first_workday(b).isoformat()), **k)
    def gir(self, sub, *a, **k): return self.m.enter(self.a, sub, str(uuid4()), self.govde(sub, *a, **k))
    def satir(self, ident): return next(r for r in self.l.list() if r['id'] == ident)
    def denetim(self, hedef):
        import psycopg
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: return [r[0] for r in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s ORDER BY id', (hedef,)).fetchall()]

    def test_tur_yasami(self):
        k = self.ekle(name='Taşınma izni ' + uuid4().hex[:6]); t = self.tip(k); self.assertEqual((t['active'], t['used'], t['locked'], t['version']), (True, 0, False, 1))
        self.assertIn(k, {x['code'] for x in self.l.types()['items']})  # personelin talep formu aynı listeyi okur
        with self.assertRaises(Conflict): self.m.put_type(self.a, str(uuid4()), tur(name=t['name'].replace('i', 'İ').upper()))
        with self.assertRaises(Conflict): self.m.put_type(self.a, k, tur(version=9))
        with self.assertRaises(Missing): self.m.put_type(self.a, 'yok', tur(version=1))
        self.m.put_type(self.a, k, tur(version=1, name=t['name'], days=3, document='Belge'))
        p = self.kisi()
        with self.assertRaises(Invalid): self.gir(p, k, 5, 4, document='1')  # en çok 3 gün
        with self.assertRaises(Invalid): self.gir(p, k, 5, 2)                # belge zorunlu
        r = self.gir(p, k, 5, 2, document='No 7'); s = self.satir(r['id'])
        self.assertEqual((s['entered_by'], s['document_ref'], s['status'], s['manager_status']), (self.a, 'No 7', 'pending', 'none'))
        with self.assertRaises(Conflict): self.m.put_type(self.a, k, tur(version=2, name=t['name'], days=3, pay='unpaid'))   # kullanılmış türün ücreti değişmez
        with self.assertRaises(Conflict): self.m.delete_type(self.a, k, dict(version=2))
        self.m.set_active(self.a, k, dict(version=2, active=False)); self.assertNotIn(k, {x['code'] for x in self.l.types()['items']})
        with self.assertRaises(Invalid): self.gir(p, k, 15, 2, document='1')
        self.assertEqual(self.satir(r['id'])['kind_name'], t['name']); self.assertEqual(self.denetim(k), ['leave_definition.add', 'leave_definition.update', 'leave_definition.update'])
        bos = self.ekle(); self.m.delete_type(self.a, bos, dict(version=1)); self.assertIsNone(self.tip(bos))

    def test_kanuni_tur_korunur(self):
        t = self.tip('marriage'); self.assertTrue(t['locked'])
        with self.assertRaises(Conflict): self.m.delete_type(self.a, 'marriage', dict(version=t['version']))
        with self.assertRaises(Conflict): self.m.set_active(self.a, 'marriage', dict(version=t['version'], active=False))
        self.m.put_type(self.a, 'marriage', tur(version=t['version'], name='Başka ad', days=1, pay='unpaid', hint=t['hint'])); y = self.tip('marriage')
        self.assertEqual((y['name'], y['fixed_days'], y['paid'], y['version']), ('Evlilik izni', 3, True, t['version'] + 1))

    def test_siralama(self):
        once = [t['code'] for t in self.m.overview()['allTypes']]; sonra = once[1:2] + once[:1] + once[2:]
        self.m.order(self.a, dict(previous=once, codes=sonra)); self.assertEqual([t['code'] for t in self.m.overview()['allTypes']], sonra)
        with self.assertRaises(Conflict): self.m.order(self.a, dict(previous=once, codes=sonra))
        with self.assertRaises(Invalid): self.m.order(self.a, dict(previous=sonra, codes=sonra[:-1]))
        self.m.order(self.a, dict(previous=sonra, codes=once))

    def test_ik_girisi(self):
        amir, p = self.kisi(), self.kisi(); self.p.put_manager(self.a, p, dict(managerSubject=amir, starts=today().isoformat(), reason='Deneme'))
        with self.assertRaises(Conflict): self.gir(p, 'annual', 10, 3)
        self.s.put_leave(self.a, p, dict(version=self.rev(p), carry=0, earned=4, used=0, pending=0, asOf=today().isoformat(), reference='Deneme'))
        with self.assertRaises(Conflict): self.gir(p, 'annual', 10, 5)       # bakiye 4 gün
        with self.assertRaises(Invalid): self.gir(p, 'annual', -1, 1)
        with self.assertRaises(Conflict): self.gir(p, 'annual', 10, 3, version=99)
        r = self.gir(p, 'annual', 10, 3); self.assertEqual(self.satir(r['id'])['manager_status'], 'pending')
        with self.assertRaises(Conflict): self.gir(p, 'unpaid', 11, 1)       # çakışma
        benim = self.l.list(p)[0]; self.assertTrue(benim['enteredByHr']); self.assertFalse({'entered_by', 'deputy_by'} & set(benim))
        self.assertIn('leave.hr_entry', self.denetim(p)); self.l.manager_decide(amir, r['id'], dict(version=1, action='approve'))
        self.assertEqual(self.l.decide(self.a, p, r['id'], dict(version=2, action='approve', charged=3))['status'], 'approved')

    def test_onay_akisi(self):
        amir, p = self.kisi(), self.kisi(); self.p.put_manager(self.a, p, dict(managerSubject=amir, starts=today().isoformat(), reason='Deneme'))
        ik, am = self.ekle(approval='hr'), self.ekle(approval='manager')
        self.assertEqual(self.satir(self.gir(p, ik, 5, 1)['id'])['manager_status'], 'none')
        r = self.gir(p, am, 7, 2); t = self.tip(am); self.m.put_type(self.a, am, tur(version=1, name=t['name'], approval='hr'))  # açık talep açıldığı akışla biter
        self.assertEqual(self.l.manager_decide(amir, r['id'], dict(version=1, action='approve'))['status'], 'approved'); self.assertEqual(self.satir(r['id'])['charged'], 2)

    def test_vekil(self):
        p, v1, v2, izinli = [self.kisi() for _ in range(4)]
        z = self.gir(izinli, 'unpaid', 20, 2); self.l.decide(self.a, izinli, z['id'], dict(version=1, action='approve', charged=2))
        r = self.l.create(p, str(uuid4()), self.govde(p, 'unpaid', 20, 3, deputy=deputy_ref(v1)))
        for d, e in ((dict(version=1, deputy=p), Invalid), (dict(version=1, deputy=izinli), Conflict), (dict(version=2, deputy=v2), Conflict), (dict(version=1, deputy=v1), Conflict), (dict(version=1, deputy='yok'), Missing)):
            with self.assertRaises(e, msg=d): self.m.deputy(self.a, p, r['id'], d)
        with self.assertRaises(Forbidden): self.m.deputy(v2, p, r['id'], dict(version=1, deputy=v2), own=False)
        self.assertEqual(self.m.deputy(self.a, p, r['id'], dict(version=1, deputy=v2))['version'], 2); s = self.satir(r['id']); self.assertEqual((s['deputy'], s['deputy_by'], s['status']), (v2, self.a, 'pending'))
        with self.s.tx() as c: b = {x['subject']: x['title'] for x in c.execute('SELECT subject,title FROM aidexa_people.calendar_notification WHERE subject=ANY(%s) ORDER BY created_at', ([v1, v2],)).fetchall()}
        self.assertIn('vekili sizsiniz', b[v2]); self.assertIn('kaldırıldı', b[v1])
        self.l.decide(p, p, r['id'], dict(version=2, action='cancel'), owner=True)
        with self.assertRaises(Conflict): self.m.deputy(self.a, p, r['id'], dict(version=3, deputy=v1))

    def test_ayarlar_ve_hesap(self):
        p = self.kisi('2010-01-01'); o = lambda: self.m.overview(); hak = lambda: next(x for x in o()['people'] if x['subject'] == p)['entitled']  # noqa: E731
        self.s.put_leave(self.a, p, dict(version=self.rev(p), carry=0, earned=26, used=6, pending=0, asOf=date(today().year - 1, 12, 1).isoformat(), reference='Deneme'))
        s = o()['settings']; vt = s['tenure']['version'] if 'tenure' in s else None; vc = s['carry']['version'] if 'carry' in s else None
        r = self.m.put_setting(self.a, 'tenure', dict(version=vt, data=dict(b1=0, b2=0, b3=4))); self.assertEqual(hak(), 30)
        with self.assertRaises(Conflict): self.m.put_setting(self.a, 'tenure', dict(version=None, data=YOK))
        r = self.m.put_setting(self.a, 'tenure', dict(version=r['version'], data=YOK)); self.assertEqual(hak(), 26)
        r = self.m.put_setting(self.a, 'carry', dict(version=vc, data={'on': True, 'when': 'year_end', 'max': 7}))
        k = next(x for x in o()['people'] if x['subject'] == p); self.assertEqual((k['carry_due'], k['earned'], k['carry']), (7, 26, 0))  # doğrulanmış bakiye değişmez
        self.m.put_setting(self.a, 'carry', dict(version=r['version'], data={'on': False, 'when': 'year_end', 'max': 7}))
        with self.assertRaises(Invalid): self.m.put_setting(self.a, 'carry', dict(version=1, data=None))
        r = self.m.put_setting(self.a, 'threshold', dict(version=None, data={'limit': 2})); self.assertEqual(o()['settings']['threshold']['data'], {'limit': 2})
        with self.assertRaises(Invalid): self.m.put_setting(self.a, self.birim, dict(version=None, data={'limit': 5000}))
        with self.assertRaises(Invalid): self.m.put_setting(self.a, str(uuid4()), dict(version=None, data={'limit': 1}))
        r = self.m.put_setting(self.a, self.birim, dict(version=None, data={'limit': 1})); self.m.put_setting(self.a, self.birim, dict(version=r['version'], data=None)); self.assertNotIn(self.birim, o()['settings'])
        with self.assertRaises(Conflict): self.m.put_setting(self.a, self.birim, dict(version=1, data=None))


if __name__ == '__main__':
    unittest.main()
