"""TES-K15 (kullanıcı kararı, 01.01.2027): Bina ve Tesis parça simgeleri renkli takımdadır."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/design-system/icons'))
import renkli_simgeler as R  # noqa: E402


class BinaTesisSimgeleri(unittest.TestCase):
    def test_renkli_simgeler(self):
        s = {k for k in R.load() if k.startswith('tesis-')}
        self.assertEqual(len(s), 22)
        katalog = (ROOT / R.CATALOG).read_text(encoding='utf-8')
        for k in s: self.assertIn('<code>' + k + '</code>', katalog)


if __name__ == '__main__':
    unittest.main()
