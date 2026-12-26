"""EXA-121 2. aşama: İK tanımları ve vekalet doğrulayıcıları; Benim Sayfam bileşen kuralı (veritabanısız)."""
import copy
import unittest
from datetime import date
from uuid import uuid4

from aidexa_people import domain
from aidexa_people.delegations import new_values
from aidexa_people.domain import Invalid, Missing
from aidexa_people.hr_definitions import COMPONENTS, KINDS_HR, RULE, values, visible

U, V, NOW = str(uuid4()), str(uuid4()), date(2026, 12, 25)
MESAI = dict(name='Tam gün', start='09:00', end='18:00', rest=60, tolerance=15, days=5, default=True)
VARDIYA = dict(name='Gece', start='22:00', end='06:00', rest=60, worktimeId=U)
YER = dict(unitId=U, mode='required', lat=41.0, lng=29.0, radius=200)
SABLON = dict(name='Aylık izin', source='izin', fields=['ad', 'kalan'], city=None, unitId=None, worker='hepsi', period='bu_ay', format='Excel', schedule=dict(type='elle'), recipients=[], access='hr', owner='ik-1')
KURAL = dict(event='probation', threshold=30, recipients=['ik'])
AYAR = {'report_template': SABLON, 'report_rule': KURAL, 'timekeeper': dict(subject='ik-1'), 'quiet_hours': dict(on=True, start='22:00', end='07:00'), 'org_setting': dict(name='unit_manager_shift', on=False),
        'notice_template': dict(event='leave_manager', title='İzin talebi · {kisi} · {tarih}', reason='Metin kısaltıldı'), 'request_type': dict(group='belge', code='sgk', reason='Dönem kapandı'),
        'approval_flow': dict(code='butce_yuksek', steps=['İK Müdürü', 'Genel Müdür'], limit=15, reason='Adım çıkarıldı')}
KART = dict(name='support', on=True, hideable=True, ownerUnitId=None, all=True, unitIds=[])


class Tanimlar(unittest.TestCase):
    def red(self, kind, temel, **ek):
        with self.assertRaises(Invalid, msg=(kind, ek)): values(kind, dict(copy.deepcopy(temel), **ek), NOW)

    def test_every_kind_accepts_a_valid_record(self):
        ornek = {'worktime': MESAI, 'shift': VARDIYA, 'shift_unit': dict(unitId=U, shiftId=V, starts='2026-12-25'), 'reader': dict(name='Ana kapı', unitId=U, state='on'),
                 'place': YER, 'delegation_rule': RULE, 'component': KART, **AYAR}
        self.assertEqual(set(ornek), set(KINDS_HR))
        for kind, d in ornek.items():
            key, out = values(kind, d, NOW); self.assertTrue(0 < len(key) <= 200); self.assertEqual(out, d)
            with self.assertRaises(Invalid): values(kind, dict(d, ek=1), NOW)
            with self.assertRaises(Invalid): values(kind, {}, NOW)
        with self.assertRaises(Missing): values('baska', {}, NOW)
        self.assertEqual(values('worktime', dict(MESAI, name='  TAM   GÜN '), NOW)[0].replace('  ', ' '), 'tam gün')

    def test_report_kinds(self):
        for ek in (dict(name='ab'), dict(source='maas'), dict(fields=[]), dict(fields=['ucret']), dict(fields='ad'), dict(schedule=dict(type='gunluk')), dict(schedule=dict(type='gunluk', time='9:00')), dict(schedule=dict(type='haftalik', time='09:00', weekday=7)),
                   dict(schedule=dict(type='elle', time='09:00')), dict(schedule=dict(type='gunluk', time='09:00')), dict(schedule=dict(type='gunluk', time='09:00'), recipients=['ik'], period='sor'), dict(recipients=['dis@ornek.invalid']), dict(recipients=['birim:x']),
                   dict(access='timekeeper'), dict(source='puantaj', fields=['ad']), dict(source='puantaj', fields=['ad'], access='timekeeper', recipients=['ik']), dict(format='exe'), dict(worker='x')): self.red('report_template', SABLON, **ek)
        o = values('report_template', dict(SABLON, fields=['kalan', 'ad', 'ad'], recipients=['ik', 'ik', 'kisi:a'], schedule=dict(type='aylik', time='08:30', monthday='son')), NOW)[1]
        self.assertEqual((o['fields'], o['recipients']), (['ad', 'kalan'], ['ik', 'kisi:a']))
        for ek in (dict(event='health'), dict(threshold=0), dict(threshold=366), dict(threshold=True), dict(recipients=[]), dict(event='leave_low', threshold=61)): self.red('report_rule', KURAL, **ek)

    def test_working_time_limits(self):
        for ek in (dict(end='08:00'), dict(end='09:00'), dict(start='9:00'), dict(end='24:00'), dict(rest=45), dict(rest=181), dict(rest=True), dict(end='21:30'), dict(days=6), dict(days=0), dict(tolerance=61), dict(default=1), dict(name='ab'), dict(name='a\nbc')):
            self.red('worktime', MESAI, **ek)
        self.assertTrue(values('worktime', dict(MESAI, start='09:00', end='13:15', rest=15), NOW))
        for ek in (dict(rest=15), dict(start="06:00"), dict(end='22:30', rest=0), dict(worktimeId='x')): self.red('shift', VARDIYA, **ek)
        self.red('shift_unit', dict(unitId=U, shiftId=V, starts='2026-12-24'))

    def test_place_rule_component(self):
        for ek in (dict(lat=35.4), dict(lng=45.1), dict(lat=float('nan')), dict(lat='41'), dict(radius=24), dict(radius=1001), dict(mode='x'), dict(mode=[])): self.red('place', YER, **ek)
        for ek in (dict(maxDays=0), dict(maxDays=366), dict(scope='x'), dict(overLimit=1)): self.red('delegation_rule', RULE, **ek)
        for ek in (dict(name='shareBirthday'), dict(unitIds='x'), dict(unitIds=['x']), dict(on=1), dict(ownerUnitId='x')): self.red('component', KART, **ek)
        self.assertEqual(values('component', dict(KART, unitIds=[V, U, U]), NOW)[1]['unitIds'], sorted((U, V)))
        self.assertLessEqual(set(COMPONENTS), domain.PREFS); self.assertEqual(len(COMPONENTS), 21)

    def test_cards_follow_unit_chain_and_lock(self):
        rows = [dict(KART, on=False), dict(KART, name='leave', all=False, unitIds=[U]), dict(KART, name='city', hideable=False), dict(KART, name='news')]
        self.assertEqual(visible(rows, [V, U]), {'hidden': ['support'], 'locked': ['city']})
        self.assertEqual(visible(rows, [V]), {'hidden': ['leave', 'support'], 'locked': ['city']})
        self.assertEqual(visible([dict(KART, all=False)], []), {'hidden': ['support'], 'locked': []})


class Vekalet(unittest.TestCase):
    def test_values(self):
        d = dict(principal='a', deputy='b', reason='assignment', starts='2026-12-20', ends='2026-12-25')
        self.assertEqual(new_values(d, NOW), ('a', 'b', 'assignment', date(2026, 12, 20), NOW))
        for ek in (dict(deputy='a'), dict(reason='report'), dict(reason=[]), dict(ends='2026-12-19'), dict(ends='2026-12-24'), dict(ends='2027-12-30'), dict(starts=None), dict(principal='a b'), dict(yetki=['x'])):
            with self.assertRaises(Invalid, msg=ek): new_values(dict(d, **ek), NOW)


if __name__ == '__main__': unittest.main()
