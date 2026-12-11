import unittest
from unittest.mock import MagicMock
from aidexa_people.calendar_service import CalendarService
from aidexa_people.domain import Invalid,Conflict
class WithdrawTests(unittest.TestCase):
    def setUp(self):
        self.store=MagicMock();self.c=self.store.tx.return_value.__enter__.return_value
        self.s=CalendarService(self.store)
        self.c.execute.return_value.fetchone.return_value={'version':2,'withdrawn_at':None}
    def test_success(self):
        self.assertEqual(self.s.withdraw('admin',2027,{'version':2,'reason':'Kaynak düzeltmesi'}),{'ok':True})
        self.store.audit.assert_called_once_with(self.c,'admin','2027','calendar.withdraw')
        self.assertTrue(any('withdrawn_at=now()' in x.args[0] for x in self.c.execute.call_args_list))
        self.assertIn('calendar_review_history',self.c.execute.call_args.args[0])
        self.assertEqual(self.c.execute.call_args.args[1],('withdraw','admin','Kaynak düzeltmesi',2027))
    def test_stale(self):
        with self.assertRaises(Conflict):self.s.withdraw('admin',2027,{'version':1,'reason':'Düzeltme'})
        self.store.audit.assert_not_called()
    def test_already_withdrawn(self):
        self.c.execute.return_value.fetchone.return_value={'version':2,'withdrawn_at':'timestamp'}
        with self.assertRaises(Conflict):self.s.withdraw('admin',2027,{'version':2,'reason':'Düzeltme'})
    def test_invalid(self):
        for d in ({'version':True,'reason':'x'},{'version':2,'reason':' '},{'version':2,'reason':'x','extra':1}):
            with self.assertRaises(Invalid):self.s.withdraw('admin',2027,d)
        self.store.tx.assert_not_called()
