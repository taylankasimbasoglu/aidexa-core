"""EXA-121 / KAR-014: İnsan Kaynakları ekranlarındaki her simge çizimi AIDEXA Design System sözlüğünde olmalı."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared/design-system/icons'))
import build_icons as B  # noqa: E402
import ik_icons as K  # noqa: E402

EKRAN = 'portal/insan_kaynaklari/ekranlar/Deneme.dc.html'
SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">%s</svg>'


class Sozluk(unittest.TestCase):
    def test_ciktilar_guncel_ve_her_ekran_simgesi_sozlukte(self):
        ver, out = K.build(ROOT)
        for rel, content in out.items():
            self.assertEqual((ROOT / rel).read_text(encoding='utf-8'), content, f'{rel} güncel değil: ik_icons.py çalıştırın')
        d = json.loads(out[K.OUT_DICT])
        self.assertEqual(d['version'], ver)
        self.assertEqual(len(d['entries']), d['counts']['ik'] + d['counts']['ui_shared'])
        self.assertEqual(out[K.OUT_SPRITE].count('<symbol '), d['counts']['ik'])
        self.assertEqual(out[K.CATALOG].count('<code>ik/'), d['counts']['ik'])
        self.assertGreater(d['counts']['ik'], 250)

    def test_v10_sozlugu_ik_setinden_etkilenmez(self):
        ui = json.loads((ROOT / 'shared/design-system/icons/dist/icon-dictionary.json').read_text(encoding='utf-8'))
        self.assertNotIn('ik/', json.dumps(ui))
        for rel in ('portal/portal.js', 'aidexa_people/static/aidx-icons.js'):
            self.assertNotIn('aidx-ik-', (ROOT / rel).read_text(encoding='utf-8'))

    def test_ekranlarda_ok_karakteri_simge_olarak_kullanilmaz(self):
        for p in K.screens(ROOT):
            t = p.read_text(encoding='utf-8').replace('\\/', '/').replace('\\"', '"')
            self.assertEqual(re.findall(r'<(?:span|button)\b(?![^>]*aria-hidden)[^>]*>\s*[›‹→←✓✕✗★☆▾▸▼▲]\s*</', t), [], p.name)
            self.assertNotIn('Tümünü gör ›', t, p.name)


class Koruma(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / 'shared/design-system/icons', self.root / 'shared/design-system/icons', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(ROOT / 'portal/insan_kaynaklari', self.root / 'portal/insan_kaynaklari', ignore=shutil.ignore_patterns('gorsel', '__pycache__'))
        shutil.copytree(ROOT / 'portal/marka', self.root / 'portal/marka')
        shutil.copytree(ROOT / 'portal/filo', self.root / 'portal/filo', ignore=shutil.ignore_patterns('__pycache__'))
        (self.root / K.CATALOG).parent.mkdir(parents=True)
        shutil.copy(ROOT / K.CATALOG, self.root / K.CATALOG)

    def tearDown(self):
        self.tmp.cleanup()

    def hatalar(self):
        try:
            K.build(self.root)
        except B.IconError as e:
            return str(e)
        return ''

    def test_sozluksuz_simge_kirmizi(self):
        yeni = 'M1 2l3 4 5 6'
        for govde in (SVG % f'<path d="{yeni}"/>', f"<script>const t={{ic:'{yeni}'}}</script>", json.dumps(SVG % f'<path d="{yeni}"/>'),
                      f"<script>const p={{bell:'<path d=\"{yeni}\"/>'}}</script>"):
            (self.root / EKRAN).write_text(govde, encoding='utf-8')
            self.assertIn('Deneme:1: simge sözlükte yok', self.hatalar(), govde)

    def test_bos_gorunen_simge_kirmizi(self):
        (self.root / EKRAN).write_text(SVG % 'M4 20h4', encoding='utf-8')
        self.assertIn('simge boş görünür', self.hatalar())

    def test_sozlukteki_cizim_farkli_yazilsa_da_yesil(self):
        (self.root / EKRAN).write_text(SVG % '<path d="M 9 6 l 6.0 6 -6 6"></path>', encoding='utf-8')
        self.assertEqual(self.hatalar(), '')

    def test_ayni_cizim_ve_kullanilmayan_simge_kirmizi(self):
        src = self.root / K.SRC
        shutil.copy(src / 'chevron-next.svg', src / 'kopya.svg')
        self.assertIn('aynı çizim', self.hatalar())
        (src / 'kopya.svg').write_text((src / 'chevron-next.svg').read_text(encoding='utf-8').replace('M9 6', 'M9 5'), encoding='utf-8')
        self.assertIn('hiçbir İnsan Kaynakları ekranında kullanılmıyor', self.hatalar())


if __name__ == '__main__':
    unittest.main()
