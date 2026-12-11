import unittest,os
from uuid import uuid4
from aidexa_people.support import new_values,command,Support
from aidexa_people.domain import Invalid,Conflict,Missing,Forbidden
from aidexa_people.db import Store

def ticket(**kw):return dict(category='it',priority='normal',title='Test talebi',description='Sentetik açıklama')|kw
def cmd(action,**kw):return dict(action=action,version=1,message='Test mesajı')|kw
class SupportTests(unittest.TestCase):
    def test_create(self):self.assertEqual(new_values(ticket())[:2],('it','normal'))
    def test_invalid(self):
        for d in [dict(category=[]),dict(priority='critical'),dict(title=''),dict(description='x'*2001),dict(subject='other'),dict(status='closed')]:
            with self.subTest(d=d),self.assertRaises(Invalid):new_values(ticket(**d))
    def test_owner_permissions(self):
        for a in ('route','resolve','start','wait'):
            with self.assertRaises(Invalid):command(cmd(a),'open',False)
    def test_transitions(self):
        for a,state,admin,target in [('start','open',True,'in_progress'),('wait','in_progress',True,'waiting'),('comment','waiting',False,'in_progress'),('resolve','waiting',True,'resolved'),('reopen','resolved',False,'open'),('close','resolved',False,'closed'),('cancel','open',False,'cancelled')]:
            self.assertEqual(command(cmd(a),state,admin)[3],target)
    def test_terminal(self):
        for admin in (True,False):
            for state in ('closed','cancelled'):
                with self.assertRaises(Conflict):command(cmd('comment'),state,admin)
    def test_route(self):
        u=str(uuid4());r=command(cmd('route',category='hr',unitId=u,priority='high'),'open',True);self.assertEqual(str(r[4][1]),u)
        for d in [cmd('route'),cmd('route',category='hr',unitId='bad',priority='high'),cmd('comment',category='hr')]:
            with self.assertRaises(Invalid):command(d,'open',True)
    def test_required_message_and_version(self):
        for d in [cmd('comment',message=''),cmd('resolve',message=''),cmd('comment',version=True),cmd('comment',version=0)]:
            with self.assertRaises(Invalid):command(d,'in_progress',True)
    def test_state_conflicts(self):
        with self.assertRaises(Conflict):command(cmd('resolve'),'open',True)
        with self.assertRaises(Conflict):command(cmd('close'),'open',False)
@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class SupportPostgresTests(unittest.TestCase):
    def test_owner_isolation_and_workflow(self):
        s=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']);svc=Support(s);a,b,r=['test-'+uuid4().hex for _ in range(3)]
        for x in (a,b,r):s.put_person('test-admin',x,dict(first='Test',last='Person',title='',unitId=None,start=None,type='review' if x==r else 'staff',active=True,version=None))
        ident=str(uuid4());svc.create(a,ident,ticket());self.assertEqual(svc.snapshot(a)['active'],1);self.assertEqual(svc.list(b)['items'],[])
        with self.assertRaises(Missing):svc.detail(b,ident)
        with self.assertRaises(Missing):svc.change(b,ident,cmd('cancel'))
        with self.assertRaises(Forbidden):svc.create(r,str(uuid4()),ticket())
        svc.change('test-admin',ident,cmd('route',category='hr',unitId=None,priority='high'),True)
        with self.assertRaises(Conflict):svc.change('test-admin',ident,cmd('start'),True)
        svc.change('test-admin',ident,cmd('start',version=2),True);svc.change('test-admin',ident,cmd('wait',version=3),True);svc.change(a,ident,cmd('comment',version=4));svc.change('test-admin',ident,cmd('resolve',version=5),True)
        d=svc.detail(a,ident);self.assertEqual(d['status'],'resolved');self.assertNotIn('actor',d['history'][0]);self.assertEqual(len(d['history']),6);self.assertIsNotNone(d['resolved_at']);svc.change(a,ident,cmd('close',version=6));self.assertEqual(svc.detail(a,ident)['status'],'closed')
