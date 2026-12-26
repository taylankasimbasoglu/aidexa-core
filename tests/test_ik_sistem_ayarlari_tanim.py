"""EXA-121: Sistem Ayarları ekranındaki varsayılan akış ve talep türü listeleri sunucudaki değerlerle aynıdır."""
import re
import unittest
from pathlib import Path

from aidexa_people import butce, ik_ayar

EKRAN = (Path(__file__).resolve().parents[1] / 'portal/insan_kaynaklari/ekranlar/SistemAyarlari.dc.html').read_text(encoding='utf-8')


class Varsayilan(unittest.TestCase):
    def test_butce_akisi(self):
        satir = re.search(r'^const AKIS = (.*)$', EKRAN, re.M).group(1)
        for kod, (_, adim), esik in zip(butce.AKIS_KOD, butce.AKIS, ('null', str(butce.ESIK))):
            self.assertIn("[%s], %s]" % (', '.join("'%s'" % a for a in adim), esik), satir[satir.index(kod + ':'):].split('] };')[0] + ']')

    def test_talep_turleri(self):
        for ad, grup in (('BELGE', 'belge'), ('DESTEK', 'destek'), ('ETKINLIK', 'etkinlik')):
            govde = re.search(r'const %s = (\[\[.*?\]\]);' % ad, EKRAN, re.S)
            self.assertIsNotNone(govde, ad)
            self.assertEqual(set(re.findall(r"\['([a-z_]+)'", govde.group(1))), set(ik_ayar.TALEP[grup]), ad)


if __name__ == '__main__':
    unittest.main()
