"""EXA-121: İşe Alım ve İşe Başlatma; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.hr_records import HrRecords
from aidexa_people.izinli import gunluk, izinler
from aidexa_people.onboarding import Onboarding
from aidexa_people.recruitment import Recruitment
from aidexa_people.tasks import Tasks
from test_recruitment import adim, oturum, plan


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class IsePostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.r, self.o, self.t = Recruitment(self.s), Onboarding(self.s), Tasks(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id'])
        with self.s.tx() as c: self.title = str(c.execute('SELECT id FROM aidexa_people.titles WHERE active AND merged_into IS NULL LIMIT 1').fetchone()['id'])
    def person(self, last='Abe'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='Yui', last=last, title='', unitId=self.unit, start='2020-01-01', type='staff', active=True, version=None)); return sub
    def df(self, kind, name=None): return next(x for x in self.r.snapshot()['definitions'] if x['kind'] == kind and name in (None, x['name']))
    def cand(self, i): return next(x for x in self.r.snapshot()['candidates'] if str(x['id']) == i)
    def position(self, owner, submit=True):
        i = str(uuid4()); return i, self.r.put_position('test-hr', i, dict(unitId=self.unit, titleId=self.title, quantity=1, owner=owner, templateId=str(self.df('template')['id']), advert='Yeterince uzun bir ilan metni.', reason='', submit=submit, version=None))
    def opened(self):
        i, r = self.position(self.person())
        for v in (1, 2, 3): self.r.act_position('test-hr', i, dict(version=v, action='approve', note=None))
        return i
    def add(self, pos, name=None):
        i = str(uuid4()); self.r.put_candidate('test-hr', i, dict(name=name or 'Aday ' + i[:8], email='a@example.org', phone='0500 000 00 00', sourceId=str(self.df('source')['id']), positionId=pos, education='', experience='', years=1, version=None)); return i
    def act(self, i, action, **k): return self.r.act_candidate('test-hr', i, dict(version=self.cand(i)['version'], action=action, **k))
    def audit(self, target):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: return {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (target,)).fetchall()}

    def test_seeded_definitions(self):
        d = [x for x in self.r.snapshot()['definitions']]; self.assertEqual([x['name'] for x in d if x['stage_type']][:1] + [x['name'] for x in d if x['stage_type'] == 'hired'], ['Başvuru', 'İşe başladı'])
        self.assertEqual(sum(x['kind'] == 'task' and x['mentor'] for x in d), 1)

    def test_position_flow(self):
        me = self.person(); a, ra = self.position(me); b, rb = self.position(me, False); self.assertEqual(int(rb['no'][-3:]), int(ra['no'][-3:]) + 1)
        with self.assertRaises(Forbidden): self.r.act_position(me, a, dict(version=1, action='approve', note=None), own=False)
        with self.assertRaises(Conflict): self.r.act_position('test-hr', b, dict(version=1, action='approve', note=None))
        with self.assertRaises(Conflict): self.r.delete_position('test-hr', a, dict(version=1))
        self.r.delete_position('test-hr', b, dict(version=1)); self.r.act_position('test-hr', a, dict(version=1, action='approve', note=None))
        with self.assertRaises(Conflict): self.r.act_position('test-hr', a, dict(version=1, action='approve', note=None))
        self.r.act_position('test-hr', a, dict(version=2, action='reject', note='Bütçe yok')); p = next(x for x in self.r.snapshot()['positions'] if str(x['id']) == a)
        self.assertEqual((p['status'], p['reject_note'], [x['decision'] for x in p['approvals']]), ('rejected', 'Bütçe yok', ['approved', 'rejected'])); self.assertLessEqual({'recruitment.position.submit', 'recruitment.position.reject'}, self.audit(a))
        with self.assertRaises(Invalid): self.add(a)

    def test_candidate_flow_and_real_delete(self):
        pos = self.opened(); i = self.add(pos, 'Işıl Örnekkişi')
        with self.assertRaises(Conflict): self.add(pos, 'ışıl örnekkişi')
        with self.assertRaises(Conflict): self.r.act_position('test-hr', pos, dict(version=4, action='close', note=None))
        self.act(i, 'score', score=80); self.act(i, 'note', noteId=str(uuid4()), text='Olumlu')
        with self.assertRaises(Conflict): self.act(i, 'back')
        with self.assertRaises(Conflict): self.act(i, 'start', startDate=today().isoformat())
        reason = self.df('reason'); self.act(i, 'reject', reasonId=str(reason['id']), note='')
        with self.assertRaises(Conflict): self.act(i, 'next')
        with self.assertRaises(Conflict): self.r.delete_definition('test-hr', str(reason['id']), dict(version=reason['version']))
        self.act(i, 'restore')
        while next(x for x in self.r.snapshot()['definitions'] if x['id'] == self.cand(i)['stage_id'])['stage_type'] != 'hired': self.act(i, 'next')
        self.act(i, 'start', startDate=(today() + timedelta(days=3)).isoformat()); m = self.person(); self.act(i, 'mentor', mentor=m); c = self.cand(i)
        self.assertEqual((c['mentor'], c['done'], c['notes'][0]['text']), (m, [self.df('task', 'Mentor eşleştirme')['id']], 'Olumlu')); self.act(i, 'mentor', mentor=None); self.assertEqual(self.cand(i)['done'], [])
        with self.assertRaises(Missing): self.act(i, 'mentor', mentor='yok')
        with self.assertRaises(Conflict): self.r.delete_candidate('test-hr', i, dict(version=1))
        self.r.delete_candidate('test-hr', i, dict(version=self.cand(i)['version'])); self.assertNotIn('Örnekkişi', str(self.r.snapshot()))
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            self.assertEqual(c.execute("SELECT (SELECT count(*) FROM aidexa_people.candidate_note WHERE candidate_id=%s)+(SELECT count(*) FROM aidexa_people.audit a WHERE a::text LIKE '%%Örnekkişi%%')", (i,)).fetchone()[0], 0)
        self.r.act_position('test-hr', pos, dict(version=4, action='close', note=None))

    def test_definitions(self):
        i, name = str(uuid4()), 'Aşama ' + uuid4().hex[:6]; put = lambda x, **k: self.r.put_definition('test-hr', x, dict(dict(kind='stage', name=name, stageType='normal', version=None), **k))  # noqa: E731
        put(i); L = [x for x in self.r.snapshot()['definitions'] if x['kind'] == 'stage']; self.assertEqual([str(L[-2]['id']), L[-1]['stage_type']], [i, 'hired'])
        with self.assertRaises(Conflict): put(str(uuid4()), name=name.upper())
        with self.assertRaises(Conflict): self.r.act_definition('test-hr', i, dict(version=1, action='down'))
        self.r.act_definition('test-hr', i, dict(version=1, action='up')); self.assertEqual(str([x for x in self.r.snapshot()['definitions'] if x['kind'] == 'stage'][-3]['id']), i)
        with self.assertRaises(Conflict): self.r.delete_definition('test-hr', i, dict(version=1))
        self.r.delete_definition('test-hr', i, dict(version=2)); son = L[-1]
        with self.assertRaises(Invalid): self.r.delete_definition('test-hr', str(son['id']), dict(version=son['version']))
        with self.assertRaises(Invalid): put(str(son['id']), version=son['version'])

    def mine(self, sub): return {x['title']: x for x in self.t.listing(sub)['mine']}
    def plan(self, sub): return next(x for x in self.o.listing()['items'] if x['subject'] == sub)

    def test_izin_gunleri(self):
        """A-286: süren ve gelecek onaylı izinler günleri ve vekiliyle döner; tür, neden ve açıklama dönmez."""
        a, b, c_, d, v = (self.person() for _ in range(5)); g = lambda n: today() + timedelta(days=n)  # noqa: E731
        def izin(s, i, j, vekil=None, durum='approved'):
            with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,1,1,%s,%s)", (str(uuid4()), s, g(i), g(j), durum, vekil))
        izin(a, -1, 2, v); izin(a, 10, 12); izin(b, -9, -1, v); izin(c_, 3, 9); izin(d, 0, 5, v, 'pending')
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends,status,created_by) VALUES(%s,%s,%s,'other',%s,%s,'active',%s)", (str(uuid4()), c_, v, g(5), g(20), a))
        L = lambda: [r for r in self.o.listing()['izin'] if r['subject'] in (a, b, c_, d)]  # noqa: E731
        self.assertEqual({tuple(r.values()) for r in L()}, {(a, g(-1), g(2), v), (a, g(10), g(12), None), (c_, g(3), g(9), None), (c_, g(5), g(9), v)}); self.assertEqual(set(L()[0]), {'subject', 'starts', 'ends', 'vekil'})
        self.assertEqual([gunluk(L(), g(n)) for n in (0, 4, 6)], [{a: v}, {c_: None}, {c_: v}])
        with self.s.tx() as c: self.assertEqual({r['subject'] for r in izinler(c, g(3), g(4)) if r['subject'] in (a, c_)}, {c_})
        with self.s.tx() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (v,))
        self.assertFalse([r for r in L() if r['vekil']])  # ayrılan kişi vekil gösterilmez

    def test_onboarding_tasks(self):
        p, a, b, hr = self.person('Mori'), self.person(), self.person(), self.person(); d = today().isoformat()
        S = [adim('a1', 'sgk', ad='SGK bildirgesi', sor=a, son=d), adim('a3', 'zimmet', ad='Zimmet teslimi', sor=b, son=d, bekle=True), adim('z1', ad='Kartvizit', sor=a, son=d, bekle=True)]
        r = self.o.put(hr, p, plan(*S)); self.assertEqual((r['version'], r['notified']), (2, 0)); self.assertEqual(self.mine(a), {})
        with self.assertRaises(Conflict): self.o.put(hr, p, plan(*S))
        with self.assertRaises(Conflict): self.o.put(hr, p, plan(*S, version=1))
        with self.assertRaises(Invalid): self.o.put(hr, p, plan(*S, dict(S[2], id='z2', sor=''), version=2, send='all'))
        with self.assertRaises(Invalid): self.o.put(hr, p, plan(dict(S[0], sor='yok'), *S[1:], version=2))
        self.assertEqual(self.o.put(hr, p, plan(*S, version=2, send='all'))['notified'], 1); t = self.mine(a)['SGK bildirgesi · Yui Mori']; self.assertEqual(self.mine(b), {})
        self.t.act(a, t['id'], dict(version=t['version'], action='finish', note=None)); z = self.mine(b)['Zimmet teslimi · Yui Mori']; self.assertTrue(self.plan(p)['steps'][0]['bit'])  # görev bitince adım biter, sıradaki bildirilir
        self.t.act(b, z['id'], dict(version=z['version'], action='finish', note=None)); self.assertTrue(self.plan(p)['steps'][1]['istek'][0]['v']); self.assertIn('Kartvizit · Yui Mori', self.mine(a))
        with self.assertRaises(Conflict): self.o.put(hr, p, plan(*S, version=3))  # başkası değiştirdi
        v = self.plan(p)['version']; S[0]['bit'] = S[1]['bit'] = True; self.o.put(hr, p, plan(*S[:2], dict(S[2], sor=b), version=v, send='all'))
        self.assertNotIn('Kartvizit · Yui Mori', self.mine(a)); self.assertIn('Kartvizit · Yui Mori', self.mine(b)); self.assertEqual({x['kind'] for x in self.plan(p)['notices']}, {'new', 'cancelled'})
        self.o.delete(hr, p, dict(version=self.plan(p)['version'])); self.assertNotIn('Kartvizit · Yui Mori', self.mine(b)); L = self.o.listing(); self.assertIn(p, L['removed']); self.assertNotIn(p, [x['subject'] for x in L['items']])
        self.o.put(hr, p, plan(*[dict(x, bit=False) for x in S])); self.assertLessEqual({'onboarding.save', 'onboarding.send', 'onboarding.delete', 'onboarding.step.done'}, self.audit(p))

    def test_asset_from_panel(self):
        # Zimmet Paneli'nden verilen demirbaş planı bitirir, iade geri açar; plan bitince iade planı açmaz.
        p, b, hr = self.person('Mori'), self.person(), self.person(); d = today().isoformat(); h = HrRecords(self.s); x = uuid4().hex[:8]; kat, kalem, dem = (str(uuid4()) for _ in range(3))
        yaz = lambda *l: h.save(hr, 'zimmet', dict(changes=[dict(kind=k, id=i, version=v, subject=s, sort=0, data=o) for k, i, v, s, o in l], topic='Zimmet', summary='Deneme'))
        D = dict(no=int(x, 16) % 9000000 + 1, k=kalem, seri='SN-' + x, d=d, st='Depoda', tut='—', alis='2026-01-05', bedel=1, loc=self.unit, raf='', used=False, yen=None, tpl=None, rtpl=None, hg=''); V = dict(D, st='Zimmette', tut='İmza bekliyor', used=True)
        istek = lambda: next((r for r in h.listing('zimmet')['istekler'] if r['subject'] == p), None)
        yaz(('zkat', kat, None, None, dict(ad='K' + x, ac='', on=True)), ('zkalem', kalem, None, None, dict(cat=kat, ad='İŞ TELEFONU', marka=x, model='T', on=True)), ('zdemirbas', dem, None, None, D)); self.assertEqual(h.listing('zimmet')['kalemKodu'][kalem], 'M1')
        S = [adim('a3', 'zimmet', ad='Zimmet teslimi', sor=b, son=d, istek=['M1', 'M2']), adim('z1', ad='Kartvizit', sor=b, son=d, bekle=True)]
        self.o.put(hr, p, plan(*S)); self.assertIsNone(istek()); self.o.put(hr, p, plan(*S, version=2, send='all')); self.assertEqual([z['ad'] for z in istek()['items']], ['İş telefonu', 'Dizüstü bilgisayar'])
        yaz(('zdemirbas', dem, 1, p, V)); z = istek()['items'][0]; self.assertEqual((z['v'], z['seri']), (d, D['seri'])); v = self.plan(p)['version']
        with self.assertRaises(Conflict): self.o.put(hr, p, plan(dict(S[0], istek=['M2']), S[1], version=v))
        self.o.put(hr, p, plan(dict(S[0], istek=['M1']), S[1], version=v)); self.assertIsNone(istek()); self.assertEqual(self.mine(b)['Zimmet teslimi · Yui Mori']['status'], 'done'); self.assertIn('Kartvizit · Yui Mori', self.mine(b))
        yaz(('zdemirbas', dem, 2, None, dict(D, used=True, seri='YENI-' + x))); self.assertEqual(istek()['items'][0]['v'], ''); self.assertEqual(self.mine(b)['Zimmet teslimi · Yui Mori']['status'], 'doing')
        yaz(('zdemirbas', dem, 3, p, V)); t = self.mine(b)['Kartvizit · Yui Mori']; self.t.act(b, t['id'], dict(version=t['version'], action='finish', note=None)); v = self.plan(p)['version']
        yaz(('zdemirbas', dem, 4, None, dict(D, used=True))); self.assertEqual(self.plan(p)['version'], v); self.assertLessEqual({'onboarding.asset.give', 'onboarding.asset.return'}, self.audit(p))

    def test_sessions(self):
        p, a, b, hr = self.person('Endo'), self.person(), self.person(), self.person(); gun = today() + timedelta(days=7); gun += timedelta(days=(7 - gun.weekday()) % 7); o = oturum(anlatan=b, tarih=gun.isoformat()); st = lambda **k: adim('a5', 'ory', ad='Oryantasyon', sor=a, son=gun.isoformat(), prog=[dict(o, **k)])  # noqa: E731
        self.o.put(hr, p, plan(st(), send='all')); self.assertIn('Oryantasyon oturumunuz · Yui Endo', self.mine(b)); v = lambda: self.plan(p)['version']  # noqa: E731
        self.o.put(hr, p, plan(st(d='katildi', gsure=1, puan=5, onayE=True, onayP=True), version=v(), send='a5')); s = self.plan(p)['steps'][0]
        self.assertTrue(s['bit']); self.assertEqual({self.mine(x)[k]['status'] for x, k in ((a, 'Oryantasyon · Yui Endo'), (b, 'Oryantasyon oturumunuz · Yui Endo'))}, {'done'})


if __name__ == '__main__': unittest.main()
