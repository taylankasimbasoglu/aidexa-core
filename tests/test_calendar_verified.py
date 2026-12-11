import unittest
from datetime import date
from aidexa_people.calendar_verified import validate_bundle,bundle_rows,merge_holidays
from aidexa_people.domain import Invalid
class ReviewTests(unittest.TestCase):
    def setUp(self):
        # Synthetic fixture, not official holiday dates.
        self.d=dict(source='https://www.diyanet.gov.tr/test',reviewed=True,ramadan='2027-03-01',sacrifice='2027-05-10',version=None)
        s,a,b=validate_bundle(2027,self.d);self.bundle=dict(year=2027,source=s,ramadan=a,sacrifice=b)
    def test_lengths(self):
        rows=bundle_rows(self.bundle);self.assertEqual([((r['ends']-r['starts']).days+1,r['half_day']) for r in rows],[(1,True),(3,False),(1,True),(4,False)])
    def test_invalid(self):
        for changes in [dict(reviewed=False),dict(source='https://www.diyanet.gov.tr.evil.test/a'),dict(source='https://user@www.diyanet.gov.tr/a'),dict(sacrifice='2027-05-01'),dict(version=True),dict(ramadan='2026-03-01')]:
            with self.subTest(changes=changes),self.assertRaises(Invalid):validate_bundle(2027,dict(self.d,**changes))
    def test_merge(self):
        manual=[dict(starts=date(2027,3,1),ends=date(2027,3,2)),dict(starts=date(2028,2,1),ends=date(2028,2,2))]
        rows,years,conflicts=merge_holidays(date(2027,1,1),manual,[self.bundle]);self.assertEqual(len(rows),5);self.assertEqual(years,{2027});self.assertEqual(conflicts,[manual[0]]);self.assertIn(manual[1],rows)
    def test_cross_year(self):
        r=dict(starts=date(2027,12,31),ends=date(2028,1,1));rows,_,conflicts=merge_holidays(date(2027,1,1),[r],[self.bundle]);self.assertNotIn(r,rows);self.assertEqual(conflicts,[r])
    def test_past(self):
        rows,_,_=merge_holidays(date(2027,6,1),[],[self.bundle]);self.assertEqual(rows,[])

    def test_cross_year_bundle(self):
        source,a,b=validate_bundle(2030,dict(self.d,ramadan='2030-11-01',sacrifice='2031-01-10'))
        bundle=dict(year=2030,source=source,ramadan=a,sacrifice=b)
        rows,_,_=merge_holidays(date(2031,1,1),[],[bundle],date(2031,12,31))
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[-1]['ends'],date(2031,1,13))
    def test_next_year_eve(self):
        source,a,b=validate_bundle(2031,dict(self.d,ramadan='2031-01-01',sacrifice='2031-03-12'))
        rows,_,_=merge_holidays(date(2030,12,31),[],[dict(year=2031,source=source,ramadan=a,sacrifice=b)],date(2030,12,31))
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0]['half_day'])
