"""A-24 opt-in kabul: gercek PostgreSQL (tek kullanimlik test veritabani); 030 ve tohum birim agaci gerekir."""
import os, random, unittest
from uuid import uuid4, UUID
from aidexa_people.db import Store
from aidexa_people.domain import Invalid, Conflict

WARN = 'Sicil numarası önerilemedi: bağlı olduğu Genel Müdürlük / Temsilcilik / Şube biriminin kodu 4 haneli olmalı.'


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class RegistryPostgres(unittest.TestCase):
    def setUp(self): self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.actor = 'test-admin'; self.types = {t['code']: str(t['id']) for t in self.s.list_unit_types()}
    def units(self): return {u['code']: u for u in self.s.list_units()}
    def unit(self, code, typ, parent=None):
        i = str(uuid4()); self.s.put_unit(self.actor, i, dict(code=code, name='Test ' + code, parentId=parent, active=True, version=None, typeId=self.types[typ])); return i
    def person(self, reg, unit=None, sub=None, version=None, **kw):
        sub = sub or 'test-' + uuid4().hex
        d = dict(first='T', last='P', title='', unitId=unit, start=None, type='staff', active=True, version=version); 
        if reg is not None or 'noreg' not in kw: d['registryNo'] = reg
        self.s.put_person(self.actor, sub, d, require_registry_no=True); return sub
    def free_code(self):
        used = set(self.units())
        while True:
            c = str(random.randint(9000, 9999))
            if c not in used: return c

    def test_suggestion_from_seeded_tree(self):
        u = self.units(); r = self.s.suggest_registry_no(str(u['IKM']['id']))   # IKM -> YHD -> 0034
        self.assertEqual(r['placeCode'], '0034'); self.assertRegex(r['suggestion'], r'^P0034\d{3}$'); self.assertIsNone(r['warning'])
        code = self.free_code(); t = self.unit(code, 'TEMSILCILIK'); child = self.unit('C' + uuid4().hex[:8], 'BIRIM', t)
        self.assertEqual(self.s.suggest_registry_no(child), {'suggestion': 'P%s001' % code, 'placeCode': code, 'warning': None})
        self.assertEqual(self.s.suggest_registry_no(t)['suggestion'], 'P%s001' % code)

    def test_sequence_is_per_place_and_increments(self):
        code = self.free_code(); t = self.unit(code, 'SUBE'); self.person('P%s001' % code, t)
        self.assertEqual(self.s.suggest_registry_no(t)['suggestion'], 'P%s002' % code)
        other = self.free_code(); o = self.unit(other, 'SUBE'); self.assertEqual(self.s.suggest_registry_no(o)['suggestion'], 'P%s001' % other)

    def test_limit_999(self):
        code = self.free_code(); t = self.unit(code, 'TEMSILCILIK'); self.person('P%s999' % code, t)
        r = self.s.suggest_registry_no(t); self.assertIsNone(r['suggestion']); self.assertIn('999', r['warning'])

    def test_warning_when_no_four_digit_ancestor(self):
        u = self.units()
        for r in (self.s.suggest_registry_no(str(u['YK']['id'])), self.s.suggest_registry_no(self.unit('Z' + uuid4().hex[:8], 'SUBE'))):
            self.assertEqual((r['suggestion'], r['warning']), (None, WARN))
        self.assertEqual(self.s.suggest_registry_no(self.unit('Q' + uuid4().hex[:8], 'BIRIM', str(u['YK']['id'])))['warning'], WARN)

    def test_required_format_unique_and_no_reuse(self):
        code = self.free_code(); t = self.unit(code, 'TEMSILCILIK'); n1, n2, n3 = ['P%s%03d' % (code, i) for i in (1, 2, 3)]
        with self.assertRaises(Invalid) as e: self.person(None, t)
        self.assertEqual(str(e.exception), 'Personel Sicil Numarası zorunludur')
        with self.assertRaises(Invalid): self.person('P12', t)
        a = self.person(n1, t)
        with self.assertRaises(Conflict) as e: self.person(n1, t)
        self.assertEqual(str(e.exception), 'Bu sicil numarası daha önce kullanıldı')
        self.person(n1, t, sub=a, version=1)                      # ayni kisi kendi numarasini kaydeder
        self.person(n2, t, sub=a, version=2)                      # numara degisimi
        with self.assertRaises(Conflict): self.person(n1, t)      # eski numara baska kisiye verilemez
        self.person(n1, t, sub=a, version=3)                      # ayni kisi eski numarasina donebilir
        b = self.person(n3, t)
        with self.assertRaises(Conflict): self.person(n3, t, sub=a, version=4)
        with self.assertRaises(Invalid): self.person(None, t, sub=b, version=1)   # guncellemede de zorunlu

    def test_change_is_audited_and_legacy_null_card_readable(self):
        code = self.free_code(); t = self.unit(code, 'SUBE'); sub = 'test-' + uuid4().hex
        self.s.put_person(self.actor, sub, dict(first='E', last='S', title='', unitId=None, start=None, type='staff', active=True, version=None))   # eski yol: sicilsiz kart
        self.assertIsNone({p['subject']: p for p in self.s.list_people()}[sub]['registry_no'])
        with self.assertRaises(Invalid): self.s.put_person(self.actor, sub, dict(first='E', last='S', title='', unitId=None, start=None, type='staff', active=True, version=1), require_registry_no=True)
        n1, n2 = 'P%s001' % code, 'P%s002' % code; acts = []; real = Store.audit   # runtime rolu audit tablosunu okuyamaz (yalniz INSERT): cagrilar yakalanir
        Store.audit = lambda st, c, actor, target, action: (acts.append((actor, target, action)), real(st, c, actor, target, action))[1]
        try:
            self.s.put_person(self.actor, sub, dict(first='E', last='S', title='', unitId=None, start=None, type='staff', active=True, version=1, registryNo=n1), require_registry_no=True)
            self.s.put_person(self.actor, sub, dict(first='E', last='S', title='', unitId=None, start=None, type='staff', active=True, version=2, registryNo=n2), require_registry_no=True)
            self.s.put_person(self.actor, sub, dict(first='E', last='S', title='', unitId=None, start=None, type='staff', active=True, version=3, registryNo=n2), require_registry_no=True)
        finally: Store.audit = real
        self.assertEqual({p['subject']: p for p in self.s.list_people()}[sub]['registry_no'], n2)
        changes = [a for a in acts if a[2].startswith('person.registry_no:')]
        self.assertEqual(changes, [(self.actor, sub, 'person.registry_no:->' + n1), (self.actor, sub, 'person.registry_no:%s>%s' % (n1, n2))])
        with self.s.tx() as c: self.assertEqual(c.execute('SELECT person_subject FROM aidexa_people.used_registry_numbers WHERE registry_no=%s', (n1,)).fetchone()['person_subject'], sub)

    def test_review_account_has_no_registry(self):
        with self.assertRaises(Invalid): self.s.put_person(self.actor, 'test-' + uuid4().hex, dict(first='R', last='V', title='', unitId=None, start=None, type='review', active=True, version=None, registryNo='P0034001'), require_registry_no=True)
