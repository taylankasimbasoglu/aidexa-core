"""KAR-060: Tasarım Kuralları Kitabı sayfası. Her kural karar numarası taşır; kapaktaki sayılar içerikle aynıdır."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'aidexa_people/static'
HTML = (STATIC / 'kurallar-kitabi.html').read_text(encoding='utf-8')
JS = (STATIC / 'kurallar-kitabi.js').read_text(encoding='utf-8')
CSS = (STATIC / 'kurallar-kitabi.css').read_text(encoding='utf-8')
API = (ROOT / 'aidexa_people/api.py').read_text(encoding='utf-8')
ADRES = '/panel/people-v1/ui/kurallar-kitabi.html'


class KurallarKitabiTest(unittest.TestCase):
    def test_her_kuralda_karar_numarasi_var(self):
        kurallar = re.findall(r'<li data-kural>(.*?)</li>', HTML, re.S)
        self.assertTrue(kurallar)
        for k in kurallar:
            self.assertRegex(k, r'<span class="k-kod">(KAR-\d{3}|A-\d{3}|GRV-K\d+)</span>')

    def test_kapaktaki_sayilar_icerikle_ayni(self):
        kapak = dict(re.findall(r'<dt>([^<]+)</dt><dd>([^<]+)</dd>', HTML))
        zorunlu = re.search(r'<section id="zorunlu".*?</section>', HTML, re.S).group(0).count('data-kural')
        self.assertEqual(int(kapak['Olmazsa olmaz']), zorunlu)
        self.assertEqual(int(kapak['Ayrıntılı kural']), HTML.count('<li data-kural>') - zorunlu)
        self.assertRegex(kapak['Son güncelleme'], r'^\d\d\.\d\d\.\d{4}$')

    def test_bolum_ve_kural_numaralari_sirali(self):
        bolum = re.findall(r'<section id="([a-z]+)"', HTML)
        self.assertEqual(re.findall(r'<a href="#([a-z]+)">', HTML), bolum)
        for n, i in enumerate(bolum, 1):
            ic = re.search(rf'<section id="{i}".*?</section>', HTML, re.S).group(0)
            self.assertIn(f'<small>{n}</small>', ic)
            no = re.findall(r'<b>(\d+\.\d+)</b>', ic)
            self.assertEqual(no, [f'{n}.{m}' for m in range(1, len(no) + 1)])

    def test_sayfa_guvenlik_kuralina_uyar(self):
        self.assertNotRegex(HTML, r'\sstyle="|\son[a-z]+="|<style|data:')
        for yasak in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'innerHTML'):
            self.assertNotIn(yasak, JS)
        self.assertNotIn('url(', CSS)

    def test_yonetici_dosyasi_ve_katalogdan_baglanti(self):
        izinli = re.search(r"if asset not in \(('management\.html'.*?)\): abort\(404\)", API, re.S).group(1)
        for ad in ('html', 'js', 'css'):
            self.assertIn(f"'kurallar-kitabi.{ad}'", izinli)
        katalog = (STATIC / 'design-catalog.html').read_text(encoding='utf-8')
        self.assertEqual(katalog.count(f'href="{ADRES}"'), 1)
        self.assertIn('href="/tasarim-yonetimi/bilesen-katalogu"', HTML)


if __name__ == '__main__':
    unittest.main()
