import unittest
from datetime import date
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import CalendarNotifications

class ReligiousReconcileTests(unittest.TestCase):
    def test_scoped_horizon(self):
        c=MagicMock()
        CalendarNotifications.reconcile_religious(c,'staff',date(2026,12,31),{'b','a'})
        sql,args=c.execute.call_args.args
        self.assertIn("kind='religious_holiday'",sql)
        self.assertIn('NOT (notification_key=ANY',sql)
        self.assertEqual(args,('staff',date(2026,12,31),date(2027,12,31),['a','b']))
    def test_empty_authoritative_set(self):
        c=MagicMock()
        CalendarNotifications.reconcile_religious(c,'staff',date(2027,1,1),set())
        self.assertEqual(c.execute.call_args.args[1][-1],[])
