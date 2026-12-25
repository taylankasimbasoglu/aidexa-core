"""EXA-121: İşe Alım ve İşe Başlatma sunucu kuralları (veritabanısız)."""
import copy, re, unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock
from uuid import uuid4
from aidexa_people import onboarding as ob, recruitment as rc
from aidexa_people.domain import Conflict, Forbidden, Invalid

KOK = Path(__file__).resolve().parents[1]
U = lambda: str(uuid4())  # noqa: E731
NOW = date(2027, 1, 4)


def adim(ident='a1', tip='ozel', **ek):
    a = dict(id=ident, tip=tip, ad='Hoş geldin yazısı', sor='u1', son='2027-01-05', yazi='Bu görev yazısı yeterince uzundur.', yaziE=False, bekle=False, bit=False)
    if tip == 'zimmet': a['istek'] = ['M1']
    if tip == 'ory': a['prog'] = [oturum()]
    if tip == 'bt': a['bt'] = dict(kul='yui.abe', eposta='yui@example.org', rol='İK', erisim=['AIDEXA CORE'])
    return dict(a, **ek)


def oturum(**ek): return dict(dict(id='o1', bolum='İdari İşler', anlatan='u2', tarih='2027-01-05', saat='11:00', sure=1, konu='Zimmet kuralları', d='', gsure=0, puan=0, onayE=False, onayP=False, **{'not': ''}), **ek)
def plan(*steps, **ek): return dict(dict(version=None, start='2027-01-05', hazard='low', vehicle=False, steps=list(steps) or [adim()], send=None), **ek)


class Cikis:
    def __init__(self): self.g, self.d, self.pasif = [], {}, set()
    def active(self, who): return who not in self.pasif
    def notify(self, a, kind, who, title, body, session): self.g.append((a['id'], kind, who, session)); self.body = body
    def state(self, a, who, done, session): self.d[a['id'], who] = done


