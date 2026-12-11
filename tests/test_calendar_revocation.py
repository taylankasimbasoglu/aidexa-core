import unittest
from datetime import date
from unittest.mock import MagicMock
from aidexa_people.calendar_service import CalendarService, revoke
from aidexa_people.calendar_notifications import CalendarNotifications, notification_key

class RevocationTests(unittest.TestCase):
    def test_duplicate_keys_revoked_once(self):
        c=MagicMock(); row=dict(kind='event',title='Eğitim',starts=date(2027,1,1),ends=date(2027,1,2))
        revoke(c,[row,row]); c.execute.assert_called_once_with('DELETE FROM aidexa_people.calendar_notification WHERE notification_key=%s',(notification_key(row),))
    def test_target_change_revokes_old(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        old=dict(kind='event',title='Eğitim',starts=date(2027,1,1),ends=date(2027,1,2),half_day=False,source='IK',active=True,audience_subject='old',audience_unit=None,version=1)
        c.execute.return_value.fetchone.return_value=old
        d=dict(old,starts='2027-01-01',ends='2027-01-02',audience_subject='new')
        CalendarService(store).put('admin','12345678-1234-1234-1234-123456789abc',d)
        self.assertTrue(any(x.args[0].startswith('DELETE FROM') and x.args[1]==(notification_key(old),) for x in c.execute.call_args_list))
    def test_snapshot_generated_after_shared_lock(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        def fresh():
            self.assertIn('lock_shared',c.execute.call_args.args[0]); return []
        CalendarNotifications(store).sync('owner',fresh)
