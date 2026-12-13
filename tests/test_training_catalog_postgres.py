"""A-30 opt-in kabul: gercek PostgreSQL (tek kullanimlik test veritabani); 032 dahil tum migration'lar gerekir."""
import csv, os, unittest, psycopg
from pathlib import Path
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.catalog import Catalog
from aidexa_people.development import Development
from aidexa_people.titles import title_key, tr_sort_key
from aidexa_people.domain import Invalid, Conflict, Missing

TR_UP = str.maketrans('abcçdefgğhıijklmnoöpqrsştuüvwxyz', 'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ')
KAT = Path(__file__).resolve().parents[1] / 'data/katalog'


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class CatalogPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.tr = Catalog(self.s, 'training'); self.co = Catalog(self.s, 'competency'); self.dev = Development(self.s); self.actor = 'test-admin'

    def audited(self, action, target):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            return c.execute('SELECT 1 FROM aidexa_people.audit WHERE action=%s AND target=%s AND actor=%s', (action, target, self.actor)).fetchone() is not None

    def person(self):
        sub = 'test-' + uuid4().hex; self.s.put_person(self.actor, sub, dict(first='Kat', last='Test', title='', unitId=None, start=None, type='staff', active=True, version=None)); return sub

    def group(self, cat, name): return next(g['id'] for g in cat.catalog()['groups'] if g['name'] == name)

    def first_group(self, cat): return cat.catalog()['groups'][0]['id']

    def learning(self, **kw): return dict(title='x', provider='Kurum', status='completed', started='2020-01-01', completed='2020-01-02', minutes=60, certificate_ref='', expires=None, evidence='Test', active=True, version=None) | kw

    def skill(self, **kw): return dict(title='x', level=3, target=4, assessed='2020-01-01', evidence='Test', active=True, version=None) | kw

    # ---- tohum ----
    def test_seed_counts_match_csv_files(self):
        for cat, fn, groups, items in ((self.tr, 'Egitim_Katalogu.csv', 20, 227), (self.co, 'Yetkinlik_Katalogu.csv', 9, 108)):
            rows = list(csv.reader((KAT / fn).read_text(encoding='utf-8-sig').splitlines(), delimiter=';'))[1:]
            self.assertEqual((len({r[0] for r in rows}), len(rows)), (groups, items))
            c = cat.catalog(include_inactive=True)
            seeded = {(i['group_name'], i['name']) for i in c['items'] if i['group_name'] != 'Aktarılan'}
            self.assertTrue({(r[0].strip(), r[1].strip()) for r in rows} <= seeded, fn)
            # tohum disindaki ogeler yalniz testlerin ekledikleri ve 'Aktarılan' (gecmis kayitlar) olabilir
            self.assertGreaterEqual(len([g for g in c['groups'] if g['name'] != 'Aktarılan']), groups)
        with self.s.tx() as c:  # SQL translate anahtari ile Python anahtari ayni
            for t in ('trainings', 'competencies', 'training_groups', 'competency_groups'):
                for r in c.execute(f'SELECT name,name_key FROM aidexa_people.{t}').fetchall(): self.assertEqual(title_key(r['name']), r['name_key'], r['name'])

    def test_turkish_alphabetical_order(self):
        for cat in (self.tr, self.co):
            c = cat.catalog(); by = {}
            for it in c['items']: by.setdefault(it['group_name'], []).append(it['name'])
            for g, names in by.items(): self.assertEqual(names, sorted(names, key=tr_sort_key), g)
            gnames = [g['name'] for g in c['groups'] if g['sort_order'] == 0]
            self.assertEqual(gnames, sorted(gnames, key=tr_sort_key))
            self.assertIn('İnsan Kaynakları', gnames) if cat is self.tr else None
        names = [g['name'] for g in self.tr.catalog()['groups']]
        self.assertLess(names.index('İnsan Kaynakları'), names.index('İnsani Yardım İlke ve Standartları'))  # Turkce: bosluk < harf
        self.assertLess(names.index('Kalite ve İdari İşler'), names.index('Kişisel Gelişim ve İletişim'))  # a < i... Kal < Kiş

    # ---- eklenen ad bir kez ----
    def test_add_typed_once_and_duplicates_return_existing(self):
        g = self.first_group(self.tr); name = 'Özel Test Eğitimi ' + uuid4().hex[:6]
        r = self.tr.add(self.actor, dict(name='  ' + name + ' ', groupId=str(g))); self.assertTrue(r['created'])
        for variant in (name.translate(TR_UP), name.lower(), '  ' + name.replace(' ', '   ')):
            d = self.tr.add(self.actor, dict(name=variant, groupId=str(g)))
            self.assertFalse(d['created'], variant); self.assertEqual(d['id'], r['id'])
        # baska grup secilse bile ayni ad yeni kayit acmaz
        other = [x['id'] for x in self.tr.catalog()['groups'] if x['id'] != g][0]
        self.assertEqual(self.tr.add(self.actor, dict(name=name, groupId=str(other)))['id'], r['id'])
        self.assertEqual(sum(1 for i in self.tr.catalog()['items'] if title_key(i['name']) == title_key(name)), 1)
        with self.assertRaises(Invalid): self.tr.add(self.actor, dict(name=name + 'x', groupId=str(uuid4())))  # grup zorunlu/gecerli
        with self.assertRaises(Invalid): self.tr.add(self.actor, dict(name='   ', groupId=str(g)))
        self.assertNotEqual(self.tr.add(self.actor, dict(name='ILIK' + uuid4().hex[:4], groupId=str(g)))['id'], None)
        self.assertTrue(self.audited('training.create', str(r['id'])))
        # yetkinlik ayni kural
        c = self.co.add(self.actor, dict(name=name, groupId=str(self.first_group(self.co)))); self.assertTrue(c['created']); self.assertFalse(self.co.add(self.actor, dict(name=name.lower(), groupId=str(self.first_group(self.co))))['created'])

    # ---- kayit baglantisi ----
    def test_records_link_catalog_and_legacy_title_goes_to_aktarilan(self):
        sub = self.person(); item = next(i for i in self.tr.catalog()['items'] if i['name'] == 'Deprem Farkındalığı')
        ident = str(uuid4()); self.dev.put(self.actor, sub, 'learning', ident, self.learning(trainingId=str(item['id'])))
        row = self.dev.list(sub, 'learning')['items'][0]; self.assertEqual((row['title'], str(row['training_id'])), ('Deprem Farkındalığı', str(item['id'])))  # ad katalogdan
        # eski istemci (kimliksiz): katalogla eslesen baglanir (buyuk/kucuk harf duyarsiz), eslesmeyen 'Aktarılan' grubunda olusturulur
        self.dev.put(self.actor, sub, 'learning', str(uuid4()), self.learning(title='deprem FARKINDALIĞI'))
        new = 'Eski Istemci Egitimi ' + uuid4().hex[:6]; self.dev.put(self.actor, sub, 'learning', str(uuid4()), self.learning(title=new))
        rows = self.dev.list(sub, 'learning')['items']
        self.assertEqual(sum(1 for r in rows if str(r['training_id']) == str(item['id'])), 2)
        made = next(i for i in self.tr.catalog()['items'] if i['name'] == new); self.assertEqual(made['group_name'], 'Aktarılan')
        # yetkinlik
        cit = self.co.catalog()['items'][0]; self.dev.put(self.actor, sub, 'skill', str(uuid4()), self.skill(competencyId=str(cit['id'])))
        self.assertEqual(self.dev.list(sub, 'skill')['items'][0]['title'], cit['name'])
        with self.assertRaises(Invalid): self.dev.put(self.actor, sub, 'learning', str(uuid4()), self.learning(trainingId=str(uuid4())))
        with self.assertRaises(Invalid): self.dev.put(self.actor, sub, 'skill', str(uuid4()), self.skill(competencyId=str(item['id'])))  # baska katalogun kimligi

    # ---- yonetim: yeniden adlandir / grup degistir / pasiflestir ----
    def test_rename_group_change_and_deactivate(self):
        g = self.first_group(self.tr); other = self.tr.catalog()['groups'][1]['id']
        a = self.tr.add(self.actor, dict(name='Yonetim A ' + uuid4().hex[:6], groupId=str(g))); b = self.tr.add(self.actor, dict(name='Yonetim B ' + uuid4().hex[:6], groupId=str(g)))
        sub = self.person(); self.dev.put(self.actor, sub, 'learning', str(uuid4()), self.learning(trainingId=str(a['id'])))
        ver = lambda i: next(x['version'] for x in self.tr.catalog(True)['items'] if x['id'] == i)
        new = 'Yeniden Adlandi ' + uuid4().hex[:6]
        self.tr.update(self.actor, a['id'], dict(version=ver(a['id']), name=new, groupId=str(other)))
        cur = next(x for x in self.tr.catalog()['items'] if x['id'] == a['id']); self.assertEqual((cur['name'], str(cur['group_id'])), (new, str(other)))
        self.assertEqual(self.dev.list(sub, 'learning')['items'][0]['title'], new)  # kayit basligi da yansir
        with self.assertRaises(Conflict): self.tr.update(self.actor, a['id'], dict(version=1, name='x'))  # eski surum
        with self.assertRaises(Conflict): self.tr.update(self.actor, a['id'], dict(version=ver(a['id']), name=b['name'].translate(TR_UP)))  # baska ogenin adi
        self.tr.update(self.actor, a['id'], dict(version=ver(a['id']), active=False))
        self.assertNotIn(a['id'], [x['id'] for x in self.tr.catalog()['items']]); self.assertIn(a['id'], [x['id'] for x in self.tr.catalog(True)['items']])
        with self.assertRaises(Conflict): self.tr.add(self.actor, dict(name=new, groupId=str(g)))  # pasif ad yeniden eklenmez
        with self.assertRaises(Invalid): self.dev.put(self.actor, self.person(), 'learning', str(uuid4()), self.learning(trainingId=str(a['id'])))  # pasif secilemez
        self.assertTrue(self.audited('training.update', str(a['id'])))

    # ---- birlestirme / silme korumalari ----
    def test_merge_relinks_records_and_guards(self):
        g = self.first_group(self.tr); a = self.tr.add(self.actor, dict(name='Birles A ' + uuid4().hex[:6], groupId=str(g))); b = self.tr.add(self.actor, dict(name='Birles B ' + uuid4().hex[:6], groupId=str(g)))
        s1, s2 = self.person(), self.person(); self.dev.put(self.actor, s1, 'learning', str(uuid4()), self.learning(trainingId=str(a['id']))); self.dev.put(self.actor, s2, 'learning', str(uuid4()), self.learning(trainingId=str(b['id'])))
        ver = lambda i: next(x['version'] for x in self.tr.catalog(True)['items'] if x['id'] == i)
        with self.assertRaises(Invalid): self.tr.merge(self.actor, a['id'], dict(targetId=str(a['id']), version=ver(a['id'])))
        with self.assertRaises(Conflict): self.tr.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=999))
        with self.assertRaises(Missing): self.tr.merge(self.actor, a['id'], dict(targetId=str(uuid4()), version=ver(a['id'])))
        r = self.tr.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=ver(a['id']))); self.assertEqual(r['moved'], 1)
        self.assertEqual(self.dev.list(s1, 'learning')['items'][0]['title'], b['name']); self.assertEqual(str(self.dev.list(s1, 'learning')['items'][0]['training_id']), str(b['id']))
        src = next(x for x in self.tr.catalog(True)['items'] if x['id'] == a['id']); self.assertEqual((src['active'], str(src['merged_into'])), (False, str(b['id'])))
        with self.assertRaises(Conflict): self.tr.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=src['version']))  # zaten birlestirilmis
        c = self.tr.add(self.actor, dict(name='Birles C ' + uuid4().hex[:6], groupId=str(g)))
        with self.assertRaises(Conflict): self.tr.merge(self.actor, c['id'], dict(targetId=str(a['id']), version=ver(c['id'])))  # pasif/birlestirilmis hedef
        # birlestirilmis adi yazinca hedef doner (yeni kayit acilmaz)
        self.assertEqual(self.tr.add(self.actor, dict(name=a['name'], groupId=str(g)))['id'], b['id'])
        # silme: kullanilan silinmez, kullanilmayan silinir
        with self.assertRaises(Conflict): self.tr.delete(self.actor, b['id'], dict(version=ver(b['id'])))
        with self.assertRaises(Conflict): self.tr.delete(self.actor, a['id'], dict(version=ver(a['id'])))  # birlestirme hedefi/kaynagi referansli
        self.assertEqual(self.tr.delete(self.actor, c['id'], dict(version=ver(c['id']))), {'deleted': True})
        self.assertTrue(self.audited('training.delete', str(c['id'])) and self.audited('training.merge>%s' % b['id'], str(a['id'])))

    def test_competency_merge_deactivates_older_duplicate_not_deletes(self):
        g = self.first_group(self.co); a = self.co.add(self.actor, dict(name='Yet A ' + uuid4().hex[:6], groupId=str(g))); b = self.co.add(self.actor, dict(name='Yet B ' + uuid4().hex[:6], groupId=str(g)))
        sub = self.person(); self.dev.put(self.actor, sub, 'skill', str(uuid4()), self.skill(competencyId=str(a['id']), assessed='2021-01-01')); self.dev.put(self.actor, sub, 'skill', str(uuid4()), self.skill(competencyId=str(b['id']), assessed='2022-01-01'))
        ver = next(x['version'] for x in self.co.catalog(True)['items'] if x['id'] == a['id'])
        r = self.co.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=ver)); self.assertEqual(r['deactivatedDuplicates'], 1)
        rows = self.dev.list(sub, 'skill', admin=True)['items']; self.assertEqual(len(rows), 2); self.assertEqual(sorted(x['active'] for x in rows), [False, True])
        self.assertEqual(next(x for x in rows if x['active'])['assessed'].isoformat(), '2022-01-01')

    # ---- migration: mevcut basliklari bagla ----
    def test_migration_links_existing_titles_and_is_rerunnable(self):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            sub = self.person(); title = 'Gecmis Baslik ' + uuid4().hex[:6]; lid = uuid4()
            c.execute('INSERT INTO aidexa_people.learning_record(id,subject,title,provider,status,started,minutes,certificate_ref,evidence,active) VALUES(%s,%s,%s,%s,%s,%s,0,%s,%s,true)', (lid, sub, '  deprem   FARKINDALIĞI ', 'K', 'planned', '2020-01-01', '', ''))
            lid2 = uuid4(); c.execute('INSERT INTO aidexa_people.learning_record(id,subject,title,provider,status,started,minutes,certificate_ref,evidence,active) VALUES(%s,%s,%s,%s,%s,%s,0,%s,%s,true)', (lid2, sub, title, 'K', 'planned', '2020-01-01', '', ''))
            sql = (Path(__file__).resolve().parents[1] / 'migrations/032_training_competency_catalog.sql').read_text()
            c.execute(sql); c.execute(sql)  # yeniden calistirilabilir
            rows = {r[0]: r for r in c.execute('SELECT r.id,t.name,g.name FROM aidexa_people.learning_record r JOIN aidexa_people.trainings t ON t.id=r.training_id JOIN aidexa_people.training_groups g ON g.id=t.group_id WHERE r.subject=%s', (sub,)).fetchall()}
            self.assertEqual(rows[lid][1], 'Deprem Farkındalığı'); self.assertEqual((rows[lid2][1], rows[lid2][2]), (title, 'Aktarılan'))
            self.assertEqual(c.execute('SELECT count(*) FROM aidexa_people.trainings WHERE name_key=%s', (title_key(title),)).fetchone()[0], 1)
            self.assertEqual(c.execute('SELECT count(*) FROM aidexa_people.learning_record WHERE training_id IS NULL').fetchone()[0], 0)
            self.assertEqual(c.execute('SELECT count(*) FROM aidexa_people.skill_record WHERE competency_id IS NULL').fetchone()[0], 0)
            c.rollback()

    def test_runtime_cannot_edit_groups_but_can_use_catalog(self):
        with self.s.tx() as c:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege): c.execute("UPDATE aidexa_people.training_groups SET name='x'")


if __name__ == '__main__': unittest.main()