class Baslatma(unittest.TestCase):
    def akis(self, *steps, sent='2027-01-04'):
        S = ob.merge([], ob.plan_values(plan(*steps))['steps'], NOW, False, True); c = Cikis()
        return S, ob.Flow({'subject': 'p1', 'steps': S, 'sent_on': sent}, {'p1': 'Yui Abe', 'u1': 'Ren Ito', 'u2': 'Mei Sato'}, NOW, c), c

    def test_bad_plans(self):
        for bad in (plan(steps=[]), plan(adim(), adim()), plan(adim('a1', 'sgk'), adim('a2', 'sgk')), plan(send='a9'), plan(send='hepsi'), plan(hazard='x'), plan(adim(parola='x')), plan(adim(tip='bilinmeyen')),
                    plan(adim('a2', 'bt', bt=dict(kul='a', eposta='', rol='Sistem yöneticisi', erisim=[]))), plan(adim('a3', 'zimmet', istek=['M1', 'M1'])), plan(adim(id='a b')), plan(adim(yazi='x' * 4001)), plan(extra=1),
                    plan(adim('a5', 'ory', prog=[oturum(d='katildi')])), plan(adim('a5', 'ory', prog=[oturum(d='katilmadi', **{'not': 'yok'})])), plan(adim('a5', 'ory', prog=[oturum(d='katildi', gsure=1, puan=4, onayE=True)])),
                    plan(adim('a5', 'ory', prog=[oturum(sure=9)])), plan(adim('a5', 'ory', prog=[oturum(puan=3)])), plan(adim('a5', 'ory', prog=[oturum(sure=True)]))):
            with self.subTest(bad), self.assertRaises(Invalid): ob.plan_values(bad)
        ob.plan_values(plan(adim('a5', 'ory', prog=[oturum(d='katildi', gsure=1.5, puan=4, onayE=True, onayP=True)]), adim(sor='', son='', yazi='')))  # taslakta eksik alan olur

    def test_server_owns_dates_and_delivery(self):
        eski = ob.merge([], ob.plan_values(plan(adim('a3', 'zimmet')))['steps'], NOW, False, True); eski[0].update(g='2027-01-01', gs='u1', gz='z'); eski[0]['istek'][0]['v'] = '2027-01-02'
        y = ob.merge(eski, ob.plan_values(plan(adim('a3', 'zimmet')))['steps'], NOW, True)[0]
        self.assertEqual((y['g'], y['gs'], y['istek']), ('2027-01-01', 'u1', [{'m': 'M1', 'v': '2027-01-02'}]))
        with self.assertRaises(Conflict): ob.merge(eski, ob.plan_values(plan(adim('a3', 'zimmet', istek=['M2'])))['steps'], NOW, True)
        with self.assertRaises(Invalid): ob.merge(eski, ob.plan_values(plan(adim('a9')))['steps'], NOW, True)  # hazır adım silinemez
        with self.assertRaises(Invalid): ob.merge(eski, ob.plan_values(plan(adim('a3')))['steps'], NOW, True)
        ert = lambda t: ob.merge([], ob.plan_values(plan(adim('a5', 'ory', prog=[oturum(d='ertelendi', tarih=t)])))['steps'], NOW, True)  # noqa: E731
        for t in ('2027-01-03', '2027-01-09'):
            with self.subTest(t), self.assertRaises(Invalid): ert(t)
        ert('2027-01-11')

    def test_waiting_step_is_sent_when_earlier_steps_finish(self):
        S, F, c = self.akis(adim('a1', 'sgk'), adim('a3', 'zimmet', bekle=True), adim('z1', bekle=True, sor='u2')); F.advance()
        self.assertEqual(c.g, [('a1', 'new', 'u1', False)])
        S[0]['bit'] = '2027-01-04'; F.advance(); self.assertEqual(c.g[1:], [('a3', 'new', 'u1', False)]); self.assertTrue(c.d['a1', 'u1'])
        S[1]['istek'][0]['v'] = '2027-01-04'; F.advance(); self.assertEqual(c.g[2:], [('z1', 'new', 'u2', False)]); self.assertEqual(S[1]['bit'], '2027-01-04')
        F.advance(); self.assertEqual(len(c.g), 3)  # yinelenmez

    def test_draft_and_unsent_steps_stay_silent(self):
        _, F, c = self.akis(adim(), sent=None); F.advance(); self.assertEqual(c.g, [])
        S, F, c = self.akis(adim(sor='u1')); c.pasif = {'u1'}; F.advance(); self.assertEqual((c.g, S[0]['g']), ([], ''))
        y = ob.merge(S, ob.plan_values(plan(adim(), adim('z2')))['steps'], NOW, True); self.assertFalse(y[1]['hz'])  # sonradan eklenen adım gönderilmeden bildirilmez

    def test_change_moves_the_task(self):
        S, F, c = self.akis(adim('a5', 'ory')); F.advance(); self.assertEqual([x[1:] for x in c.g], [('new', 'u1', False), ('session', 'u2', True)]); self.assertIn('05.01.2027 saat 11:00, 1 saat', c.body)
        c.g.clear(); F.update(S[0]); self.assertEqual(c.g, [])
        S[0]['sor'] = 'u3'; S[0]['prog'][0]['anlatan'] = 'u4'; F.update(S[0])
        self.assertEqual([x[1:] for x in c.g], [('cancelled', 'u1', False), ('new', 'u3', False), ('session', 'u4', True), ('cancelled', 'u2', True)])
        c.g.clear(); S[0]['ad'] = 'Yeni ad'; F.update(S[0]); self.assertEqual([x[1] for x in c.g], ['updated'])
        c.g.clear(); F.removed(S[0]); self.assertEqual(c.g, [('a5', 'cancelled', 'u3', False)])

    def test_send_needs_everything(self):
        iyi = ob.merge([], ob.plan_values(plan(adim('a2', 'bt')))['steps'], NOW)[0]; self.assertEqual(ob.step_errors(iyi), [])
        for ek in (dict(sor=''), dict(son=''), dict(yazi='kısa'), dict(ad='x'), dict(bt=dict(iyi['bt'], kul='A')), dict(bt=dict(iyi['bt'], eposta='x')), dict(bt=dict(iyi['bt'], erisim=[]))):
            with self.subTest(ek): self.assertTrue(ob.step_errors(dict(copy.deepcopy(iyi), **ek)))

    def test_no_password_or_outside_delivery(self):
        for f in ('onboarding.py', 'recruitment.py'):
            s = (KOK / 'aidexa_people' / f).read_text(encoding='utf-8'); self.assertNotRegex(s, r'smtplib|requests|urllib|keycloak|password')

    def test_two_screens_share_the_same_block(self):
        b = [re.search(r'/\*@ortak_baslatma\.js\*/.*?/\*@/ortak_baslatma\.js\*/', (KOK / 'portal/insan_kaynaklari/ekranlar' / (f + '.dc.html')).read_text(encoding='utf-8'), re.S)[0] for f in ('IseBaslatma', 'OryantasyonTakip')]
        self.assertEqual(*b)


