"""KAR-053: renkli hava ve özel gün simgeleri, kişinin slayt süresi, fotoğraf sahibi bilgisi."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/design-system/icons'))
import renkli_simgeler as R  # noqa: E402
from aidexa_people.city import LABELS, credit  # noqa: E402
from aidexa_people.domain import Invalid, SLIDE_SECONDS, prefs  # noqa: E402


class RenkliSimgeler(unittest.TestCase):
    def test_ciktilar_guncel(self):
        for rel, icerik in R.build().items():
            self.assertEqual((ROOT / rel).read_text(encoding='utf-8'), icerik, rel + ' güncel değil: renkli_simgeler.py çalıştırın')

    def test_her_hava_kodunun_simgesi_var(self):
        self.assertEqual(set(R.KOD), set(LABELS))
        s = R.load()
        for ad in R.KOD.values():
            self.assertIn('hava-' + ad, s)
            if ad in ('acik', 'az', 'parcali') or ad.startswith('s-'): self.assertIn('hava-' + ad + '-gece', s)

    def test_slayt_suresi(self):
        for v in SLIDE_SECONDS: self.assertEqual(prefs({'slideSeconds': v}), {'slideSeconds': v})
        for v in (0, 6, 61, '7', 7.0, True, None):
            with self.subTest(v=v), self.assertRaises(Invalid): prefs({'slideSeconds': v})

    def test_fotograf_bilgisi(self):
        for r in json.loads((ROOT / 'aidexa_people/sehir_fotograflari/liste.json').read_text(encoding='utf-8')):
            c = credit(r)
            self.assertTrue(c['author'] and c['license'] and c['change'] and c['licenseUrl'].startswith('https://'), r['title'])
            self.assertEqual(c['source'], r['source']); self.assertNotIn('Wikimedia', c['author'] + c['detail'])
        self.assertIsNone(credit(dict(title='x', attribution='')))
        c = credit(dict(title='x', attribution='Ren Mori · Kurum arşivi'))
        self.assertEqual((c['author'], c['detail'], c['license'], c['source']), ('Ren Mori', 'Kurum arşivi', '', ''))


if __name__ == '__main__':
    unittest.main()
