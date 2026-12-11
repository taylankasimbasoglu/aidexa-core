import unittest
from aidexa_people.calendar_source_worker import run, configuration

URL='https://vakithesaplama.diyanet.gov.tr/example'
class WorkerTests(unittest.TestCase):
    def test_disabled(self):
        self.assertEqual(run({},store_factory=lambda _: self.fail('DB accessed')),0)
    def test_invalid(self):
        for raw in ['[]','[{"url":"https://example.com/a","year":2027}]','[{"url":"'+URL+'","year":2030}]']:
            with self.assertRaises(ValueError): configuration(raw,2026)
    def test_collect_and_failure(self):
        env={'AIDEXA_CALENDAR_SOURCE_ENABLED':'YES','AIDEXA_PEOPLE_DSN':'unused','AIDEXA_CALENDAR_SOURCE_ENTRIES':'[{"url":"'+URL+'","year":2026},{"url":"'+URL+'","year":2027}]'}
        calls=[]
        def collect(store,url,year):
            calls.append(year)
            if year==2026: raise RuntimeError('secret')
            return 1
        self.assertEqual(run(env,collect,lambda _:None,2026),1)
        self.assertEqual(calls,[2026,2027])
