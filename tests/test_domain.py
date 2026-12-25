import unittest
from datetime import date,datetime,timedelta
from decimal import Decimal
from aidexa_people.domain import *
from aidexa_people.api import jsonable
from uuid import UUID
class DomainTests(unittest.TestCase):
    def test_amount(self): self.assertEqual(amount('12.50'),Decimal('12.50'))
    def test_bad_amounts(self):
        for x in (True,-1,'NaN','Infinity','1.234',100000,None):
            with self.subTest(x=x),self.assertRaises(Invalid): amount(x)
    def test_family_valid(self):
        self.assertEqual(family(dict(name='Deniz',kind='child',event='birth',date='2016-02-29')),('Deniz','child','birth',2016,2,29))
        self.assertEqual(family(dict(name='Deniz',kind='spouse',event='marriage',date=today().isoformat()))[1:3],('spouse','marriage'))
    def test_family_bad(self):
        for t in ('2015-02-30','2015-04-31','2015-13-01','1899-12-31',(today()+timedelta(days=1)).isoformat(),'11.12.2016','',None,True):
            with self.subTest(t=t),self.assertRaises(Invalid): family(dict(name='D',kind='child',event='birth',date=t))
        for k,e in (('marriage','marriage'),('kuzen','birth'),('child','nisan'),(None,'birth'),('child',None)):
            with self.subTest(k=k,e=e),self.assertRaises(Invalid): family(dict(name='D',kind=k,event=e,date='2016-01-01'))
        with self.assertRaises(Invalid): family(dict(name='D',kind='child',month=1,day=1))
    def test_family_label(self):
        self.assertEqual([family_label(k,e) for k,e in (('child','birth'),('spouse','marriage'),('other','death'),('marriage','marriage'),('other','other'))],['Çocuğumun doğum günü','Evlilik yıl dönümü','Vefat günü','Evlilik yıl dönümü','Özel gün'])
    def test_no_extra_family_data(self):
        with self.assertRaises(Invalid): family(dict(name='D',kind='child',event='birth',date='2016-01-01',identity='not permitted'))
    def test_leap(self): self.assertEqual(next_day(2,29,date(2027,2,1)),date(2027,2,28))
    def test_next_year(self): self.assertEqual(next_day(1,1,date(2026,12,10)),date(2027,1,1))
    def test_today(self): self.assertEqual(next_day(12,10,date(2026,12,10)),date(2026,12,10))
    def test_tenure(self):
        t=tenure(date(2020,3,1),datetime(2026,12,10,17,12,tzinfo=TZ)); self.assertEqual(t['values'],[6,9,9,17,12]);self.assertEqual([b['years'] for b in t['badges'] if b['earned']],[1,3,5]);self.assertEqual(t['remainingDays'],81)
    def test_tenure_month_end(self): self.assertEqual(tenure(date(2026,1,31),datetime(2026,2,28,0,0,tzinfo=TZ))['values'],[0,1,0,0,0])
    def test_no_fake_tenure(self): self.assertIsNone(tenure(None))
    def test_pref(self): self.assertEqual(prefs({'family':False,'cityName':'Antalya','celebrationDays':3}),{'family':False,'cityName':'Antalya','celebrationDays':3})
    def test_invalid_prefs(self):
        for d in ({'role':'admin'},{'family':'false'},{'celebrationDays':31}):
            with self.subTest(d=d),self.assertRaises(Invalid): prefs(d)
    def test_admin_mfa(self):
        claims=dict(active=True,sub='abc',acr='mfa',auth_time=1000);roles={'portal-admin','portal-access'}
        self.assertTrue(admin_allowed(roles,claims,'mfa','abc',1100));self.assertTrue(admin_allowed(roles,claims,'mfa','abc',8200))
        for r,c,a,s,t in [(roles,claims,'mfa','other',1100),(roles,claims,'mfa','abc',8201),({'portal-access'},claims,'mfa','abc',1100),(roles,claims,'','abc',1100),(roles,dict(claims,active=False),'mfa','abc',1100)]:self.assertFalse(admin_allowed(r,c,a,s,t))
    def test_identity(self):
        for v in ('x/y','x\n',None,'a'*129):
            with self.assertRaises(Invalid): subject(v)
    def test_version(self):
        for v in (True,0,-1,'2'):
            with self.assertRaises(Invalid): version(v)
    def test_json(self): self.assertEqual(jsonable({'date':date(2026,12,10),'u':UUID(int=0)}),{'date':'2026-12-10','u':'00000000-0000-0000-0000-000000000000'})
if __name__=='__main__': unittest.main()
