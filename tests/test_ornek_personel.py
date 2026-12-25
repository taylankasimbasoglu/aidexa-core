"""EXA-121: örnek personel dosyası sunucunun kendi doğrulamasından geçer (veritabanısız)."""
import unittest
from collections import Counter
from PIL import Image
from aidexa_people import ornek_personel as O
from aidexa_people import vehicle
from aidexa_people.domain import day, family, today
from aidexa_people.personnel import FIELDS, check_photo, clean_detail


class OrnekPersonel(unittest.TestCase):
    def setUp(self): self.l = O.kisiler()

    def test_records_pass_server_validation(self):
        self.assertEqual(len(self.l), 160); self.assertEqual(len({k['id'] for k in self.l}), 160); self.assertEqual(len({k['resim'] for k in self.l}), 160)
        for k in self.l:
            with self.subTest(k['id']):
                self.assertTrue(k['id'].startswith(O.ONEK)); d = clean_detail({**k['detay']}); self.assertEqual(set(k['detay']), set(FIELDS))
                self.assertGreaterEqual(day(k['giris']).year - d['birth_date'].year, 18); self.assertLessEqual(day(k['giris']), today())
                self.assertGreaterEqual(len(d['emergency_contacts']), 2); self.assertTrue(k['detay']['work_email'].endswith('.example'))
                for ad, yakin, tur, tarih in k['aile']: family(dict(name=ad, kind=yakin, event=tur, date=tarih))

    def test_src_only_where_title_needs_it(self):
        u = Counter(k['unvan'] for k in self.l if k['src'])
        self.assertEqual(set(u), {'Lojistik ve Dağıtım Personeli', 'Lojistik ve Dağıtım Uzmanı', 'Lojistik ve Dağıtım Uzman Yardımcısı', 'Arama Kurtarma Uzmanı'})
        self.assertFalse([k['id'] for k in self.l if k['unvan'] in u and not k['src']])
        vehicle.clean(O.arac_belgesi(next(k for k in self.l if k['src']), today()))

    def test_pictures(self):
        t = Image.open(O.resim_dosyasi()); self.addCleanup(t.close)
        for n in (0, max(k['resim'] for k in self.l)): self.assertGreater(len(check_photo(O.resim(t, n))), 5000)

    def test_place_code_and_unit_fallback(self):
        b = {'a': dict(id='a', code='YK', parent_id=None), 'b': dict(id='b', code='SBK', parent_id='a'), 'c': dict(id='c', code='0006', parent_id='b'), 'd': dict(id='d', code='0006-YH', parent_id='c')}
        self.assertEqual([O.yer_kodu(b[x], b) for x in 'abcd'], ['0034', '0006', '0006', '0006'])
        k = {u['code']: u for u in b.values()}; self.assertEqual((O.birim_bul('0006-YH', k)['id'], O.birim_bul('0006-XX', k)['id'], O.birim_bul('9999', k)), ('d', 'c', None))


if __name__ == '__main__': unittest.main()
