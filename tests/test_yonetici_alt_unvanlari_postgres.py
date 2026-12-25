"""EXA-121: yönetici unvanı olan her alanda Uzmanı, Uzman Yardımcısı ve Personeli unvanları vardır (CI PostgreSQL)."""
import os, unittest
from aidexa_people.db import Store
from aidexa_people.titles import Titles

EKLER = ('Uzmanı', 'Uzman Yardımcısı', 'Personeli')
# Alanı başka adla geçen, iki alanı birleştiren ya da alan bildirmeyen yönetici unvanları.
BASKA_AD = {'Yetim Birimi': ('Yetim İlişkileri',), 'Mali İşler ve Finans': ('Muhasebe ve Finans',), 'İnsan Kaynakları ve İdari İşler': ('İnsan Kaynakları', 'İdari İşler'),
            'Uluslararası Faaliyetler / İlişkiler': ('Uluslararası Faaliyetler', 'Uluslararası İlişkiler'), 'Uluslararası İlişkiler Operasyon': ('Uluslararası İlişkiler',)}
GENEL = {'Genel', 'Şube', 'Merkez', 'İşletme'}


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class YoneticiAltUnvanlari(unittest.TestCase):
    def test_every_manager_field_has_three_titles(self):
        t = Titles(Store(os.environ['AIDEXA_PEOPLE_TEST_DSN'])).catalog()['items']; ad = {x['name']: x['group_name'] for x in t}; eksik = []
        for u in ad:
            alan = next((u[:-len(e)] for e in (' Yöneticisi', ' Müdürü') if u.endswith(e)), None)
            if alan and alan not in GENEL: eksik += [a + ' ' + e for a in BASKA_AD.get(alan, (alan,)) for e in EKLER if a + ' ' + e not in ad]
        self.assertEqual(eksik, []); self.assertEqual((ad['İdari İşler Uzmanı'], ad['İdari İşler Uzman Yardımcısı'], ad['İdari İşler Personeli']), ('Uzman Kadrosu', 'Uzman Kadrosu', 'Destek ve Operasyon'))
        self.assertEqual(ad['Arama Kurtarma Personeli'], 'Saha')  # var olan unvanın grubu değişmez

    def test_titles_are_in_unit_positions(self):
        with Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']).tx() as c:
            r = c.execute("SELECT t.name,ut.sort_order FROM aidexa_people.unit_titles ut JOIN aidexa_people.units u ON u.id=ut.unit_id JOIN aidexa_people.titles t ON t.id=ut.title_id WHERE u.code='IDM' ORDER BY ut.sort_order").fetchall()
        l = [x['name'] for x in r]; self.assertEqual(l[0], 'İdari İşler Yöneticisi'); self.assertEqual(len({x['sort_order'] for x in r}), len(r))
        for x in ('İdari İşler Uzmanı', 'İdari İşler Uzman Yardımcısı', 'İdari İşler Personeli', 'Satın Alma Personeli'): self.assertIn(x, l)


if __name__ == '__main__': unittest.main()
