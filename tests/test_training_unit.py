"""A-30/A-37 birim testleri (veritabani yok): dogrulama, sure/ay hesabi, Turkce siralama anahtari, kayit alanlari."""
import unittest
from datetime import date
from decimal import Decimal
from aidexa_people.domain import Invalid
from aidexa_people.training_sessions import clean, add_months, hours_value, record_values
from aidexa_people.titles import tr_sorted

NOW = date(2026, 12, 10)
def pay(**kw):
    d = dict(trainingId='0b6f4c2e-1111-4a3b-9c2d-123456789abc', started='2026-11-02', ended='2026-11-03', hours=8, trainer='E', venueType='online', venue='', certificateGiven=True, validityMonths=12, description='',
             participants=[dict(subject='a', attendance='attended')], version=None)
    d.update(kw); return d

class Unit(unittest.TestCase):
    def test_add_months_clamps(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28)); self.assertEqual(add_months(date(2026, 11, 3), 12), date(2027, 11, 3)); self.assertEqual(add_months(date(2026, 12, 15), 1), date(2027, 1, 15))
    def test_hours(self):
        self.assertEqual(hours_value('1,5', 'x'), Decimal('1.5'))
        for bad in (0, -1, 1001, True, None, 'a', 1.234, float('nan')):
            with self.assertRaises(Invalid): hours_value(bad, 'x')
    def test_quarter_hour_increments(self):
        for n in ('0.25','0,50','0.75','1','1.25','1.50','999.75','1000'):
            with self.subTest(hours=n):
                self.assertEqual(hours_value(n,'x'),Decimal(n.replace(',','.')))
        for n in ('0.01','0.24','0.26','0.30','1.10','1.99','999.99'):
            with self.subTest(hours=n), self.assertRaisesRegex(Invalid,'15 dakika'):
                hours_value(n,'x')
    def test_session_and_participant_precision(self):
        for payload in (pay(hours='1.10'),pay(participants=[dict(subject='a',attendance='partial',hours='0.30')]),pay(participants=[dict(subject='a',attendance='attended',hours='0.30')])):
            with self.subTest(payload=payload), self.assertRaisesRegex(Invalid,'15 dakika'):
                clean(payload,NOW)
        s=clean(pay(hours='1.25',participants=[dict(subject='a',attendance='attended'),dict(subject='b',attendance='partial',hours='0.25'),dict(subject='c',attendance='absent')]),NOW)
        self.assertEqual([p['hours'] for p in s['participants']],[Decimal('1.25'),Decimal('0.25'),Decimal(0)])
        self.assertEqual([record_values(s,p,'EG-2026-0001','Ad')['minutes'] for p in s['participants'][:2]],[75,15])
    def test_clean_ok_and_defaults(self):
        s = clean(pay(), NOW); self.assertEqual(s['participants'][0]['hours'], Decimal(8)); self.assertEqual(s['hours'], Decimal(8))
    def test_clean_rejects(self):
        for kw in (dict(ended='2026-12-11'), dict(extra=1), dict(participants=[dict(subject='a', attendance='partial')]), dict(participants=[dict(subject='a', attendance='attended'), dict(subject='a', attendance='absent')]),
                   dict(participants=[dict(subject='a b', attendance='attended')]), dict(validityMonths=1, certificateGiven=False)):
            with self.subTest(kw=kw), self.assertRaises(Invalid): clean(pay(**kw), NOW)
    def test_record_values(self):
        s = clean(pay(), NOW); p = dict(s['participants'][0], hours=Decimal('2.5'), cert_no='C1', score=70)
        v = record_values(s, p, 'EG-2026-0001', 'Ad'); self.assertEqual((v['minutes'], v['certificate_ref'], v['expires'], v['status']), (150, 'C1', date(2027, 11, 3), 'completed')); self.assertIn('EG-2026-0001', v['evidence'])
        v = record_values(s, dict(p, cert_no=''), 'EG-2026-0001', 'Ad'); self.assertEqual((v['certificate_ref'], v['expires']), ('', None))
    def test_turkish_sort(self):
        self.assertEqual(tr_sorted(['Işık', 'İlk', 'Zeka', 'Çay', 'Ilık', 'Şu', 'Ağ', 'Öz', 'Ünlü', 'Gül', 'Ğ', 'Ha']), ['Ağ', 'Çay', 'Gül', 'Ğ', 'Ha', 'Ilık', 'Işık', 'İlk', 'Öz', 'Şu', 'Ünlü', 'Zeka'])

if __name__ == '__main__': unittest.main()
