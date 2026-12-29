"""EXA-109: rapor hesabı; süre ve oranlar yalnız görev geçmişinden (veritabanı gerekmez)."""
import unittest
from datetime import date, datetime, timedelta
from aidexa_people.domain import TZ, Invalid
from aidexa_people.gorevler import rapor as R

t = lambda gun, saat=9: datetime(2026, 12, gun, saat, tzinfo=TZ); B, S = date(2026, 12, 1), date(2026, 12, 31)
def g(**k): return {'id': 1, 'title': 'x', 'birim': None, 'modul': 'm', 'assignee': 'a', 'atayan': 'b', 'status': 'new', 'priority': 'normal', 'due': date(2026, 12, 10), 'arsiv': False, 'kaynak': None, 'kabul': '', 'amir_onay': '', 'created_at': t(1), **k}
def olay(ad, at, **d): return {'gorev': 1, 'olay': ad, 'degisen': d, 'at': at}
ACILIS = olay('olusturuldu', t(2), assignee=[None, 'a'], due=[None, '2026-12-10'])


class Rapor(unittest.TestCase):
    def test_bitis_gecmisten(self):
        gec = [ACILIS, olay('durum', t(4), status=['new', 'done']), olay('durum', t(5), status=['done', 'doing']), olay('durum', t(8), status=['doing', 'done']), olay('cop', t(9), status=['done', 'cancelled']), olay('geri_al', t(20), status=['cancelled', 'done'])]
        self.assertEqual(R.izle(g(status='done'), gec), (t(2), t(8), []))  # son bitiş; çöpten dönüş bitişi değiştirmez
        self.assertIsNone(R.izle(g(status='doing'), gec[:3])[1]); self.assertEqual(R.izle(g(), []), (t(1), None, []))
        l = R.hazirla([g(status='done')], gec, date(2026, 12, 28)); self.assertEqual((l[0]['sure'], l[0]['zamaninda'], l[0]['gecikme']), (6, True, 0))
        self.assertEqual(R.olc(l, B, S), {'acilan': 1, 'tamam': 1, 'zamaninda': 100, 'sure': 6}); self.assertEqual(R.olc(l, date(2026, 11, 1), date(2026, 11, 30)), {'acilan': 0, 'tamam': 0, 'zamaninda': None, 'sure': None})
        gece = R.hazirla([g(status='done')], [ACILIS, olay('durum', datetime(2026, 12, 11, 0, 30, tzinfo=TZ), status=['new', 'done'])], S)[0]; self.assertEqual((gece['bitti'], gece['zamaninda']), (date(2026, 12, 11), False))  # gün İstanbul saatine göre

    def test_onay_sureleri(self):
        # Kabul açılıştan beri bekliyor; görev beklerken başkasına verilince süre baştan başlar
        self.assertEqual(R.izle(g(kabul='bekliyor'), [ACILIS])[2], [{'adim': 'kabul', 'bas': t(2), 'bit': None, 'sonuc': None}])
        l = [ACILIS, olay('ata', t(3), assignee=['x', 'a']), olay('kabul', t(3, 15), kabul=['bekliyor', 'kabul']), olay('durum', t(4), status=['new', 'review']), olay('geri_gonder', t(5), status=['review', 'doing']), olay('durum', t(6), status=['doing', 'review']), olay('onayla', t(6, 12), status=['review', 'done'])]
        self.assertEqual([(a['adim'], a['bas'], a['bit'], a['sonuc']) for a in R.izle(g(status='done', kabul='kabul'), l)[2]], [('kabul', t(3), t(3, 15), 'olumlu'), ('tamamlama', t(4), t(5), 'red'), ('tamamlama', t(6), t(6, 12), 'olumlu')])
        # Kabul geri çevrilince düşen amir onayı sonuçlanmış sayılmaz; aynı birime yeniden verme de
        self.assertEqual([(a['adim'], a['bas'], a['sonuc']) for a in R.izle(g(), [ACILIS, olay('kabul_ret', t(4), assignee=['x', 'a'], kabul=['bekliyor', ''], amir_onay=['bekliyor', ''])])[2]], [('kabul', t(2), 'red')])
        self.assertEqual(R.izle(g(), [ACILIS, olay('ata', t(4), assignee=['x', 'a'], kabul=['bekliyor', ''])])[2], [])
        bek, biten = R.onaylar(R.hazirla([g(status='done', kabul='kabul')], l, S), B, S, t(28)); self.assertEqual((bek, biten), ([], [{'adim': 'kabul', 'sayi': 1, 'red': 0, 'ort': 6.0, 'enuzun': 6.0}, {'adim': 'tamamlama', 'sayi': 2, 'red': 1, 'ort': 13.5, 'enuzun': 24.0}]))

    def test_donem(self):
        self.assertEqual(R.onceki(B, S), (date(2026, 10, 31), date(2026, 11, 30))); self.assertEqual(R.aralik(S, B), (B, S))
        with self.assertRaises(Invalid): R.aralik(date(2020, 1, 1), S)
        l = R.hazirla([g(due=date(2026, 9, 1)), g(id=2, arsiv=True, due=date(2026, 9, 1)), g(id=3, due=date(2027, 1, 5))], [], S)
        self.assertEqual([x['gecikme'] > 0 for x in l], [True, False, False]); self.assertEqual(R.moduller(l, B, S), [{'birim': None, 'modul': 'm', 'gorev': 1, 'biten': 0, 'geciken': 1, 'p': 0}])
        self.assertEqual(R.kisiler(l, B, S, ['a', 'z']), [{'kim': 'a', 'atanan': 1, 'biten': 0, 'acik': 1, 'geciken': 1, 'zamaninda': None}, {'kim': 'z', 'atanan': 0, 'biten': 0, 'acik': 0, 'geciken': 0, 'zamaninda': None}])
        h = R.haftalar(l, S - timedelta(days=300), S); self.assertEqual((len(h), h[-1]['bas']), (R.HAFTA_SINIR, date(2026, 12, 28))); self.assertEqual(sum(x['acilan'] for x in R.haftalar(l, B, S)), 3)
