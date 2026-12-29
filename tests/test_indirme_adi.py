"""İndirilen dosyanın adı: Türkçe harfli ad sunucuda hataya yol açmaz ve bozulmadan iner."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

from flask import Response
from aidexa_people.domain import indirme_adi

KOK = Path(__file__).resolve().parents[1] / 'aidexa_people'


class IndirmeAdi(unittest.TestCase):
    def baslik(self, ad): r = Response(b''); indirme_adi(r, ad); return r.headers['Content-Disposition']

    def test_turkce_harfler(self):
        for ad in ('Tutanağı.pdf', 'İşe giriş.pdf', 'Özgür.pdf', 'şube "A"; ğ.pdf', 'ı%20.pdf'):
            with self.subTest(ad):
                b = self.baslik(ad); b.encode('latin-1')  # sunucu başlığı bu kodlamayla yazar
                self.assertEqual(unquote(re.fullmatch(r"attachment; filename\*=UTF-8''([A-Za-z0-9._~%-]+)", b)[1]), ad)

    def test_duz_ad_degismez(self):
        self.assertEqual(self.baslik('a.pdf'), 'attachment; filename=a.pdf')
        self.assertEqual(self.baslik('a b.pdf'), 'attachment; filename="a b.pdf"')

    def test_satir_sonu_yeni_baslik_acamaz(self):
        self.assertNotIn('\n', self.baslik('ş\r\nX-A: 1.pdf'))
        with self.assertRaises(ValueError): self.baslik('a\r\nX-A: 1.pdf')

    def test_butun_indirme_uclari_ortak_islevi_kullanir(self):
        for f in KOK.rglob('*.py'):
            if f.name != 'domain.py': self.assertNotIn('Content-Disposition', f.read_text(encoding='utf-8'), f)


if __name__ == '__main__':
    unittest.main()
