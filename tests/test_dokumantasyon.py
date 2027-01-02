"""EXA-16: Dokümantasyon Yönetimi sayfası, izinli dosyaları, menüsü ve kaynak kuralları. Canlı veritabanı ve Keycloak kullanılmaz; kayıt kuralları test_dokumantasyon_postgres.py'dedir."""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import dokumantasyon as sayfa, test_giyim_performans as ortak  # noqa: E402
from aidexa_people.dokumantasyon import kurallar as K  # noqa: E402
from test_isg_page import MISSING  # noqa: E402


def calistir(acik):
    """Giyim Performans testindeki sayfa yoklaması, bu modülün adresleriyle; ek olarak eski MOD-06.04 adresi ve portal menüsü."""
    eski = ortak.PROBE, ortak.sayfa
    try:
        ortak.PROBE = (eski[0].replace("'/giyim-performans', '/portal-v127/giyim-performans/'", "'/kalite/dokumanlar', '/portal-v127/dokumantasyon/'").replace('access-clothing-performance', 'access-quality-management')
                       .replace("P + '/hedefler'", "'/kalite'").replace("P + '/' + x) for x in ('hedefler', 'gerceklesme', 'performans')", "x) for x in ('/kalite',)").replace("'ana.js'", "'kabuk.js'").replace('print(json.dumps(out))', "out['eski'] = get(['portal-access', 'access-documentation', 'access-quality-management'], '/dokumantasyon')\nout['ctx'] = json.loads(get(ok, '/portal-v127/context')['govde'])\nprint(json.dumps(out))"))
        ortak.sayfa = type('S', (), {'ANAHTAR': sayfa.ANAHTAR, 'KENDI': sayfa.KENDI, 'IK': sayfa.IK, 'ORTAK': sayfa.ORTAK, 'LOGO': 'kabuk.js'}); return ortak.calistir(acik)
    finally: ortak.PROBE, ortak.sayfa = eski


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def kalite(self, o): return next(a for g in o['ctx']['catalog'] for a in g['apps'] if a['id'] == 'kalite')

    def test_acikken_giris_yetki_ve_dosyalar(self):
        o = calistir(True)
        self.assertEqual((o['anon']['code'], o['anon']['loc'], o['v_anon']['code']), (302, '/giris', 401)); self.assertEqual(o['v_baska']['code'], 200)  # aynı dosyalar Benim Sayfam'daki ekranda da yüklenir
        for k in ('baska', 'alt_baska'): self.assertEqual(o[k]['code'], 403); self.assertNotIn('dokumantasyon/kabuk.js', o[k]['govde'])
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, sayfa.SAYFA)); self.assertIn("script-src 'self'; style-src 'self'", r['csp']); self.assertIn('no-store', r['cache'])
        self.assertEqual((o['yok']['code'], set(o['v_yok'])), (404, {404}))
        for ad, (kod, tur) in o['dosya'].items(): self.assertEqual(kod, 200, ad); self.assertTrue(tur.startswith({'js': 'text/javascript', 'css': 'text/css'}[ad.rsplit('.', 1)[1]]), (ad, tur))
        self.assertEqual(o['eski']['loc'], sayfa.ADRES); self.assertEqual([(s['path'], s['title']) for s in self.kalite(o)['workspace']['sections']], [('dokumanlar', 'Dokümantasyon Yönetimi')])
        self.assertNotIn('dokumantasyon', [a['id'] for g in o['ctx']['catalog'] for a in g['apps']])

    def test_anahtar_yokken_eski_sayfa_ve_menu_surer(self):
        o = calistir(False); eski = (PORTAL / 'index.html').read_text(encoding='utf-8')
        for r in (o['ok'], *o['alt']): self.assertEqual((r['code'], r['govde']), (200, eski))
        self.assertEqual({k for k, _ in o['dosya'].values()}, {404}); self.assertGreater(len(self.kalite(o)['workspace']['sections']), 1); self.assertIn('dokumantasyon', [a['id'] for g in o['ctx']['catalog'] for a in g['apps']])


