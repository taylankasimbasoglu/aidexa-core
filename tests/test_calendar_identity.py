import unittest
from datetime import date
from uuid import UUID
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import notification_key
from aidexa_people.calendar_reminders import reminders
from aidexa_people.calendar_service import revoke

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(id=UUID(int=1),kind='event',title='Eğitim',starts=date(2027,1,1),ends=date(2027,1,1))
    def test_distinct_events(self):
        other=dict(self.row,id=UUID(int=2))
        self.assertNotEqual(notification_key(self.row),notification_key(other))
        self.assertEqual(len(reminders({'events':[self.row,other]}, {}, date(2027,1,1))),2)
    def test_stable_identity(self):
        self.assertEqual(notification_key(self.row),notification_key(dict(self.row,title='Yeni')))
    def test_revoke_does_not_target_other_identity(self):
        c=MagicMock(); revoke(c,[self.row]); keys={x.args[1][0] for x in c.execute.call_args_list}
        self.assertIn(notification_key(self.row),keys)
        self.assertNotIn(notification_key(dict(self.row,id=UUID(int=2))),keys)
