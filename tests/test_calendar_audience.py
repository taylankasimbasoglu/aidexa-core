import unittest
from unittest.mock import MagicMock
from datetime import date
from aidexa_people.calendar_service import validate, CalendarService
from aidexa_people.domain import Invalid

class AudienceTests(unittest.TestCase):
    def setUp(self):
        self.d=dict(kind='event',title='Eğitim',starts='2027-01-02',ends='2027-01-03',half_day=False,source='İK',active=True,version=None)
    def test_default_public(self):
        self.assertEqual(validate(self.d)[-2:],(None,None))
    def test_person(self):
        self.assertEqual(validate(dict(self.d,audience_subject='staff-1'))[-2],'staff-1')
    def test_exclusive(self):
        with self.assertRaises(Invalid): validate(dict(self.d,audience_subject='staff-1',audience_unit='12345678-1234-1234-1234-123456789abc'))
    def test_holiday_public(self):
        with self.assertRaises(Invalid): validate(dict(self.d,kind='religious_holiday',audience_subject='staff-1'))
    def test_snapshot_query_scoped(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        c.execute.return_value.fetchall.side_effect=[[],[],[],[]]
        CalendarService(store).snapshot(date(2026,12,10),sub='staff-1')
        sql,args=c.execute.call_args_list[0].args
        self.assertIn("p.account_type='staff'",sql)
        self.assertIn('p.unit_id=audience_unit',sql)
        self.assertEqual(args[-1],'staff-1')
