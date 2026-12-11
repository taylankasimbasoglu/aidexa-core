import unittest
from datetime import date
from unittest.mock import MagicMock
from aidexa_people.calendar_notifications import CalendarNotifications, notification_key

class ReconcileTests(unittest.TestCase):
    def row(self, ident, permitted):
        return dict(id=ident,permitted=permitted,kind='event',title='Test',starts=date(2027,1,1),ends=date(2027,1,1))
    def run_rows(self, rows):
        c=MagicMock(); c.execute.return_value.fetchall.return_value=rows
        CalendarNotifications(None).reconcile(c,'owner')
        return [x.args for x in c.execute.call_args_list]
    def test_revoked_scoped(self):
        r=self.row('a',False); calls=self.run_rows([r]); self.assertIn(('DELETE FROM aidexa_people.calendar_notification WHERE subject=%s AND notification_key=%s',('owner',notification_key(r))),calls)
    def test_unique_merge(self):
        calls=self.run_rows([self.row('a',True)]); self.assertTrue(any('COALESCE(n.read_at,o.read_at)' in x[0] for x in calls)); self.assertTrue(any('SET notification_key=' in x[0] for x in calls))
    def test_ambiguous_denied(self):
        calls=self.run_rows([self.row('a',True),self.row('b',False)]); self.assertFalse(any('SET notification_key=' in x[0] for x in calls)); self.assertEqual(sum(x[0].startswith('DELETE') for x in calls),2)
