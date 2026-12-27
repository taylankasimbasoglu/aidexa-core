"""A-32 opt-in kabul: gercek PostgreSQL, yalniz tek kullanimlik test veritabani; 031 dahil tum migration'lar gerekir."""
import os, unittest, psycopg
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.titles import Titles, title_key, tr_sort_key
from aidexa_people.domain import Invalid, Conflict, Missing

TR_UP = str.maketrans('abcçdefgğhıijklmnoöpqrsştuüvwxyz', 'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ')
# 079: şemada yeri olmayan unvanlar silindi; 'Geçici ve Proje' grubunda unvan kalmadı
SEED_COUNTS = {'Üst Yönetim': 1, 'Yönetici': 10, 'Uzman Kadrosu': 8, 'Destek ve Operasyon': 10, 'Saha': 1, 'Geçici ve Proje': 0}


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TitlesPostgres(unittest.TestCase):
    def setUp(self): self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.t = Titles(self.s); self.actor = 'test-admin'

    def audited(self, action, target):  # audit tablosunu calisma rolu okuyamaz; sahip DSN'i ile dogrulanir
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            return c.execute('SELECT 1 FROM aidexa_people.audit WHERE action=%s AND target=%s AND actor=%s', (action, target, self.actor)).fetchone() is not None

    def person(self, **kw):
        sub = 'test-' + uuid4().hex; d = dict(first='Unvan', last='Test', title='', unitId=None, start=None, type='staff', active=True, version=None); d.update(kw)
        self.s.put_person(self.actor, sub, d); return sub

    def group(self, name):
        return next(g['id'] for g in self.t.catalog()['groups'] if g['name'] == name)

    def listed(self, sub):
        return {p['subject']: p for p in self.s.list_people()}[sub]

    def test_seed_groups_titles_and_key_consistency(self):
        cat = self.t.catalog(); by = {}
        for it in cat['items']: by.setdefault(it['group_name'], []).append(it['name'])
        for g, n in SEED_COUNTS.items(): self.assertEqual(len(by.get(g, [])) >= n, True, g)
        self.assertEqual([g['name'] for g in cat['groups']][:6], list(SEED_COUNTS))
        for g, names in by.items(): self.assertEqual(names, sorted(names, key=tr_sort_key), g)  # Turkce alfabetik
        for n in ('Temsilci', 'Genel Müdür', 'Sosyal İnceleme Uzmanı', 'İç Denetçi'): self.assertIn(n, [i['name'] for i in cat['items']])
        with self.s.tx() as c:  # SQL translate anahtari ile Python anahtari ayni
            for r in c.execute('SELECT name,name_key FROM aidexa_people.titles').fetchall(): self.assertEqual(title_key(r['name']), r['name_key'], r['name'])

    def test_add_new_once_and_duplicates_rejected(self):
        g = self.group('Saha'); name = 'Özel Test Unvanı ' + uuid4().hex[:6]
        r = self.t.add(self.actor, dict(name='  ' + name + ' ', groupId=str(g))); self.assertTrue(r['created'])
        for variant in (name.translate(TR_UP), name.lower(), '  ' + name.replace(' ', '   ')):
            d = self.t.add(self.actor, dict(name=variant, groupId=str(g)))
            self.assertFalse(d['created'], variant); self.assertEqual(d['id'], r['id'])
        self.assertEqual(sum(1 for i in self.t.catalog()['items'] if title_key(i['name']) == title_key(name)), 1)
        with self.assertRaises(Invalid): self.t.add(self.actor, dict(name=name + 'x', groupId=str(uuid4())))  # grup zorunlu/gecerli
        with self.assertRaises(Invalid): self.t.add(self.actor, dict(name='   ', groupId=str(g)))
        # Turkce: I -> ı, i ayri; "ILIK" ile "ilik" ayni degil
        a = self.t.add(self.actor, dict(name='ILIK' + uuid4().hex[:4], groupId=str(g)))
        self.assertTrue(a['created'])
        self.assertTrue(self.audited('title.create', str(r['id'])))

    def test_multiple_titles_save_load_and_legacy_text(self):
        cat = {i['name']: i for i in self.t.catalog()['items']}
        ids = [str(cat[n]['id']) for n in ('Temsilci', 'Mağaza Sorumlusu', 'Şube Müdürü')]
        sub = self.person(titleIds=ids)
        p = self.listed(sub); self.assertEqual([t['name'] for t in p['titles']], ['Mağaza Sorumlusu', 'Şube Müdürü', 'Temsilci']); self.assertEqual(p['title'], 'Mağaza Sorumlusu, Şube Müdürü, Temsilci')
        self.s.put_person(self.actor, sub, dict(first='Unvan', last='Test', title='', unitId=None, start=None, type='staff', active=True, version=p['version'], titleIds=[ids[1]]))
        p = self.listed(sub); self.assertEqual([t['name'] for t in p['titles']], ['Mağaza Sorumlusu']); self.assertEqual(p['title'], 'Mağaza Sorumlusu')
        # titleIds verilmezse (eski cagrilar) unvanlar ve metin degismez
        self.s.put_person(self.actor, sub, dict(first='Yeni', last='Test', title='Eski metin', unitId=None, start=None, type='staff', active=True, version=p['version']))
        self.assertEqual([t['name'] for t in self.listed(sub)['titles']], ['Mağaza Sorumlusu'])
        with self.assertRaises(Invalid): self.person(titleIds=[str(uuid4())])
        with self.assertRaises(Invalid): self.person(titleIds=ids * 3 + [str(cat[n]['id']) for n in ('Genel Müdür', 'İç Denetçi', 'Şube Başkanı')])  # 5'ten fazla
        with self.assertRaises(Invalid): self.person(type='review', titleIds=ids)
        self.assertTrue(self.audited('person.titles', sub))

    def test_rename_group_change_deactivate_and_guards(self):
        g1, g2 = self.group('Saha'), self.group('Geçici ve Proje'); n = 'Yeniden Ad ' + uuid4().hex[:6]
        t = self.t.add(self.actor, dict(name=n, groupId=str(g1))); sub = self.person(titleIds=[str(t['id'])])
        row = next(i for i in self.t.catalog()['items'] if i['id'] == t['id'])
        r = self.t.update(self.actor, t['id'], dict(version=row['version'], name=n + ' Yeni', groupId=str(g2)))
        row = next(i for i in self.t.catalog()['items'] if i['id'] == t['id'])
        self.assertEqual((row['name'], row['group_name'], row['used_count']), (n + ' Yeni', 'Geçici ve Proje', 1)); self.assertEqual(self.listed(sub)['title'], n + ' Yeni')
        with self.assertRaises(Conflict): self.t.update(self.actor, t['id'], dict(version=1, name='İç Denetçi'))  # eski surum
        with self.assertRaises(Conflict): self.t.update(self.actor, t['id'], dict(version=row['version'], name='İÇ DENETÇİ'))  # baska unvanla ayni ad
        with self.assertRaises(Conflict): self.t.delete(self.actor, t['id'], dict(version=row['version']))  # kullanilan silinemez
        self.t.update(self.actor, t['id'], dict(version=row['version'], active=False))
        self.assertNotIn(t['id'], [i['id'] for i in self.t.catalog()['items']]); self.assertIn(t['id'], [i['id'] for i in self.t.catalog(True)['items']])
        with self.assertRaises(Invalid): self.person(titleIds=[str(t['id'])])  # pasif yeni secilemez
        with self.assertRaises(Conflict): self.t.add(self.actor, dict(name=n + ' Yeni', groupId=str(g1)))  # pasif ayni ad: sessizce yeniden acilmaz
        with self.assertRaises(Missing): self.t.update(self.actor, uuid4(), dict(version=1, name='X'))
        # kullanilmayan silinebilir
        u = self.t.add(self.actor, dict(name='Silinecek ' + uuid4().hex[:6], groupId=str(g1))); self.t.delete(self.actor, u['id'], dict(version=1))
        self.assertNotIn(u['id'], [i['id'] for i in self.t.catalog(True)['items']])

    def test_merge_relinks_persons_without_duplicates(self):
        g = self.group('Saha'); a = self.t.add(self.actor, dict(name='Birlesen A ' + uuid4().hex[:6], groupId=str(g))); b = self.t.add(self.actor, dict(name='Birlesen B ' + uuid4().hex[:6], groupId=str(g)))
        both = self.person(titleIds=[str(a['id']), str(b['id'])]); only_a = self.person(titleIds=[str(a['id'])])
        row = next(i for i in self.t.catalog()['items'] if i['id'] == a['id'])
        with self.assertRaises(Invalid): self.t.merge(self.actor, a['id'], dict(targetId=str(a['id']), version=row['version']))
        r = self.t.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=row['version'])); self.assertEqual(r['moved'], 2)
        self.assertEqual([t['id'] for t in self.listed(both)['titles']], [b['id']]); self.assertEqual([t['id'] for t in self.listed(only_a)['titles']], [b['id']])
        self.assertEqual(self.listed(only_a)['title'], b['name'])
        cat = {i['id']: i for i in self.t.catalog(True)['items']}
        self.assertFalse(cat[a['id']]['active']); self.assertEqual(cat[a['id']]['merged_into'], b['id']); self.assertEqual(cat[b['id']]['used_count'], 2)
        # birlestirilen adi yazmak hedefi dondurur; birlestirilmis unvan degistirilemez/silinemez/secilemez
        again = self.t.add(self.actor, dict(name=a['name'].translate(TR_UP), groupId=str(g))); self.assertFalse(again['created']); self.assertEqual(again['id'], b['id'])
        with self.assertRaises(Conflict): self.t.update(self.actor, a['id'], dict(version=cat[a['id']]['version'], name='Baska'))
        with self.assertRaises(Conflict): self.t.delete(self.actor, b['id'], dict(version=cat[b['id']]['version']))
        with self.assertRaises(Invalid): self.person(titleIds=[str(a['id'])])
        with self.assertRaises(Conflict): self.t.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=cat[a['id']]['version']))
        self.assertTrue(self.audited('title.merge>%s' % b['id'], str(a['id'])))

    def test_runtime_role_cannot_create_groups(self):
        with self.s.tx() as c:
            with self.assertRaises(Exception): c.execute("INSERT INTO aidexa_people.title_groups(id,name,name_key) VALUES(gen_random_uuid(),'x','x')")


if __name__ == '__main__': unittest.main()
