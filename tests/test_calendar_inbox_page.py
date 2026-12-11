import unittest
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import CalendarNotifications
from aidexa_people.domain import Invalid

class InboxPageTests(unittest.TestCase):
    def setUp(self):
        self.store=MagicMock(); self.c=self.store.tx.return_value.__enter__.return_value
        self.inbox=CalendarNotifications(self.store)
    def test_page_scope_and_next(self):
        self.c.execute.return_value.fetchall.side_effect=[[],[{'key':str(i)} for i in range(3)]]
        result=self.inbox.page('owner','unread',10,2)
        self.assertEqual(result['nextOffset'],12)
        self.assertEqual(len(result['rows']),2)
        sql,args=self.c.execute.call_args.args
        self.assertIn('subject=%s AND read_at IS NULL',sql)
        self.assertEqual(args,('owner',3,10))
        self.store.lock.assert_called_once_with(self.c,'owner',staff=True)
    def test_invalid(self):
        for args in [('bad',0,50),('all',-1,50),('all',0,101),('all',True,50)]:
            with self.assertRaises(Invalid): self.inbox.page('owner',*args)
        self.store.tx.assert_not_called()
    def test_count(self):
        self.c.execute.return_value.fetchone.return_value={'total':350}
        self.assertEqual(self.inbox.unread_count('owner'),350)
        self.assertNotIn('LIMIT',self.c.execute.call_args.args[0])
    def test_read_all(self):
        self.c.execute.return_value.rowcount=350
        self.assertEqual(self.inbox.mark_all_read('owner',{}),{'updated':350})
        self.assertEqual(self.c.execute.call_args.args[1],('owner',))
        with self.assertRaises(Invalid): self.inbox.mark_all_read('owner',{'subject':'other'})
