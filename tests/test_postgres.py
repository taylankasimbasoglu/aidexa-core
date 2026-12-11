"""Opt-in destructive-to-test-records acceptance. Dedicated empty test DB only.
Requires migration done with separate owner and runtime role; never production DSN.
"""
import os, unittest
from uuid import uuid4
from datetime import date
from aidexa_people.db import Store
from aidexa_people.domain import Conflict,Missing,Forbidden,Invalid

@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class PostgresTests(unittest.TestCase):
    def test_end_to_end(self):
        s=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); actor='test-admin'; a='test-'+uuid4().hex;b='test-'+uuid4().hex;r='test-'+uuid4().hex; u=str(uuid4()); child=str(uuid4()); f=str(uuid4())
        self.assertEqual(s.snapshot(a)['status'],'unlinked')
        s.put_unit(actor,u,dict(code=u,name='Test unit',parentId=None,active=True,version=None))
        s.put_unit(actor,child,dict(code=child,name='Test subunit',parentId=u,active=True,version=None))
        with self.assertRaises(Invalid): s.put_unit(actor,u,dict(code=u,name='Cycle',parentId=child,active=True,version=1))
        for sub in (a,b): s.put_person(actor,sub,dict(first='Test',last='Person',title='Test',unitId=u,start='2020-03-01',type='staff',active=True,version=None))
        s.put_person(actor,r,dict(first='Test',last='Review',title='',unitId=None,start=None,type='review',active=True,version=None))
        self.assertIsNone(s.snapshot(a)['leave']); self.assertIsNone(s.snapshot(r)['tenure'])
        s.put_family(a,f,dict(version=1,record=dict(name='Test child',kind='child',month=2,day=29)))
        self.assertEqual(s.snapshot(a)['family'][0]['id'],f); self.assertEqual(s.snapshot(b)['family'],[])
        with self.assertRaises(Missing): s.delete_family(b,f,dict(version=1))
        with self.assertRaises(Missing): s.put_family(b,f,dict(version=1,record=dict(name='Attempt',kind='child',month=1,day=1)))
        with self.assertRaises(Forbidden): s.put_family(r,str(uuid4()),dict(version=1,record=dict(name='Attempt',kind='child',month=1,day=1)))
        with self.assertRaises(Conflict): s.put_leave(actor,a,dict(version=1,carry=0,earned=20,used=8,pending=0,asOf=date.today().isoformat(),reference='test'))
        s.put_leave(actor,a,dict(version=2,carry=4,earned=20,used=8,pending=2,asOf=date.today().isoformat(),reference='test'))
        self.assertEqual(s.snapshot(a)['leave']['balance'],16)
        s.put_prefs(a,dict(version=3,settings={'family':False}));self.assertFalse(s.snapshot(a)['prefs']['family'])
        s.delete_family(a,f,dict(version=4));self.assertEqual(s.snapshot(a)['family'],[])
        self.assertEqual(s.snapshot(a)['revision'],5)
        with self.assertRaises(Conflict):s.put_unit(actor,u,dict(code=u,name='Test',parentId=None,active=False,version=1))
        self.assertNotIn('family',s.list_people()[0])
