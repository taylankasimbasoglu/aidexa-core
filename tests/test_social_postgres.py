"""Opt-in acceptance: real PostgreSQL, disposable DB only, requires all migrations."""
import os, unittest
from uuid import uuid4
from datetime import timedelta
from aidexa_people.db import Store
from aidexa_people.social import Social
from aidexa_people.domain import today,Conflict,Missing,Forbidden

@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class SocialPostgres(unittest.TestCase):
    def test_scope_consent_revocation(self):
        store=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); social=Social(store)
        actor='test-admin'; a,b,c,r=['test-'+uuid4().hex for _ in range(4)];u,v=str(uuid4()),str(uuid4())
        for i in [u,v]:store.put_unit(actor,i,dict(code=i,name='Social test',parentId=None,active=True,version=None))
        for sub,unit in [(a,u),(b,u),(c,v),(r,None)]:store.put_person(actor,sub,dict(first='Synthetic',last=sub,title='',unitId=unit,start=None,type='review' if sub==r else 'staff',active=True,version=None))
        now=today();ends=now+timedelta(days=3);ident=str(uuid4());record=dict(category='graduation',title='Synthetic private news',message='Synthetic',audience='unit',starts=now.isoformat(),ends=ends.isoformat(),consent=False)
        store.put_family_hr(actor,a,str(uuid4()),dict(version=None,record=dict(name='Private child',kind='child',event='birth',date=now.isoformat())))
        store.put_family_hr(actor,a,str(uuid4()),dict(version=None,record=dict(name='Private self label',kind='self',event='birth',date=now.isoformat())))
        store.put_family_hr(actor,a,str(uuid4()),dict(version=None,record=dict(name='Private wedding',kind='self',event='marriage',date=now.isoformat())))
        def feed(sub):return social.snapshot(sub)
        def contains(sub):return any(str(n['id'])==ident for n in feed(sub)['news'])
        self.assertFalse(any(a in x['name'] for x in feed(b)['dates']))
        store.put_prefs(a,dict(version=1,settings={'shareBirthday':True}))
        self.assertTrue(any(a in x['name'] for x in feed(b)['dates']))
        self.assertEqual(len([x for x in feed(b)['dates'] if a in x['name']]),1)  # yalnız doğum günü paylaşılır
        self.assertNotIn('Private child',str(feed(b)));self.assertNotIn('Private self label',str(feed(b)))
        social.create(actor,a,ident,record,False)
        self.assertFalse(contains(b))
        with self.assertRaises(Conflict):social.decide(actor,ident,dict(version=1,action='publish'),False)
        with self.assertRaises(Missing):social.decide(b,ident,dict(version=1,action='confirm'),True)
        social.decide(a,ident,dict(version=1,action='confirm'),True)
        self.assertFalse(contains(b));social.decide(actor,ident,dict(version=2,action='publish'),False)
        self.assertTrue(contains(b));self.assertFalse(contains(c));self.assertFalse(contains(r))
        with self.assertRaises(Missing):social.react(c,ident,dict(kind='congrats'))
        with self.assertRaises(Forbidden):social.react(r,ident,dict(kind='congrats'))
        social.react(b,ident,dict(kind='congrats'));social.react(b,ident,dict(kind='congrats'))
        reaction=[n for n in feed(a)['notifications'] if n['key'].startswith('reaction:')];self.assertEqual(len(reaction),1)
        social.mark_read(a,dict(key=reaction[0]['key']));self.assertTrue(next(n for n in feed(a)['notifications'] if n['key']==reaction[0]['key'])['read'])
        social.decide(a,ident,dict(version=3,action='withdraw'),True);self.assertFalse(contains(b))
        rid=str(uuid4());social.recognition(actor,a,rid,dict(title='Synthetic recognition',message='Test'))
        self.assertTrue(any(str(n['id'])==rid for n in feed(a)['recognition']));self.assertFalse(any(str(n['id'])==rid for n in feed(b)['recognition']))
        social.revoke(actor,rid,dict(version=1));self.assertFalse(any(str(n['id'])==rid for n in feed(a)['recognition']))
        store.put_prefs(a,dict(version=2,settings={'shareBirthday':False}));self.assertFalse(any(a in x['name'] for x in feed(b)['dates']))
