import unittest
from datetime import date
from uuid import UUID
from unittest.mock import MagicMock
from aidexa_people.calendar_service import CalendarService
from aidexa_people.calendar_notifications import notification_key

class EditNotifications(unittest.TestCase):
    def edit(self, **changes):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        ident=UUID('12345678-1234-1234-1234-123456789abc')
        old=dict(id=ident,kind='event',title='Eski',starts=date(2027,1,1),ends=date(2027,1,1),half_day=False,source='IK',active=True,audience_subject=None,audience_unit=None,version=1)
        c.execute.return_value.fetchone.return_value=old
        d={k:v for k,v in old.items() if k!='id'}; d.update(starts='2027-01-01',ends='2027-01-01'); d.update(changes)
        CalendarService(store).put('admin',str(ident),d)
        return old,[x.args for x in c.execute.call_args_list]
    def test_title_preserves_read(self):
        old,calls=self.edit(title='Yeni')
        updates=[x for x in calls if x[0].startswith('UPDATE aidexa_people.calendar_notification')]
        self.assertEqual(len(updates),1); self.assertNotIn('read_at',updates[0][0]); self.assertEqual(updates[0][1],('Yeni',notification_key(old)))
        self.assertFalse(any(x[0].startswith('DELETE FROM') and x[1]==(notification_key(old),) for x in calls))
    def test_date_revokes(self):
        old,calls=self.edit(starts='2027-01-02',ends='2027-01-02')
        self.assertTrue(any(x[0].startswith('DELETE FROM') and x[1]==(notification_key(old),) for x in calls))
    def test_audience_revokes(self):
        old,calls=self.edit(audience_subject='new')
        self.assertTrue(any(x[0].startswith('DELETE FROM') and x[1]==(notification_key(old),) for x in calls))