class IseAlim(unittest.TestCase):
    aday = lambda self, **ek: dict(dict(name='Yui  Abe', email='yui@example.org', phone='0500 000 00 00', sourceId=U(), positionId=U(), education='', experience='', years=0, version=None), **ek)

    def test_candidate_fields_are_limited(self):
        self.assertEqual(rc.candidate_values(self.aday())[0]['full_name'], 'Yui Abe')
        for ek in (dict(name='Yui'), dict(email='x'), dict(phone='12'), dict(phone='0500 000 00 0x'), dict(years=51), dict(years='3'), dict(sourceId='x'), dict(cv='x'), dict(tc='00000000000'), dict(salary=1), dict(health='x')):
            with self.subTest(ek), self.assertRaises(Invalid): rc.candidate_values(self.aday(**ek))
        sql = (KOK / 'migrations/051_ise_alim.sql').read_text(encoding='utf-8'); govde = re.search(r'CREATE TABLE aidexa_people\.candidate \((.*?)\n\);', sql, re.S)[1]
        self.assertNotRegex(govde, r'(?i)resume|cv|tckn|national|salary|health|birth|gender|bytea')

    def test_candidate_actions(self):
        now = date(2027, 1, 4); b = lambda a, **k: rc.candidate_action(dict(version=1, action=a, **k), now)  # noqa: E731
        self.assertEqual(b('next'), ('next', 1, {})); self.assertEqual(b('score', score=100)[2], {'score': 100}); b('start', startDate='2026-12-05'); b('note', noteId=U(), text='Bir\nİki')
        for a, k in (('uc', {}), ('next', dict(x=1)), ('score', dict(score=101)), ('score', dict(score=True)), ('reject', dict(reasonId=None, note='')), ('start', dict(startDate='2026-12-04')), ('start', dict(startDate='2028-01-05')), ('note', dict(noteId=U(), text=' ')), ('task', dict(taskId=U(), done=1))):
            with self.subTest(a, k=k), self.assertRaises(Invalid): b(a, **k)

    def test_definitions(self):
        d = lambda k, **ek: rc.definition_values(dict(kind=k, name='Ad', version=None, **ek))  # noqa: E731
        d('stage', stageType='offer'); d('reason'); d('template', body='{unvan} aranıyor, başvurun.'); d('task', owner='İnsan Kaynakları', dueDays=0)
        for k, ek in (('stage', {}), ('stage', dict(stageType='x')), ('reason', dict(body='x')), ('template', dict(body='kısa')), ('task', dict(owner='x', dueDays=1)), ('task', dict(owner='İnsan Kaynakları', dueDays=366)), ('x', {})):
            with self.subTest(k, ek=ek), self.assertRaises(Invalid): d(k, **ek)

    def test_position(self):
        p = dict(unitId=U(), titleId=U(), quantity=1, owner=None, templateId=None, advert='', reason='', submit=False, version=None); rc.position_values(p)
        for ek in (dict(submit=True), dict(submit=True, owner='u1', advert='kısa'), dict(quantity=0), dict(quantity=21), dict(titleId='x')):
            with self.subTest(ek), self.assertRaises(Invalid): rc.position_values(dict(p, **ek))
        with self.assertRaises(Invalid): rc.position_action(dict(version=1, action='reject', note='yok'))
        with self.assertRaises(Invalid): rc.position_action(dict(version=1, action='approve', note='fazladan'))

    def test_hr_cannot_decide_own_request(self):
        st = mock.MagicMock(); db = st.tx.return_value.__enter__.return_value; db.execute.return_value.fetchone.return_value = dict(id=U(), version=1, status='pending', step=0, owner='ik', opened_on=None, reject_note='')
        for act, note in (('approve', None), ('reject', 'Bütçe yok')):
            with self.subTest(act), self.assertRaises(Forbidden): rc.Recruitment(st).act_position('ik', U(), dict(version=1, action=act, note=note), own=False)
        st.audit.assert_not_called(); rc.Recruitment(st).act_position('baska', U(), dict(version=1, action='approve', note=None), own=False)


if __name__ == '__main__': unittest.main()
