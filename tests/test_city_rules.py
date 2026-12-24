import unittest,tempfile,json
from pathlib import Path
from datetime import datetime,timezone,timedelta
from aidexa_people.city_rules import lookup_ip,select_city,choose_images,tags,fresh
from aidexa_people.domain import Invalid,prefs
class CityRulesTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,10,12,tzinfo=timezone.utc)
        self.w=dict(code=61,is_day=True,fetched_at=self.now,observed_at=self.now)
        self.rows=[dict(slot=1,light='any',condition='any'),dict(slot=2,light='day',condition='rain'),dict(slot=3,light='night',condition='any'),dict(slot=4,light='day',condition='snow')]
    def test_matching_and_order(self):
        self.assertEqual([r['slot'] for r in choose_images(self.rows,self.w,self.now)],[1,2])
        self.assertEqual([r['slot'] for r in choose_images(self.rows,dict(self.w,is_day=False),self.now)],[1,3])
    def test_hourly_data_is_fresh(self):
        self.assertTrue(fresh(dict(self.w,fetched_at=self.now-timedelta(minutes=65),observed_at=self.now-timedelta(minutes=80)),self.now))
    def test_unknown_and_stale(self):
        for w in (None,dict(self.w,fetched_at=self.now-timedelta(minutes=76)),dict(self.w,observed_at=self.now+timedelta(hours=1))):
            self.assertFalse(fresh(w,self.now));self.assertEqual(choose_images(self.rows,w,self.now),self.rows[:1])
    def test_tags(self):
        self.assertEqual(tags({}),('any','any'))
        for x in ({'light':'bad'},{'condition':False},{'light':[]}):
            with self.assertRaises(Invalid):tags(x)
    def test_opt_in_and_fallback(self):
        cities=[{'code':'ankara','name':'Ankara'},{'code':'antalya','name':'Antalya'}]
        for p,code,expected in [({'cityName':'Antalya'},'ankara',(cities[1],'manual')),({'cityMode':'auto','cityName':'Antalya'},'ankara',(cities[0],'unit')),({'cityMode':'auto','cityName':'Antalya'},'unknown',(cities[1],'manual-fallback')),({'cityMode':'auto'},None,(None,'manual-fallback'))]:self.assertEqual(select_city(cities,p,code),expected)
        self.assertEqual(prefs({'cityMode':'auto'})['cityMode'],'auto')
        with self.assertRaises(Invalid):prefs({'cityMode':'precise'})
    def test_offline_ip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'map.json';p.write_text(json.dumps([{'network':'8.8.0.0/16','city':'ankara'},{'network':'8.8.8.0/24','city':'antalya'}]))
            self.assertEqual(lookup_ip('8.8.8.8',str(p)),'antalya');self.assertEqual(lookup_ip('8.8.1.1',str(p)),'ankara')
            for ip in ('127.0.0.1','10.0.0.1','192.168.0.1','1.1.1.1','bad',None,'224.0.0.1'):self.assertIsNone(lookup_ip(ip,str(p)))
            p.write_text('invalid');self.assertIsNone(lookup_ip('8.8.8.8',str(p)))
