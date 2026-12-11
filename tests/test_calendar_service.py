import unittest
from datetime import date
from aidexa_people.calendar_service import fixed,validate
from aidexa_people.domain import Invalid
class CalendarTests(unittest.TestCase):
    def test_fixed_next_year(self):
        for y in (2026,2027,2028):
            rows=fixed(y);self.assertEqual(len(rows),8);self.assertTrue(all(r['starts'].year==y for r in rows))
    def test_half_day(self):
        self.assertEqual([r['starts'] for r in fixed(2027) if r['half_day']],[date(2027,10,28)])
    def test_no_fabricated_variable_dates(self):
        self.assertTrue(all(r['kind']=='statutory' for r in fixed(2027)))
    def test_validation(self):
        d=dict(kind='event',title='Eğitim',starts='2027-01-02',ends='2027-01-03',half_day=False,source='İK',active=True,version=None)
        self.assertEqual(validate(d)[2],date(2027,1,2))
        with self.assertRaises(Invalid):validate(dict(d,half_day=True))
        with self.assertRaises(Invalid):validate(dict(d,ends='2027-01-01'))
