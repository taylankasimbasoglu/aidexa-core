"""EXA-97 Paket 1 kabul: gercek PostgreSQL (CI, tek kullanimlik veritabani)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Invalid, Missing, today
from aidexa_people.duties import Duties
from aidexa_people.personnel import FIELDS, Personnel


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class PersonnelPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.p = Personnel(self.s); self.d = Duties(self.s); self.a = 'test-admin'; self.day = today().isoformat()
        self.units = [u for u in self.s.list_units() if u['active']][:2]
        from aidexa_people.titles import Titles
        self.titles = [str(t['id']) for t in Titles(self.s).catalog()['items'][:2]]
    def person(self, unit=0, **kw):
        sub = 'test-' + uuid4().hex
        self.s.put_person(self.a, sub, dict(first='T', last='P', title='', unitId=str(self.units[unit]['id']), start='2020-01-01', type='staff', active=True, version=None, titleIds=[self.titles[0]], **kw)); return sub
    def duty(self, scope='kurum'):
        code = 'test_' + uuid4().hex[:8]; self.d.put(self.a, code, dict(name=code, description='', scope=scope, version=None, canView=True, canEdit=False, canApprove=False, canClose=False, canDelete=False, delegable=True, active=True)); return code
    def detail(self, **kw): return {**{k: None for k in FIELDS}, **kw}

    def test_detail_versions_and_directory(self):
        sub = self.person(); self.assertEqual(self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(gender='kadin', birth_date='1990-05-01', mobile='0500 000 00 00')})['version'], 1)
        with self.assertRaises(Conflict): self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail()})
        self.assertEqual(self.p.put_detail(self.a, sub, {'version': 1, 'detail': self.detail(gender='erkek')})['version'], 2)
        row = next(r for r in self.p.directory()['items'] if r['subject'] == sub); self.assertEqual(row['gender'], 'erkek'); self.assertNotIn('mobile', row); self.assertNotIn('birth_date', row)
        with self.assertRaises(Invalid): self.p.put_detail(self.a, sub, {'version': 2, 'detail': self.detail(leave_date='2019-01-01')})
        s = self.p.summary(); self.assertEqual(s['today'], today()); self.assertNotIn('changes', s)

    def test_extra_fields_round_trip(self):
        sub = self.person(); dil = [{'name': 'Diğer', 'level': 'A1', 'document': 'x'}]; egt = [{'name': 'İlk yardım', 'provider': '', 'taken': '2024-01-01', 'until': '2027-01-01'}]
        self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(weekly_hours='22.5', military_status='muaf', sgk_code='4321', languages=dil, trainings=egt, field_suitability='uygun')})
        d = self.p.card(sub)['detail']; self.assertEqual((float(d['weekly_hours']), d['military_status'], d['sgk_code'], d['languages'], d['trainings'], d['field_suitability']), (22.5, 'muaf', '4321', dil, egt, 'uygun'))
        self.p.put_detail(self.a, sub, {'version': 1, 'detail': self.detail()}); d = self.p.card(sub)['detail']; self.assertEqual((d['weekly_hours'], d['languages'], d['trainings'], d['school']), (None, [], [], ''))

    def test_emergency_contacts_round_trip(self):
        sub = self.person(); k = [{'name': 'Rin', 'relation': 'Eş', 'phone': '0500 111 00 00', 'city': 'Antalya'}, {'name': 'Mio', 'relation': 'Kardeş', 'phone': '0500 222 00 00', 'city': ''}]
        eski = lambda: (lambda d: (d['emergency_contacts'], d['emergency_name'], d['emergency_relation'], d['emergency_phone']))(self.p.card(sub)['detail'])
        self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(emergency_contacts=k)}); self.assertEqual(eski(), (k, 'Rin', 'Eş', '0500 111 00 00'))
        self.p.put_detail(self.a, sub, {'version': 1, 'detail': self.detail(emergency_contacts=k[1:])}); self.assertEqual(eski(), (k[1:], 'Mio', 'Kardeş', '0500 222 00 00'))
        self.p.put_detail(self.a, sub, {'version': 2, 'detail': self.detail()}); self.assertEqual(eski(), ([], '', '', ''))

    def test_summary_birthdays_carry_no_birth_year(self):
        near, far = self.person(), self.person(); d = today() + timedelta(days=5); e = today() + timedelta(days=90)
        for sub, x in ((near, d), (far, e)): self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(birth_date='1990-%02d-%02d' % (x.month, min(x.day, 28)))})
        rows = {b['subject']: b for b in self.p.summary()['birthdays']}
        self.assertEqual(set(rows[near]), {'subject', 'on'}); self.assertTrue(today() <= rows[near]['on'] <= d); self.assertNotIn(far, rows)

    def move(self, sub, **kw):
        v = self.p.card(sub)['version']; return self.p.move(self.a, sub, str(uuid4()), {**dict(version=v, kind='terfi', effective=self.day, titleIds=[self.titles[1]], unitId=str(self.units[0]['id']), reason='Deneme', documentNo=''), **kw})
    def test_o_gunku_birim_ve_unvan(self):  # A-281
        from aidexa_people.o_gunku import o_gun
        sub = self.person(); kisi = lambda: next(r for r in self.p.directory()['items'] if r['subject'] == sub)
        self.assertNotIn('past', kisi()); eski = kisi(); self.move(sub, effective='2026-01-10')
        dun = today() - timedelta(days=1); self.move(sub, kind='nakil', unitId=str(self.units[1]['id']), effective=dun.isoformat())
        k = kisi(); p = k['past']; self.assertEqual([(x['title'], x['unit'], x['unitId']) for x in p], [(eski['title'], eski['unit'], str(eski['unit_id'])), (k['title'], eski['unit'], str(eski['unit_id']))])
        self.assertEqual(o_gun(p, dun - timedelta(days=1))['unit'], eski['unit']); self.assertIsNone(o_gun(p, dun)); self.assertIsNone(o_gun(None, dun))
        self.move(sub, kind='duzeltme', unitId=str(self.units[0]['id']), effective=dun.isoformat()); self.assertEqual(len(kisi()['past']), 2)  # duzeltme gecmis sayilmaz

    def test_movement_updates_card_and_history(self):
        sub = self.person(); self.move(sub); c = self.p.card(sub); self.assertEqual(len(c['movements']), 1); self.assertNotEqual(c['movements'][0]['old_title'], c['movements'][0]['new_title'])
        self.move(sub, kind='nakil', unitId=str(self.units[1]['id'])); self.assertEqual(self.p.card(sub)['movements'][0]['new_unit'], self.units[1]['name'])
        for bad in (dict(kind='terfi', unitId=str(self.units[1]['id'])), dict(kind='nakil', unitId=str(self.units[1]['id'])), dict(effective=(today() + timedelta(days=1)).isoformat(), titleIds=[self.titles[0]]), dict(effective='2019-12-31', titleIds=[self.titles[0]])):
            with self.subTest(bad), self.assertRaises(Invalid): self.move(sub, **bad)
        with self.assertRaises(Conflict): self.move(sub, version=1, titleIds=[self.titles[0]])
        self.assertEqual(len(self.p.card(sub)['movements']), 2)

    def test_movement_cannot_precede_last_one(self):
        sub = self.person(); self.move(sub, effective='2024-05-01')
        with self.assertRaises(Invalid): self.move(sub, effective='2024-04-30', titleIds=[self.titles[0]])
        self.move(sub, effective='2024-05-01', titleIds=[self.titles[0]]); self.assertEqual(len(self.p.card(sub)['movements']), 2)

    def test_card_returns_current_unit_and_titles(self):
        sub = self.person(); c = self.p.card(sub); self.assertEqual(str(c['unitId']), str(self.units[0]['id'])); self.assertEqual([str(t['id']) for t in c['titles']], [self.titles[0]])

    def test_departed_person_is_not_working(self):
        boss, sub = self.person(), self.person(); self.p.put_manager(self.a, sub, dict(managerSubject=boss, starts=self.day, reason='Deneme')); self.assertIn(sub, self.p.card(boss)['team'])
        gone = (today() - timedelta(days=1)).isoformat(); self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(leave_date=gone)}); self.assertNotIn(sub, self.p.card(boss)['team'])
        self.p.put_detail(self.a, boss, {'version': None, 'detail': self.detail(leave_date=gone)}); self.assertNotEqual(self.p.card(sub)['manager'], boss)
        with self.assertRaises(Invalid): self.d.assign(self.a, str(uuid4()), dict(subject=sub, dutyCode=self.duty(), unitId=None, starts=self.day, ends=None, reason='Deneme'))

    def test_expired_duty_can_be_renewed(self):
        sub = self.person(); old = str(uuid4()); base = dict(subject=sub, dutyCode=self.duty(), unitId=None, starts=self.day, ends=self.day, reason='Deneme'); self.d.assign(self.a, old, base)
        with self.s.tx() as c: c.execute("UPDATE aidexa_people.duty_assignment SET starts=starts-10,ends=ends-5 WHERE id=%s", (old,))
        self.assertEqual(self.p.card(sub)['duties'], []); self.d.assign(self.a, str(uuid4()), base); self.assertEqual(len(self.p.card(sub)['duties']), 1)
        self.assertIsNotNone(next(r for r in self.d.listing()['assignments'] if str(r['id']) == old)['ended_at'])

    def test_experience_and_owner(self):
        sub, other, i = self.person(), self.person(), str(uuid4()); d = dict(version=None, title='Uzman', company='Firma', sector='', starts='2015-01-01', ends='2018-01-01')
        self.p.put_experience(self.a, sub, i, d); self.assertEqual(len(self.p.card(sub)['experience']), 1)
        from aidexa_people.domain import Missing
        with self.assertRaises(Missing): self.p.put_experience(self.a, other, i, {**d, 'version': 1})
        with self.assertRaises(Missing): self.p.delete_experience(self.a, other, i, {'version': 1})
        self.p.delete_experience(self.a, sub, i, {'version': 1}); self.assertEqual(self.p.card(sub)['experience'], [])

    def test_manual_manager_blocks_cycle(self):
        x, y = self.person(), self.person(); put = lambda s, m: self.p.put_manager(self.a, s, dict(managerSubject=m, starts=self.day, reason='Deneme'))
        put(x, y); c = self.p.card(x); self.assertEqual((c['manager'], c['managerSource']), (y, 'elle')); self.assertIn(x, self.p.card(y)['team'])
        with self.assertRaises(Invalid): put(y, x)
        with self.assertRaises(Invalid): put(x, x)
        put(x, None); self.assertNotEqual(self.p.card(x)['managerSource'], 'elle')

    def test_my_team_shows_only_name_title_unit(self):
        boss, x, y = self.person(), self.person(), self.person()
        for s in (x, y): self.p.put_manager(self.a, s, dict(managerSubject=boss, starts=self.day, reason='Gizli neden'))
        up = self.p.my_team(x); self.assertEqual(set(up['manager']), {'name', 'title', 'unit'}); self.assertEqual(up['line'][0], up['manager']['name'])
        down = self.p.my_team(boss); self.assertEqual(down['teamCount'], len(self.p.card(boss)['team'])); self.assertGreaterEqual(down['teamCount'], 2)
        for secret in (boss, x, y, 'Gizli neden'): self.assertNotIn(secret, repr((up, down)))
        gone = (today() - timedelta(days=1)).isoformat()
        self.p.put_detail(self.a, y, {'version': None, 'detail': self.detail(leave_date=gone)})
        self.assertEqual(self.p.my_team(boss)['teamCount'], down['teamCount'] - 1)
        with self.assertRaises(Missing): self.p.my_team(y)

    def test_duties(self):
        sub = self.person(); self.assertEqual([d['code'] for d in self.d.listing()['duties'] if d['core']], [])  # hazir tanim yazilmaz
        kurum = self.duty(); base = dict(subject=sub, dutyCode=kurum, unitId=None, starts=self.day, ends=None, reason='Deneme'); i = str(uuid4()); self.d.assign(self.a, i, base)
        import psycopg
        with self.assertRaises(psycopg.errors.UniqueViolation): self.d.assign(self.a, str(uuid4()), base)
        with self.assertRaises(Invalid): self.d.assign(self.a, str(uuid4()), {**base, 'dutyCode': self.duty('birim')})
        self.assertEqual([x['name'] for x in self.p.card(sub)['duties']], [kurum]); self.d.end(self.a, i, {'version': 1}); self.assertEqual(self.p.card(sub)['duties'], [])
        with self.assertRaises(Conflict): self.d.end(self.a, i, {'version': 2})
        code = 'test_' + uuid4().hex[:8]; new = dict(name=code, description='', scope='kurum', version=None, canView=True, canEdit=False, canApprove=False, canClose=False, canDelete=False, delegable=True, active=True)
        self.d.put(self.a, code, new); self.assertFalse(next(d for d in self.d.listing()['duties'] if d['code'] == code)['health'])
        # Cekirdek tanim (ileride ayri kararla eklenirse) pasife alinamaz; test sonunda isaret kaldirilir.
        core = 'test_' + uuid4().hex[:8]
        with self.s.tx() as c: c.execute('INSERT INTO aidexa_people.duty(code,name,core,active) VALUES(%s,%s,true,true)', (core, core))
        try:
            with self.assertRaises(Invalid): self.d.put(self.a, core, {**new, 'name': core, 'version': 1, 'active': False})
        finally:
            with self.s.tx() as c: c.execute('UPDATE aidexa_people.duty SET core=false WHERE code=%s', (core,))

    def test_photo_reaches_own_page(self):
        from unittest import mock
        sub, other = self.person(), self.person(); before = self.s.snapshot(sub); self.assertIsNone(before['profile']['photo'])
        with mock.patch('aidexa_people.personnel.check_photo', return_value=b'jpeg'): self.p.put_photo(self.a, sub, {'content': 'x'})
        after = self.s.snapshot(sub); self.assertEqual(after['profile']['photo'], 1); self.assertGreater(after['revision'], before['revision'])  # açık sayfa yenilenir
        self.assertEqual(self.p.photo(sub), b'jpeg'); self.assertIsNone(self.s.snapshot(other)['profile']['photo'])

    def test_every_write_is_audited(self):
        import psycopg
        sub, boss = self.person(), self.person(); exp, ident = str(uuid4()), str(uuid4())
        self.p.put_detail(self.a, sub, {'version': None, 'detail': self.detail(gender='kadin')}); self.move(sub)
        self.p.put_experience(self.a, sub, exp, dict(version=None, title='Uzman', company='Firma', sector='', starts='2015-01-01', ends='2018-01-01')); self.p.delete_experience(self.a, sub, exp, {'version': 1})
        for m in (boss, None): self.p.put_manager(self.a, sub, dict(managerSubject=m, starts=self.day, reason='Deneme'))
        code = self.duty(); self.d.assign(self.a, ident, dict(subject=sub, dutyCode=code, unitId=None, starts=self.day, ends=None, reason='Deneme')); self.d.end(self.a, ident, {'version': 1})
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:  # calisma rolu audit tablosunu okuyamaz; sahip DSN'i ile dogrulanir
            got = {r[0] for r in c.execute('SELECT action FROM aidexa_people.audit WHERE actor=%s AND target=ANY(%s)', (self.a, [sub, code])).fetchall()}
        want = {'person.detail', 'person.movement', 'person.experience', 'person.experience_delete', 'person.manager', 'person.manager_clear', 'duty.upsert', 'duty.assign:' + code, 'duty.end:' + code}
        self.assertEqual(want - got, set())

    def test_health_access_is_limited_by_database(self):
        import psycopg
        code = 'test_' + uuid4().hex[:8]
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.s.tx() as c: c.execute('INSERT INTO aidexa_people.duty(code,name,health) VALUES(%s,%s,true)', (code, code))

    def test_runtime_cannot_rewrite_history(self):
        import psycopg
        for q in ('SELECT 1 FROM aidexa_people.audit', 'DELETE FROM aidexa_people.audit', 'UPDATE aidexa_people.audit SET action=action', 'DELETE FROM aidexa_people.career_movement', 'DELETE FROM aidexa_people.duty_assignment'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with self.s.tx() as c: c.execute(q)


if __name__ == '__main__': unittest.main()
