"""EXA-104: belge talebi doğrulama kuralları (veritabanı gerekmez)."""
import unittest
from datetime import date
from aidexa_people.document_requests import new_values
from aidexa_people.domain import Invalid

NOW = date(2026, 12, 24)
def req(**kw): return dict(dict(kind='employment', period=None, institution=None, reason='Vize başvurusu için'), **kw)


class DocumentRequestRules(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(new_values(req(), NOW), ('employment', None, '', 'Vize başvurusu için'))
        self.assertEqual(new_values(req(kind='payslip', period='2026-11'), NOW)[1], '2026-11')
        self.assertEqual(new_values(req(kind='salary', institution=' Banka '), NOW)[2], 'Banka')

    def test_invalid(self):
        for bad in (req(kind='tc'), req(kind=['employment']), req(reason='kısa'), req(reason='x' * 201), req(period='2026-11'), req(institution='Banka'),
                    req(kind='payslip'), req(kind='payslip', period='2026-12'), req(kind='payslip', period='2026-13'), req(kind='payslip', period='1990-01'),
                    req(kind='salary'), req(kind='salary', institution='ab'), req(extra=1)):
            with self.subTest(bad), self.assertRaises(Invalid): new_values(bad, NOW)


if __name__ == '__main__': unittest.main()
