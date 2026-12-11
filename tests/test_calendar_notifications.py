import unittest
from datetime import date
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import CalendarNotifications, notification_key
from aidexa_people.domain import Invalid, Missing

class InboxTests(unittest.TestCase):
    def setUp(self):
        self.store=MagicMock(); self.c=self.store.tx.return_value.__enter__.return_value
        self.inbox=CalendarNotifications(self.store)
        self.row=dict(kind='statutory',title='Tatil',starts=date(2027,1,1),ends=date(2027,1,1))
        self.key=notification_key(self.row)
    def test_key_stable(self):
        self.assertEqual(self.key,notification_key(dict(self.row)))
        self.assertNotEqual(self.key,notification_key(dict(self.row,ends=date(2027,1,2))))
    def test_sync_scoped(self):
        self.inbox.sync('owner',[dict(self.row,key=self.key)])
        self.store.lock.assert_called_once_with(self.c,'owner',staff=True)
        sql,args=next(x.args for x in self.c.execute.call_args_list if x.args[0].startswith("INSERT"))
        self.assertIn('ON CONFLICT(subject,notification_key) DO NOTHING',sql)
        self.assertEqual(args[0:2],('owner',self.key))
    def test_read_scoped(self):
        self.inbox.mark_read('owner',{'key':self.key})
        sql,args=self.c.execute.call_args.args
        self.assertIn('COALESCE(read_at,now())',sql)
        self.assertEqual(args,('owner',self.key))
    def test_invalid_and_missing(self):
        with self.assertRaises(Invalid): self.inbox.mark_read('owner',{'key':'bad'})
        self.c.execute.return_value.fetchone.return_value=None
        with self.assertRaises(Missing): self.inbox.mark_read('owner',{'key':self.key})
