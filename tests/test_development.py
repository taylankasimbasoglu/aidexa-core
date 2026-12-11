import unittest,os
from datetime import date
from uuid import uuid4
from aidexa_people.development import values,Development,descriptor,integer
from aidexa_people.domain import Invalid,Conflict,Missing,Forbidden
from aidexa_people.db import Store

NOW=date(2026,12,10)
def learning(**kw):
    return dict(title='İlk yardım',provider='Test sağlayıcı',status='completed',started='2026-10-01',completed='2026-10-02',minutes=120,certificate_ref='TEST-1',expires='2027-10-02',evidence='Test doğrulama',active=True,version=None)|kw

def skill(**kw):
    return dict(title='Saha planlama',level=3,target=4,assessed='2026-10-01',evidence='Test değerlendirme',active=True,version=None)|kw

class DevelopmentTests(unittest.TestCase):
    def test_completed(self):
        vals,ver=values('learning',learning(),NOW);self.assertEqual(vals[5],120);self.assertIsNone(ver)
    def test_planned(self):
        vals,_=values('learning',learning(status='planned',started='2027-01-01',completed=None,minutes=0,certificate_ref='',expires=None,evidence=''),NOW);self.assertEqual(vals[2],'planned')
    def test_completion_requires_evidence_and_date(self):
        for change in (dict(evidence=''),dict(completed=None),dict(completed='2027-01-01'),dict(completed='2026-09-01'),dict(started='2027-01-01')):
            with self.subTest(change=change),self.assertRaises(Invalid):values('learning',learning(**change),NOW)
    def test_no_unearned_certificate_or_hours(self):
        for state in ('planned','ongoing','cancelled'):
            with self.assertRaises(Invalid):values('learning',learning(status=state),NOW)
    def test_expiry(self):
        for change in (dict(expires='2026-01-01'),dict(certificate_ref='')):
            with self.assertRaises(Invalid):values('learning',learning(**change),NOW)
    def test_skill(self):
        self.assertEqual(values('skill',skill(),NOW)[0][1:3],(3,4))
        for change in (dict(level=6),dict(target=0),dict(level=True),dict(assessed='2027-01-01'),dict(evidence='')):
            with self.subTest(change=change),self.assertRaises(Invalid):values('skill',skill(**change),NOW)
    def test_fields_and_version(self):
        for change in (dict(version=0),dict(active=1),dict(minutes=-1),dict(minutes=1.5),dict(subject='other'),dict(title='')):
            with self.subTest(change=change),self.assertRaises(Invalid):values('learning',learning(**change),NOW)
    def test_kind_and_page(self):
        with self.assertRaises(Invalid):descriptor('learning; DROP TABLE')
        with self.assertRaises(Invalid):integer(0,1,10000)

@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY')=='YES','Dedicated PostgreSQL test database not configured')
class DevelopmentPostgresTests(unittest.TestCase):
    def test_verified_records_isolation_archive_version(self):
        s=Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']);d=Development(s);a,b,r=['test-'+uuid4().hex for _ in range(3)]
        for x in (a,b,r):s.put_person('test-admin',x,dict(first='Test',last='Person',title='',unitId=None,start=None,type='review' if x==r else 'staff',active=True,version=None))
        ident=str(uuid4()); v=learning(started='2020-01-01',completed='2020-01-02',expires=None)
        d.put('test-admin',a,'learning',ident,v);self.assertEqual(d.snapshot(a)['minutes'],120);self.assertEqual(d.snapshot(b)['completed'],0);self.assertIsNone(d.snapshot(r));self.assertEqual(d.list(b,'learning')['items'],[])
        with self.assertRaises(Forbidden):d.list(r,'learning')
        with self.assertRaises(Missing):d.put('test-admin',b,'learning',ident,v)
        with self.assertRaises(Conflict):d.put('test-admin',a,'learning',ident,v)
        d.put('test-admin',a,'learning',ident,v|dict(version=1,active=False));self.assertEqual(d.snapshot(a)['completed'],0);self.assertEqual(d.list(a,'learning')['items'],[]);self.assertEqual(len(d.list(a,'learning',admin=True)['items']),1)
        d.put('test-admin',a,'skill',str(uuid4()),skill(assessed='2020-01-01',target=3));self.assertEqual(d.snapshot(a)['target_met'],1)
