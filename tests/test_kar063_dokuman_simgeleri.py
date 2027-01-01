"""KAR-063 (kullanıcı kararı, 01.01.2027): Doküman Yönetimi simgeleri kütüphanede ve katalogdadır."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/design-system/icons'))
import renkli_simgeler as R  # noqa: E402


class DokumanSimgeleri(unittest.TestCase):
    def test_renkli_simgeler(self):
        s = {k for k in R.load() if k.startswith('dokuman-')}
        self.assertEqual(len(s), 20)
        katalog = (ROOT / 'aidexa_people/static/design-catalog.html').read_text(encoding='utf-8')
        for k in s: self.assertIn('<code>' + k + '</code>', katalog)

    def test_kilidi_ac(self):
        for p in ('portal/portal.js', 'aidexa_people/static/aidx-icons.js'):
            self.assertIn("'lock-open':", (ROOT / p).read_text(encoding='utf-8'), p)


if __name__ == '__main__':
    unittest.main()
