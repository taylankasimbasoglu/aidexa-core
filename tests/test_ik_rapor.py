"""EXA-121: Raporlar ve vardiya bağlantısı: veritabanısız hesaplar."""
import unittest
from datetime import date, datetime, timedelta
from aidexa_people.domain import TZ, Invalid
from aidexa_people.ik_ayar import gorunur
from aidexa_people.ik_rapor import aralik, donem, mesai_satiri, son_zaman, yildonumu
from aidexa_people.vardiya import planci, satir

M = {'name': 'Tam gün', 'days': 6, 'tolerance': 10}
V = lambda ad='Gündüz', a='09:00', b='18:00', mola=60: {'name': ad, 'start': a, 'end': b, 'rest': mola}  # noqa: E731


class Vardiya(unittest.TestCase):
    def test_en_yakin_birim_ve_en_yeni_baslangic(self):
        p = planci([satir('ust', '2026-01-01', V('Üst'), M), satir('alt', '2026-06-01', V('Alt'), M), satir('alt', '2026-09-01', V('Yeni'), M)], {'kok': None, 'ust': 'kok', 'alt': 'ust'})
        ad = lambda b, *t: (p(b, date(*t)) or {}).get('ad')
        self.assertEqual([ad('alt', 2026, 5, 31), ad('alt', 2026, 8, 31), ad('alt', 2026, 9, 1), ad('ust', 2026, 9, 1), ad('kok', 2026, 9, 1), ad(None, 2026, 9, 1), ad('yok', 2026, 9, 1), ad('alt', 2025, 1, 1)], ['Üst', 'Alt', 'Yeni', 'Üst', None, None, None, None])
        self.assertIsNone(planci([], {'a': 'a'})('a', date(2026, 1, 1)))
        self.assertIsNone(planci([satir('b', '2026-01-01', V(), M)], {'a': 'c', 'c': 'a'})('a', date(2026, 2, 1)))  # döngü

    def test_mesai_satiri(self):
        r = lambda c, o, g=date(2026, 12, 16): mesai_satiri({'subject': 'a', 'day': g, 'in': c, 'out': o, 'source': 'manual'}, satir('b', '2026-01-01', V(), M), {date(2026, 12, 17)})  # noqa: E731
        s = lambda x: (x['net'], x['late'], x['extra'])  # noqa: E731
        self.assertEqual(s(r('09:05', '18:00')), (475, 0, 0)); self.assertEqual(s(r('09:20', '19:30')), (550, 20, 90)); self.assertEqual(s(r('09:20', None)), (None, 20, None))
        self.assertEqual(s(r('10:00', '14:00', date(2026, 12, 17))), (180, 0, 180)); self.assertEqual(s(r(None, '18:00')), (None, None, None))
        self.assertEqual(s(mesai_satiri({'subject': 'a', 'day': date(2026, 12, 16), 'in': '22:00', 'out': '06:00', 'source': 'manual'}, None, set())), (480, None, None))


class Zaman(unittest.TestCase):
    def test_son_zaman(self):
        an = datetime(2026, 12, 16, 14, 0, tzinfo=TZ); z = lambda **k: son_zaman(dict(time='09:00', **k), an)  # noqa: E731
        self.assertEqual(z(type='gunluk').date(), date(2026, 12, 16)); self.assertEqual(son_zaman(dict(type='gunluk', time='15:00'), an).date(), date(2026, 12, 15))
        self.assertEqual(z(type='haftalik', weekday=0).date(), date(2026, 12, 13)); self.assertEqual(z(type='haftalik', weekday=3).date(), date(2026, 12, 16))
        self.assertEqual(z(type='aylik', monthday='son').date(), date(2026, 11, 30)); self.assertEqual(z(type='aylik', monthday=16).date(), date(2026, 12, 16)); self.assertEqual(z(type='aylik', monthday=28).date(), date(2026, 11, 28))

    def test_donem_ve_yildonumu(self):
        t = date(2026, 3, 1)
        self.assertEqual([donem(k, t) for k in ('bu_ay', 'gecen_ay', 'son_30', 'yil')], [(t, t), (date(2026, 2, 1), date(2026, 2, 28)), (t - timedelta(days=29), t), (date(2026, 1, 1), t)])
        self.assertEqual(yildonumu(date(2024, 2, 29), date(2026, 2, 20)), (date(2026, 2, 28), 2)); self.assertEqual(yildonumu(date(2020, 1, 5), date(2026, 12, 20)), (date(2027, 1, 5), 7))
        for a, b in (('2026-02-01', '2026-01-01'), ('2024-01-01', '2026-01-01'), (None, '2026-01-01'), ('1999-01-01', '1999-01-02')):
            with self.assertRaises(Invalid): aralik(a, b)

    def test_gorunurluk(self):
        T = lambda i, y, k, s='a': {'id': i, 'kind': 'report_template', 'active': True, 'data': {'access': y, 'owner': s, 'source': k}}  # noqa: E731
        L = [T(1, 'self', 'izin'), T(2, 'hr', 'izin'), T(3, 'timekeeper', 'puantaj'), {'id': 4, 'kind': 'timekeeper', 'active': True, 'data': {'subject': 'p'}}, {'id': 5, 'kind': 'timekeeper', 'active': False, 'data': {'subject': 'b'}}]
        j = {'items': L, 'log': [{'kind': 'report_template', 'old': L[0]['data'], 'new': None}, {'kind': 'shift', 'old': None, 'new': {}}]}
        self.assertEqual([[r['id'] for r in gorunur(j, k)['items']] for k in 'abp'], [[1, 2, 4, 5], [2, 4, 5], [2, 3, 4, 5]]); self.assertEqual([len(gorunur(j, k)['log']) for k in 'ab'], [2, 1])


if __name__ == '__main__': unittest.main()
