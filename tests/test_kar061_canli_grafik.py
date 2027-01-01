"""KAR-061 (kullanıcı kararı, 01.01.2027): canlı grafik renkleri ve arşiv simgeleri kütüphanededir; katalog, ui-kit ve referans aynıdır."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/design-system/icons'))
import renkli_simgeler as R  # noqa: E402

RENK = json.loads((ROOT / 'shared/design-system/central-tokens.json').read_text(encoding='utf-8'))['decisions']['KAR-061']['tokens']
oku = lambda p: (ROOT / 'aidexa_people/static' / p).read_text(encoding='utf-8')
SIRA = ('1', '2', '3', '4', '5', '6', '7', 'diger')


class CanliGrafik(unittest.TestCase):
    def test_renkler_her_yerde_ayni(self):
        beklenen = {k: RENK[k] for k in SIRA}
        self.assertEqual(dict(re.findall(r'--ui-canli-(\w+):(#[0-9a-f]{6})', oku('ui-kit.css'))), beklenen)
        self.assertEqual({k: v for k, v, _ in re.findall(r'<li data-grafik="(\w+)">.*?fill="(#[0-9a-f]{6})".*?<code>(#[0-9a-f]{6})</code></li>', oku('design-catalog.html'))}, beklenen)
        kart = dict(re.findall(r'\.ax-gosterge\[data-canli="(\w+)"\]\{--k:(#[0-9a-f]{6})\}', oku('bilesenler.css')))
        self.assertEqual({'1': RENK['1'], **kart}, beklenen)

    def test_eski_grafik_paleti_durur(self):
        self.assertIn('--ui-chart-1:#0072b2', oku('ui-kit.css'))

    def test_arsiv_simgeleri(self):
        s = {k for k in R.load() if k.startswith('arsiv-')}
        self.assertEqual(len(s), 19)
        katalog = oku('design-catalog.html')
        for k in s: self.assertIn('<code>' + k + '</code>', katalog)


if __name__ == '__main__':
    unittest.main()
