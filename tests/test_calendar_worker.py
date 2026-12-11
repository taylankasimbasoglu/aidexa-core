import unittest
from unittest.mock import MagicMock, patch
from aidexa_people.calendar_worker import run
from aidexa_people.domain import Forbidden

class WorkerTests(unittest.TestCase):
    def test_batch_validation(self):
        with self.assertRaises(ValueError): run(MagicMock(),0)
    @patch('aidexa_people.calendar_worker.CalendarService')
    @patch('aidexa_people.calendar_worker.CalendarNotifications')
    def test_worker(self,inbox,calendar):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        c.execute.return_value.fetchall.side_effect=[[{'subject':'a'},{'subject':'b'}],[]]
        c.execute.return_value.fetchone.return_value={'settings':{'calendarReminders':False}}
        store.lock.side_effect=[None,Forbidden('inactive')]
        calendar.return_value.snapshot.return_value={}
        self.assertEqual(run(store),dict(processed=1,skipped=1,failed=0))
        inbox.return_value.insert_rows.assert_called_once_with(c,'a',[])
        self.assertIn("account_type='staff'",c.execute.call_args_list[0].args[0])
        self.assertEqual(c.execute.call_args_list[-1].args[1],('b',100))
    @patch('aidexa_people.calendar_worker.CalendarService')
    def test_failure_count(self,calendar):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        c.execute.return_value.fetchall.side_effect=[[{'subject':'a'}],[]]
        store.lock.side_effect=RuntimeError('db')
        self.assertEqual(run(store)['failed'],1)
