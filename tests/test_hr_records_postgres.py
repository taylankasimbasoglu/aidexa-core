"""EXA-121: Performans ve Zimmet Paneli kayıtları; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, today
from aidexa_people.catalog import Catalog
from aidexa_people.development import Development
from aidexa_people.hr_records import HrRecords, IsgEgitim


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
        with self.assertRaises(Invalid): self.yaz(('zdemirbas', i, 2, None, dict(self.d, used=True)), ('zkalem', self.kalem, 1, None, None))
        self.assertEqual(self.kayit(i)['version'], 2); self.assertEqual(self.h.listing('zimmet')['log'][0]['actor'], 'test-admin')
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            self.assertIn('hr.zdemirbas.update', {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (a,)).fetchall()})

    def test_links(self):
        i = self.demirbas(); ver = dict(self.d, st='Zimmette', tut='Eksik', used=True)
        for s in ('test-yok-' + self.x, self.person('review'), self.person(active=False)):
            with self.assertRaises(Invalid): self.yaz(('zdemirbas', i, 1, s, ver))
        with self.assertRaises(Invalid): self.yaz(('zdemirbas', i, 1, None, dict(self.d, loc=str(uuid4()))))
        self.yaz(('zdemirbas', i, 1, None, None)); self.assertIsNone(self.kayit(i))

    def test_isg_izin(self):
        """A-287: İSG listesi yalnız bugün izinli olanı ve vekilini verir; öteki alanlarda bu bilgi yoktur."""
        a, v, b = self.person(), self.person(), self.person(); g = lambda n: today() + timedelta(days=n)  # noqa: E731
        with self.s.tx() as c:
            for s, i, j, d, st in ((a, -1, 1, v, 'approved'), (b, 1, 2, v, 'approved'), (v, 0, 0, None, 'pending')):
                c.execute("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,charged,status,kind,return_date,deputy,manager_status) VALUES(%s,%s,%s,%s,1,%s,%s,'unpaid',%s,%s,'none')", (uuid4(), s, g(i), g(j), 1 if st == 'approved' else None, st, g(j + 1), d))
        L = [r for r in self.h.listing('isg')['izin'] if r['subject'] in (a, v, b)]
        self.assertEqual(L, [{'subject': a, 'vekil': v}]); self.assertNotIn('izin', self.h.listing('performans'))

    def test_seed_and_areas(self):
        p = self.h.listing('performans'); self.assertLessEqual({'all', 'yer', 'birim'}, {r['data']['tur'] for r in p['items'] if r['kind'] == 'hkategori'})
        self.assertFalse([r for r in p['items'] if r['kind'].startswith('z')])
        with self.assertRaises(Invalid): self.yaz(('zkat', str(uuid4()), None, None, dict(ad='x', ac='', on=True)), area='performans')

    def test_isg_seed_and_catalog(self):
        p = self.h.listing('isg')['items']; temel = next(r for r in p if r['kind'] == 'egturu' and r['data']['per'] == 'sinif')
        self.assertEqual({r['data']['key'] for r in p if r['kind'] == 'uyari'} & {'egit', 'saglik', 'sgk'}, {'egit', 'saglik', 'sgk'}); self.assertEqual(temel['data']['ad'], 'İş Sağlığı ve Güvenliği Temel Eğitimi')
        katalog = lambda: {str(i['id']): i['name'] for i in Catalog(self.s, 'training').catalog(True)['items']}  # noqa: E731
        d = dict(kid=None, ad='Sürüş ' + self.x, per='sabit', ay=36, zor=True, hedef='arac', aktif=True); i = str(uuid4())
        self.yaz(('egturu', i, None, None, d), area='isg'); r = self.kayit(i, 'isg'); kid = r['data']['kid']; self.assertEqual(katalog()[kid], d['ad'])
        # Ad değişikliği aynı katalog öğesine işlenir; aynı ada ikinci tür açılamaz.
        self.yaz(('egturu', i, 1, None, dict(r['data'], ad='Güvenli sürüş ' + self.x)), area='isg'); self.assertEqual(katalog()[kid], 'Güvenli sürüş ' + self.x)
        self.assertEqual(self.kayit(i, 'isg')['data']['ad'], 'Güvenli sürüş ' + self.x)
        with self.assertRaises(Conflict): self.yaz(('egturu', str(uuid4()), None, None, dict(d, ad='GÜVENLİ SÜRÜŞ ' + self.x.upper())), area='isg')
        # Akademideki eğitim içeriği aynı adla açılınca aynı katalog öğesini kullanır.
        a = str(uuid4()); self.yaz(('egticerik', a, None, None, dict(kid=None, ad='Güvenli sürüş ' + self.x, sure=4, alan=None, egitmen=self.person(), adim=None, aktif=True)), area='egitim')
        self.assertEqual(self.kayit(a, 'egitim')['data']['kid'], kid)

    def test_isg_learning_is_shared_record(self):
        dev = Development(self.s); e = IsgEgitim(self.s, dev); a = self.person(); i = str(uuid4()); bugun = today().isoformat()
        kid = next(r for r in self.h.listing('isg')['items'] if r['kind'] == 'egturu' and r['data']['per'] == 'sinif')['data']['kid']
        e.put('test-admin', a, i, dict(trainingId=kid, completed='2026-01-05', expires='2031-01-05'))
        k = next(r for r in e.listing()['items'] if r['subject'] == a); self.assertEqual((str(k['id']), str(k['training_id']), k['expires'].isoformat()), (i, kid, '2031-01-05'))
        self.assertEqual([str(x['id']) for x in dev.list(a, 'learning', admin=True)['items']], [i])
        baska = next(str(t['id']) for t in Catalog(self.s, 'training').catalog()['items'] if t['name'] == 'Ergonomi')
        for x in (dict(trainingId=baska, completed='2026-01-05', expires='2031-01-05'), dict(trainingId=kid, completed='2026-01-05', expires='2026-01-05'), dict(trainingId=kid, completed=bugun)):
            with self.assertRaises(Invalid): e.put('test-admin', a, str(uuid4()), x)

    def test_hazard_goes_to_person(self):
        a, i = self.person(), str(uuid4()); sinif = lambda: next(p for p in self.s.list_people() if p['subject'] == a)['hazard_class']  # noqa: E731
        self.yaz(('tehlike', i, None, a, dict(sinif='tehlikeli', gerekce='Depoda çalışıyor')), area='isg'); self.assertEqual(sinif(), 'tehlikeli')
        with self.assertRaises(Forbidden): self.yaz(('tehlike', i, 1, a, dict(sinif=None, gerekce='')), area='isg', actor=a, ik=True)
        self.yaz(('tehlike', i, 1, a, dict(sinif=None, gerekce='')), area='isg'); self.assertIsNone(sinif())


if __name__ == '__main__': unittest.main()
