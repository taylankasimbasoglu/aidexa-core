"""EXA-112: araç yetkisi doğrulama kuralları (veritabanı gerekmez)."""
import unittest
from aidexa_people.domain import Invalid
from aidexa_people.vehicle import clean

def d(**kw): return dict(dict(version=None, license=None, src=[], psycho=None, required=dict(license=True, src=True, psycho=True), manual=None), **kw)
B = {'class': 'B', 'issued': '2015-05-01'}; S = {'class': 'SRC2', 'issued': '2020-01-01', 'until': '2030-01-01'}


class VehicleRules(unittest.TestCase):
    def test_valid(self):
        v = clean(d(version=2, license=dict(until='2030-01-01', classes=[B]), src=[S], psycho=dict(date='2025-01-01', until='2030-01-01', suitable=False), manual=dict(status='pasif', reason='Neden')))
        self.assertEqual((v[0], v[1][1][0][0], v[2][0][0], v[3][2], v[5]), (2, 'B', 'SRC2', 'uygun_degil', ('pasif', 'Neden')))

    def test_invalid(self):
        for bad in (dict(license=dict(until='2030-01-01', classes=[])), dict(license=dict(until=None, classes=[B])), dict(license=dict(until='2030-01-01', classes=[B, B])), dict(license=dict(until='2030-01-01', classes=[{'class': 'X', 'issued': '2015-05-01'}])),
                    dict(license=dict(until='2030-01-01', classes=[{'class': 'B', 'issued': '2999-01-01'}])), dict(license=dict(until='2030-01-01', classes=[B], number='1')), dict(src=[dict(S, until='2019-01-01')]), dict(src=None),
                    dict(psycho=dict(date='2025-01-01', until='2024-01-01', suitable=True)), dict(psycho=dict(date='2025-01-01', until='2030-01-01', suitable='evet')), dict(manual=dict(status='aktif', reason='')), dict(manual=dict(status='suresi_yaklasiyor', reason='x')), dict(required=dict(license=1, src=True, psycho=True))):
            with self.subTest(bad), self.assertRaises(Invalid): clean(d(**bad))


if __name__ == '__main__': unittest.main()
