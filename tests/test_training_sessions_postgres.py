"""A-37 opt-in kabul: gercek PostgreSQL (tek kullanimlik test veritabani); 032 dahil tum migration'lar gerekir."""
import os, random, unittest, psycopg
from datetime import date
from decimal import Decimal
from unittest import mock
from uuid import uuid4
from aidexa_people.db import Store
from aidexa_people.catalog import Catalog
from aidexa_people.training_sessions import TrainingSessions
from aidexa_people.development import Development
from aidexa_people.domain import Invalid, Conflict, Missing


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class SessionsPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.ts = TrainingSessions(self.s); self.cat = Catalog(self.s, 'training'); self.dev = Development(self.s); self.actor = 'test-admin'
        types = {t['code']: str(t['id']) for t in self.s.list_unit_types()}
        used = {u['code'] for u in self.s.list_units()}; code = next(c for c in (str(random.randint(9000, 9999)) for _ in range(500)) if c not in used)
        self.root = self.unit(code, 'TEMSILCILIK', None, types); self.child = self.unit('C' + uuid4().hex[:8], 'BIRIM', self.root, types); self.grand = self.unit('G' + uuid4().hex[:8], 'BIRIM', self.child, types); self.other = self.unit('O' + uuid4().hex[:8], 'BIRIM', None, types)
        self.p_root = self.person('Ayşe', 'Yıldız', self.root); self.p_child = self.person('Can', 'Çelik', self.child); self.p_grand = self.person('Deniz', 'Aksoy', self.grand); self.p_out = self.person('Eda', 'Zor', self.other)
        self.p_off = self.person('Pasif', 'Kişi', self.child, active=False)
        self.training = next(i for i in self.cat.catalog()['items'] if i['name'] == 'Deprem Farkındalığı')

    def unit(self, code, typ, parent, types):
        i = str(uuid4()); self.s.put_unit(self.actor, i, dict(code=code, name='Test ' + code, parentId=parent, active=True, version=None, typeId=types[typ])); return i

    def person(self, first, last, unit, active=True, typ='staff'):
        sub = 'test-' + uuid4().hex
        for _ in range(50):
            reg = 'P8%06d' % random.randint(0, 999999)
            try: self.s.put_person(self.actor, sub, dict(first=first, last=last, title='', unitId=unit, start=None, type=typ, active=active, version=None, registryNo=reg)); self.regs = getattr(self, 'regs', {}); self.regs[sub] = reg; return sub
            except (Conflict, Invalid): continue
        raise AssertionError('sicil uretilemedi')

    def audited(self, action, target):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            return c.execute('SELECT 1 FROM aidexa_people.audit WHERE action=%s AND target=%s AND actor=%s', (action, target, self.actor)).fetchone() is not None

    def payload(self, parts, **kw):
        d = dict(trainingId=str(self.training['id']), started='2026-11-02', ended='2026-11-03', hours=8, trainer='Test Eğitmen', venueType='place', venue='Antalya', certificateGiven=True, validityMonths=12, description='', participants=parts, version=None)
        d.update(kw); return d

    def part(self, sub, att='attended', **kw): return dict(subject=sub, attendance=att) | kw

    def records(self, sub, admin=True): return self.dev.list(sub, 'learning', admin=admin)['items']

    def count_sessions(self):
        with self.s.tx() as c: return c.execute('SELECT count(*) AS n FROM aidexa_people.training_sessions').fetchone()['n']

    # ---- katilimci bulma ----
    def test_unit_members_with_and_without_subunits(self):
        direct = {r['subject'] for r in self.ts.unit_members(self.root, False)['items']}; self.assertEqual(direct, {self.p_root})
        deep = {r['subject'] for r in self.ts.unit_members(self.root, True)['items']}
        self.assertEqual(deep, {self.p_root, self.p_child, self.p_grand})  # pasif ve baska birimdeki yok
        self.assertEqual({r['subject'] for r in self.ts.unit_members(self.child, True)['items']}, {self.p_child, self.p_grand})
        names = [r['last_name'] for r in self.ts.unit_members(self.root, True)['items']]; self.assertEqual(names, ['Aksoy', 'Çelik', 'Yıldız'])  # Turkce alfabetik

    def test_registry_paste_matching(self):
        r_ok, r_ch, r_off, r_out = (self.regs[x] for x in (self.p_root, self.p_child, self.p_off, self.p_out))
        raw = ' %s\n%s,%s;%s  %s\nP0000000 abc123 %s\n' % (r_ok, r_ch.lower(), r_off, r_ok, r_out, 'P12')
        res = self.ts.resolve_registry(raw)
        self.assertEqual({m['subject'] for m in res['matched']}, {self.p_root, self.p_child, self.p_out})
        self.assertEqual([i['registryNo'] for i in res['inactive']], [r_off])
        nf = {x['registryNo']: x['reason'] for x in res['notFound']}; self.assertEqual(set(nf), {'P0000000', 'ABC123', 'P12'}); self.assertEqual(nf['P0000000'], 'Bulunamadı'); self.assertIn('Biçim', nf['ABC123'])
        self.assertEqual(res['duplicatesIgnored'], 1)
        with self.assertRaises(Invalid): self.ts.resolve_registry('P3407001 ' * 1001)
        self.assertEqual(self.ts.resolve_registry('   ')['matched'], [])

    # ---- aktarim ----
    def test_transfer_creates_records_only_for_attendees(self):
        parts = [self.part(self.p_root, certNo='SRT-1', score=90), self.part(self.p_child, 'partial', hours=3.5), self.part(self.p_grand, 'absent')]
        res = self.ts.put(self.actor, str(uuid4()), self.payload(parts)); self.assertEqual((res['created'], res['absent']), (2, 1)); self.assertRegex(res['ref'], r'^EG-\d{4}-\d{4}$')
        a = self.records(self.p_root); self.assertEqual(len(a), 1); a = a[0]
        self.assertEqual((a['status'], a['title'], a['provider'], a['minutes'], a['certificate_ref'], a['active']), ('completed', 'Deprem Farkındalığı', 'Test Eğitmen', 480, 'SRT-1', True))
        self.assertEqual((a['started'].isoformat(), a['completed'].isoformat(), a['expires'].isoformat()), ('2026-11-02', '2026-11-03', '2027-11-03'))  # bitis = tamamlanma; gecerlilik 12 ay
        self.assertIn(res['ref'], a['evidence']); self.assertIn('puan 90', a['evidence']); self.assertEqual(str(a['training_id']), str(self.training['id']))
        b = self.records(self.p_child)[0]; self.assertEqual((b['minutes'], b['certificate_ref'], b['expires']), (210, '', None))  # kismen: 3,5 saat; sertifika no yok
        self.assertEqual(self.records(self.p_grand), [])  # katilmayana kayit yok
        self.assertEqual(self.dev.snapshot(self.p_root)['minutes'], 480); self.assertEqual(self.dev.snapshot(self.p_root)['certificates'], 1)
        d = self.ts.get(res['id']); self.assertEqual([(p['last_name'], p['attendance']) for p in d['participants']], [('Aksoy', 'absent'), ('Çelik', 'partial'), ('Yıldız', 'attended')])
        self.assertTrue(self.audited('training_session.create', str(res['id'])))
        # ikinci oturum referansi artar
        r2 = self.ts.put(self.actor, str(uuid4()), self.payload([self.part(self.p_out)])); self.assertEqual(int(r2['ref'][-4:]), int(res['ref'][-4:]) + 1)

    def test_quarter_hour_transfer_and_rejection(self):
        n=self.count_sessions()
        for d in (self.payload([self.part(self.p_root)],hours='1.10'),
                  self.payload([self.part(self.p_root,'partial',hours='0.30')]),
                  self.payload([self.part(self.p_root,'attended',hours='0.30')])):
            with self.subTest(d=d), self.assertRaisesRegex(Invalid,'15 dakika'):
                self.ts.put(self.actor,str(uuid4()),d)
        self.assertEqual(self.count_sessions(),n)
        self.assertEqual(self.records(self.p_root),[])
        r=self.ts.put(self.actor,str(uuid4()),self.payload([self.part(self.p_root),self.part(self.p_child,'partial',hours='0.25'),self.part(self.p_grand,'absent')],hours='1.25'))
        self.assertEqual((r['created'],r['absent']),(2,1))
        self.assertEqual(self.records(self.p_root)[0]['minutes'],75)
        self.assertEqual(self.records(self.p_child)[0]['minutes'],15)
        self.assertEqual(self.records(self.p_grand),[])
        detail=self.ts.get(r['id'])
        self.assertEqual(detail['hours'],1.25)
        self.assertEqual({x['subject']:x['hours'] for x in detail['participants']},{self.p_root:1.25,self.p_child:0.25,self.p_grand:0.0})
    def test_validation_rules(self):
        base = lambda **kw: self.payload([self.part(self.p_root)], **kw); n = self.count_sessions()
        bad = [base(ended='2026-11-01'), base(ended='2999-01-01', started='2026-11-02'), base(hours=0), base(hours=1001), base(hours='x'), base(trainer='  '), base(venueType='x'), base(venue=''), base(validityMonths=0), base(certificateGiven=False),
               base(participants=[]), base(trainingId=str(uuid4())),
               self.payload([self.part(self.p_root), self.part(self.p_root)]),                       # ayni kisi iki kez
               self.payload([self.part(self.p_root, 'partial')]),                                     # kismen: sure zorunlu
               self.payload([self.part(self.p_root, 'partial', hours=9)]),                            # oturum suresinden fazla
               self.payload([self.part(self.p_root, 'absent', certNo='X')]),                          # katilmayana sertifika
               self.payload([self.part(self.p_root, score=101)]), self.payload([self.part(self.p_root, score=-1)]), self.payload([self.part(self.p_root, 'bogus')]),
               self.payload([self.part(self.p_root, certNo='X')], certificateGiven=False, validityMonths=None),
               self.payload([self.part(self.p_off)]), self.payload([self.part('test-yok-' + uuid4().hex)])]   # pasif / olmayan personel
        for d in bad:
            with self.subTest(d=str(d)[:120]):
                with self.assertRaises(Invalid): self.ts.put(self.actor, str(uuid4()), d)
        self.assertEqual(self.count_sessions(), n)
        # online: yer zorunlu degil; sertifikasiz; gecerlilik yok
        ok = self.ts.put(self.actor, str(uuid4()), self.payload([self.part(self.p_root)], venueType='online', venue='', certificateGiven=False, validityMonths=None)); self.assertEqual(ok['created'], 1)

    def test_atomic_all_or_nothing(self):
        n = self.count_sessions(); good = self.person('Iyi', 'Kisi', self.root)
        with self.assertRaises(Invalid): self.ts.put(self.actor, str(uuid4()), self.payload([self.part(good), self.part(self.p_off)]))  # biri gecersiz -> hicbiri yazilmaz
        self.assertEqual(self.count_sessions(), n); self.assertEqual(self.records(good), [])
        # veritabani hatasi ortasinda: ayni islemdeki tum satirlar geri alinir
        real = self.s.audit
        def boom(c, actor, target, action):
            if action == 'training_session.create': raise psycopg.errors.OperationalError('zorla')
            return real(c, actor, target, action)
        with mock.patch.object(self.s, 'audit', boom):
            with self.assertRaises(psycopg.errors.OperationalError): self.ts.put(self.actor, str(uuid4()), self.payload([self.part(good), self.part(self.p_root)]))
        self.assertEqual(self.count_sessions(), n); self.assertEqual(self.records(good), []); self.assertEqual(self.records(self.p_root), [])
        with self.s.tx() as c: self.assertEqual(c.execute("SELECT count(*) AS n FROM aidexa_people.training_participants WHERE subject=%s", (good,)).fetchone()['n'], 0)

    # ---- duzenleme ----
    def test_edit_propagates_to_linked_records(self):
        sid = str(uuid4()); r = self.ts.put(self.actor, sid, self.payload([self.part(self.p_root, certNo='A-1'), self.part(self.p_child), self.part(self.p_grand, 'absent'), self.part(self.p_out)]))
        rid = {s: self.records(s)[0]['id'] for s in (self.p_root, self.p_child, self.p_out)}
        # oturum alanlari + katilim degisir: root tam->kismen(5), child -> katilmadi, grand katilmadi->katildi (yeni kayit), out cikarildi
        other = next(i for i in self.cat.catalog()['items'] if i['name'] == 'Afet Psikolojisi')
        d = self.payload([self.part(self.p_root, 'partial', hours=5, certNo='A-2'), self.part(self.p_child, 'absent'), self.part(self.p_grand)], trainingId=str(other['id']), started='2026-11-04', ended='2026-11-05', hours=10, trainer='Yeni Eğitmen', validityMonths=6, version=r['version'])
        u = self.ts.put(self.actor, sid, d); self.assertEqual((u['ref'], u['version'], u['created'], u['updated'], u['removed']), (r['ref'], 2, 1, 1, 1))
        a = self.records(self.p_root); self.assertEqual(len(a), 1); a = a[0]; self.assertEqual(a['id'], rid[self.p_root])  # ayni kayit guncellendi
        self.assertEqual((a['title'], a['provider'], a['minutes'], a['certificate_ref'], a['started'].isoformat(), a['completed'].isoformat(), a['expires'].isoformat(), a['active']), ('Afet Psikolojisi', 'Yeni Eğitmen', 300, 'A-2', '2026-11-04', '2026-11-05', '2027-05-05', True))
        c = self.records(self.p_child); self.assertEqual(len(c), 1); self.assertFalse(c[0]['active']); self.assertEqual(self.records(self.p_child, admin=False), [])  # katilmadi -> kayit pasif
        g = self.records(self.p_grand); self.assertEqual(len(g), 1); self.assertEqual((g[0]['minutes'], g[0]['active']), (600, True))
        o = self.records(self.p_out); self.assertEqual(len(o), 1); self.assertFalse(o[0]['active']); self.assertEqual(o[0]['id'], rid[self.p_out])  # cikarilan: kayit pasif, silinmez
        self.assertEqual({p['subject'] for p in self.ts.get(sid)['participants']}, {self.p_root, self.p_child, self.p_grand})
        # cikarilan kisi geri eklenince ayni kayit yeniden etkinlesir
        v = self.ts.put(self.actor, sid, self.payload([self.part(self.p_root), self.part(self.p_out)], trainingId=str(other['id']), version=2)); self.assertEqual(v['updated'], 2)
        o = self.records(self.p_out); self.assertEqual((len(o), o[0]['active'], o[0]['id']), (1, True, rid[self.p_out]))
        self.assertFalse(self.records(self.p_grand)[0]['active'])  # artik listede yok
        with self.assertRaises(Conflict): self.ts.put(self.actor, sid, self.payload([self.part(self.p_root)], version=1))  # eski surum
        with self.assertRaises(Conflict): self.ts.put(self.actor, str(uuid4()), self.payload([self.part(self.p_root)], version=3))  # olmayan oturum, surumlu
        self.assertTrue(self.audited('training_session.update', sid))

    def test_edit_keeps_participant_who_became_inactive(self):
        sid = str(uuid4()); sub = self.person('Sonra', 'Pasif', self.root); r = self.ts.put(self.actor, sid, self.payload([self.part(sub)]))
        p = next(x for x in self.s.list_people() if x['subject'] == sub); self.s.put_person(self.actor, sub, dict(first='Sonra', last='Pasif', title='', unitId=self.root, start=None, type='staff', active=False, version=p['version'], registryNo=p['registry_no']))
        self.ts.put(self.actor, sid, self.payload([self.part(sub), self.part(self.p_root)], version=r['version']))  # mevcut katilimci pasif olsa da oturum duzenlenebilir
        with self.assertRaises(Invalid): self.ts.put(self.actor, str(uuid4()), self.payload([self.part(sub)]))  # yeni oturuma pasif eklenemez

    def test_merge_of_training_relinks_sessions(self):
        g = self.cat.catalog()['groups'][0]['id']; a = self.cat.add(self.actor, dict(name='Oturum Birles A ' + uuid4().hex[:6], groupId=str(g))); b = self.cat.add(self.actor, dict(name='Oturum Birles B ' + uuid4().hex[:6], groupId=str(g)))
        sid = str(uuid4()); self.ts.put(self.actor, sid, self.payload([self.part(self.p_root)], trainingId=str(a['id'])))
        with self.assertRaises(Conflict): self.cat.delete(self.actor, a['id'], dict(version=next(x['version'] for x in self.cat.catalog(True)['items'] if x['id'] == a['id'])))  # oturumu olan silinmez
        self.cat.merge(self.actor, a['id'], dict(targetId=str(b['id']), version=next(x['version'] for x in self.cat.catalog(True)['items'] if x['id'] == a['id'])))
        self.assertEqual(self.ts.get(sid)['training_name'], b['name']); self.assertEqual(self.records(self.p_root)[0]['title'], b['name'])
        with self.assertRaises(Invalid): self.ts.put(self.actor, str(uuid4()), self.payload([self.part(self.p_root)], trainingId=str(a['id'])))  # birlestirilmis egitim secilemez

    # ---- liste ve rapor ----
    def test_list_filters_and_report_totals(self):
        t2 = next(i for i in self.cat.catalog()['items'] if i['name'] == 'Afet Psikolojisi')
        s1 = str(uuid4()); self.ts.put(self.actor, s1, self.payload([self.part(self.p_root), self.part(self.p_child, 'partial', hours=2.5), self.part(self.p_grand, 'absent')], started='2025-03-10', ended='2025-03-11', hours=6))
        s2 = str(uuid4()); self.ts.put(self.actor, s2, self.payload([self.part(self.p_child), self.part(self.p_out)], trainingId=str(t2['id']), started='2025-06-01', ended='2025-06-01', hours=4))
        ids = lambda **a: {str(x['id']) for x in self.ts.list(a)['items']}
        self.assertEqual(ids(unit_id=self.grand) & {s1, s2}, {s1})                      # grand yalniz s1'de (katilmadi olarak)
        self.assertEqual(ids(unit_id=self.root) & {s1, s2}, {s1, s2})                   # alt birimler dahil
        self.assertEqual(ids(unit_id=self.other) & {s1, s2}, {s2})
        self.assertEqual(ids(training_id=str(t2['id'])) & {s1, s2}, {s2})
        self.assertEqual(ids(**{'from': '2025-06-01', 'to': '2025-06-30'}) & {s1, s2}, {s2})
        self.assertEqual(ids(**{'from': '2025-03-11', 'to': '2025-03-11'}) & {s1, s2}, {s1})  # aralikla ortusen
        row = next(x for x in self.ts.list(dict(unit_id=self.root))['items'] if str(x['id']) == s1); self.assertEqual((row['attended'], row['partial'], row['absent'], row['hours']), (1, 1, 1, 6.0))
        rep = self.ts.report(dict(unit_id=self.root, **{'from': '2025-01-01', 'to': '2025-12-31'}))
        pt = {x['subject']: x for x in rep['personTotals']}; self.assertEqual(set(pt), {self.p_root, self.p_child, self.p_grand})
        self.assertEqual((pt[self.p_root]['hours'], pt[self.p_root]['sessions']), (6.0, 1)); self.assertEqual((pt[self.p_child]['hours'], pt[self.p_child]['sessions']), (6.5, 2)); self.assertEqual((pt[self.p_grand]['hours'], pt[self.p_grand]['absent']), (0.0, 1))
        ut = {str(x['unitId']): x for x in rep['unitTotals']}; self.assertEqual(ut[self.root]['hours'], 6.0); self.assertEqual(ut[self.child]['hours'], 6.5); self.assertEqual(self.other not in ut, True)
        self.assertEqual([x['name'] for x in rep['personTotals']], ['Deniz Aksoy', 'Can Çelik', 'Ayşe Yıldız'])  # Turkce alfabetik (soyad)
        self.assertEqual(len(rep['items']), 4); self.assertFalse(rep['truncated'])
        rep2 = self.ts.report(dict(training_id=str(t2['id'])))
        self.assertEqual({x['subject'] for x in rep2['items']} & {self.p_child, self.p_out}, {self.p_child, self.p_out})

    def test_runtime_grants(self):
        with self.s.tx() as c:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege): c.execute('DELETE FROM aidexa_people.training_sessions')


if __name__ == '__main__': unittest.main()
