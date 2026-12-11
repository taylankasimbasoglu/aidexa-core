import unittest
from unittest.mock import MagicMock
from aidexa_people.calendar_service import CalendarService
from aidexa_people.domain import Invalid
class AudienceCountTests(unittest.TestCase):
    def setUp(self):
        self.store=MagicMock(); self.c=self.store.tx.return_value.__enter__.return_value
        self.c.execute.return_value.fetchone.return_value={'total':7}
        self.d=dict(kind='event',title='Eğitim',starts='2027-01-02',ends='2027-01-03',half_day=False,source='IK',active=True,version=None)
    def test_count(self):
        self.assertEqual(CalendarService(self.store).audience_count(dict(self.d,audience_subjects=['a','a'])),{'total':7})
        sql,args=self.c.execute.call_args.args
        self.assertIn('p.subject=recipient.subject',sql)
        self.assertIn('WITH RECURSIVE',sql)
        self.assertEqual(args,(None,None,['a'],[],False))
        self.assertEqual(sql.count('('),sql.count(')'))
    def test_invalid(self):
        with self.assertRaises(Invalid): CalendarService(self.store).audience_count(dict(self.d,include_descendants=True))
        self.c.execute.assert_not_called()
