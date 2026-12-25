import unittest
from datetime import date
from aidexa_people.celebrations import celebrations
class CelebrationsTest(unittest.TestCase):
    def setUp(self):
        self.p={'type':'staff','start':'2020-12-10'}
        self.f=[{'id':'a','kindCode':'child','event':'birth','month':12,'day':10,'name':'Örnek'}]
    def test_today_both(self):
        r=celebrations(self.p,self.f,{},date(2026,12,10));self.assertEqual(len(r),2);self.assertTrue(all(x['age']==0 for x in r));self.assertTrue(any('6 yılı' in x['text'] for x in r))
    def test_retention(self):
        self.assertEqual(len(celebrations(self.p,self.f,{},date(2026,12,13))),2);self.assertEqual(celebrations(self.p,self.f,{},date(2026,12,14)),[])
    def test_events(self):
        for e,n in (('death',0),('marriage',1),('other',1)):
            self.f[0].update(kindCode='spouse',event=e);r=celebrations({'type':'staff','start':None},self.f,{},date(2026,12,10));self.assertEqual(len(r),n,e)
    def test_optout(self): self.assertEqual(celebrations(self.p,self.f,{'celebrate':False},date(2026,12,10)),[])
    def test_review(self): self.assertEqual(celebrations({'type':'review'},self.f,{},date(2026,12,10)),[])
    def test_first_day_not_anniversary(self): self.assertEqual(celebrations(self.p,[],{},date(2020,12,10)),[])
    def test_year_boundary(self):
        self.f[0].update(month=12,day=31);self.assertEqual(celebrations(self.p,self.f,{},date(2027,1,1))[0]['age'],1)
    def test_leap(self):
        self.f[0].update(month=2,day=29);self.assertEqual(celebrations(self.p,self.f,{},date(2027,2,28))[0]['age'],0)
