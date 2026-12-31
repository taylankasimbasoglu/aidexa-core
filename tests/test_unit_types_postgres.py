"""A-25/A-26/A-27 opt-in kabul: gercek PostgreSQL, yalniz tek kullanimlik test veritabani; 029 dahil tum migration'lar gerekir."""
import os, unittest
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Invalid, Conflict

SEED = [('Kurul', 'Başkan'), ('Genel Merkez', 'Genel Müdür'), ('Genel Müdürlük', 'Genel Müdür'), ('Koordinatörlük', 'Koordinatör'), ('Direktörlük', 'Direktör'),
        ('Müdürlük', 'Müdür'), ('Merkez', 'Merkez Müdürü'), ('Birim', 'Birim Sorumlusu'), ('Temsilcilik', 'Temsilci'), ('Şube', 'Şube Başkanı')]


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class UnitTypesPostgres(unittest.TestCase):
    def setUp(self): self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN'])

    def test_seed_types_and_org_tree(self):
        types = {t['name']: t for t in self.s.list_unit_types()}
        for name, title in SEED: self.assertEqual(types[name]['default_manager_title'], title)
        self.assertEqual([t['name'] for t in self.s.list_unit_types() if t['name'] in dict(SEED)][:10], [n for n, _ in SEED])
        units = {u['code']: u for u in self.s.list_units()}; by_id = {u['id']: u for u in units.values()}
        for code in 'YK SBK RDK 0034 STB KGID BIM KIM PEM UID UFM YAD YHM LDM YHD IKM MIFM IDM'.split(): self.assertIn(code, units, code)
        for code in 'OKM DAN IIM UPFM AKEM IKY'.split(): self.assertNotIn(code, units, code)  # A-82 (036): silinen 6 birim; AKM, KGM, BTM 038 ile geri eklendi
        parent = lambda c: by_id[units[c]['parent_id']]['code'] if units[c]['parent_id'] else None
        self.assertIsNone(parent('YK')); self.assertEqual(parent('0034'), 'YK'); self.assertEqual(parent('IKM'), 'YHD'); self.assertEqual(parent('UFM'), 'UID')
        self.assertEqual((units['0034']['name'], units['0034']['unit_type']['name']), ('Genel Müdürlük', 'Genel Müdürlük'))
        self.assertEqual((units['SBK']['manager_title'], units['UID']['manager_title'], units['KGID']['manager_title']), ('Şube Başkanı', 'Uluslararası İlişkiler Direktörü', 'Kaynak Geliştirme Kıdemli Uzmanı'))  # A-80/A-81 (036)

    def test_unit_fields_and_validation(self):
        s = self.s; actor = 'test-admin'; t = {x['name']: x for x in s.list_unit_types()}['Müdürlük']
        a, b = str(uuid4()), str(uuid4()); sub = 'test-' + uuid4().hex
        s.put_person(actor, sub, dict(first='Yönetici', last='Test', title='', unitId=None, start=None, type='staff', active=True, version=None))
        s.put_unit(actor, a, dict(code='T' + a[:8], name='Birim A', parentId=None, active=True, version=None, typeId=str(t['id'])))
        r = s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B', parentId=None, active=True, version=None, typeId=str(t['id']), managerTitle=' genel  MÜDÜR ', managerSubject=sub, functionalUnitId=a))
        row = {u['id']: u for u in s.list_units()}[__import__('uuid').UUID(b)]
        self.assertEqual((row['manager_title'], row['manager_title_raw'], row['manager_person']['name'], row['functional_unit']['name']), ('Genel Müdür', 'Genel Müdür', 'Yönetici Test', 'Birim A'))
        row_a = {u['id']: u for u in s.list_units()}[__import__('uuid').UUID(a)]; self.assertEqual((row_a['manager_title'], row_a['manager_title_raw']), ('Müdür', None))
        with self.assertRaises(Invalid): s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B', parentId=None, active=True, version=r['version'], functionalUnitId=b))
        with self.assertRaises(Invalid): s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B', parentId=None, active=True, version=r['version'], functionalUnitId=str(uuid4())))
        with self.assertRaises(Invalid): s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B', parentId=None, active=True, version=r['version'], managerSubject='test-yok'))
        # alanlar verilmezse mevcut deger korunur
        r2 = s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B2', parentId=None, active=True, version=r['version']))
        self.assertEqual({u['id']: u for u in s.list_units()}[__import__('uuid').UUID(b)]['manager_title'], 'Genel Müdür')
        s.put_unit(actor, b, dict(code='T' + b[:8], name='Birim B2', parentId=None, active=True, version=r2['version'], managerTitle=None, managerSubject=None, functionalUnitId=None))
        self.assertEqual({u['id']: u for u in s.list_units()}[__import__('uuid').UUID(b)]['manager_title'], 'Müdür')

    def test_type_crud_inactive_and_delete_rules(self):
        s = self.s; actor = 'test-admin'; i = str(uuid4()); code = 'T' + uuid4().hex[:8].upper()
        s.put_unit_type(actor, i, dict(code=code, name='Test türü ' + code, defaultManagerTitle='Temsilci', sortOrder=900, active=True, version=None))
        with self.assertRaises(Invalid): s.put_unit_type(actor, i, dict(code='DEGISTI', name='x', defaultManagerTitle='y', sortOrder=1, active=True, version=1))
        u = str(uuid4()); s.put_unit(actor, u, dict(code='T' + u[:8], name='Türlü', parentId=None, active=True, version=None, typeId=i))
        with self.assertRaises(Conflict): s.delete_unit_type(actor, i, dict(version=1))
        s.put_unit_type(actor, i, dict(code=code, name='Test türü ' + code, defaultManagerTitle='Temsilci', sortOrder=900, active=False, version=1))
        with self.assertRaises(Invalid): s.put_unit(actor, str(uuid4()), dict(code='T' + uuid4().hex[:8], name='Pasif türlü', parentId=None, active=True, version=None, typeId=i))
        # mevcut atama pasif turde korunur
        row = {x['id']: x for x in s.list_units()}[__import__('uuid').UUID(u)]
        s.put_unit(actor, u, dict(code=row['code'], name='Türlü 2', parentId=None, active=True, version=row['version'], typeId=i))
        free = str(uuid4()); fc = 'T' + uuid4().hex[:8].upper()
        s.put_unit_type(actor, free, dict(code=fc, name='Kullanılmayan ' + fc, defaultManagerTitle='Temsilci', sortOrder=901, active=True, version=None))
        self.assertEqual(s.delete_unit_type(actor, free, dict(version=1)), {'deleted': True})
        with self.assertRaises(Conflict): s.put_unit_type(actor, i, dict(code=code, name='Test', defaultManagerTitle='Temsilci', sortOrder=1, active=True, version=1))