class Kaynak(unittest.TestCase):
    def test_sayfa_yalniz_izinli_yerel_dosyalari_yukler(self):
        for yol in re.findall(r'(?:src|href)="([^"]+)"', sayfa.SAYFA):
            if yol.startswith(sayfa.VARLIK): self.assertIsNotNone(sayfa.klasor(yol[len(sayfa.VARLIK):]), yol)
            else: self.assertTrue(yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        self.assertNotRegex(sayfa.SAYFA, r'<style|style="|<script(?![^>]*src=)')
        self.assertEqual({f.name for f in sayfa.KOK.iterdir() if f.is_file()} - {'__init__.py', 'sayfa.html'}, sayfa.KENDI)
        self.assertIn('COPY --chmod=755 portal/dokumantasyon/ /app/dokumantasyon/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))

    def test_betik_ve_stil_kurallari(self):
        for f in sorted(sayfa.KOK.glob('*.js')):
            k = f.read_text(encoding='utf-8')
            for yasak in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'http://', 'https://'): self.assertNotIn(yasak, k, (f.name, yasak))
            if f.name != 'temel.js': self.assertNotIn('fetch(', k, f.name)
        css = (sayfa.KOK / 'ekran.css').read_text(encoding='utf-8'); self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', css) if float(x) < 12])

    def test_butun_simgeler_svg_ve_ortak_kutuphaneden(self):
        """Kullanıcı kararı 01.01.2027: her simge SVG'dir. KAR-014, KAR-057: çizgi simgeler kütüphaneyle birebir aynı, renkli simgeler renkli-simge.js'tedir."""
        hepsi = ''
        for f in sorted(sayfa.KOK.glob('*.*')):
            if f.suffix not in ('.js', '.css', '.html'): continue
            k = re.sub(r'/\*.*?\*/', '', f.read_text(encoding='utf-8'), flags=re.S); hepsi += k if f.name != 'simge.js' else ''
            self.assertEqual(re.findall('[\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2900-\u2bff\ufe0f\U0001f000-\U0001faff]', k), [], f.name)
            self.assertEqual(set(re.findall(r'[\w/.-]+\.(?:png|jpe?g|gif|webp|ico)\b', k)) - {'/portal-v127/marka/logo.png', '/portal-v127/assets/favicon.ico'}, set(), f.name)
        kok = ROOT / 'shared/design-system/icons/src'; l = re.findall(r"^  '([\w-]+)': \['([a-z]+/[\w-]+)', '(.*)'\],$", (sayfa.KOK / 'simge.js').read_text(encoding='utf-8'), re.M); self.assertGreater(len(l), 10)
        for ad, yol, cizim in l: self.assertIn('>' + cizim + '</svg>', re.sub(r'\s*\n\s*', '', (kok / (yol + '.svg')).read_text(encoding='utf-8')), ad)
        self.assertEqual(set(re.findall(r"C\('([\w-]+)'", hepsi)) - {ad for ad, _, _ in l}, set())
        renkli = (PORTAL / 'insan_kaynaklari/renkli-simge.js').read_text(encoding='utf-8')
        for ad in set(re.findall(r"'((?:arsiv|dokuman)-[\w-]+)'", hepsi)): self.assertRegex(renkli, "['\"]?" + ad + "['\"]?\\s*:", ad)
        self.assertIn("C('gear'", hepsi)  # KAR-057: Ayarlar ve Tanımlar
        kabuk = (sayfa.KOK / 'kabuk.js').read_text(encoding='utf-8'); govde = kabuk[kabuk.index('function menu()'):kabuk.index('const ilkEkran')]
        self.assertEqual({x for x in re.findall(r"\['[\w]+', '[^']+', '([\w-]+)'\]", govde)} - {ad for ad, _, _ in l}, set()); self.assertEqual(govde.count("'dashboard'"), 1)  # KAR-068: sol menü tek renk

    def test_veritabani_dosyasi_yalniz_tip_getirir(self):
        sql = (ROOT / 'migrations/103_dokumantasyon.sql').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'INSERT INTO aidexa_people\.(\w+)', sql)), {'dokumantasyon_tip'}); self.assertNotRegex(sql, r'(?i)\b(DROP|TRUNCATE|DELETE FROM|ALTER)\b')
        sql = re.sub(r'(?m)--.*$', '', (ROOT / 'migrations/104_dokumantasyon_dokuman.sql').read_text(encoding='utf-8'))
        self.assertNotRegex(sql, r'(?i)\b(DROP|TRUNCATE|DELETE FROM|INSERT INTO|UPDATE)\b'); self.assertEqual(re.findall(r'ALTER TABLE ([\w.]+)\s+(\w+)', sql), [('aidexa_people.dokumantasyon_tip', 'ADD')])
        self.assertTrue(all(x.startswith('dokumantasyon_') for x in re.findall(r'CREATE TABLE aidexa_people\.(\w+)', sql)))


