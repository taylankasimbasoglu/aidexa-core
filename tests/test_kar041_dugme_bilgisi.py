"""KAR-041: Bileşen kataloğundaki her düğmenin Özellikler ve Nasıl çalışır bölümü vardır."""
import html
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KATALOG = (ROOT / 'aidexa_people/static/design-catalog.html').read_text(encoding='utf-8')
KIT = (ROOT / 'aidexa_people/static/ui-kit.js').read_text(encoding='utf-8')
BOLUM = re.findall(r'<section\b([^>]*)>(.*?)</section>', KATALOG, re.S)
DUGME = {re.search(r'data-dugme="([^"]+)"', a)[1]: g for a, g in BOLUM if 'data-dugme=' in a}


class DugmeBilgisi(unittest.TestCase):
    def test_basligi_dugme_olan_bolum_isaretlidir(self):
        for a, g in BOLUM:
            baslik = re.search(r'<h2[^>]*>(.*?)</h2>', g, re.S)[1]
            if re.search('düğme', baslik, re.I): self.assertIn('data-dugme=', a, baslik)

    def test_ortak_dugmelerin_hepsi_katalogdadir(self):
        adlar = re.search(r'window\.AidexaUI=\{([^}]*)\}', KIT)[1].split(',')
        for ad in (x.split(':')[0].strip() for x in adlar):
            if re.search('button|toggle|dugme', ad, re.I): self.assertIn(ad, DUGME, ad)

    def test_iki_baslik_da_doludur(self):
        for ad, g in DUGME.items():
            for sinif, baslik in (('ozellik', 'Özellikler'), ('calisma', 'Nasıl çalışır')):
                m = re.search(rf'<div class="dugme-{sinif}"><h3>{baslik}</h3><ul>(.*?)</ul></div>', g, re.S)
                self.assertTrue(m, (ad, baslik))
                self.assertGreaterEqual(len(re.findall(r'<li>[^<]{10,}', m[1])), 3, (ad, baslik))

    def test_kopyalanacak_kalp_ekrandakiyle_ayni(self):
        kod = html.unescape(re.search(r'<code>(.*?)</code>', DUGME['menuDar'].split('dugme-kod', 1)[1], re.S)[1])
        js = (ROOT / 'portal/insan_kaynaklari/menu.js').read_text(encoding='utf-8')
        self.assertIn(re.search(r'class="dis"[^>]* d="([^"]+)"', js)[1], kod)
        for ok in re.findall(r"'(m1[^']+)'", js): self.assertIn(ok, kod)


class AyarDugmesi(unittest.TestCase):
    """KAR-043: aç/kapat düğmesi her yerde aynıdır."""
    def test_tek_bicim(self):
        blok = lambda yol: re.search(r'/\* KAR-043 baş.*?/\* KAR-043 son \*/', (ROOT / yol).read_text(encoding='utf-8'), re.S)[0]
        self.assertEqual(blok('aidexa_people/static/ui-kit.css'), blok('portal/insan_kaynaklari/menu.css'))
        kod = html.unescape(re.search(r'<code>(.*?)</code>', DUGME['switchToggle'], re.S)[1])
        sec = ':is(.ui-switch,[data-bky-ekran] button[role=switch])'
        for satir in blok('aidexa_people/static/ui-kit.css').splitlines()[1:]: self.assertIn(satir.replace(sec, '.ayar-dugmesi'), kod)

    def test_her_dugme_durumunu_soyler(self):
        for f in sorted((ROOT / 'portal/insan_kaynaklari/ekranlar').glob('*.html')):
            for b in re.findall(r'<button[^>]*role="switch"[^>]*>', f.read_text(encoding='utf-8')): self.assertRegex(b, r'aria-checked="(\{\{|\$\{)', f.name)

    def test_kutucuktan_yapilmis_ac_kapat_dugmesi_yok(self):
        """KAR-053: gizli onay kutusu ve boş span ile çizilen eski düğme kütüphane düğmesinin yerini tutmaz."""
        for f in sorted((ROOT / 'portal/insan_kaynaklari/ekranlar').glob('*.html')):
            self.assertNotRegex(f.read_text(encoding='utf-8'), r'type="checkbox"[^>]*>\s*<span></span>', f.name)


class TarihSecici(unittest.TestCase):
    def test_kopyalanacak_kod_ortak_dosyayla_ayni(self):
        g = next(g for a, g in BOLUM if 'id="sec-tarih"' in a)
        kod = html.unescape(re.search(r'<code>(.*?)</code>', g, re.S)[1])
        for t in ('css', 'js'): self.assertIn((ROOT / f'aidexa_people/static/tarih-secici.{t}').read_text(encoding='utf-8').strip(), kod, t)
        for b in ('Özellikler', 'Nasıl çalışır'): self.assertIn(f'<h3>{b}</h3>', g)


class IkBilesenleri(unittest.TestCase):
    """KAR-050: sekiz bileşenin kopyalanacak kodu ortak dosyalarla aynıdır; bilgi bölümleri doludur."""
    PARCALAR = {'dugme': 'düğme', 'sekme': 'sekme', 'rozet': 'rozet', 'suzme': 'süzme', 'form': 'form', 'kart': 'kart', 'tablo': 'tablo', 'pencere': 'pencere', 'excel-aktar': 'excel aktar', 'canli-grafik': 'canlı grafik'}

    def test_kod_ortak_dosyayla_ayni(self):
        dosya = {t: (ROOT / f'aidexa_people/static/bilesenler.{t}').read_text(encoding='utf-8') for t in ('css', 'js')}
        for ad, parca in self.PARCALAR.items():
            g = next(g for a, g in BOLUM if f'id="sec-{"" if ad in ("excel-aktar", "canli-grafik") else "ik-"}{ad}"' in a)
            kod = html.unescape(re.search(r'<code>(.*?)</code>', g, re.S)[1])
            for t, metin in dosya.items():
                m = re.search(rf'/\* {parca} baş \*/\n(.*?)/\* {parca} son \*/', metin, re.S)
                if t == 'css' or m: self.assertIn(m[1], kod, (ad, t))
            for b in ('Özellikler', 'Nasıl çalışır'):
                m = re.search(rf'<h3>{b}</h3><ul>(.*?)</ul>', g, re.S)
                self.assertGreaterEqual(len(re.findall(r'<li>[^<]{10,}', m[1])), 3, (ad, b))


if __name__ == '__main__':
    unittest.main()
