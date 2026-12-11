import unittest
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import CalendarNotifications

class SnapshotCountTests(unittest.TestCase):
    def test_single_transaction_and_reconcile(self):
        store=MagicMock(); inbox=CalendarNotifications(store)
        inbox.reconcile=MagicMock(); inbox._history=MagicMock(return_value=[]); inbox._count=MagicMock(return_value=230)
        self.assertEqual(inbox.sync('staff',[],with_count=True),([],230))
        store.tx.assert_called_once(); inbox.reconcile.assert_called_once(); inbox._count.assert_called_once()
