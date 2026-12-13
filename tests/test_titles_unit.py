"""A-32: Turkce ad anahtari ve Turkce alfabetik siralama (veritabani gerektirmez)."""
import unittest
from aidexa_people.titles import title_key, tr_sorted, tr_sort_key

class TitleKeys(unittest.TestCase):
    def test_key_is_turkish_case_and_space_insensitive(self):
        self.assertEqual(title_key('  MÜDÜR  YARDIMCISI '), title_key('müdür yardımcısı'))
        self.assertEqual(title_key('IŞIK Uzmanı'), 'ışık uzmanı'); self.assertEqual(title_key('İPEK'), 'ipek')
        self.assertNotEqual(title_key('ILIK'), title_key('ilik'))  # Turkce: I -> ı, i ayri harf
        self.assertNotEqual(title_key('Muhasebe Elemani'), title_key('Muhasebe Elemanı'))

    def test_turkish_alphabetical_order(self):
        names = ['Zeynep', 'Çağla', 'Ali', 'Işıl', 'İpek', 'Ömer', 'Şule', 'Ayşe', 'Gül', 'Ğ', 'Hakan', 'Ulaş', 'Üzeyir', 'Sema', 'Şoför']
        self.assertEqual(tr_sorted(names), ['Ali', 'Ayşe', 'Çağla', 'Gül', 'Ğ', 'Hakan', 'Işıl', 'İpek', 'Ömer', 'Sema', 'Şoför', 'Şule', 'Ulaş', 'Üzeyir', 'Zeynep'])
        self.assertEqual(tr_sorted(['Şule', 'Sema', 'Zeynep', 'Çağla', 'Ali', 'Işıl', 'İpek', 'Ömer', 'Ayşe', 'Ulaş', 'Üzeyir']),
                         ['Ali', 'Ayşe', 'Çağla', 'Işıl', 'İpek', 'Ömer', 'Sema', 'Şule', 'Ulaş', 'Üzeyir', 'Zeynep'])
        self.assertEqual(tr_sorted(['Şoför', 'Sekreter', 'Stajyer', 'Saha Görevlisi', 'Eleman', 'Çocuk']), ['Çocuk', 'Eleman', 'Saha Görevlisi', 'Sekreter', 'Stajyer', 'Şoför'])
        self.assertEqual(tr_sorted(['Müdür', 'Müdür Yardımcısı', 'Mühendis']), ['Müdür', 'Müdür Yardımcısı', 'Mühendis'])

    def test_prefix_before_longer(self):
        self.assertEqual(tr_sorted(['Müdür Yardımcısı', 'Müdür']), ['Müdür', 'Müdür Yardımcısı'])
        self.assertLess(tr_sort_key('Uzman'), tr_sort_key('Uzman Yardımcısı'))
        self.assertLess(tr_sort_key('Ula'), tr_sort_key('Ulaş'))

if __name__ == '__main__': unittest.main()
