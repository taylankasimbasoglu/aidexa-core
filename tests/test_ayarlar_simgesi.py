"""KAR-056: "Ayarlar ve Tanımlar" satırı bütün modüllerde kütüphanedeki dişli çarkı ve aynı adı taşır."""
import json, re, unittest
from pathlib import Path

K = Path(__file__).resolve().parents[1]; oku = lambda p: (K / p).read_text(encoding='utf-8')
YOL = re.search(r'<path d="([^"]+)"', oku('shared/design-system/icons/src/ui/gear.svg'))[1]


class AyarlarSimgesi(unittest.TestCase):
    def test_ana_menu(self):
        self.assertIn("title=\"Ayarlar\">${icon('gear')}", oku('portal/portal.js')); self.assertIn(YOL, oku('portal/portal.js'))
        for b in re.findall(r'<button[^>]*data-open="settings".*?</button>', oku('aidexa_people/static/live-home.html')): self.assertIn('data-icon="gear"', b)

    def test_moduller(self):
        for p, desen in (('portal/isg_modulu/index.html', r"NI\.ayar='(.*?)';"), ('portal/giyim_performans/temel.js', r"ayarlar: '(.*?)'"), ('aidexa_people/gorevler/ekran/simge.js', r"'ayar': \['ui/gear', '(.*?)'\]"), ('portal/filo/temel.js', r"\bayar:'(.*?)'")):
            self.assertIn(YOL, re.search(desen, oku(p))[1], p)
        self.assertIn(YOL, json.loads(oku('aidexa_people/beden_olcu/ekran/ikon.json'))['ayar'])
        for p in ('portal/isg_modulu/index.html', 'portal/giyim_performans/ekranlar.js', 'aidexa_people/gorevler/ekran/menu.js', 'aidexa_people/beden_olcu/ekran/panel.js', 'portal/filo/ekranlar.js'):
            self.assertIn("'Ayarlar ve Tanımlar'", oku(p), p); self.assertNotRegex(oku(p), 'Tanımlar ve [Aa]yarlar', p)

    def test_insan_kaynaklari(self):
        n = 0
        for f in (K / 'portal/insan_kaynaklari/ekranlar').glob('*.html'):
            for m in re.findall(r'<a class="sh-mi[^"]*" href="SistemAyarlari\.dc\.html"[^>]*>(<svg.*?</svg>)', f.read_text('utf-8')): n += 1; self.assertIn(YOL, m, f.name)
        self.assertGreater(n, 10)

    def test_belge_kocan(self):
        n = 0
        for f in (K / 'portal/belge_kocan/ekranlar').glob('*.html'):
            s = f.read_text('utf-8'); self.assertNotIn('M12.22 2h-.44', s, f.name)
            for m in re.findall(r'onClick="\{\{ og_tanim\.pick \}\}".*?(<svg.*?</svg>)', s, re.S): n += 1; self.assertIn(YOL, m, f.name)
        self.assertGreater(n, 50)


if __name__ == '__main__': unittest.main()
