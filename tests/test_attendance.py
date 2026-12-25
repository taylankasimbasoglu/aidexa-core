"""EXA-121: Giriş-Çıkış sunucu kuralları (veritabanısız)."""
import re, unittest
from datetime import date, datetime, time
from pathlib import Path
from unittest import mock
from uuid import uuid4
from aidexa_people import attendance as at
from aidexa_people.domain import Forbidden, Invalid

KOK = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 16, 14, 20, tzinfo=at.TZ)
T = time.fromisoformat


def gun(i, o, night=False): return {'in': T(i) if i else None, 'out': T(o) if o else None, 'night': night, 'source': 'manual'}
def elle(**ek): return dict({'subject': 'u1', 'day': '2026-12-16', 'in': '09:00', 'out': None, 'night': False, 'reason': 'Kart cihazı okumadı.', 'version': None}, **ek)
def duz(**ek): return dict(dict(subject='u1', day='2026-12-15', kind='missing_out', time='18:05', reason='Çıkış kaydı alınmadı.'), **ek)
def mesai(**ek): return dict(dict(subject='u1', day='2026-12-15', minutes=120, reason='Yıl sonu raporu', shift=dict(name='Gündüz', start='09:00', end='18:00', weekDays=5)), **ek)


class Kurallar(unittest.TestCase):
    def test_entry(self):
        self.assertEqual(at.entry_values(elle(), NOW)['in'], T('09:00'))
        for ek in ({'in': None}, {'in': '14:21'}, {'out': '15:00'}, {'day': '2026-12-17'}, {'day': '2026-11-30'}, {'in': '9:00'}, {'in': '24:00'}, {'reason': 'kısa'}, {'night': 1}, {'version': 0}, {'konum': '41,29'}, {'subject': ''}):
            with self.subTest(ek), self.assertRaises(Invalid): at.entry_values(elle(**ek), NOW)

    def test_correction(self):
        at.correction_values(duz(day='2026-11-30'), NOW)  # önceki dönem yalnız düzeltme talebiyle
        for ek in ({'day': '2026-12-17'}, {'day': '2025-12-14'}, {'day': '2026-12-16'}, {'kind': 'x'}, {'kind': []}, {'time': None}, {'reason': 'kısa'}, {'file': 'x.pdf'}):
            with self.subTest(ek), self.assertRaises(Invalid): at.correction_values(duz(**ek), NOW)

    def test_overtime(self):
        self.assertEqual(at.overtime_values(mesai(), NOW)['shift_end'], T('18:00'))
        for ek in ({'minutes': 15}, {'minutes': 495}, {'minutes': 40}, {'minutes': True}, {'day': '2026-11-30'}, {'day': '2026-12-17'}, {'reason': 'kısa'}, {'shift': dict(name='G', start='09:00', end='18:00', weekDays=7)}, {'shift': 'V2'}):
            with self.subTest(ek), self.assertRaises(Invalid): at.overtime_values(mesai(**ek), NOW)

    def test_merge_and_correct(self):
        r = at.merged(gun('09:34', None), dict(at.entry_values(elle(**{'in': None, 'out': '13:00'}), NOW)))
        self.assertEqual((at.hm(r['in']), at.hm(r['out']), r['source']), ('09:34', '13:00', 'manual'))
        with self.assertRaises(Invalid): at.merged(gun('13:30', None), at.entry_values(elle(**{'in': None, 'out': '13:00'}), NOW))
        self.assertEqual(at.packed(at.corrected(gun('09:34', '18:00'), 'wrong_in', T('08:48'))), {'in': '08:48', 'out': '18:00', 'night': False, 'source': 'correction'})
        self.assertEqual(at.packed(at.corrected(None, 'no_record', T('08:55')))['out'], None)
        with self.assertRaises(Invalid): at.corrected(gun('09:00', None), 'missing_out', T('08:00'))
        self.assertEqual(at.corrected(gun('23:00', None, True), 'missing_out', T('07:30'))['out'], T('07:30'))

    def test_extra_time(self):
        e = lambda r, off=False, a='09:00', b='18:00': at.extra(r, T(a), T(b), off)  # noqa: E731
        self.assertEqual([e(gun('09:00', '20:05')), e(gun('09:00', '17:00')), e(gun('10:00', '14:00'), True), e(gun('09:00', None)), e(None)], [125, 0, 240, None, None])
        self.assertEqual([e(gun('23:00', '08:00', True), a='23:00', b='07:00'), e(gun('19:00', '21:00'))], [60, 120])
        cmt, paz, pzt = date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21)
        self.assertEqual([at.day_off(*x) for x in ((cmt, 5, False), (cmt, 6, False), (paz, 6, False), (pzt, 5, False), (pzt, 5, True))], [True, False, True, False, True])
        self.assertTrue(at.day_off(date(2026, 12, 18), 4, False))

    def test_hr_own_record_and_request(self):
        st = mock.MagicMock(); db = st.tx.return_value.__enter__.return_value; A = at.Attendance(st)
        db.execute.return_value.fetchone.return_value = dict(id='x', subject='ik', day=date(2026, 12, 15), version=1, status='pending', step=1, created_by='baska')
        with mock.patch.object(at, 'clock', lambda: NOW), mock.patch.object(A, '_holidays', lambda *a: []):
            for fn, d in ((A.put_entry, elle(subject='ik')), (A.undo_entry, dict(action='undo')), (A.act_correction, dict(version=1, action='approve')), (A.act_correction, dict(version=1, action='reject')),
                          (A.act_overtime, dict(version=1, action='approve')), (A.act_overtime, dict(version=1, action='reject')), (A.act_overtime, dict(version=1, action='withdraw'))):
                with self.subTest(fn=fn.__name__, d=d), self.assertRaises(Forbidden): fn('ik', str(uuid4()), d, own=False)
        st.audit.assert_not_called()

    def test_no_device_location_or_file(self):
        sql = re.sub(r'--.*', '', (KOK / 'migrations/052_giris_cikis.sql').read_text(encoding='utf-8'))
        self.assertNotRegex(sql, r'(?i)latitude|longitude|location|finger|face|device|bytea|file')

    def test_screen_uses_the_same_kinds_and_limits(self):
        s = (KOK / 'portal/insan_kaynaklari/ekranlar/GirisCikis.dc.html').read_text(encoding='utf-8')
        self.assertEqual(tuple(re.findall(r"\['(\w+)', '[^']+'\]", s[s.index('const TUR = '):].split('\n')[0])), at.KINDS)
        self.assertIn('x >= sure - %d ' % at.TOLERANCE, s)
        islem = set(re.findall(r"'((?:entry|correction|overtime)\.\w+)':", s)); kod = (KOK / 'aidexa_people/attendance.py').read_text(encoding='utf-8')
        self.assertEqual(islem, {'entry.add', 'entry.undo', 'correction.open', 'correction.manager', 'correction.apply', 'correction.reject', 'overtime.open', 'overtime.manager', 'overtime.approve', 'overtime.reject', 'overtime.withdraw'})
        self.assertTrue(all("'" + x.split('.')[0] + '.' in kod for x in islem))


if __name__ == '__main__': unittest.main()
