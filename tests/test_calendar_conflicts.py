import unittest
from datetime import date,timedelta
from aidexa_people.calendar_verified import reconcile_bundles
class ConflictTests(unittest.TestCase):
    def test_conflict_and_duplicate(self):
        a=dict(year=2027,source='legacy',ramadan=date(2027,3,1),sacrifice=date(2027,5,10))
        b=dict(a,source='new',ramadan=a['ramadan']+timedelta(days=1))
        self.assertEqual(reconcile_bundles([a],[b]),([a],[b]))
        self.assertEqual(reconcile_bundles([a],[dict(a,source='new')]),([a],[]))
    def test_distinct(self):
        a=dict(year=2027,source='legacy',ramadan=date(2027,1,1),sacrifice=date(2027,3,12))
        b=dict(a,source='new',ramadan=a['ramadan']+timedelta(days=354),sacrifice=a['sacrifice']+timedelta(days=354))
        self.assertEqual(reconcile_bundles([a],[b]),([a,b],[]))
