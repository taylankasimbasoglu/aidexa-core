"""KAR-054 (kullanıcı kararı, 28.12.2026): bütün modüllerde ana düğme mavi, Sil düğmesi kırmızı. Belge Koçan kendi prototipiyle geçer."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANA, UZERINDE, SIL, SIL_UZERINDE = '#1d63ed', '#1552d0', '#dc2626', '#ff0000'
ESKI = ('#315f97', '#29507f', '#284f80', '#264d7c')
KURAL = re.compile(r'([^{}]+)\{([^{}]*)\}')
DUGME = re.compile(r'button\[type=submit\]|button\.primary|btn-(?:primary|add)\b|#new\b|\.un-primary|#add\b')
STILLER = ['aidexa_people/static/%s.css' % x for x in ('ui-kit', 'management', 'training', 'releases', 'development', 'self-leave', 'theme-admin', 'update-notice', 'city')] + ['portal/v10.css', 'portal/admin.css']


def oku(yol): return (ROOT / yol).read_text(encoding='utf-8').lower()


class DugmeRenkleri(unittest.TestCase):
    def test_ana_dugmede_eski_mavi_kalmadi(self):
        for yol in STILLER:
            for sec, blok in KURAL.findall(oku(yol)):
                if DUGME.search(sec):
                    for e in ESKI: self.assertNotIn(e, blok, (yol, sec.strip()))

    def test_ortak_dugme(self):
        s = oku('aidexa_people/static/ui-kit.css')
        for ad, renk in (('btn', ANA), ('btn-hover', UZERINDE), ('sil', SIL), ('sil-hover', SIL_UZERINDE)): self.assertIn('--ui-%s:%s;' % (ad, renk), s)
        self.assertRegex(s, r'button\.ui-btn\.btn-danger,a\.ui-btn\.btn-danger\{background:var\(--ui-sil\)')
        self.assertRegex(s, r'btn-danger:hover[^{]*\{background:var\(--ui-sil-hover\)')

    def test_kendi_stili_olan_ekranlarda_sil_kirmizi(self):
        for yol in ('aidexa_people/static/training.css', 'aidexa_people/static/management.css', 'aidexa_people/static/live-home.html'):
            s = oku(yol)
            self.assertRegex(s, r'button\.danger[^{]*\{background:' + SIL, yol); self.assertRegex(s, r'button\.danger:hover[^{]*\{background:' + SIL_UZERINDE, yol)
        self.assertIn('.btn.btn-sil{background:' + SIL, oku('portal/admin.css'))

    def test_insan_kaynaklari_ekranlarinda_sil_kirmizi(self):
        """Yazısı Sil, Kaldır ya da Çıkar olan hiçbir düğme ikinci düğme sınıfını (bs) taşımaz."""
        sayi = 0
        for p in sorted((ROOT / 'portal/insan_kaynaklari/ekranlar').glob('*.html')):
            for etiket, yazi in re.findall(r'<button\b([^>]*)>((?:(?!</button>).)*)</button>', p.read_text(encoding='utf-8'), re.S):
                if re.sub(r'<[^>]+>', '', yazi).strip() not in ('Sil', 'Kaldır', 'Çıkar'): continue
                sayi += 1
                c = re.search(r'class="([^"]*)"', etiket)
                self.assertNotIn('bs', c[1].split() if c else [], (p.name, etiket[:120]))
        self.assertGreater(sayi, 3)

    def test_kirmizi_dugme_uzerine_gelince_kirmizi_kalir(self):
        """Beyaz yazılı kırmızı düğme üzerine gelince açık pembeye dönmez; yazı okunur kalır."""
        sayi = 0
        for p in sorted((ROOT / 'portal/insan_kaynaklari').rglob('*')):
            if p.suffix not in ('.html', '.css'): continue
            s = p.read_text(encoding='utf-8').lower()
            for c in set(re.findall(r'([.][\w.-]+)\{[^}]*background:#dc2626;(?:border-color:#dc2626;)?color:#fff', s)):
                for blok in re.findall(re.escape(c) + r':hover[^{,]*\{([^}]*)\}', s):
                    sayi += 1
                    if 'background' in blok: self.assertIn(SIL_UZERINDE, blok, (p.name, c))
        self.assertGreater(sayi, 20)


if __name__ == '__main__': unittest.main()
