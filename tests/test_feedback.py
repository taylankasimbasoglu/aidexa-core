import unittest,os
from datetime import date,timedelta
from uuid import uuid4
from aidexa_people.feedback import feedback_values,feedback_change,survey_values,ratings,survey_transition,aggregate,Feedback
from aidexa_people.domain import Invalid,Conflict,Forbidden,today
from aidexa_people.db import Store

def sample(**kw):return dict(category='suggestion',title='Öneri',message='İyileştirme',anonymous=True)|kw
def survey(**kw):return dict(title='Memnuniyet',questions=['İş ortamı','İletişim'],startsOn=today().isoformat(),endsOn=(today()+timedelta(days=5)).isoformat())|kw
class FeedbackTests(unittest.TestCase):
    def test_anonymous_boolean_and_shape(self):
        self.assertTrue(feedback_values(sample())[-1]);self.assertEqual(feedback_values(sample(message='İlk\nİkinci'))[2],'İlk\nİkinci')
        for d in [sample(anonymous='true'),sample(subject='x'),sample(category='bad'),sample(message=''),sample(title='x'*181)]:
            with self.assertRaises(Invalid):feedback_values(d)
    def test_feedback_transitions(self):
        self.assertEqual(feedback_change(dict(status='reviewing',version=1,note='İncelemede'),'new')[0],'reviewing')
        for a,b in [('new','closed'),('closed','reviewing')]:
            with self.assertRaises(Conflict):feedback_change(dict(status=b,version=1,note='Test'),a)
    def test_survey_questions(self):
        self.assertEqual(len(survey_values(survey())[1]),2)
        for q in [[],['x']*11,['x','X'],[1]]:
            with self.assertRaises(Invalid):survey_values(survey(questions=q))
    def test_survey_dates(self):
        with self.assertRaises(Invalid):survey_values(survey(endsOn='1900-01-01'))
    def test_ratings(self):
        self.assertEqual(ratings({'ratings':[1,5]},2),[1,5])
        for v in [[1],[True,2],[0,6],['1',2]]:
            with self.assertRaises(Invalid):ratings({'ratings':v},2)
    def test_publish_close(self):
        self.assertEqual(survey_transition({'action':'publish','version':1},'draft',today())[0],'published')
        self.assertEqual(survey_transition({'action':'close','version':2},'published',today())[0],'closed')
        with self.assertRaises(Conflict):survey_transition({'action':'publish','version':1},'closed',today())
    def test_privacy_threshold(self):
        self.assertEqual(aggregate(['x'],[],4),{'available':False,'minimum':5})
    def test_aggregate(self):
        d=aggregate(['x'],[dict(question_no=1,rating=4,total=3),dict(question_no=1,rating=5,total=2)],5)
        self.assertEqual(d['questions'][0]['average'],4.4);self.assertEqual(d['questions'][0]['distribution'],[0,0,0,3,2])
    def test_aggregate_inconsistent(self):
        with self.assertRaises(Conflict):aggregate(['x'],[],5)
@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class FeedbackPostgresTests(unittest.TestCase):
    def test_workflow(self):
        s=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']);f=Feedback(s);people=['test-'+uuid4().hex for _ in range(6)]
        for a in people:s.put_person('test-admin',a,dict(first='Test',last='Person',title='',unitId=None,start=None,type='staff',active=True,version=None))
        a,b=people[:2];self.assertEqual(f.create(a,sample()),{'accepted':True});self.assertEqual(f.list(a)['items'],[])
        r=f.create(a,sample(anonymous=False));self.assertEqual(f.list(a)['items'][0]['id'],r['id']);self.assertEqual(f.list(b)['items'],[])
        f.change('test-admin',r['id'],dict(status='reviewing',version=1,note='İncelemede'))
        ident=str(uuid4());f.create_survey('test-admin',ident,survey());f.survey_change('test-admin',ident,dict(action='publish',version=1));f.vote(a,ident,{'ratings':[4,5]})
        with self.assertRaises(Conflict):f.vote(a,ident,{'ratings':[4,5]})
        for p in people[1:]:f.vote(p,ident,{'ratings':[4,5]})
        self.assertFalse(f.results(ident)['available']);f.survey_change('test-admin',ident,dict(action='close',version=2));self.assertEqual(f.results(ident)['count'],6)
