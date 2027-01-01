"""KAR-063, KAR-064 (kullanıcı kararları, 01.01.2027): Doküman Yönetimi simgeleri kütüphanededir; kopuk oklu geri al simgesi kullanılmaz."""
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

    def test_geri_al_ok_ucu_yaya_bagli(self):
        self.assertFalse((ROOT / 'shared/design-system/icons/src/ik/undo.svg').exists())
        for d in ('portal', 'aidexa_people'):
            for p in (ROOT / d).rglob('*'):
                if p.suffix in ('.html', '.js'): self.assertNotIn('M3 7v6h6M3 13a9', p.read_text(encoding='utf-8'), p.name)


if __name__ == '__main__':
    unittest.main()
