import unittest
from aidexa_people.calendar_source import extract,check_url
URL='https://vakithesaplama.diyanet.gov.tr/test'
# Synthetic dates, not official source data.
HTML='<table><tr><td>Ramazan Bayramı 1. Günü</td><td>1 Mart 2027</td></tr><tr><td>Kurban Bayramı 1. Günü</td><td>10.05.2027</td></tr></table>'
class SourceTests(unittest.TestCase):
    def test_candidate(self):
        r=extract(HTML,URL,2027); self.assertFalse(r['reviewed']); self.assertEqual(r['candidates'][0]['sacrifice'],'2027-05-10')
    def test_missing(self):
        with self.assertRaises(ValueError): extract('<table></table>',URL,2027)
    def test_host(self):
        for u in ['http://diyanet.gov.tr/a','https://diyanet.gov.tr.evil/a','https://x@diyanet.gov.tr/a']:
            with self.assertRaises(ValueError): check_url(u)
    def test_ambiguous(self):
        with self.assertRaises(ValueError): extract(HTML.replace('10.05.2027','10.05.2027 11.05.2027'),URL,2027)
