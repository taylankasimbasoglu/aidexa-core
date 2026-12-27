"""Personel ve Organizasyon (A-56, A-59, A-60, A-61, A-62, A-65) — gerçek PostgreSQL davranışı."""
import os, unittest
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.contact_requests import ContactRequests
from aidexa_people.family_requests import FamilyRequests
from aidexa_people.city import CityService
from aidexa_people.titles import Titles
from aidexa_people.domain import Invalid, Conflict, Forbidden, Missing


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class PersonelOrgPostgresTests(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.actor = 'test-admin'

    def unit(self, **kw):
        ident = str(uuid4()); d = dict(code='T' + uuid4().hex[:8], name='Test birimi', parentId=None, active=True, version=None); d.update(kw)
        self.s.put_unit(self.actor, ident, d); return ident

    def unit_row(self, ident):
        return next(u for u in self.s.list_units() if str(u['id']) == ident)

    def person(self, **kw):
        sub = 'test-' + uuid4().hex; d = dict(first='Org', last='Test', title='', unitId=None, start=None, type='staff', active=True, version=None); d.update(kw)
        self.s.put_person(self.actor, sub, d); return sub

    def listed(self, sub):
        return {p['subject']: p for p in self.s.list_people()}[sub]

    def test_unit_city_and_hazard(self):
        u = self.unit(cityCode='antalya', hazardClass='tehlikeli'); r = self.unit_row(u)
        self.assertEqual((r['city_code'], r['hazard_class']), ('antalya', 'tehlikeli'))
        with self.assertRaises(Invalid): self.unit(cityCode='olmayan-sehir')
        with self.assertRaises(Invalid): self.unit(hazardClass='cok_tehlikeli')
        self.s.put_unit(self.actor, u, dict(code=r['code'], name=r['name'], parentId=None, active=True, version=r['version'], cityCode=None, hazardClass=None))
        r = self.unit_row(u); self.assertEqual((r['city_code'], r['hazard_class']), (None, None))

    def test_unit_city_drives_auto_city(self):
        u = self.unit(cityCode='mersin'); sub = self.person(unitId=u)
        self.assertEqual(CityService(self.s).unit_city(sub), 'mersin')
        self.assertIsNone(CityService(self.s).unit_city(self.person(unitId=self.unit())))

    def test_person_hazard_overrides_unit_and_vehicle_use(self):
        u = self.unit(hazardClass='az_tehlikeli'); sub = self.person(unitId=u)
        p = self.listed(sub); self.assertEqual((p['hazard_class'], p['unit_hazard_class'], p['vehicle_use']), (None, 'az_tehlikeli', None))
        self.s.put_person(self.actor, sub, dict(first='Org', last='Test', title='', unitId=u, start=None, type='staff', active=True, version=p['version'], hazardClass='tehlikeli', vehicleUse=True))
        p = self.listed(sub); self.assertEqual((p['hazard_class'], p['vehicle_use']), ('tehlikeli', True))
        # Alan gönderilmezse mevcut değer korunur
        self.s.put_person(self.actor, sub, dict(first='Org', last='Test', title='', unitId=u, start=None, type='staff', active=True, version=p['version']))
        p = self.listed(sub); self.assertEqual((p['hazard_class'], p['vehicle_use']), ('tehlikeli', True))
        with self.assertRaises(Invalid):
            self.s.put_person(self.actor, sub, dict(first='Org', last='Test', title='', unitId=u, start=None, type='staff', active=True, version=p['version'], hazardClass='x'))
        with self.assertRaises(Invalid):
            self.s.put_person(self.actor, sub, dict(first='Org', last='Test', title='', unitId=u, start=None, type='staff', active=True, version=p['version'], vehicleUse='evet'))

    def test_title_vehicle_default(self):
        t = Titles(self.s); g = t.catalog()['groups'][0]['id']
        r = t.add(self.actor, dict(name='Araç Testi ' + uuid4().hex[:6], groupId=g))
        item = next(x for x in t.catalog()['items'] if x['id'] == r['id']); self.assertFalse(item['vehicle_use'])
        t.update(self.actor, r['id'], dict(version=item['version'], vehicleUse=True))
        item = next(x for x in t.catalog()['items'] if x['id'] == r['id']); self.assertTrue(item['vehicle_use'])
        sub = self.person(titleIds=[str(r['id'])])
        self.assertEqual([x['vehicle_use'] for x in self.listed(sub)['titles']], [True])

    def test_family_hr_record_cannot_be_changed_by_staff(self):
        sub = self.person(); rid = str(uuid4()); rec = dict(name='Elif', kind='child', event='birth', date='2015-04-23')
        self.s.put_family_hr(self.actor, sub, rid, dict(version=None, record=rec))
        items = self.s.family_hr_list(sub)['items']; self.assertEqual([(x['id'], x['source']) for x in items], [(rid, 'hr')])
        snap = self.s.snapshot(sub); self.assertEqual([(f['id'], f['source']) for f in snap['family']], [(rid, 'hr')])
        fr = FamilyRequests(self.s); v = self.listed(sub)['version']
        with self.assertRaises(Forbidden): fr.propose(sub, rid, dict(version=v, record=dict(rec, name='Değişti')))
        with self.assertRaises(Forbidden): fr.propose_delete(sub, rid, dict(version=v))
        self.assertEqual(self.s.family_hr_list(sub)['items'][0]['name'], 'Elif')
        # Personelin kendi kaydı İK onayıyla eklenir, değişir ve silinir (EXA-101)
        def decide(action, note=None):
            r, = [x for x in fr.pending()['items'] if x['subject'] == sub]
            return fr.decide(self.actor, r['id'], dict(version=r['version'], action=action, note=note))
        ver = lambda: self.listed(sub)['version']
        ids = lambda: [x['id'] for x in self.s.family_hr_list(sub)['items']]
        own = str(uuid4()); fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='Kendi')))
        self.assertNotIn(own, ids()); decide('approve')
        self.assertEqual({x['id']: x['source'] for x in self.s.family_hr_list(sub)['items']}[own], 'self')
        name = lambda: next(x['name'] for x in self.s.family_hr_list(sub)['items'] if x['id'] == own)
        fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='İlk')))
        fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='Son')))  # yeni değişiklik bekleyenin yerine geçer
        stale, = [x for x in fr.pending()['items'] if x['subject'] == sub]; self.assertEqual((stale['name'], stale['old_name']), ('Son', 'Kendi'))
        with self.assertRaises(Conflict): fr.decide(self.actor, stale['id'], dict(version=stale['version'] - 1, action='approve', note=None))
        decide('reject', 'Belge eksik'); self.assertEqual(name(), 'Kendi')
        last = fr.mine(sub)[0]; self.assertEqual((last['status'], last['note']), ('rejected', 'Belge eksik'))
        with self.assertRaises(Conflict): fr.decide(self.actor, last['id'], dict(version=last['version'], action='approve', note=None))
        r = fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='Vazgeçilen')))
        other = self.person()
        with self.assertRaises(Missing): fr.withdraw(other, r['requestId'], dict(version=self.listed(other)['version']))
        fr.withdraw(sub, r['requestId'], dict(version=ver())); self.assertEqual([x for x in fr.pending()['items'] if x['subject'] == sub], [])
        fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='Geç kalan')))
        self.s.put_family_hr(self.actor, sub, own, dict(version=None, record=dict(rec, name='İK düzeltti')))
        with self.assertRaises(Conflict): decide('approve')  # araya giren İK kaydı ezilmez
        decide('reject'); self.assertEqual(name(), 'İK düzeltti')
        own = str(uuid4()); fr.propose(sub, own, dict(version=ver(), record=dict(rec, name='Kendi'))); decide('approve'); self.assertIn(own, ids())
        fr.propose_delete(sub, own, dict(version=ver())); self.assertIn(own, ids()); decide('approve')
        self.assertNotIn(own, [x['id'] for x in self.s.family_hr_list(sub)['items']])

    def test_family_event_and_year(self):
        sub = self.person(); rid = str(uuid4())
        self.s.put_family_hr(self.actor, sub, rid, dict(version=None, record=dict(name='Deniz', kind='other', event='death', date='2019-11-12')))
        r, = self.s.family_hr_list(sub)['items']; self.assertEqual((r['kind'], r['event'], r['year'], r['month'], r['day']), ('other', 'death', 2019, 11, 12))
        f, = self.s.snapshot(sub)['family']; self.assertEqual((f['kindCode'], f['event'], f['year'], f['kind']), ('other', 'death', 2019, 'Vefat günü'))
        fr = FamilyRequests(self.s); fr.propose(sub, str(uuid4()), dict(version=self.listed(sub)['version'], record=dict(name='Yıl dönümü', kind='spouse', event='marriage', date='2012-06-09')))
        q, = [x for x in fr.pending()['items'] if x['subject'] == sub]; self.assertEqual((q['event'], q['year'], q['old_event'], q['kindName']), ('marriage', 2012, None, 'Evlilik yıl dönümü'))
        fr.decide(self.actor, q['id'], dict(version=q['version'], action='approve', note=None))
        self.assertIn(('marriage', 2012, 'self'), [(x['event'], x['year'], x['source']) for x in self.s.family_hr_list(sub)['items']])

    def test_contact_change_waits_for_hr(self):
        cr = ContactRequests(self.s); a, b = self.person(), self.person(); rev = lambda s: self.s.snapshot(s)['revision']
        def kart(s):
            with self.s.tx() as c: return cr._kart(c, s)[1]
        g = dict(mobile='0500 000 00 00', corporate_line='', extension='1204', work_email='')
        put = lambda s, d, reason=None: cr.propose(s, dict(version=rev(s), contact=d, reason=reason)); mine = lambda: [x for x in cr.pending()['items'] if x['subject'] == a]
        with self.assertRaises(Invalid): put(a, dict.fromkeys(g, ''))
        for k, v in (('mobile', '0500 11'), ('mobile', 'abc'), ('extension', '12345678901'), ('work_email', 'yok'), ('mobile', None)):
            with self.subTest(k=k, v=v), self.assertRaises(Invalid): put(a, dict(g, **{k: v}))
        with self.assertRaises(Conflict): cr.propose(a, dict(version=rev(a) + 1, contact=g, reason=None))
        put(a, g, 'Yeni hat'); self.assertEqual(kart(a), dict.fromkeys(g, '')); r, = mine()
        self.assertEqual((r['mobile'], r['corporate_line'], r['extension'], r['old_mobile'], r['reason']), ('0500 000 00 00', None, '1204', '', 'Yeni hat'))
        # Yeni talep bekleyenin yerine geçer; eski sürümle karar verilemez.
        put(a, dict(g, extension='')); n, = mine(); self.assertEqual((n['id'], n['extension'], n['version']), (r['id'], None, 2))
        karar = lambda x, act, note=None, **k: cr.decide(self.actor, x['id'], dict(version=x['version'], action=act, note=note), **k)
        with self.assertRaises(Conflict): karar(r, 'approve')
        with self.assertRaises(Forbidden): cr.decide(a, n['id'], dict(version=2, action='approve', note=None), own=False)
        with self.assertRaises(Missing): cr.withdraw(b, n['id'], dict(version=rev(b)))
        karar(n, 'approve'); self.assertEqual(kart(a)['mobile'], '0500 000 00 00'); self.assertEqual(cr.mine(a)['status'], 'approved'); self.assertIsNone(cr.mine(b))
        with self.assertRaises(Conflict): karar(dict(n, version=3), 'approve')
        # Yalnız değişen alan yazılır; öteki bilgiler durur. Kartın sürümü artar: açık kalan eski form üstüne yazamaz.
        put(a, dict(g, extension='', work_email='org@kurum.example')); n, = mine(); karar(n, 'approve')
        self.assertEqual(kart(a), dict(g, extension='', work_email='org@kurum.example'))
        with self.s.tx() as c: self.assertEqual(c.execute('SELECT version FROM aidexa_people.person_detail WHERE subject=%s', (a,)).fetchone()['version'], 2)
        put(a, dict(g, mobile='', extension='', work_email='org@kurum.example')); n, = mine(); self.assertEqual(n['mobile'], ''); karar(n, 'reject', 'Numara gerekli')
        self.assertEqual((kart(a)['mobile'], cr.mine(a)['status'], cr.mine(a)['note']), ('0500 000 00 00', 'rejected', 'Numara gerekli'))
        put(a, dict(g, work_email='org@kurum.example')); n, = mine(); cr.withdraw(a, n['id'], dict(version=rev(a))); self.assertEqual(mine(), [])

    def test_family_hr_cannot_target_other_person_record(self):
        a = self.person(); b = self.person(); rid = str(uuid4()); rec = dict(name='Eş', kind='spouse', event='birth', date='1990-01-02')
        self.s.put_family_hr(self.actor, a, rid, dict(version=None, record=rec))
        with self.assertRaises(Forbidden): self.s.put_family_hr(self.actor, b, rid, dict(version=None, record=rec))

    def test_vehicle_notice_settings(self):
        cur = self.s.vehicle_notice_settings()
        self.assertTrue(cur['expire_days'] <= cur['near_days'] <= cur['warn_days'])
        r = self.s.put_vehicle_notice_settings(self.actor, dict(warnDays=45, nearDays=10, expireDays=1, version=cur['version']))
        now = self.s.vehicle_notice_settings(); self.assertEqual((now['warn_days'], now['near_days'], now['expire_days'], now['version']), (45, 10, 1, r['version']))
        with self.assertRaises(Conflict): self.s.put_vehicle_notice_settings(self.actor, dict(warnDays=30, nearDays=7, expireDays=0, version=cur['version']))
        self.s.put_vehicle_notice_settings(self.actor, dict(warnDays=30, nearDays=7, expireDays=0, version=now['version']))
        back = self.s.vehicle_notice_settings(); self.assertEqual((back['warn_days'], back['near_days'], back['expire_days']), (30, 7, 0))


if __name__ == '__main__': unittest.main()
