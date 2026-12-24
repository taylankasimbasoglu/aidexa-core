"""EXA-112: araç yetkisi; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Missing, today
from aidexa_people.vehicle import Vehicle


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class VehiclePostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.v = Vehicle(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id'])
    def person(self, typ='staff', **kw):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=self.unit if typ == 'staff' else None, start='2020-01-01' if typ == 'staff' else None, type=typ, active=True, version=None, **kw)); return sub
    def data(self, version=None, days=400, **kw):
        end = (today() + timedelta(days=days)).isoformat()
        return dict(dict(version=version, license=dict(until=end, classes=[{'class': 'B', 'issued': '2015-05-01'}, {'class': 'C', 'issued': '2018-05-01'}]), src=[{'class': 'SRC2', 'issued': '2020-01-01', 'until': end}],
                         psycho=dict(date='2024-01-01', until=end, suitable=True), required=dict(license=True, src=True, psycho=True), manual=None), **kw)

    def test_states_and_own_view(self):
        self.assertEqual(self.v.mine(self.person()), {'applies': False})
        sub = self.person(vehicleUse=True); m = self.v.mine(sub); self.assertEqual((m['status'], [x['state'] for x in m['documents']]), ('pasif', ['pasif'] * 3))
        self.v.put('test-admin', sub, self.data()); m = self.v.mine(sub); self.assertEqual((m['status'], m['classes'], m['src']), ('aktif', ['B', 'C'], ['SRC2']))
        with self.assertRaises(Conflict): self.v.put('test-admin', sub, self.data())
        self.v.put('test-admin', sub, self.data(1, days=1)); self.assertEqual(self.v.mine(sub)['status'], 'suresi_yaklasiyor')
        bad = self.data(2); bad['psycho']['suitable'] = False; self.v.put('test-admin', sub, bad); m = self.v.mine(sub); self.assertEqual(m['status'], 'pasif')
        for secret in ('uygun', 'suitable', 'result'): self.assertNotIn(secret, repr(m))  # psikoteknik sonucu personele dönmez
        self.v.put('test-admin', sub, dict(bad, version=3, manual=dict(status='aktif', reason='Geçici görev'))); m = self.v.mine(sub); self.assertEqual((m['status'], m['manual'], m['reason']), ('aktif', True, 'Geçici görev'))
        self.v.put('test-admin', sub, self.data(4, license=None, src=[], psycho=None, required=dict(license=False, src=False, psycho=False))); c = self.v.card(sub)
        self.assertEqual((c['status'], c['license'], c['src'], c['psycho'], c['manual'], c['version']), ('aktif', None, [], None, None, 5)); self.assertEqual({x['state'] for x in self.v.mine(sub)['documents']}, {'gerekmez'})

    def test_only_staff(self):
        with self.assertRaises(Missing): self.v.card('yok-' + uuid4().hex)
        with self.assertRaises(Forbidden): self.v.put('test-admin', self.person('review'), self.data())


if __name__ == '__main__': unittest.main()
