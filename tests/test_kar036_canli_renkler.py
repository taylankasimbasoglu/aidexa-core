"""KAR-036 / KAR-037 (kullanıcı kararı, 25.12.2026): canlı renkler İnsan Kaynakları ve Benim Sayfam ekranlarında; eski renk kalırsa bu test durdurur."""
import importlib.util
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DS = ROOT / 'shared/design-system'
KARAR = json.loads((DS / 'central-tokens.json').read_text(encoding='utf-8'))['decisions']
CANLI, ESLESME = KARAR['KAR-036']['tokens'], KARAR['KAR-037']['eslesme']
_spec = importlib.util.spec_from_file_location('renk_cevir', DS / 'renk_cevir.py')
rc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rc)


def ratio(a, b):
    def lum(h):
        ch = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        ch = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
        return ch[0] * 0.2126 + ch[1] * 0.7152 + ch[2] * 0.0722
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


class Ekranlar(unittest.TestCase):
    def test_hicbir_ekranda_eski_renk_yok(self):
        kalan, sayi = {}, 0
        for p in rc.dosyalar():
            sayi += 1
            n = rc.cevir(p.read_text(encoding='utf-8'))[1]
            if n: kalan[p.relative_to(ROOT).as_posix()] = n
        self.assertGreater(sayi, 35)
        self.assertEqual(kalan, {}, 'Eski renk kaldı. Çözüm: python shared/design-system/renk_cevir.py --yaz')

    def test_ana_dosyalar_canli_rengi_tasir(self):
        for p in ('portal/insan_kaynaklari/ekranlar/PersonelListesi.dc.html', 'portal/insan_kaynaklari/ekranlar/BenimSayfam.dc.html'):
            with self.subTest(p): self.assertIn(CANLI['ana'], (ROOT / p).read_text(encoding='utf-8').lower())

    def test_katalog_ekrani_referansla_ayni(self):
        html = (ROOT / 'aidexa_people/static/design-catalog.html').read_text(encoding='utf-8')
        satir = re.findall(r'<li data-renk="([^"]+)">.*?fill="(#[0-9a-f]{6})".*?<code>(#[0-9a-f]{6})</code></li>', html)
        self.assertEqual({k: v for k, v, _ in satir}, CANLI)
        for k, a, b in satir: self.assertEqual(a, b, k)


class Okunurluk(unittest.TestCase):
    def test_yazi_en_az_4_5(self):
        cift = [(CANLI['ana-yazi'], CANLI[k]) for k in ('ana', 'ana-uzerinde', 'silme-kenar')]
        cift += [(CANLI['secili-yazi'], CANLI[k]) for k in ('secili-zemin', 'avatar-zemin', 'acik-mavi-basili', 'ikincil-uzerinde-zemin')]
        cift += [(CANLI[s + '-text'], CANLI[s + '-bg']) for s in ('success', 'warning', 'error', 'info')]
        cift += [(CANLI[k], '#ffffff') for k in ('hata-yazisi', 'ana')] + [(CANLI['ana'], '#fafafa')]
        for y, z in cift:
            with self.subTest(yazi=y, zemin=z): self.assertGreaterEqual(ratio(y, z), 4.5)

    def test_silme_uzerinde_kullanici_karari(self):
        # KAR-054: üzerine gelince #ff0000 kullanıcının seçimidir; beyaz yazı 4,0:1'dir. Yalnız bu renk ve yalnız bu durum istisnadır.
        self.assertEqual(CANLI['silme-uzerinde'], '#ff0000'); self.assertEqual(CANLI['silme-kenar'], '#dc2626')
        self.assertGreaterEqual(ratio(CANLI['ana-yazi'], CANLI['silme-uzerinde']), 3.9)

    def test_odak_en_az_3(self):
        for z in ('#ffffff', '#fafafa', '#ebebeb', '#f3f5f7', CANLI['secili-zemin']):
            with self.subTest(z): self.assertGreaterEqual(ratio(CANLI['odak'], z), 3)

    def test_ana_mavi_yazi_acik_mavi_zemine_dusmez(self):
        for p in rc.dosyalar():
            for blok in rc.BLOK.findall(p.read_text(encoding='utf-8')):
                if rc.ACIK.search(blok): self.assertIsNone(rc.ANA_YAZI.search(blok), (p.name, blok[:160]))


