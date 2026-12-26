"""EXA-121 (iş 85): Benim Sayfam Yönetimi kayıtları (069) ile bildirim tercihi, okundu işareti ve hedef ilerlemesi (070); gerçek PostgreSQL."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
from psycopg.types.json import Jsonb
from aidexa_people.benim import Page
from aidexa_people.bildirim import DEFAULT, Goals, Reminders
from aidexa_people.calendar_reminders import reminders
from aidexa_people.calendar_service import CalendarService
from aidexa_people.content import Content
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.feedback import Feedback
from aidexa_people.hr_definitions import HrDefinitions
from aidexa_people.personnel import Personnel
from aidexa_people.sayfam import OwnPage
from aidexa_people.social import Social
from aidexa_people.support import Support

A = 'test-admin'


def gun(n): return (today() + timedelta(days=n)).isoformat()


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class BenimBildirimPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.p = Page(self.s); self.soc = Social(self.s); self.r = Reminders(self.s); self.g = Goals(self.s)
        self.units = [u for u in self.s.list_units() if u['active']]; self.unit = next(u for u in self.units if u['parent_id'])
        ust = {str(self.unit['id'])}; u = self.unit
        while u and u['parent_id']: ust.add(str(u['parent_id'])); u = next((x for x in self.units if x['id'] == u['parent_id']), None)
        self.other = next(u for u in self.units if str(u['id']) not in ust)
        with self.s.tx() as c: self.onceki = [r['id'] for r in c.execute("SELECT id FROM aidexa_people.hr_record").fetchall()]  # hazır kayıtlar korunur
        self.addCleanup(self.temizle)

    def temizle(self):
        with self.s.tx() as c:
            c.execute("DELETE FROM aidexa_people.page_definition WHERE kind='page_text'"); c.execute("DELETE FROM aidexa_people.hr_definition WHERE kind='component'")
            c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('hedef','hkategori','donem') AND NOT id = ANY(%s)", (self.onceki,))

    def person(self, unit=None):
        sub = 'test-' + uuid4().hex
        self.s.put_person(A, sub, dict(first='Deneme', last='Kişi', title='', unitId=str((unit or self.unit)['id']), start='2020-01-01', type='staff', active=True, version=None)); return sub

    def duy(self, ident=None, version=None, active=True, **ek):
        i = ident or str(uuid4()); u = str(self.unit['id'])
        self.p.put_announcement(A, i, dict(version=version, active=active, payload=dict(dict(title='Duyuru', body='Metin', date=gun(0), ends=None, senderUnitId=u, all=True, unitIds=[]), **ek))); return i

    def duyurular(self, sub): return {n['key'].split(':')[1]: n for n in self.soc.snapshot(sub)['notifications'] if n['key'].startswith('announcement:')}

    def test_announcement_targets_dates_read_and_history(self):
        ic, dis = self.person(), self.person(self.other); u = str(self.unit['id'])
        hepsi, bizim = self.duy(), self.duy(all=False, unitIds=[u])
        ileri, gecmis, kapali = self.duy(date=gun(1)), self.duy(date=gun(-3), ends=gun(-1)), self.duy(active=False)
        a, b = self.duyurular(ic), self.duyurular(dis)
        self.assertTrue({hepsi, bizim} <= set(a)); self.assertIn(hepsi, b); self.assertNotIn(bizim, b)
        for x in (ileri, gecmis, kapali): self.assertNotIn(x, a)
        self.assertEqual((a[bizim]['body'], a[bizim]['sender'], a[bizim]['read']), ('Metin', self.unit['name'], False))
        self.soc.mark_read(ic, dict(key='announcement:' + bizim)); self.assertTrue(self.duyurular(ic)[bizim]['read'])
        with self.assertRaises(Missing): self.soc.mark_read(dis, dict(key='announcement:' + bizim))
        with self.assertRaises(Conflict): self.duy(bizim, None)
        self.duy(bizim, 1, title='Yeni başlık'); self.assertEqual(self.duyurular(ic)[bizim]['text'], 'Yeni başlık')
        with self.assertRaises(Conflict): self.p.remove(A, 'announcement', bizim, dict(version=1))
        self.p.remove(A, 'announcement', bizim, dict(version=2)); self.assertNotIn(bizim, self.duyurular(ic))
        self.assertNotIn(bizim, {x['id'] for x in self.p.manage()['announcements']})
        with self.assertRaises(Missing): self.duy(bizim, 3)
        with self.s.tx() as c: self.assertEqual(c.execute("SELECT count(*) AS n FROM aidexa_people.content_history WHERE kind='announcement' AND id=%s", (bizim,)).fetchone()['n'], 3)
        with self.assertRaises(Invalid): self.duy(all=False, unitIds=[str(uuid4())])
        with self.assertRaises(Invalid): Content(self.s).list('announcement')  # genel içerik ucu duyuruyu açmaz

    def test_page_reads_components_and_texts(self):
        sub = self.person(); m = self.p.mine(sub); self.assertEqual((m['cards'], m['speed'], m['texts']['kutGun']), ({'hidden': [], 'locked': []}, None, 3))
        kart = dict(name='support', on=True, hideable=False, ownerUnitId=None, all=False, unitIds=[str(self.other['id'])]); i = str(uuid4())
        HrDefinitions(self.s).put(A, 'component', i, dict(version=None, active=True, data=kart)); self.assertEqual(self.p.mine(sub)['cards']['hidden'], ['support'])
        self.assertEqual(self.p.mine(self.person(self.other))['cards'], {'hidden': [], 'locked': ['support']})
        self.assertEqual(self.p.put_text(A, 'hiz', dict(version=None, values=dict(hiz=12)))['version'], 1); self.assertEqual(self.p.mine(sub)['speed'], 12)
        with self.assertRaises(Conflict): self.p.put_text(A, 'hiz', dict(version=None, values=dict(hiz=9)))
        self.p.put_text(A, 'hiz', dict(version=1, values=dict(hiz=9))); self.assertEqual(self.p.manage()['texts']['hiz'], {'values': {'hiz': 9}, 'version': 2})
        self.assertEqual(self.p.reset(A, {}), {'reset': 2}); m = self.p.mine(sub); self.assertEqual((m['cards']['hidden'], m['speed']), ([], None))
        self.assertEqual({(x['kind'], x['action']) for x in self.p.manage()['log'][:1]}, {('page_text', 'delete')})

    def test_topics_route_and_name_survive(self):
        sub = self.person(); konu = {x['name']: x['id'] for x in self.p.mine(sub)['topics']['feedback']}; self.assertTrue({'Görüş', 'Öneri', 'Beklenti', 'Memnuniyet', 'Sorun'} <= set(konu))
        i, u = str(uuid4()), str(self.other['id']); ad = 'Konu ' + i[:8]
        self.p.put_topic(A, i, dict(version=None, type='support', name=ad, unitId=u, active=True))
        with self.assertRaises(Conflict): self.p.put_topic(A, str(uuid4()), dict(version=None, type='support', name=ad.upper(), unitId=None, active=True))
        t = str(uuid4()); Support(self.s).create(sub, t, dict(category='other', priority='normal', title='Baş', description='Açıklama', topicId=i))
        with self.assertRaises(Invalid): Feedback(self.s).create(sub, dict(category='other', title='a', message='b', anonymous=False, topicId=i))  # başka türün konusu
        self.p.delete_topic(A, i, dict(version=1)); r = Support(self.s).detail(A, t, True); self.assertEqual((r['topic'], str(r['unit_id'])), (ad, u))
        with self.assertRaises(Invalid): Support(self.s).create(sub, str(uuid4()), dict(category='other', priority='normal', title='Baş', description='A', topicId=i))
        f = Feedback(self.s).create(sub, dict(category='suggestion', title='Baş', message='Metin', anonymous=False, topicId=konu['Öneri']))
        self.assertEqual(next(x for x in Feedback(self.s).list(sub)['items'] if x['id'] == f['id'])['topic'], 'Öneri')

    def test_life_news_edit_needs_consent_again(self):
        kisi, okur = self.person(), self.person(); i = str(uuid4())
        d = dict(category='graduation', title='Mezuniyet', message='Metin', audience='all', starts=gun(0), ends=gun(5), consent=True, event=gun(-2))
        self.soc.create(kisi, kisi, i, d, True); self.soc.decide(A, i, dict(version=1, action='publish'), False)
        n = next(x for x in self.soc.snapshot(okur)['news'] if str(x['id']) == i); self.assertEqual(n['event_date'].isoformat(), gun(-2))
        self.soc.react(okur, i, dict(kind='congrats', message='Kutlarım, daim olsun')); b = next(x for x in self.soc.snapshot(kisi)['notifications'] if x['key'].startswith('reaction:'))
        self.assertEqual((b['body'], b['sender']), ('Kutlarım, daim olsun', 'Deneme Kişi'))
        self.assertEqual(self.p.revise_news(A, i, dict(version=2, news=dict(d, title='Yeni', consent=False)))['status'], 'consent')
        self.assertFalse([x for x in self.soc.snapshot(okur)['news'] if str(x['id']) == i])
        self.soc.decide(kisi, i, dict(version=3, action='confirm'), True); self.p.remove(A, 'life', i, dict(version=4))
        with self.s.tx() as c: self.assertEqual(c.execute('SELECT status FROM aidexa_people.life_news WHERE id=%s', (i,)).fetchone()['status'], 'withdrawn')

    def test_recognition_edit_and_remove(self):
        sub = self.person(); i = str(uuid4()); self.soc.recognition(A, sub, i, dict(title='Takdir', message='Metin'))
        self.p.revise_recognition(A, i, dict(version=1, title='Teşekkür', message='Metin', active=True)); self.assertEqual(self.soc.snapshot(sub)['recognition'][0]['title'], 'Teşekkür')
        self.p.remove(A, 'recognition', i, dict(version=2)); self.assertEqual(self.soc.snapshot(sub)['recognition'], []); self.assertIn({'kind': 'recognition', 'id': i}, self.p.manage()['removed'])
        with self.assertRaises(Missing): self.p.revise_recognition(A, i, dict(version=3, title='a', message='b', active=True))

    def test_removed_automatic_content_stays_removed(self):
        i = str(uuid4()); ad = 'Bedel ' + i; url = 'https://www.denizfeneri.org.tr/'; d = dict(title=ad, region='Yurt içi', unit='1 adet', kind='free', amount=None, currency='TRY', url=url)
        c0 = Content(self.s); c0.automatic('price', [d]); r = next(x for x in c0.list('price') if x['payload']['title'] == ad)
        self.p.remove(A, 'price', str(r['id']), dict(version=r['version'])); c0.automatic('price', [d])
        self.assertFalse(next(x for x in c0.list('price') if x['payload']['title'] == ad)['active'])

    def test_reminders_stage_read_and_preferences(self):
        ik, kisi = self.person(), self.person(); set_ = lambda k, v: c.execute(f'INSERT INTO aidexa_people.person_detail(subject,{k},updated_by) VALUES(%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET {k}=EXCLUDED.{k}', (kisi, v, A))
        with self.s.tx() as c: set_('probation_end', gun(6)); set_('contract_type', 'belirli'); set_('contract_end', gun(20))
        al = lambda: {x['kind']: x for x in self.r.listing(ik)['items'] if x['subject'] == kisi}
        a = al(); self.assertEqual(set(a), {'probation', 'contract'}); self.assertFalse(a['contract']['read'])
        self.r.mark(ik, dict(keys=[a['contract']['key']], read=True)); self.assertTrue(al()['contract']['read'])
        with self.s.tx() as c: set_('contract_end', gun(5))
        self.assertFalse(al()['contract']['read'])  # yeni aşama yeniden okunmamıştır
        with self.assertRaises(Missing): self.r.mark(ik, dict(keys=['contract:yok'], read=True))
        self.r.mark(ik, dict(keys=[a['contract']['key']], read=False))
        t = dict(DEFAULT, version=None, portal=dict(DEFAULT['portal'], contract=False), quiet=False, lead=dict(DEFAULT['lead'], probation='1')); self.assertEqual(self.r.put_preferences(ik, t)['version'], 1)
        self.assertEqual(al(), {}); r = self.r.listing(ik); self.assertFalse(r['quietNow']); self.assertEqual(r['preferences']['version'], 1)
        with self.assertRaises(Conflict): self.r.put_preferences(ik, t)

    def test_goal_progress_is_personal(self):
        ben, es, dis = self.person(), self.person(), self.person(self.other); h, h2, kb, ka, d = (str(uuid4()) for _ in range(5))
        hed = lambda k, b: dict(ad='Hedef', acik='', tip='Sayısal', kat=k, birim=b, ag=40, il=10, gercek='1 / 10')
        with self.s.tx() as c:
            for i, k, v in ((kb, 'hkategori', dict(ad='Birim', tur='birim', aktif=True)), (ka, 'hkategori', dict(ad='Herkes', tur='all', aktif=True)), (h, 'hedef', hed(kb, str(self.unit['id']))), (h2, 'hedef', hed(ka, None)), (d, 'donem', dict(ad='2026', bas='2026-01-01', durum='Açık'))):
                c.execute('INSERT INTO aidexa_people.hr_record(id,kind,data,updated_by) VALUES(%s,%s,%s,%s)', (i, k, Jsonb(v), A))
        al = lambda s: {x['id']: x for x in self.g.mine(s)['items']}
        self.assertEqual(self.g.mine(ben)['period'], '2026'); self.assertEqual(set(al(ben)), {h, h2}); self.assertEqual(set(al(dis)), {h2})
        v = self.g.update(ben, h, dict(version=None, progress=55, note='Yarısı tamamlandı'))['version']; self.assertEqual((al(ben)[h]['progress'], al(es)[h]['progress']), (55, 10))
        with self.assertRaises(Conflict): self.g.update(ben, h, dict(version=None, progress=60, note='Yarısı tamamlandı'))
        self.g.update(ben, h, dict(version=v, progress=60, note='Üçte ikisine yakın'))
        with self.assertRaises(Missing): self.g.update(dis, h, dict(version=None, progress=1, note='Yarısı tamamlandı'))
        for ek in (dict(progress=101), dict(progress=True), dict(note='kısa')):
            with self.assertRaises(Invalid): self.g.update(ben, h, dict(dict(version=None, progress=1, note='Yarısı tamamlandı'), **ek))

    def test_assets_are_own_and_without_price(self):
        ben, es = self.person(), self.person(); g, k, z = (str(uuid4()) for _ in range(3))
        with self.s.tx() as c:
            for i, t, s, v in ((g, 'zkat', None, dict(ad='Bilgisayar')), (k, 'zkalem', None, dict(cat=g, ad='Dizüstü', marka='M', model='X')), (z, 'zdemirbas', ben, dict(no=12, k=k, seri='S1', d='2026-01-02', st='Zimmette', tut='İmzalı', bedel=100))):
                c.execute('INSERT INTO aidexa_people.hr_record(id,kind,subject,data,updated_by) VALUES(%s,%s,%s,%s,%s)', (i, t, s, Jsonb(v), A))
            self.addCleanup(self.sil, [z, k, g])
        r = self.p.assets(ben)['items']; self.assertEqual([(x['name'], x['category'], x['serial']) for x in r], [('Dizüstü', 'Bilgisayar', 'S1')]); self.assertNotIn('bedel', str(r)); self.assertEqual(self.p.assets(es)['items'], [])

    def amir(self, sub, m):
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.person_manager(subject,manager_subject,starts,reason,created_by) VALUES(%s,%s,%s,'Deneme ataması',%s)", (sub, m, gun(-5), A))

    def test_own_page_shows_only_permitted_records(self):
        o = OwnPage(self.s); ben, es, dis = self.person(), self.person(), self.person(self.other); u = str(self.unit['id']); t1, t2 = str(uuid4()), str(uuid4())
        hedef = dict(tum=False, birimler=[], unvanlar=[], loks=[], kisiler=[])
        with self.s.tx() as c:
            for s, d in ((es, ben), (dis, None)):
                c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,2,2,'approved',%s)", (str(uuid4()), s, gun(3), gun(4), d))
            for i, h in ((t1, dict(hedef, birimler=[u])), (t2, dict(hedef, kisiler=[dis]))):
                c.execute("INSERT INTO aidexa_people.hr_record(id,kind,data,updated_by) VALUES(%s,'dtalimat',%s,%s)", (i, Jsonb(dict(ad='Kural', tur='genel', ozet='x', surum='1.0', dosya=i, yayin='2026-01-02', hedef=h, onay=False, sure=0, yeniden=False, on=True)), A))
            self.addCleanup(self.sil, [t1, t2])
        r = o.mine(ben)
        self.assertEqual(len(r['leaves']), 1); self.assertEqual(set(r['leaves'][0]), {'name', 'title', 'starts', 'ends', 'days'})
        self.assertEqual([(x['starts'].isoformat(), x['pending']) for x in r['deputyOf']], [(gun(3), False)])
        self.assertEqual([x['id'] for x in r['rules']], [t1]); self.assertEqual([x['id'] for x in o.mine(dis)['rules']], [t2])
        self.assertEqual(sum(x['count'] for x in r['units']), r['total']); self.assertLessEqual(len(r['units']), 9); self.assertEqual(r['events'], {'units': [], 'own': []})

    def test_leave_note_owner_writes_manager_reads(self):
        o = OwnPage(self.s); ben, m, es = self.person(), self.person(), self.person(); i = str(uuid4())
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,status,manager,manager_status) VALUES(%s,%s,'annual',%s,%s,2,'pending',%s,'pending')", (i, ben, gun(3), gun(4), m))
        with self.assertRaises(Missing): o.put_leave_note(m, i, dict(version=None, note='x'))
        o.put_leave_note(ben, i, dict(version=None, note='Aile ziyareti'))
        with self.assertRaises(Conflict): o.put_leave_note(ben, i, dict(version=None, note='y'))
        o.put_leave_note(ben, i, dict(version=1, note='Aile ziyareti, 2 gün'))
        self.assertEqual(o.mine(m)['leaveNotes'], {i: {'note': 'Aile ziyareti, 2 gün', 'version': 2}}); self.assertEqual(o.mine(es)['leaveNotes'], {}); self.assertIn(i, o.mine(ben)['leaveNotes'])
        o.put_leave_note(es, i, dict(version=2, note='İK girişi'), hr=True)
        once = Personnel(self.s).summary()
        with self.s.tx() as c:
            c.execute("INSERT INTO aidexa_people.overtime_request(id,subject,day,minutes,reason,shift_name,shift_start,shift_end,week_days,created_by) VALUES(%s,%s,%s,60,'Yıl sonu sayımı','Gündüz','09:00','18:00',5,%s)", (str(uuid4()), ben, gun(0), m))
            c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,1,1,'approved',%s)", (str(uuid4()), es, gun(0), gun(0), m))
        son = Personnel(self.s).summary()
        with self.s.tx() as c:  # bu testin eklediği satırlar öteki testlerin sayımına karışmasın
            c.execute("UPDATE aidexa_people.leave_request SET status='cancelled',charged=NULL WHERE subject=%s", (es,))
        self.assertEqual((son['waiting']['overtime'] - once['waiting']['overtime'], son['delegations']['n'] - once['delegations']['n'], son['delegations']['now'] - once['delegations']['now']), (1, 1, 1))
        with self.s.tx() as c: c.execute("UPDATE aidexa_people.leave_request SET status='rejected' WHERE id=%s", (i,))
        self.assertEqual(o.mine(m)['leaveNotes'], {})
        with self.assertRaises(Conflict): o.put_leave_note(ben, i, dict(version=3, note='z'))

    def test_manager_event_scope_ownership_and_reminder(self):
        o = OwnPage(self.s); m, es, dis = self.person(), self.person(), self.person(self.other); self.amir(es, m); u = str(self.unit['id']); i = str(uuid4())
        d = dict(version=None, title='Tanışma', date=gun(5), start='10:00', end='11:00', place='Salon', category='toplanti', units=[u], remind=['hafta'], note='')
        self.assertIn(u, [x['id'] for x in o.mine(m)['events']['units']])
        with self.assertRaises(Forbidden): o.put_event(es, i, d)
        with self.assertRaises(Forbidden): o.put_event(m, i, dict(d, units=[str(self.other['id'])]))
        for ek in (dict(date=gun(-1)), dict(end='09:00'), dict(end=None), dict(category='x'), dict(units=[]), dict(remind=['yil']), dict(place='')):
            with self.assertRaises(Invalid): o.put_event(m, i, dict(d, **ek))
        o.put_event(m, i, d); cal = CalendarService(self.s); bak = lambda s: next((x for x in cal.snapshot(sub=s)['events'] if str(x.get('id')) == i), None)
        self.assertEqual((bak(es)['category'], bak(es)['remind'], bak(es)['place']), ('toplanti', ['hafta'], 'Salon')); self.assertNotIn('created_by', bak(es)); self.assertIsNone(bak(dis))
        var = lambda: any(x['title'] == 'Tanışma' for x in reminders(cal.snapshot(sub=es), {}))
        self.assertTrue(var()); o.put_event(m, i, dict(d, version=1, remind=[])); self.assertFalse(var())
        with self.assertRaises(Conflict): o.put_event(m, i, dict(d, version=1))
        with self.assertRaises(Forbidden): o.delete_event(es, i, dict(version=2))
        o.delete_event(m, i, dict(version=2)); self.assertIsNone(bak(es))
        with self.assertRaises(Conflict): o.put_event(m, i, d)

    def sil(self, l):
        with self.s.tx() as c: c.execute('DELETE FROM aidexa_people.hr_record WHERE id=ANY(%s::uuid[])', (l,))


if __name__ == '__main__': unittest.main()
