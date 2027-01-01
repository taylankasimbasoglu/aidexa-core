"""EXA-151: Arşiv Yönetimi sayfası, izinli dosyaları ve kaynak kuralları. Canlı veritabanı ve Keycloak kullanılmaz; kayıt kuralları test_arsiv_postgres.py'dedir."""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import arsiv as sayfa, test_giyim_performans as ortak  # noqa: E402
from test_isg_page import MISSING  # noqa: E402


def calistir(acik):
    """Giyim Performans testindeki sayfa yoklaması, bu modülün adresleriyle."""
    eski = ortak.PROBE, ortak.sayfa
    try:
        ortak.PROBE = (eski[0].replace("'/giyim-performans', '/portal-v127/giyim-performans/'", "'/arsiv', '/portal-v127/arsiv/'").replace('access-clothing-performance', 'access-corporate-archive')
                       .replace("'/hedefler'", "'/arama'").replace("'hedefler', 'gerceklesme', 'performans'", "'arsiv-kayitlari', 'siniflandirma', 'arama'").replace("'ana.js'", "'kabuk.js'"))
        ortak.sayfa = type('S', (), {'ANAHTAR': sayfa.ANAHTAR, 'KENDI': sayfa.KENDI, 'IK': sayfa.IK, 'ORTAK': sayfa.ORTAK, 'LOGO': 'kabuk.js'}); return ortak.calistir(acik)
    finally: ortak.PROBE, ortak.sayfa = eski


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def test_acikken_giris_yetki_ve_dosyalar(self):
        o = calistir(True)
        self.assertEqual((o['anon']['code'], o['anon']['loc']), (302, '/giris')); self.assertEqual((o['v_anon']['code'], o['v_baska']['code']), (401, 403))
        for k in ('baska', 'alt_baska'): self.assertEqual(o[k]['code'], 403); self.assertNotIn('arsiv/kabuk.js', o[k]['govde'])
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, sayfa.SAYFA)); self.assertIn("script-src 'self'; style-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['yok']['code'], set(o['v_yok'])), (404, {404}))
        for ad, (kod, tur) in o['dosya'].items(): self.assertEqual(kod, 200, ad); self.assertTrue(tur.startswith({'js': 'text/javascript', 'css': 'text/css', 'svg': 'image/svg+xml'}[ad.rsplit('.', 1)[1]]), (ad, tur))

    def test_anahtar_yokken_eski_sayfa_surer(self):
        o = calistir(False); eski = (PORTAL / 'index.html').read_text(encoding='utf-8')
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, eski))
        self.assertEqual({k for k, _ in o['dosya'].values()}, {404})


class Kaynak(unittest.TestCase):
    def test_sayfa_yalniz_izinli_yerel_dosyalari_yukler(self):
        for yol in re.findall(r'(?:src|href)="([^"]+)"', sayfa.SAYFA):
            if yol.startswith(sayfa.VARLIK): self.assertIsNotNone(sayfa.klasor(yol[len(sayfa.VARLIK):]), yol)
            else: self.assertTrue(yol in ('/bildirim', '/') or yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        self.assertNotRegex(sayfa.SAYFA, r'<style|style="|<script(?![^>]*src=)')
        self.assertEqual({f.name for f in sayfa.KOK.iterdir() if f.is_file()} - {'__init__.py', 'sayfa.html'}, sayfa.KENDI)
        self.assertIn('COPY --chmod=755 portal/arsiv/ /app/arsiv/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))

    def test_betik_ve_stil_kurallari(self):
        for f in sorted(sayfa.KOK.glob('*.js')):
            k = re.sub(r'(?m)^\s*//.*$', '', f.read_text(encoding='utf-8'))  # qrcode.js lisans notundaki adresler
            for yasak in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'http://', 'https://'): self.assertNotIn(yasak, re.sub(r'https?://(www\.w3\.org/\w+/\w+|schemas\.openxmlformats\.org)', '', k), (f.name, yasak))
            if f.name != 'temel.js': self.assertNotIn('fetch(', k, f.name)
        css = (sayfa.KOK / 'ekran.css').read_text(encoding='utf-8')
        self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', css) if float(x) < 12])

    def test_butun_simgeler_svg(self):
        """Kullanıcı kararı 01.01.2027: modüldeki her simge SVG'dir; emoji, yazı oku ya da resim dosyası simge yerine kullanılmaz. Logo marka dosyasıdır."""
        for f in sorted(sayfa.KOK.glob('*.*')):
            if f.suffix not in ('.js', '.css', '.html') or f.name == 'qrcode.js': continue
            k = re.sub(r'/\*.*?\*/', '', f.read_text(encoding='utf-8'), flags=re.S)
            self.assertEqual(re.findall('[\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2900-\u2bff\ufe0f\U0001f000-\U0001faff]', k), [], f.name)
            self.assertEqual(set(re.findall(r'[\w/.-]+\.(?:png|jpe?g|gif|webp|ico)\b', k)) - {'/portal-v127/marka/logo.png', '/portal-v127/assets/favicon.ico'}, set(), f.name)
        css = (sayfa.KOK / 'ekran.css').read_text(encoding='utf-8'); self.assertTrue(all(u.endswith('.svg') and sayfa.klasor(u) for u in re.findall(r'url\("([^"]+)"\)', css)))

    def test_simgeler_ortak_kutuphaneden(self):
        """KAR-014, KAR-056, KAR-057: ekran kendi çizimini kullanmaz; her simge kütüphanedekiyle birebir aynıdır."""
        kok = ROOT / 'shared/design-system/icons/src'; l = re.findall(r"^  (\w+): \['([a-z]+/[\w-]+)', '(.*)'\],$", (sayfa.KOK / 'simge.js').read_text(encoding='utf-8'), re.M); self.assertGreater(len(l), 40)
        for ad, yol, cizim in l: self.assertIn('>' + cizim + '</svg>', re.sub(r'\s*\n\s*', '', (kok / (yol + '.svg')).read_text(encoding='utf-8')), ad)

    def test_veritabani_dosyasi_kisi_ve_kayit_getirmez(self):
        """Yalnız belge türü ve klasör tanımıyla başlar; depo, raf, kişi ya da belge yazılmaz."""
        sql = (ROOT / 'migrations/099_arsiv.sql').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'INSERT INTO aidexa_people\.(\w+)', sql)), {'arsiv_klasor', 'arsiv_tur'}); self.assertNotRegex(sql, r'(?i)\b(DROP|TRUNCATE|DELETE FROM)\b')


if __name__ == '__main__': unittest.main()
