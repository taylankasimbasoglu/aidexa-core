import os, unittest
from uuid import uuid4
from datetime import date
from aidexa_people.db import Store
from aidexa_people.calendar_service import CalendarService
from aidexa_people.calendar_notifications import CalendarNotifications, notification_key
from aidexa_people.domain import Missing

@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class CalendarPostgresTests(unittest.TestCase):
    def test_targeted_inbox(self):
        s=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); cal=CalendarService(s); inbox=CalendarNotifications(s)
        a,b=['test-'+uuid4().hex for _ in range(2)]; u,child,other,event=[str(uuid4()) for _ in range(4)]
        for ident,parent in ((u,None),(child,u),(other,None)):
            s.put_unit('test-admin',ident,dict(code=ident,name='Test',parentId=parent,active=True,version=None))
        def person(sub,unit,version=None):
            s.put_person('test-admin',sub,dict(first='Test',last='Person',title='Test',unitId=unit,start='2020-01-01',type='staff',active=True,version=version))
        person(a,child); person(b,other)
        day=date.today(); d=dict(kind='event',title='Acceptance '+event,starts=day.isoformat(),ends=day.isoformat(),half_day=False,source='test',active=True,version=None,audience_units=[u],include_descendants=True)
        self.assertEqual(cal.audience_count(d)['total'],1)
        cal.put('test-admin',event,d)
        row=next(r for r in cal.snapshot(now=day,sub=a)['events'] if str(r.get('id'))==event)
        self.assertFalse(any(str(r.get('id'))==event for r in cal.snapshot(now=day,sub=b)['events']))
        key=notification_key(row); item=dict(key=key,title=row['title'],kind=row['kind'],starts=row['starts'])
        inbox.sync(a,[item]); self.assertEqual(inbox.unread_count(a),1)
        inbox.mark_read(a,dict(key=key)); self.assertEqual(inbox.unread_count(a),0)
        self.assertEqual(inbox.page(b)['rows'],[])
        person(a,other,s.snapshot(a)['revision'])
        self.assertFalse(any(r['key']==key for r in inbox.page(a)['rows']))
        with self.assertRaises(Missing): inbox.mark_read(a,dict(key=key))
