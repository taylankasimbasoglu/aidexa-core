"""EXA-121: Performans ve Zimmet Paneli kayıtları; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, today
from aidexa_people.hr_records import HrRecords


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class HrRecordsPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.h = HrRecords(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id']); self.x = uuid4().hex[:8]
    def person(self, typ='staff', active=True):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=self.unit if typ == 'staff' else None, start='2020-01-01' if typ == 'staff' else None, type=typ, active=active, version=None)); return sub
    def yaz(self, *l, area='zimmet', actor='test-admin', ik=False, ozet='Deneme'):
        return self.h.save(actor, area, dict(changes=[dict(kind=k, id=i, version=v, subject=s, sort=0, data=d) for k, i, v, s, d in l], topic='Zimmet', summary=ozet), ik)
    def kayit(self, i, area='zimmet'): return next((r for r in self.h.listing(area)['items'] if r['id'] == i), None)
    def demirbas(self):
        kat, kalem, dem = (str(uuid4()) for _ in range(3)); no = int(self.x, 16) % 9000000 + 1; self.kalem = kalem
        self.d = dict(no=no, k=kalem, seri='SN-' + self.x, d=today().isoformat(), st='Depoda', tut='—', alis='2026-01-05', bedel=10.5, loc=self.unit, raf='', used=False, yen=None, tpl=None, rtpl=None, hg='')
        self.yaz(('zkat', kat, None, None, dict(ad='K' + self.x, ac='', on=True)), ('zkalem', kalem, None, None, dict(cat=kat, ad='Dizüstü' + self.x, marka='A', model='B', on=True)), ('zdemirbas', dem, None, None, self.d)); return dem

    def test_assign_audit_conflict(self):
        i, a = self.demirbas(), self.person(); ver = dict(self.d, st='Zimmette', tut='İmza bekliyor', used=True)
        self.yaz(('zdemirbas', i, 1, a, ver)); r = self.kayit(i); self.assertEqual((r['version'], r['subject'], r['data']['bedel']), (2, a, 10.5))
        with self.assertRaises(Conflict): self.yaz(('zdemirbas', i, 1, a, ver))
        with self.assertRaises(Forbidden): self.yaz(('zdemirbas', i, 2, None, dict(self.d, used=True)), actor=a, ik=True)
        # Bir satırı kurala uymayan istekte hiçbir satır yazılmaz.
        with self.assertRaises(Conflict): self.yaz(('zdemirbas', i, 2, None, dict(self.d, used=True)), ('zkalem', self.kalem, 1, None, None))
        self.assertEqual(self.kayit(i)['version'], 2); self.assertEqual(self.h.listing('zimmet')['log'][0]['actor'], 'test-admin')
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            self.assertIn('hr.zdemirbas.update', {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (a,)).fetchall()})

    def test_links(self):
        i = self.demirbas(); ver = dict(self.d, st='Zimmette', tut='Eksik', used=True)
        for s in ('test-yok-' + self.x, self.person('review'), self.person(active=False)):
            with self.assertRaises(Invalid): self.yaz(('zdemirbas', i, 1, s, ver))
        with self.assertRaises(Invalid): self.yaz(('zdemirbas', i, 1, None, dict(self.d, loc=str(uuid4()))))
        self.yaz(('zdemirbas', i, 1, None, None)); self.assertIsNone(self.kayit(i))

    def test_seed_and_areas(self):
        p = self.h.listing('performans'); self.assertLessEqual({'all', 'yer', 'birim'}, {r['data']['tur'] for r in p['items'] if r['kind'] == 'hkategori'})
        self.assertFalse([r for r in p['items'] if r['kind'].startswith('z')])
        with self.assertRaises(Invalid): self.yaz(('zkat', str(uuid4()), None, None, dict(ad='x', ac='', on=True)), area='performans')


if __name__ == '__main__': unittest.main()
