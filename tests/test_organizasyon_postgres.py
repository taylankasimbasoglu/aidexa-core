"""EXA-121 (063, 064) opt-in kabul: gerçek PostgreSQL, yalnız tek kullanımlık test veritabanı.
Lokasyon, birim sırası ve silme, norm kadro, geçmiş tarihli yapı, şemada gizlenenler ve son değişiklikler listesi."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Invalid, Missing, today
from aidexa_people.organizasyon import Organizasyon
from aidexa_people.titles import Titles


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class OrganizasyonPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.o = Organizasyon(self.s); self.t = Titles(self.s)
        self.x = uuid4().hex[:8]; self.a = 'org-test-' + self.x
        self.tipler = {t['code']: t['id'] for t in self.s.list_unit_types()}

    def birim(self, ad, ust=None, **ek):
        i = uuid4()
        self.s.put_unit(self.a, i, dict(code='ORG-' + uuid4().hex[:8], name=ad + ' ' + self.x, parentId=str(ust) if ust else None, active=True, version=None, typeId=str(self.tipler['BIRIM']), **ek))
        return i

    def oku(self, i): return next(u for u in self.s.list_units() if u['id'] == i)

    def unvan(self, ad):
        g = self.t.catalog()['groups'][0]['id']
        return self.t.add(self.a, {'name': ad + ' ' + self.x, 'groupId': str(g)})['id']

    def kisi(self, birim, unvanlar=()):
        s = 'org-kisi-' + uuid4().hex[:8]
        self.s.put_person(self.a, s, dict(first='Deneme', last='Kişi', title='', unitId=str(birim), start=None, type='staff', active=True, version=None, titleIds=[str(u) for u in unvanlar]))
        return s

    def lokasyon(self, ad, **ek):
        i = uuid4(); d = dict(name=ad + ' ' + self.x, kind='temsilcilik', cityCode='izmir', address='Örnek Mah. No 1', parentId=None, active=True, version=None); d.update(ek)
        self.o.lokasyon_yaz(self.a, i, d); return i

    def lok(self, i): return next(r for r in self.o.lokasyonlar()['items'] if r['id'] == i)

    def islem(self, tab, i): return [(r['name'], r['op']) for r in self.o.degisiklikler()['items'] if r['tab'] == tab and r['target'] == i]

    # ---- lokasyon ----
    def test_seed_locations_come_from_unit_tree(self):
        l = {r['name']: r for r in self.o.lokasyonlar()['items']}; m = l['Genel Merkez']
        self.assertEqual((m['kind'], m['city_code'], m['parent_id'], m['address']), ('merkez', 'istanbul', None, ''))
        self.assertEqual((l['Ankara Şube']['kind'], l['Ankara Şube']['parent_id']), ('sube', None))
        e = l['Ege Temsilciliği']; self.assertEqual((e['kind'], e['city_code'], e['parent_id'], e['address']), ('temsilcilik', 'izmir', m['id'], ''))
        u = {x['code']: x for x in self.s.list_units()}
        for kod, ad in (('0034', 'Genel Merkez'), ('BIM', 'Genel Merkez'), ('STB', 'Genel Merkez'), ('3435', 'Ege Temsilciliği'), ('0006-YT', 'Ankara Şube')):
            self.assertEqual(u[kod]['location_id'], l[ad]['id'], kod)
        self.assertIsNone(u['YK']['location_id'])

    def test_location_write_rules(self):
        a = self.lokasyon('Üst'); b = self.lokasyon('Alt', parentId=str(a)); r = self.lok(a)
        g = dict(name=r['name'], kind='sube', cityCode='ankara', address='Yeni adres', parentId=None, active=True, version=r['version'])
        for d, hata in ((dict(g, parentId=str(b)), Invalid), (dict(g, parentId=str(a)), Invalid), (dict(g, version=99), Conflict), (dict(g, kind='depo'), Invalid), (dict(g, cityCode=None), Invalid),
                        (dict(g, name=self.lok(b)['name'].upper().replace('I', 'İ')), Conflict), (dict(g, name=' '), Invalid), (dict(g, cityCode='yok-' + self.x), Invalid)):
            with self.subTest(d), self.assertRaises(hata): self.o.lokasyon_yaz(self.a, a, d)
        u = self.birim('Bağlı', locationId=str(a)); self.assertEqual((self.oku(u)['city_code'], self.oku(u)['location_id']), ('izmir', a))
        self.o.lokasyon_yaz(self.a, a, g); r = self.lok(a)
        self.assertEqual((r['kind'], r['city'], r['address'], r['version']), ('sube', 'Ankara', 'Yeni adres', 2))
        self.assertEqual((self.oku(u)['city_code'], self.oku(u)['version']), ('ankara', 2))
        self.assertEqual(self.islem('lok', a), [(r['name'], 'Güncellendi: tür, şehir, adres'), (r['name'], 'Lokasyon eklendi')])
        self.o.lokasyon_yaz(self.a, a, dict(g, active=False, version=2)); self.assertEqual(self.islem('lok', a)[0][1], 'Pasife alındı')
        with self.assertRaises(Invalid): self.birim('Yeni', locationId=str(a))
        k = self.oku(u)  # bağlı birim korunur ve kaydedilebilir; eski ekran yalnız şehri değiştirirse çelişen bağ kalkar
        d = dict(code=k['code'], name=k['name'], parentId=None, active=True, version=k['version'])
        self.s.put_unit(self.a, u, dict(d, locationId=str(a))); self.assertEqual(self.oku(u)['location_id'], a)
        self.s.put_unit(self.a, u, dict(d, version=k['version'] + 1, cityCode='izmir')); self.assertEqual((self.oku(u)['location_id'], self.oku(u)['city_code']), (None, 'izmir'))

    # ---- sıra ----
    def test_move_changes_only_siblings(self):
        ust = self.birim('Üst'); k = [self.birim(a, ust) for a in 'ABC']
        sira = lambda: [u['id'] for u in sorted((u for u in self.s.list_units() if u['parent_id'] == ust), key=lambda u: u['sort_order'])]
        self.assertEqual(sira(), k)
        self.o.birim_tasi(self.a, k[2], {'direction': 'up', 'version': 1}); self.assertEqual(sira(), [k[0], k[2], k[1]])
        self.assertEqual([self.oku(i)['version'] for i in k], [1, 2, 2])
        with self.assertRaises(Conflict): self.o.birim_tasi(self.a, k[2], {'direction': 'up', 'version': 1})
        with self.assertRaises(Conflict): self.o.birim_tasi(self.a, k[1], {'direction': 'down', 'version': 2})
        with self.assertRaises(Invalid): self.o.birim_tasi(self.a, k[1], {'direction': 'sola', 'version': 2})
        self.assertEqual(self.islem('birim', k[2])[0][1], 'Sıra değiştirildi (yukarı)')
        with self.s.tx() as c: c.execute('UPDATE aidexa_people.units SET sort_order=0 WHERE parent_id=%s', (ust,))  # eski kayıtlar: sıra eşit, ada göre
        self.o.birim_tasi(self.a, k[0], {'direction': 'down', 'version': self.oku(k[0])['version']}); self.assertEqual(sira(), [k[1], k[0], k[2]])

    # ---- silme ----
    def test_delete_only_unreferenced_unit(self):
        ust = self.birim('Üst'); alt = self.birim('Alt', ust); f = self.birim('Fonk', functionalUnitId=str(ust)); t = self.unvan('Muhasebe Uzmanı'); s = self.kisi(ust, [t]); self.o.kadro_yaz(self.a, ust, t, {'norm': 2, 'version': None})
        with self.assertRaises(Conflict) as e: self.o.birim_sil(self.a, ust, {'version': 1})
        for m in ('1 alt birim', '1 personel', '1 unvan kadrosu', 'fonksiyonel'): self.assertIn(m, str(e.exception))
        with self.assertRaises(Conflict): self.o.birim_sil(self.a, alt, {'version': 9})
        self.o.birim_sil(self.a, alt, {'version': 1}); self.assertNotIn(alt, [u['id'] for u in self.s.list_units()])
        self.assertEqual(self.islem('birim', alt)[0][1], 'Birim silindi')
        with self.assertRaises(Missing): self.o.birim_sil(self.a, alt, {'version': 1})
        self.o.birim_sil(self.a, f, {'version': 1})
        self.s.put_person(self.a, s, dict(first='Deneme', last='Kişi', title='', unitId=None, start=None, type='staff', active=True, version=1, titleIds=[]))
        self.o.kadro_yaz(self.a, ust, t, {'norm': 0, 'version': 1})
        with self.assertRaisesRegex(Conflict, 'geçmişte bu birimde'): self.o.birim_sil(self.a, ust, {'version': 1})
        b = self.birim('Belge')  # başka modülün JSON kaydı
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.hr_definition(id,kind,key,data) VALUES(%s,'shift_unit',%s,jsonb_build_object('unitId',%s::text))", (uuid4(), self.x, str(b)))
        with self.assertRaisesRegex(Conflict, 'başka ekranlarda'): self.o.birim_sil(self.a, b, {'version': 1})
        with self.s.tx() as c: c.execute("DELETE FROM aidexa_people.hr_definition WHERE kind='shift_unit' AND key=%s", (self.x,))
        self.o.gizli_yaz(self.a, {'items': [f'b:{b}:m:0'], 'version': self.o.gizliler()['version']})  # gizleme seçimi silmeyi engellemez
        self.assertEqual(self.o.birim_sil(self.a, b, {'version': 1}), {'deleted': True})

    # ---- norm kadro ----
    def test_norm_headcount(self):
        b = self.birim('Kadro'); t = self.unvan('Muhasebe Uzmanı'); y = lambda n, v: self.o.kadro_yaz(self.a, b, t, {'norm': n, 'version': v}); al = lambda: [(x['id'], x['norm'], x['version']) for x in self.oku(b)['titles']]
        with self.assertRaises(Invalid): y(0, None)
        self.assertEqual(y(1, None), {'norm': 1, 'version': 1}); self.assertEqual(al(), [(t, 1, 1)])
        with self.assertRaises(Conflict): y(2, None)
        self.assertEqual(y(3, 1)['version'], 2); self.kisi(b, [t]); self.kisi(b, [t])
        with self.assertRaisesRegex(Conflict, 'Dolu kadro azaltılamaz'): y(1, 2)
        for n in (-1, 1000, True, '2', 1.5, None):
            with self.subTest(n), self.assertRaises(Invalid): y(n, 2)
        self.assertEqual(y(2, 2)['norm'], 2)
        self.assertEqual([op for _, op in self.islem('kadro', b)], [f'Kadro: Muhasebe Uzmanı {self.x} 3 → 2', f'Kadro: Muhasebe Uzmanı {self.x} 1 → 3', f'Kadro eklendi: Muhasebe Uzmanı {self.x} (1)'])
        self.s.put_unit(self.a, b2 := self.birim('Kapalı'), dict(code='ORG-' + uuid4().hex[:8], name='Kapalı', parentId=None, active=False, version=1))
        with self.assertRaisesRegex(Invalid, 'Kapalı birime'): self.o.kadro_yaz(self.a, b2, t, {'norm': 1, 'version': None})
        with self.assertRaises(Conflict): self.t.delete(self.a, self.sil_unvan(b), {'version': 1})

    def sil_unvan(self, b):
        t = self.unvan('Kadrolu'); self.o.kadro_yaz(self.a, b, t, {'norm': 1, 'version': None}); return t

    def test_title_merge_moves_headcount(self):
        a, b = self.birim('Bir'), self.birim('İki'); kaynak, hedef = self.unvan('Kaynak'), self.unvan('Hedef')
        for u, t, n in ((a, kaynak, 2), (a, hedef, 3), (b, kaynak, 4)): self.o.kadro_yaz(self.a, u, t, {'norm': n, 'version': None})
        self.t.merge(self.a, kaynak, {'targetId': str(hedef), 'version': 1})
        self.assertEqual([[(x['id'], x['norm']) for x in self.oku(u)['titles']] for u in (a, b)], [[(hedef, 5)], [(hedef, 4)]])
        self.assertIn('2 kadro kaydı taşındı', self.islem('unvan', kaynak)[0][1])

    # ---- gizlenenler ----
    def test_hidden_positions_version_and_shape(self):
        r = self.o.gizliler(); b = str(uuid4()); l = ['k:kisi-1', f'b:{b}:m:0', f'b:{b}:{b}:12']
        y = self.o.gizli_yaz(self.a, {'items': l, 'version': r['version']}); self.assertEqual((y['items'], self.o.gizliler()['items']), (l, l))
        with self.assertRaises(Conflict): self.o.gizli_yaz(self.a, {'items': [], 'version': r['version']})
        for k in ('kisi', ['x'], ['k:a', 'k:a'], [1], ['k:<b>'], ['k:a'] * 501):
            with self.subTest(str(k)[:20]), self.assertRaises(Invalid): self.o.gizli_yaz(self.a, {'items': k, 'version': y['version']})
        self.o.gizli_yaz(self.a, {'items': [], 'version': y['version']})

    # ---- geçmiş ----
    def test_history_rebuilds_past_day(self):
        """Günlük satırları yönetici bağlantısıyla geriye alınır (yalnız testte): dünkü yapı bugünkü değişiklikten etkilenmez."""
        import psycopg
        ust, b = self.birim('Üst'), self.birim('Birim'); t = self.unvan('Muhasebe Uzmanı'); s = self.kisi(b, [t]); y = self.kisi(ust)
        self.o.kadro_yaz(self.a, b, t, {'norm': 4, 'version': None}); k = self.oku(ust)
        self.s.put_unit(self.a, ust, dict(code=k['code'], name=k['name'], parentId=None, active=True, version=k['version'], managerSubject=y))
        k = self.oku(b); self.s.put_unit(self.a, b, dict(code=k['code'], name=k['name'], parentId=str(ust), active=True, version=k['version']))
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute("UPDATE aidexa_people.org_history SET at=at-interval '3 days'")
        gun = today() - timedelta(days=3); k = self.oku(b)
        self.s.put_unit(self.a, b, dict(code=k['code'], name='Yeni ad ' + self.x, parentId=None, active=True, version=k['version'])); self.o.kadro_yaz(self.a, b, t, {'norm': 7, 'version': 1})
        self.s.put_person(self.a, s, dict(first='Deneme', last='Kişi', title='', unitId=str(ust), start=None, type='staff', active=True, version=1, titleIds=[]))
        g = self.o.gecmis_gunleri(); self.assertEqual((g['since'] <= gun, gun in g['days'], today() in g['days']), (True, True, False))
        r = self.o.gecmis(gun.isoformat()); u = {x['id']: x for x in r['units']}; p = {x['subject']: x for x in r['people']}
        self.assertEqual((u[str(b)]['name'], u[str(b)]['parent_id'], [(x['id'], x['norm']) for x in u[str(b)]['titles']]), ('Birim ' + self.x, str(ust), [(str(t), 4)]))
        self.assertEqual((p[s]['unit_id'], [x['id'] for x in p[s]['titles']], p[s]['manager']), (str(b), [str(t)], y))
        self.assertEqual(sorted(u[str(b)]), sorted(self.oku(b)))
        for kotu, hata in ((today().isoformat(), Invalid), ('2020-01-01', Missing), ('dün', Invalid)):
            with self.subTest(kotu), self.assertRaises(hata): self.o.gecmis(kotu)
        self.assertNotIn('Deneme', repr([x for x in r['people'] if x['subject'] == s]))

    def test_runtime_cannot_rewrite_history(self):
        import psycopg
        for q in ('DELETE FROM aidexa_people.org_history', 'UPDATE aidexa_people.org_history SET at=at', 'DELETE FROM aidexa_people.org_log', "UPDATE aidexa_people.org_log SET op='x'", 'DELETE FROM aidexa_people.location'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with self.s.tx() as c: c.execute(q)


if __name__ == '__main__': unittest.main()