class MenuDugmesi(unittest.TestCase):
    def test_katalog_ornegi_ekrandakiyle_ayni(self):
        k = ROOT / 'portal/insan_kaynaklari'
        js, css = (k / 'menu.js').read_text(encoding='utf-8'), (k / 'menu.css').read_text(encoding='utf-8')
        ds = {t: (ROOT / 'aidexa_people/static' / ('design-catalog.' + t)).read_text(encoding='utf-8') for t in ('html', 'css', 'js')}
        kalp = re.search(r'class="dis"[^>]* d="([^"]+)"', js)[1]
        self.assertIn(f' d="{kalp}"', ds['html'])
        for ok in re.findall(r"'(m1[^']+)'", js): self.assertIn(ok, ds['js'])
        for ad in ('zemin', 'uzerinde', 'boyut', 'menu-dar'):
            for t in (css, ds['css']): self.assertIn(KARAR['KAR-039']['tokens'][ad], t, ad)

    def test_menu_renkleri_referansla_ayni(self):
        css = (ROOT / 'portal/insan_kaynaklari/menu.css').read_text(encoding='utf-8')
        for ad in ('menu-zemini', 'yazi', 'ikinci-yazi', 'secili-zemin', 'ana', 'ana-uzerinde'): self.assertIn(CANLI[ad], css, ad)

    def test_menu_yazisi_okunur(self):
        for y in ('yazi', 'ikinci-yazi'):
            for z in ('menu-zemini', 'secili-zemin', 'sayfa-zemini'): self.assertGreaterEqual(ratio(CANLI[y], CANLI[z]), 4.5)


class Cevirici(unittest.TestCase):
    def test_eslesme_zincirleme_degil(self):
        for eski, yeni in ESLESME.items():
            self.assertRegex(eski, r'^#[0-9a-f]{6}$'); self.assertRegex(yeni, r'^#[0-9a-f]{6}$')
            self.assertNotIn(yeni, ESLESME)

    def test_yazimlar(self):
        for a, b in (('color:#315f97', 'color:#1d63ed'), ('color:#315F97', 'color:#1D63ED'), ('#315f9780', '#1d63ed80'),
                     ("url('%23315f97')", "url('%231d63ed')"), ('rgba(49,95,151,.35)', 'rgba(29,99,237,.35)'), ('rgb(49, 95, 151)', 'rgb(29, 99, 237)')):
            self.assertEqual(rc.cevir(a), (b, 1), a)

    def test_baska_metne_dokunmaz(self):
        for a in ('#315f971', 'href="#a12a2abc1"', 'rgb(49,95,150)', '#fff', 'kimlik-315f97'): self.assertEqual(rc.cevir(a), (a, 0), a)

    def test_acik_mavi_zeminde_yazi_koyulasir(self):
        self.assertEqual(rc.cevir('.a{background:#e7eff9;color:#315f97;border-color:#315f97}')[0], '.a{background:#dbe6fc;color:#1147b8;border-color:#1d63ed}')

    def test_prototip_dosyasi_cevrilir(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(StringIO()):
            p = Path(d) / 'yeni.html'
            p.write_bytes(b'<b style="color:#a12a2a">x</b>\r\n')
            self.assertEqual(rc.main([str(p)]), 1); self.assertIn(b'#a12a2a', p.read_bytes())
            self.assertEqual(rc.main(['--yaz', str(p)]), 0); self.assertEqual(p.read_bytes(), b'<b style="color:#b10e1c">x</b>\r\n')
            self.assertEqual(rc.main([str(p)]), 0)


if __name__ == '__main__': unittest.main()
