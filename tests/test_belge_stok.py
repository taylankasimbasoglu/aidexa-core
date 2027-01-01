"""EXA-114: Belge Koçan gerçek kayıtlı ekranların sayfası, izinli dosyaları ve kaynak kuralları. Canlı veritabanı ve Keycloak kullanılmaz; kayıt kuralları test_belge_stok_postgres.py'dedir."""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import belge_stok as sayfa, test_giyim_performans as ortak  # noqa: E402
from aidexa_people.belge_kocan import aidexa as bag, kurallar as K  # noqa: E402
from test_isg_page import MISSING  # noqa: E402


def calistir(acik):
    """Giyim Performans testindeki sayfa yoklaması, bu modülün adresleriyle."""
    eski = ortak.PROBE, ortak.sayfa
    try:
        ortak.PROBE = (eski[0].replace("'/giyim-performans', '/portal-v127/giyim-performans/'", "'/belge-kocan', '/portal-v127/belge-stok/'").replace('access-clothing-performance', 'access-serial-document-control')
                       .replace("'/hedefler'", "'/stok-girisi'").replace("'hedefler', 'gerceklesme', 'performans'", "'belge-stogu', 'zimmetli', 'tanimlar'").replace("'ana.js'", "'kabuk.js'"))
        ortak.sayfa = type('S', (), {'ANAHTAR': sayfa.ANAHTAR, 'KENDI': sayfa.KENDI | sayfa.ARSIV, 'IK': sayfa.IK, 'ORTAK': sayfa.ORTAK, 'LOGO': 'kabuk.js'}); return ortak.calistir(acik)
    finally: ortak.PROBE, ortak.sayfa = eski


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def test_acikken_giris_yetki_ve_dosyalar(self):
        o = calistir(True)
        self.assertEqual((o['anon']['code'], o['anon']['loc']), (302, '/giris')); self.assertEqual((o['v_anon']['code'], o['v_baska']['code']), (401, 403))
        for k in ('baska', 'alt_baska'): self.assertEqual(o[k]['code'], 403); self.assertNotIn('belge-stok/kabuk.js', o[k]['govde'])
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, sayfa.SAYFA)); self.assertIn("script-src 'self'; style-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['yok']['code'], set(o['v_yok'])), (404, {404}))
        for ad, (kod, tur) in o['dosya'].items(): self.assertEqual(kod, 200, ad); self.assertTrue(tur.startswith({'js': 'text/javascript', 'css': 'text/css', 'svg': 'image/svg+xml'}[ad.rsplit('.', 1)[1]]), (ad, tur))

    def test_anahtar_yokken_eski_sayfa_surer(self):
        o = calistir(False); eski = (PORTAL / 'index.html').read_text(encoding='utf-8')
        self.assertEqual((o['ok']['code'], o['ok']['govde']), (200, eski)); self.assertEqual({k for k, _ in o['dosya'].values()}, {404}); self.assertNotIn('belge-stok', ''.join(r['govde'] for r in o['alt']))


class Kaynak(unittest.TestCase):
    def test_sayfa_yalniz_izinli_yerel_dosyalari_yukler(self):
        for yol in re.findall(r'(?:src|href)="([^"]+)"', sayfa.SAYFA):
            if yol.startswith(sayfa.VARLIK): self.assertIsNotNone(sayfa.klasor(yol[len(sayfa.VARLIK):]), yol)
            else: self.assertTrue(yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        self.assertNotRegex(sayfa.SAYFA, r'<style|style="|<script(?![^>]*src=)'); self.assertEqual({f.name for f in sayfa.KOK.iterdir() if f.is_file()} - {'__init__.py', 'sayfa.html'}, sayfa.KENDI)
        self.assertIn('COPY --chmod=755 portal/belge_stok/ /app/belge_stok/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8')); self.assertEqual(sayfa.ANAHTAR, bag.ANAHTAR)

    def test_betik_stil_ve_simge_kurallari(self):
        for f in sorted(sayfa.KOK.glob('*.*')):
            if f.suffix not in ('.js', '.css', '.html'): continue
            k = re.sub(r'/\*.*?\*/', '', f.read_text(encoding='utf-8'), flags=re.S)
            for yasak in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'fetch(', 'http://', 'https://'): self.assertNotIn(yasak, k, f.name)
            self.assertEqual(re.findall('[\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2900-\u2bff\ufe0f\U0001f000-\U0001faff]', k), [], f.name)
        self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', (sayfa.KOK / 'stok.css').read_text(encoding='utf-8')) if float(x) < 12])

    def test_simgeler_ortak_kutuphaneden(self):
        kok = ROOT / 'shared/design-system/icons/src'; l = re.findall(r"^  (\w+): \['([a-z]+/[\w-]+)', '(.*)'\],$", (sayfa.KOK / 'simge.js').read_text(encoding='utf-8'), re.M); self.assertGreater(len(l), 20)
        for ad, yol, cizim in l: self.assertIn('>' + cizim + '</svg>', re.sub(r'\s*\n\s*', '', (kok / (yol + '.svg')).read_text(encoding='utf-8')), ad)
        js = ''.join((d / f).read_text(encoding='utf-8') for d, L in ((sayfa.KOK, sayfa.KENDI), (sayfa.KOK.parent / 'arsiv', sayfa.ARSIV)) for f in L if f.endswith('.js')); self.assertEqual(set(re.findall(r"\bic\('(\w+)'", js)) - {a for a, *_ in l}, set())

    def test_roller_ve_ekranlar_sunucuyla_ayni(self):
        v = (sayfa.KOK / 'veri.js').read_text(encoding='utf-8'); s = v[v.index('const ROLES={'):v.index('};', v.index('const ROLES={'))]
        self.assertEqual(dict(re.findall(r"'([\w.]+)':'([^']+)'", s)), K.ROL); self.assertEqual(set(sayfa.ADRESLER), set(K.EKRAN)); self.assertEqual(set(re.findall(r"\['([a-z-]{4,})','", v[v.index('const GROUPS'):v.index('const SAYFALAR')])), set(K.EKRAN))

    def test_veritabani_dosyasi_kisi_ve_kayit_getirmez(self):
        sql = (ROOT / 'migrations/101_belge_kocan.sql').read_text(encoding='utf-8'); self.assertEqual(set(re.findall(r'INSERT INTO aidexa_people\.(\w+)', sql)), {'bky_tur'}); self.assertNotRegex(sql, r'(?i)\b(DROP|TRUNCATE|DELETE FROM)\b')


if __name__ == '__main__': unittest.main()
