"""EXA-121: Raporlar, hatırlatma kuralları, puantör yetkisi ve vardiya bağlantısı (071); gerçek PostgreSQL."""
import json, unittest
from datetime import datetime, timedelta
from uuid import uuid4
from aidexa_people.domain import TZ, Conflict, Forbidden, Invalid, today
from aidexa_people.hr_definitions import HrDefinitions
from aidexa_people.ik_ayar import gorunur
from aidexa_people.ik_rapor import IkRapor
import test_para_postgres as T


def gun(n): return (today() + timedelta(days=n)).isoformat()


class IkRaporPostgres(T.ParaTaban):
    def setUp(self):
        super().setUp(); self.R, self.K = IkRapor(self.s, self.h), HrDefinitions(self.s); self.sil(); self.addCleanup(self.sil)

    def sil(self):
        for t in ('hr_definition', 'report_run', 'attendance_day'): self.sql('DELETE FROM aidexa_people.' + t)
        self.sql("DELETE FROM aidexa_people.calendar_notification WHERE subject LIKE 'para-%%'")

    def put(self, kind, data, ident=None, version=None, active=True, kim=None):
        ident = ident or str(uuid4()); self.K.put(kim or self.ik, kind, ident, dict(version=version, active=active, data=data)); return ident

    def sablon(self, **k): return dict(dict(name='Deneme şablonu', source='izin', fields=['ad', 'kalan'], city=None, unitId=None, worker='hepsi', period='bu_ay', format='Excel', schedule=dict(type='elle'), recipients=[], access='hr', owner=self.ik), **k)
    def gelen(self, sub): return [r[0] for r in self.sql('SELECT title FROM aidexa_people.calendar_notification WHERE subject=%s ORDER BY title', sub)]

    def test_puantor_kurallari(self):
        with self.assertRaises(Forbidden): self.R.veri(self.ik, 'puantaj', gun(-10), gun(0))
        P = self.sablon(name='Puantaj', source='puantaj', fields=['ad', 'normal'], access='timekeeper', recipients=['kisi:' + self.ik2])
        with self.assertRaises(Forbidden): self.put('report_template', P)
        a = self.put('timekeeper', dict(subject=self.ik))
        with self.assertRaisesRegex(Invalid, 'puantör olmalı'): self.put('report_template', P)
        with self.assertRaisesRegex(Conflict, 'En az bir puantör'): self.put('timekeeper', dict(subject=self.ik), a, 1, False)
        b = self.put('timekeeper', dict(subject=self.ik2)); p = self.put('report_template', P)
        with self.assertRaisesRegex(Conflict, 'şablonunun alıcısı'): self.put('timekeeper', dict(subject=self.ik2), b, 1, False)
        self.assertIn(p, [r['id'] for r in gorunur(self.K.listing(), self.ik2)['items']]); self.assertNotIn(p, [r['id'] for r in gorunur(self.K.listing(), self.u)['items']])
        self.put('timekeeper', dict(subject=self.ik), a, 1, False)
        with self.assertRaises(Forbidden): self.R.veri(self.ik, 'puantaj', gun(-10), gun(0))
        with self.assertRaises(Forbidden): self.K.delete(self.ik, 'report_template', p, {'version': 1})
        with self.assertRaises(Invalid): self.put('timekeeper', dict(subject='yok-boyle'))
        o = self.R.ozet(self.ik2); self.assertTrue(o['timekeeper']); self.assertEqual({x['subject'] for x in o['candidates']}, {self.ik, self.ik2})

    def test_vardiya_puantaji_belirler_atama_yoksa_ayni(self):
        self.put('timekeeper', dict(subject=self.ik)); bit = today() - timedelta(days=1); bas = bit - timedelta(days=13)
        def x(s): return next(r for r in self.R.veri(self.ik, 'puantaj', bas.isoformat(), bit.isoformat())['items'] if r['subject'] == s)
        once = x(self.u); diger = self.kisi('Öteki', 1); d0 = x(diger); G = [bas + timedelta(days=i) for i in range(14)]
        with self.s.tx() as c: tatil = T.P.Defter(c, self.h, self.ik).tatiller(bas, bit)
        self.assertEqual(once['worked'], sum(g.weekday() < 5 and g not in tatil for g in G)); self.assertEqual(once['normal'], once['worked'] * 480)
        m = self.put('worktime', dict(name='Altı gün', start='09:00', end='17:00', rest=60, tolerance=5, days=6, default=True)); v = self.put('shift', dict(name='Gündüz', start='09:00', end='17:00', rest=60, worktimeId=m))
        i = self.put('shift_unit', dict(unitId=str(self.units[1]['id']), shiftId=v, starts=gun(0))); self.sql("UPDATE aidexa_people.hr_definition SET data=data||%s::jsonb WHERE id=%s", json.dumps({'starts': bas.isoformat()}), i)
        self.assertEqual(x(diger)['worked'], sum(g.weekday() < 6 and g not in tatil for g in G)); self.assertEqual(x(diger)['normal'], x(diger)['worked'] * 420)
        ust = {u['id']: u['parent_id'] for u in self.s.list_units()}
        if ust[self.units[0]['id']] != self.units[1]['id']: self.assertEqual(x(self.u), once)
        self.sql('DELETE FROM aidexa_people.hr_definition WHERE id=%s', i); self.assertEqual(x(diger), d0)

    def test_mesai_verisi(self):
        self.sql("INSERT INTO aidexa_people.attendance_day(subject,day,time_in,time_out,night,source) VALUES(%s,%s,'09:00','17:30',false,'manual')", self.u, today() - timedelta(days=1))
        r, = self.R.veri(self.ik, 'mesai', gun(-5), gun(0))['items']; self.assertEqual((r['subject'], r['net'], r['shift'], r['extra']), (self.u, 510, None, None))
        self.assertEqual(self.R.veri(self.ik, 'mesai', gun(-5), gun(-3))['items'], [])
        for k in ('harcama', 'x'):
            with self.assertRaises(Invalid): self.R.veri(self.ik, k, gun(-5), gun(0))

    def test_calistirma_kaydi(self):
        g = dict(templateId=None, name='İzin bakiye', source='izin', format='CSV', params=dict(fields=['ad'], city=None, unitId=None, worker='hepsi', **{'from': None, 'to': None}), rows=3); i = str(uuid4()); self.R.calisti(self.ik, i, g)
        with self.assertRaises(Conflict): self.R.calisti(self.ik, i, g)
        t = self.put('report_template', self.sablon(access='self')); self.R.calisti(self.ik, str(uuid4()), dict(g, templateId=t, name='Benim'))
        with self.assertRaises(Conflict): self.R.calisti(self.ik2, str(uuid4()), dict(g, templateId=t))
        with self.assertRaises(Forbidden): self.R.calisti(self.ik, str(uuid4()), dict(g, source='puantaj'))
        with self.assertRaises(Forbidden): self.put('report_template', self.sablon(name='Başka', access='self'), t, 1, kim=self.ik2)
        o = self.R.ozet(self.ik); self.assertEqual({x['name'] for x in o['runs']}, {'İzin bakiye', 'Benim'}); self.assertIn(t, o['lastRuns']); self.assertEqual([x['name'] for x in self.R.ozet(self.ik2)['runs']], ['İzin bakiye'])
        self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.audit WHERE action='report.run' AND target=%s", i)[0][0], 1)

    def test_kurallar_ve_bildirim(self):
        self.sql('INSERT INTO aidexa_people.person_detail(subject,probation_end,updated_by) VALUES(%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET probation_end=EXCLUDED.probation_end', self.u, today() + timedelta(days=5), 'test')
        self.sql("INSERT INTO aidexa_people.attendance_day(subject,day,time_in,night,source) VALUES(%s,%s,'09:00',false,'manual')", self.u, today() - timedelta(days=1))
        self.sql("INSERT INTO aidexa_people.leave_balance(subject,carry,earned,used,pending,as_of,reference) VALUES(%s,0,14,12,0,%s,'İK')", self.u, today())
        self.sql("INSERT INTO aidexa_people.learning_record(id,subject,title,provider,status,started,completed,minutes,certificate_ref,expires,evidence) VALUES(%s,%s,'İlk Yardım Eğitimi','X','completed',%s,%s,60,'B-1',%s,'E'),(%s,%s,'Yangın Eğitimi','X','completed',%s,%s,60,'B-2',%s,'E')",
                 uuid4(), self.u, today(), today(), today() + timedelta(days=9), uuid4(), self.u, today(), today(), today() + timedelta(days=8))
        self.addCleanup(self.sql, 'DELETE FROM aidexa_people.learning_record WHERE subject=%s', self.u)
        K = {o: self.put('report_rule', dict(event=o, threshold=n, recipients=['ik'])) for o, n in (('probation', 5), ('missing_out', 1), ('leave_low', 3), ('first_aid', 30), ('training', 30), ('asset_return', 30), ('anniversary', 365))}
        with self.assertRaises(Conflict): self.put('report_rule', dict(event='probation', threshold=5, recipients=['ik']))
        H = self.R.ozet(self.ik)['reminders']; m = lambda o: [x['text'] for x in H[K[o]]]
        self.assertEqual(m('probation'), ['Umut Deneme']); self.assertEqual(m('missing_out'), ['1 kişinin çıkış kaydı eksik']); self.assertEqual(m('leave_low'), ['Umut Deneme · 2 gün'])
        self.assertEqual(m('first_aid'), ['Umut Deneme · İlk Yardım Eğitimi']); self.assertEqual(m('training'), ['Umut Deneme · Yangın Eğitimi']); self.assertEqual(m('asset_return'), []); self.assertTrue(all('. yıl' in x for x in m('anniversary')))
        an = datetime.now(TZ).replace(hour=14, minute=0); self.put('quiet_hours', dict(on=True, start='13:00', end='15:00')); self.assertTrue(self.R.zamanla(an)['quiet']); self.assertEqual(self.gelen(self.ik), [])
        self.sql("DELETE FROM aidexa_people.hr_definition WHERE kind='quiet_hours'"); s = self.R.zamanla(an); self.assertEqual(s['failed'], 0); self.assertGreater(s['reminders'], 0)
        self.assertTrue(any(x.startswith('Deneme süresi bitişi: Umut Deneme') for x in self.gelen(self.ik))); self.assertEqual(self.gelen(self.u), []); n = len(self.gelen(self.ik)); self.R.zamanla(an); self.assertEqual(len(self.gelen(self.ik)), n)

    def test_zamanli_sablon(self):
        an = datetime.now(TZ) + timedelta(days=1); z = dict(type='gunluk', time='00:00'); t = self.put('report_template', self.sablon(schedule=z, recipients=['kisi:' + self.ik2])); s = self.R.zamanla(an); self.assertEqual((s['reports'], s['failed']), (1, 0))
        self.assertEqual(self.R.zamanla(an)['reports'], 0); self.assertEqual(len(self.gelen(self.ik2)), 1); r = self.R.ozet(self.ik2)['runs'][0]; self.assertEqual((r['origin'], r['rows'], r['template_id']), ('zamanli', None, __import__('uuid').UUID(t)))
        with self.assertRaisesRegex(Conflict, 'zamanlaması etkin'): self.K.delete(self.ik, 'report_template', t, {'version': 1})
        self.put('report_template', self.sablon(schedule=z, recipients=['kisi:' + self.ik2]), t, 1, False); self.assertEqual(self.R.zamanla(an + timedelta(days=1))['reports'], 0); self.K.delete(self.ik, 'report_template', t, {'version': 2})
