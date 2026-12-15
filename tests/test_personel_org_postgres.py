"""Personel ve Organizasyon (A-56, A-59, A-60, A-61, A-62, A-65) — gerçek PostgreSQL davranışı."""
import os, unittest
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.city import CityService
from aidexa_people.titles import Titles
from aidexa_people.domain import Invalid, Conflict, Forbidden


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
        sub = self.person(); rid = str(uuid4()); rec = dict(name='Elif', kind='child', month=4, day=23)
        self.s.put_family_hr(self.actor, sub, rid, dict(version=None, record=rec))
        items = self.s.family_hr_list(sub)['items']; self.assertEqual([(x['id'], x['source']) for x in items], [(rid, 'hr')])
        snap = self.s.snapshot(sub); self.assertEqual([(f['id'], f['source']) for f in snap['family']], [(rid, 'hr')])
        v = self.listed(sub)['version']
        with self.assertRaises(Forbidden): self.s.put_family(sub, rid, dict(version=v, record=dict(rec, name='Değişti')))
        with self.assertRaises(Forbidden): self.s.delete_family(sub, rid, dict(version=v))
        self.assertEqual(self.s.family_hr_list(sub)['items'][0]['name'], 'Elif')
        # Personelin kendi kaydı değiştirilebilir ve silinebilir
        own = str(uuid4()); self.s.put_family(sub, own, dict(version=self.listed(sub)['version'], record=dict(rec, name='Kendi')))
        self.assertEqual({x['id']: x['source'] for x in self.s.family_hr_list(sub)['items']}[own], 'self')
        self.s.delete_family(sub, own, dict(version=self.listed(sub)['version']))
        self.assertNotIn(own, [x['id'] for x in self.s.family_hr_list(sub)['items']])

    def test_family_hr_cannot_target_other_person_record(self):
        a = self.person(); b = self.person(); rid = str(uuid4()); rec = dict(name='Eş', kind='spouse', month=1, day=2)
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
