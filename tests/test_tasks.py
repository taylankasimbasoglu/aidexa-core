"""EXA-109: görev doğrulama kuralları ve sayfa adresi (veritabanı gerekmez)."""
import unittest
from datetime import date
from aidexa_people.domain import Invalid
from aidexa_people.tasks import ACTIONS, key, new_values
from tests.test_personel_paket1 import MISSING, make

NOW = date(2026, 12, 25)
def req(**kw): return dict(dict(to=None, title='Rapor hazırla', description='', due=None, priority='normal'), **kw)


class TaskRules(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(new_values(req(), NOW), (None, 'Rapor hazırla', '', None, 'normal'))
        self.assertEqual(new_values(req(to=key('u1'), title=' A ', description='bir\r\niki', due='2026-12-25', priority='urgent'), NOW), (key('u1'), 'A', 'bir\niki', NOW, 'urgent'))

    def test_invalid(self):
        for bad in (req(to='u1'), req(to=5), req(title=' '), req(title='x' * 161), req(title=None), req(description='x' * 1001), req(description='a\x00'), req(description=None),
                    req(due='2026-12-24'), req(due='yarın'), req(priority='low'), req(priority=['high']), req(extra=1)):
            with self.subTest(bad), self.assertRaises(Invalid): new_values(bad, NOW)

    def test_owner_rules(self):
        # Görevi yalnız sahibi ilerletir; yalnız veren listeden çıkarır.
        self.assertEqual({k: v[0] for k, v in ACTIONS.items()}, {'start': 'assignee', 'finish': 'assignee', 'reopen': 'assignee', 'cancel': 'creator'})


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class TaskPage(unittest.TestCase):
    def test_page_address(self):
        c = make(('portal-access',))
        r = c.get('/benim-sayfam?ekran=gorevler'); self.assertEqual(r.status_code, 200); self.assertIn('self-tasks.js', r.get_data(as_text=True)); r.close()
        r = c.get('/benim-sayfam'); self.assertNotIn('self-tasks.js', r.get_data(as_text=True)); r.close()
        with c.session_transaction() as s: s.clear()
        r = c.get('/benim-sayfam?ekran=gorevler'); self.assertEqual((r.status_code, r.location), (302, '/giris'))


if __name__ == '__main__': unittest.main()
