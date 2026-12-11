import unittest
from datetime import date
from aidexa_people.calendar_special import upcoming,OBSERVANCES
from aidexa_people.calendar_service import fixed

class SpecialTests(unittest.TestCase):
    def test_window(self):
        rows=upcoming(date(2026,12,10))
        self.assertEqual(len(rows),len(OBSERVANCES)+1)
        self.assertEqual(rows[0]['starts'],date(2026,12,10))
        self.assertEqual(rows[-1]['starts'],date(2027,12,10))
    def test_not_holiday(self):
        self.assertTrue(all(r['kind']=='observance' and not r['half_day'] for r in upcoming(date(2027,1,1))))
        self.assertEqual(len(fixed(2027)),8)
    def test_unique(self):
        rows=upcoming(date(2027,1,1))
        self.assertEqual(len(rows),len({(r['title'],r['starts']) for r in rows}))