class Kurallar(unittest.TestCase):
    def kurum(self, **k):
        b = lambda i, ust, y, tur='BIRIM': {'id': i, 'name': i, 'parent_id': ust, 'manager_subject': y, 'functional_unit_id': None, 'active': True, 'tur': tur}
        B = {x['id']: x for x in (b('gm', None, 'gm', 'GENEL_MUDURLUK'), b('lo', 'gm', 'sef'), b('alt', 'lo', None))}; P = {x: {'ad': x, 'unvan': '', 'birim': u} for x, u in (('gm', 'gm'), ('dy', 'gm'), ('sef', 'lo'), ('per', 'lo'), ('al', 'alt'))}
        return K.Kurum(B, P, {'sef': 'gm', 'per': 'sef', 'al': 'sef'}, k.get('izin', {}), 'dy')

    def test_ad_anahtari_turkce(self): self.assertEqual(K.anahtar('  KALİTE  Işık '), K.anahtar('kalite ışık')); self.assertNotEqual(K.anahtar('Işık'), K.anahtar('İşik'))

    def test_onay_sirasi(self):
        k = self.kurum(); self.assertEqual((k.yoneten('alt'), k.gm, k.yoneticiler), ('sef', 'gm', {'gm', 'dy', 'sef'})); self.assertEqual([k.onaylayan(a, 'lo', 'per') for a in K.SIRA], ['sef', 'gm', 'dy'])
        self.assertEqual((k.onaylayan('birim', 'lo', 'sef'), k.onaylayan('gm', 'gm', 'gm')), ('gm', 'dy'))  # DOC-K18
        self.assertEqual((k.sonraki('birim', 'lo', 'per', {'sef'}), k.sonraki('birim', 'gm', 'al', {'gm'}), k.sonraki('gm', 'lo', 'per', {'sef', 'gm'})), ('gm', 'dy', 'dy'))
        self.assertEqual((k.personeli('lo'), k.personeli('alt'), k.personeli('gm')), (['per', 'al'], ['al'], []))

    def test_vekil(self):
        k = self.kurum(izin={'sef': {'vekil': 'per'}}); self.assertTrue(k.onaylar_mi('birim', 'lo', 'al', 'per')); self.assertFalse(k.onaylar_mi('birim', 'lo', 'per', 'per')); self.assertFalse(self.kurum().onaylar_mi('birim', 'lo', 'al', 'per'))

    def test_dokuman_onay_listesi_ve_yayinci(self):
        k = self.kurum(); self.assertEqual(k.onay_listesi(['sef', 'per'], False, 'per'), [('sef', False)])  # DOC-K18: hazırlayanın adımı amirine
        self.assertEqual(k.onay_listesi(['sef', 'gm'], True, 'per'), [('sef', False), ('gm', True)]); self.assertEqual(k.onay_listesi(['sef'], True, 'gm'), [('sef', False), ('dy', True)])  # DOC-K38
        self.assertEqual((k.yayincilar('per', ['sef']), k.yayincilar('sef', ['sef', 'gm']), k.yayincilar('gm', ['gm'])), (['sef'], ['gm'], ['dy']))  # DOC-K31

    def test_onay_turleri_ve_ayrilan(self):
        L = lambda *y: [{'asil': a, 'son': a == 'gm', **({'yapan': a} if a in y else {})} for a in ('sef', 'al', 'dy', 'gm')]; S = K.Kurum.siradakiler
        self.assertEqual((S(L(), 'Sıralı'), S(L('sef'), 'Sıralı'), S(L('sef', 'al', 'dy'), 'Sıralı')), ([0], [1], [3])); self.assertEqual((S(L(), 'Aynı anda'), S(L('al'), 'Aynı anda'), S(L('sef', 'al', 'dy'), 'Aynı anda')), ([0, 1, 2], [0, 2], [3])); self.assertEqual((S(L(), 'Karışık'), S(L('sef'), 'Karışık')), ([0], [1, 2]))
        k = self.kurum(izin={'sef': {'vekil': 'al'}}); self.assertEqual([k.onay_adimi(L(), 'Aynı anda', h, b) for h, b in (('per', 'al'), ('al', 'al'), ('per', 'sef'), ('per', 'gm'))], [1, None, 0, None]); self.assertEqual(k.onay_adimi(L(), 'Sıralı', 'per', 'al'), 0)
        self.assertEqual((k.sahibi({'asil': 'ayrildi'}, 'per'), k.sahibi({'asil': 'ayrildi'}, 'dy')), ('dy', 'gm'))
        g = {'asil': 'eski_gm', 'son': True}; self.assertEqual((k.sahibi(g, 'per'), k.sahibi({**g, 'asil': 'sef'}, 'per'), k.sahibi(g, 'gm')), ('gm', 'gm', 'dy'))  # DOC-K38: son onay bugünkü genel müdürdedir

    def test_dosyayi_yukleyen_de_onaylayamaz(self):
        k = self.kurum(); self.assertEqual(k.onay_listesi(['sef', 'gm'], False, 'per', 'sef'), [('gm', False)]); self.assertEqual((k.yayincilar('per', ['sef', 'gm'], 'sef'), k.yayincilar('per', ['gm'], 'sef')), (['dy'] if k.amir['per'] == 'sef' else None, ['gm']))
        L = [{'asil': 'sef', 'son': False}]; self.assertIsNone(k.onay_adimi(L, 'Sıralı', 'per', 'sef', 'sef'))

    def test_dosya_turu(self):
        for u, b, t in (('pdf', b'%PDF-1.7', 1), ('pdf', b'MZ\x90', 0), ('docx', b'PK\x03\x04', 1), ('xls', b'\xd0\xcf\x11\xe0', 1), ('jpeg', b'\xff\xd8\xff\xe0', 1), ('png', b'<svg', 0), ('dxf', b'  0\r\nSECTION', 1), ('dxf', b'MZ\0', 0), ('tif', b'II*\0', 1)): self.assertEqual(K.icerik_uyar(u, b), bool(t), (u, b))
        self.assertFalse({'exe', 'html', 'svg', 'js', 'docm'} & set(K.UZANTI)); self.assertTrue(K.GORUNUR <= set(K.UZANTI))


if __name__ == '__main__': unittest.main()
