import unittest
from aidexa_people.calendar_service import multi_targets
from aidexa_people.domain import Invalid
class MultiAudienceTests(unittest.TestCase):
    def test_deduplicate(self):
        self.assertEqual(multi_targets(dict(kind='event',audience_subjects=['a','a','b']))[0],['a','b'])
    def test_holiday_reject(self):
        with self.assertRaises(Invalid): multi_targets(dict(kind='religious_holiday',audience_subjects=['a']))
    def test_descendants_require_units(self):
        with self.assertRaises(Invalid): multi_targets(dict(kind='event',include_descendants=True))
    def test_legacy_conflict(self):
        with self.assertRaises(Invalid): multi_targets(dict(kind='event',audience_subject='a',audience_subjects=['b']))
    def test_limit(self):
        with self.assertRaises(Invalid): multi_targets(dict(kind='event',audience_subjects=['a']*201))
