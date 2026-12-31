"""A-289 / A-290: birim ve birim türünün yönetici unvanı unvan listesine bağlıdır; Temsilcilikler: Şube Sorumlusu (CI PostgreSQL)."""
import os, unittest, psycopg
from pathlib import Path
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Invalid, Conflict
from aidexa_people.titles import Titles

SQL = Path(__file__).resolve().parents[1] / 'migrations/093_sube_sorumlusu.sql'


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class YoneticiUnvani(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.t = Titles(self.s); self.k = uuid4().hex[:8]
        self.grup = str(next(g['id'] for g in self.t.catalog()['groups'] if g['name'] == 'Yönetici'))

    def unvan(self, ad): return str(self.t.add('test', dict(name=ad, groupId=self.grup))['id'])
    def surum(self, i): return next(x['version'] for x in self.t.catalog(True)['items'] if str(x['id']) == i)
    def birim(self, i): return next(u for u in self.s.list_units() if str(u['id']) == i)
    def tur(self, i): return next(u for u in self.s.list_unit_types() if str(u['id']) == i)

    def birim_yaz(self, i, unvan, version=None, active=True): return self.s.put_unit('test', i, dict(code='Y' + i[:8], name='Birim ' + i[:8], parentId=None, active=active, version=version, managerTitle=unvan))
    def tur_yaz(self, i, unvan, version=None, active=True): return self.s.put_unit_type('test', i, dict(code='Y' + i[:8].upper(), name='Tür ' + i[:8], defaultManagerTitle=unvan, sortOrder=950, active=active, version=version))

    def test_rename_merge_and_guards(self):
        a, b = 'Deneme Şefi ' + self.k, 'Deneme Lideri ' + self.k; ia, ib, u, y = self.unvan(a), self.unvan(b), str(uuid4()), str(uuid4())
        self.birim_yaz(u, '  ' + a + ' '); self.tur_yaz(y, a)
        self.assertEqual((self.birim(u)['manager_title_raw'], self.tur(y)['default_manager_title']), (a, a))  # listedeki yazılış
        for islem in (lambda: self.t.delete('test', ia, dict(version=1)), lambda: self.t.update('test', ia, dict(version=1, active=False))):
            with self.assertRaises(Conflict) as h: islem()
            self.assertIn('Birim ' + u[:8], str(h.exception)); self.assertIn('Tür ' + y[:8] + ' (birim türü)', str(h.exception))
        with self.assertRaises(Invalid): self.t.update('test', ia, dict(version=1, name='U' * 101))
        self.assertEqual(self.birim(u)['manager_title_raw'], a)  # yarım kalmaz
        r = self.t.update('test', ia, dict(version=1, name=a + ' Yeni')); self.assertEqual(r['units'], 1)
        x = self.birim(u); self.assertEqual((x['manager_title_raw'], x['version'], self.tur(y)['default_manager_title']), (a + ' Yeni', 2, a + ' Yeni'))
        with self.assertRaises(Conflict): self.birim_yaz(u, b, 1)  # açık kalmış eski form üstüne yazamaz
        self.assertEqual(self.t.merge('test', ia, dict(targetId=ib, version=self.surum(ia)))['units'], 1)
        self.assertEqual((self.birim(u)['manager_title_raw'], self.tur(y)['default_manager_title']), (b, b))
        with self.assertRaises(Conflict): self.t.update('test', ib, dict(version=self.surum(ib), active=False))
        self.birim_yaz(u, b, 3, active=False); self.tur_yaz(y, b, 3, active=False)
        self.t.update('test', ib, dict(version=self.surum(ib), active=False))  # kapalı birim ve tür engel olmaz
        self.birim_yaz(u, b, 4, active=False)  # değişmeyen eski unvan korunur

    def test_free_text_is_refused_and_old_value_stays(self):
        u = str(uuid4())
        for yaz in (lambda: self.birim_yaz(u, 'Listede Yok ' + self.k), lambda: self.tur_yaz(u, 'Listede Yok ' + self.k)):
            with self.assertRaises(Invalid) as h: yaz()
            self.assertIn('listeden seçin', str(h.exception))
        self.birim_yaz(u, None); self.assertIsNone(self.birim(u)['manager_title_raw'])
        d = next(t for t in self.s.list_unit_types() if t['code'] == 'DIREKTORLUK')
        self.s.put_unit_type('test', str(d['id']), dict(code=d['code'], name=d['name'], defaultManagerTitle='Direktör', sortOrder=d['sort_order'], active=True, version=d['version']))
        self.assertEqual(self.tur(str(d['id']))['default_manager_title'], 'Direktör')

    def test_representative_offices_head(self):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            oku = lambda: c.execute("SELECT u.manager_title,u.version,(SELECT count(*) FROM aidexa_people.titles WHERE name='Şube Sorumlusu' AND active),(SELECT count(*) FROM aidexa_people.org_log WHERE actor='migration-093') FROM aidexa_people.units u WHERE u.code='STB'").fetchone()
            once = oku(); self.assertEqual((once[0], once[2], once[3]), ('Şube Sorumlusu', 1, 2))
            c.execute(SQL.read_text(encoding='utf-8')); self.assertEqual(oku(), once)  # ikinci kez çalışınca değişmez
            c.execute("UPDATE aidexa_people.units SET manager_title='Temsilci' WHERE code='STB'"); c.execute(SQL.read_text(encoding='utf-8')); self.assertEqual(oku()[0], 'Temsilci')  # sonradan seçilen unvan ezilmez
            c.rollback()


if __name__ == '__main__': unittest.main()
