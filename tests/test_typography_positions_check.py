"""KAR-020 konum tablosu: üretici betik --check ile kaynak, JSON ve docs tablosu uyumlu olmalı; veritabanı gerekmez."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'shared/design-system/typography_positions.py'


class TypographyPositionsCheckTest(unittest.TestCase):
    def test_generated_table_matches_source_and_json(self):
        result = subprocess.run([sys.executable, str(SCRIPT), '--check'],
                                cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('JSON ile birebir', result.stdout)


if __name__ == '__main__':
    unittest.main()
