"""A-292, KAR-067: tebliğ ekranlarındaki her simge kütüphaneden gelen SVG'dir; karakter, emoji ya da resim simge olarak kullanılmaz."""
import html
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'shared/design-system/icons'), str(ROOT / 'portal')]
import build_icons as B  # noqa: E402
import ik_icons as I  # noqa: E402

EKRAN = ROOT / 'portal/insan_kaynaklari/ekranlar'
MODUL = ('DijitalTalimatlar', 'TebligBelge', 'TebligKutuphane', 'TebligTanim', 'TebligOku')
SRC = ROOT / 'shared/design-system/icons/src'
DOSYALAR = {'simge-liste-oku': 'ik/chevron-expand', 'simge-isaret': 'ui/check', 'simge-secim': 'ik/dot', 'simge-temizle': 'ik/close', 'simge-takvim': 'ui/calendar'}
# Ok, geometrik şekil, işaret ve emoji aralıkları ile çarpı.
KARAKTER = re.compile('[\u00d7\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff]')
# Başka kaydı açan ya da süzen, yazısı veriden gelen düğmeler; bunlar işlem düğmesi değildir.
VERI = {'{{r.ad}}', '{{r.konu}}', '{{s.l}}', '{{x.l}}', '{{b.ad}}', '{{r.l}}'}


def ekran(ad):
    s = (EKRAN / (ad + '.dc.html')).read_text(encoding='utf-8')
    return re.sub(r'<!--MENU-START-->.*?<!--MENU-END-->', '', s, flags=re.S)


class TebligSimgeleri(unittest.TestCase):
    def test_simge_yerine_karakter_yok(self):
        for ad in MODUL:
            s = re.sub(r'/\*.*?\*/', '', ekran(ad), flags=re.S)
            self.assertEqual(KARAKTER.findall(html.unescape(s)), [], ad)

    def test_her_islem_dugmesinde_svg_var(self):
        for ad in MODUL:
            for govde in re.findall(r'<button\b[^>]*>(.*?)</button>', ekran(ad), re.S):
                if 'class="kn"' in govde or '<svg' in govde:
                    continue
                yazi = re.sub(r'<[^>]+>', '', govde).strip()
                self.assertTrue(any(yazi.startswith(v) for v in VERI), (ad, yazi))

    def test_tarayici_simgeleri_kutuphane_cizimidir(self):
        css = ''.join(ekran(a) for a in MODUL)
        for dosya, kaynak in DOSYALAR.items():
            oku = lambda p: I.canon(B.inner_markup(p.read_text(encoding='utf-8')))
            self.assertEqual(oku(ROOT / f'portal/insan_kaynaklari/{dosya}.svg'), oku(SRC / (kaynak + '.svg')), dosya)
            self.assertIn(dosya + '.svg', css)

    def test_tarayicinin_kendi_cizimi_gorunmez(self):
        # Her ekran kendi kuralını taşır; Tanımlar ekranı Dijital Talimatlar'ın içinde açılır ve onun kuralını kullanır.
        s = {a: ekran(a) for a in MODUL}
        dt = s['DijitalTalimatlar']
        for ad in MODUL:
            kural = s[ad] + (dt if ad == 'TebligTanim' else '')
            for var, gereken in (('<select', 'simge-liste-oku.svg'), ('type="checkbox"', 'simge-isaret.svg'), ('type="radio"', 'simge-secim.svg'),
                                 ('type="search"', 'simge-temizle.svg'), ('type="date"', 'simge-takvim.svg'), ('type="number"', '::-webkit-inner-spin-button')):
                if var in s[ad]:
                    self.assertIn(gereken, kural, (ad, var))

    def test_simge_dosyalari_personele_de_sunulur(self):
        import insan_kaynaklari as ik
        for dosya in DOSYALAR:
            self.assertEqual(ik.KENDI_VARLIK[dosya + '.svg'], 'image/svg+xml')
            self.assertIn(dosya + '.svg', ik.KISISEL_VARLIK)


if __name__ == '__main__':
    unittest.main()
