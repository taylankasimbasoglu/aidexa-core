import unittest
from unittest.mock import MagicMock
from aidexa_people.calendar_service import CalendarService
from aidexa_people.domain import Invalid

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.store=MagicMock(); self.c=self.store.tx.return_value.__enter__.return_value
        self.service=CalendarService(self.store)
    def test_review_records_history(self):
        self.c.execute.return_value.fetchone.return_value=None
        self.service.review('admin',2027,dict(source='https://www.diyanet.gov.tr/test',reviewed=True,ramadan='2027-03-01',sacrifice='2027-05-10',version=None))
        self.assertIn('calendar_review_history',self.c.execute.call_args.args[0])
        self.assertEqual(self.c.execute.call_args.args[1],('review','admin',None,2027))
    def test_history_scoped(self):
        self.service.history(2027)
        self.assertEqual(self.c.execute.call_args.args[1],(2027,))
    def test_invalid_year(self):
        with self.assertRaises(Invalid): self.service.history(True)
        self.store.tx.assert_not_called()
