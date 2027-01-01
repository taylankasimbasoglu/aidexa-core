"""KAR-066: ekranlarda simge yazı karakteriyle çizilmez; kişi, kutu ve ok simgeleri kütüphanedeki SVG çizimleridir."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'shared/design-system/icons/src'
KARAKTER = re.compile('[✕✖✗✓✔☐☑☒◐✦✥☆★⇢‹↑↓←▾▸▼▲●⬇⬆↗↩⟲↺⚠]')
# Belge Koçan kendi prototipini bekliyor; pencere-dugme.js eski kapatma karakterini tanıyıp SVG'ye çevirir.
HARIC = ('belge_kocan', 'marka/pencere-dugme.js')


def cizim(ad):
    return re.sub(r'^<svg[^>]*>|</svg>\s*$', '', (SRC / (ad + '.svg')).read_text(encoding='utf-8').strip())


class SimgeSvgTest(unittest.TestCase):
    def test_simge_yazi_karakteriyle_cizilmez(self):
        kotu = []
        for kok in ('portal', 'aidexa_people'):
            for p in (ROOT / kok).rglob('*'):
                ad = p.relative_to(ROOT).as_posix()
                if p.suffix not in ('.html', '.js', '.css', '.py') or any(h in ad for h in HARIC):
                    continue
                for n, satir in enumerate(p.read_text(encoding='utf-8').split('\n'), 1):
                    if KARAKTER.search(satir):
                        kotu.append('%s:%d' % (ad, n))
        self.assertEqual(kotu, [])

    def test_eklenen_cizimler_kutuphaneyle_ayni(self):
        isg = (ROOT / 'portal/isg_modulu/index.html').read_text(encoding='utf-8')
        for ad in ('ui/square', 'ik/check-square', 'ui/help'):
            self.assertIn(cizim(ad), isg, ad)
        for ad, cins in (('calisan-erkek', 'Erkek'), ('calisan-kadin', 'Kadın')):
            ic = re.search(r'aria-label="%s"[^>]*>(.*?)</svg>' % cins, isg).group(1).replace(' stroke="none"', '')
            self.assertIn(ic, cizim('renkli/' + ad))
        st = ROOT / 'aidexa_people/static'
        for dosya, adlar in (('searchable-select.js', ('ik/close', 'ik/check-mark')), ('ui-kit.js', ('ik/chevron-next',)), ('city.js', ('ik/arrow-up', 'ik/arrow-down')),
                             ('management.js', ('ik/link', 'ui/new-tab')), ('live-home.html', ('ik/close', 'ik/chevron-back', 'ik/chevron-next'))):
            metin = (st / dosya).read_text(encoding='utf-8')
            for ad in adlar:
                self.assertIn(cizim(ad), metin, dosya + ' ' + ad)


if __name__ == '__main__':
    unittest.main()
