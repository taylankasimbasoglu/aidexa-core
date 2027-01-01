"""EXA-137: Şartlı Bağış kuralları, raporları, sayfası ve yetkisi. Canlı veritabanı ve Keycloak kullanılmaz."""
import io, re, sys, unittest, zipfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; PORTAL = ROOT / 'portal'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT), str(PORTAL)]
import sartli_bagis as sayfa, test_giyim_performans as ortak  # noqa: E402
from aidexa_people import sartli_bagis as sb  # noqa: E402
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing  # noqa: E402
from aidexa_people.yetki_kapi import Karar  # noqa: E402
from sartli_bagis_fixture import ROL, Servis, kimlik, ornek, paket  # noqa: E402
from test_isg_page import MISSING  # noqa: E402

APP = 'app/restricted-donation/'


def calistir(acik):
    """Giyim Performans testindeki sayfa yoklaması, bu modülün adresleriyle."""
    eski = ortak.PROBE, ortak.sayfa
    try:
        ortak.PROBE = (eski[0].replace("'/giyim-performans', '/portal-v127/giyim-performans/'", "'/sartli-bagis', '/portal-v127/sartli-bagis/'").replace('access-clothing-performance', 'access-restricted-donation')
                       .replace("'/hedefler'", "'/tahsis'").replace("'hedefler', 'gerceklesme', 'performans'", "'bagis-amaci', 'tahsis', 'kontrol'").replace("'/tatiller'", "'/aktar'"))
        ortak.sayfa = type('S', (), {'ANAHTAR': sayfa.ANAHTAR, 'KENDI': sayfa.KENDI, 'IK': sayfa.IK, 'ORTAK': sayfa.ORTAK, 'LOGO': 'ana.js'}); return ortak.calistir(acik)
    finally: ortak.PROBE, ortak.sayfa = eski


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class SayfaYolu(unittest.TestCase):
    def test_acikken_giris_yetki_ve_dosyalar(self):
        o = calistir(True)
        self.assertEqual((o['anon']['code'], o['anon']['loc']), (302, '/giris')); self.assertEqual((o['v_anon']['code'], o['v_baska']['code']), (401, 403))
        for k in ('baska', 'alt_baska'): self.assertEqual(o[k]['code'], 403); self.assertNotIn('sartli-bagis/ana.js', o[k]['govde'])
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
            else: self.assertTrue(yol == '/bildirim' or yol.startswith(('/portal-v127/marka/', '/portal-v127/assets/')), yol)
        self.assertNotRegex(sayfa.SAYFA, r'<style|style="|<script(?![^>]*src=)')
        self.assertIn('COPY --chmod=755 portal/sartli_bagis/ /app/sartli_bagis/', (PORTAL / 'Dockerfile').read_text(encoding='utf-8'))

    def test_betik_ve_stil_kurallari(self):
        for f in sorted((PORTAL / 'sartli_bagis').glob('*.js')):
            k = f.read_text(encoding='utf-8')
            for yasak in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'http://', 'https://'): self.assertNotIn(yasak, re.sub(r'http://(www\.w3\.org/2000/svg|schemas\.openxmlformats\.org)', '', k), (f.name, yasak))
            if f.name != 'temel.js': self.assertNotIn('fetch(', k, f.name)
            if f.name == 'ornek.js': self.assertNotRegex(k, r'import|=>|\bis\.|\baktar\(', f.name)  # KAR-058: "Örnek listeyle dene" verisi; işlem yapmaz
            else: self.assertNotRegex(k, r'ÖRN-|Örnek (Bağışçı|Aile)', f.name)  # örnek kayıt canlıya geçmez
        css = (PORTAL / 'sartli_bagis/ekran.css').read_text(encoding='utf-8')
        self.assertFalse([x for x in re.findall(r'font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px', css) if float(x) < 12])
        self.assertNotIn('INSERT', (ROOT / 'migrations/098_sartli_bagis.sql').read_text(encoding='utf-8').upper().replace('SELECT,INSERT', ''))


class Kurallar(unittest.TestCase):
    def hata(self, alan, f, *a, **k):
        with self.assertRaises(Invalid) as e: f(*a, **k)
        self.assertEqual(getattr(e.exception, 'code', None), alan, str(e.exception)); return str(e.exception)

    def test_simgeler_ortak_kutuphaneden(self):
        """KAR-014, KAR-056, KAR-057: ekran kendi çizimini kullanmaz; her simge kütüphanedekiyle birebir aynıdır."""
        kok = ROOT / 'shared/design-system/icons/src'; l = re.findall(r"^  (\w+): \['([a-z]+/[\w-]+)', '(.*)'\],$", (sayfa.KOK / 'simge.js').read_text(encoding='utf-8'), re.M); self.assertGreater(len(l), 30)
        for ad, yol, cizim in l: self.assertIn('>' + cizim + '</svg>', re.sub(r'\s*\n\s*', '', (kok / (yol + '.svg')).read_text(encoding='utf-8')), ad)
        self.assertEqual({a: y for a, y, _ in l}['ayar'], 'ui/gear')
        for d in sayfa.KENDI:  # SBT-K26: yazı karakteri simge yerine kullanılmaz ("×" yalnız "10 × 2.500 TL" çarpımıdır)
            m = re.sub(r'/\*.*?\*/|^\s*//.*$', '', (sayfa.KOK / d).read_text(encoding='utf-8'), flags=re.S | re.M); self.assertEqual(re.findall('[\u2190-\u21ff\u2300-\u23ff\u2460-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff‹›•]', m), [], d)

    def test_bagis_girisi(self):
        s, o = ornek(); r = s.oku(ROL, None); self.assertTrue(r['yaz'])
        b = {x['no']: x for x in r['bagis']}; self.assertEqual((b['ÖRN-001']['miktar'], b['ÖRN-001']['birim'], b['ÖRN-002']['miktar'], b['ÖRN-002']['birim'], b['ÖRN-003']['miktar']), (10000, 1, 10, 2500, 1500.5))
        for alan, d in (('no', {'no': ' örn-001 '}), ('no', {'no': ''}), ('bAd', {'bAd': 'x' * 121}), ('tarih', {'tarih': ''}), ('tarih', {'tarih': '2026-02-30'}), ('tutar', {'tutar': 0}), ('tutar', {'tutar': 1.234}), ('tutar', {'tutar': True}), ('tutar', {'tutar': float('nan')}),
                        ('adet', {'tur': 'kart'}), ('adet', {'tur': 'kart', 'adet': 1.5}), ('tur', {'tur': 'çek'}), ('sart', {'sart': kimlik()}), ('sart', {'sart': ''}), ('bId', {'bId': 'a\u0085b\x00'})): self.hata(alan, s.bagis, **{'no': 'ÖRN-009', 'sart': o['gida'], **d})
        self.assertEqual(len(s.oku(ROL, None)['bagis']), 3)

    def test_yalniz_sartina_uygun_ve_kalan_kadar_verilir(self):
        s, o = ornek(); V = lambda **d: s.cikis(**{'amac': o['kis'], 'bagis': o['nakit'], 'makbuz': 'GM-ÖRN-09', **d})
        self.assertIn('Kış yardımı', self.hata('no', V, amac=o['gida'])); self.assertIn('6.000 TL', self.hata('miktar', V, miktar=6000.01)); self.hata('tarih', V, tarih='2026-11-30'); self.hata('makbuz', V, makbuz='gm-örn-02'); self.hata('amac', V, amac='')
        self.assertIn('0 kart', self.hata('miktar', V, amac=o['gida'], bagis=o['kart'], miktar=1)); V(miktar=6000, makbuz='GM-ÖRN-01'); self.hata('miktar', V, miktar=1)
        k, _ = s.bagis(sart=o['gida'], no='ÖRN-010', tur='kart', adet=3, tutar=100); self.hata('miktar', V, amac=o['gida'], bagis=k, miktar=1.5); V(amac=o['gida'], bagis=k, miktar=3)

    def test_yanlis_kayit_duzeltilir(self):
        s, o = ornek(); D = lambda **d: s.bagis(o['nakit'], **{'version': 1, 'sart': o['kis'], **d})
        self.assertIn('4.000 TL', self.hata('tutar', D, tutar=3999)); self.hata('tur', D, tur='kart', adet=5); self.hata('tarih', D, tarih='2026-12-06'); self.hata('sart_onay', D, sart=o['egitim'])
        _, i = D(sart=o['egitim'], sart_onay=True, no='ÖRN-001'); self.hata('no', s.cikis, amac=o['kis'], bagis=o['nakit'], miktar=1)
        with self.assertRaises(Conflict): D(tutar=9000)  # eski sürüm
        s.yap('geri_al', geri=i); self.assertEqual(next(b for b in s.oku(ROL, None)['bagis'] if b['id'] == o['nakit'])['sart'], o['kis'])
        # verilen kaydın kendi miktarı düzeltmede kalana eklenir
        c = next(c for c in s.oku(ROL, None)['cikis'] if c['bagis'] == o['nakit']); s.cikis(c['id'], version=1, amac=o['kis'], bagis=o['nakit'], miktar=10000)

    def test_silme_ve_geri_alma(self):
        s, o = ornek(); once = s.oku(ROL, None)
        with self.assertRaises(Conflict): s.yap('bagis_sil', o['nakit'], version=1)
        c = next(c for c in once['cikis'] if c['bagis'] == o['nakit']); r1 = s.yap('cikis_sil', c['id'], version=1); self.assertEqual(r1['silinen']['cikis'], [c['id']]); r2 = s.yap('bagis_sil', o['nakit'], version=1)
        with self.assertRaises(Conflict): s.yap('geri_al', geri=r1['islem'])  # bağışı silinmiş
        with self.assertRaises(Missing): s.yap('bagis_sil', o['nakit'], version=1)
        s.kim = 'baska'
        with self.assertRaises(Missing): s.yap('geri_al', geri=r2['islem'])  # başkasının işlemi
        s.kim = 'ben'; s.yap('geri_al', geri=r2['islem']); s.yap('geri_al', geri=r1['islem']); sade = lambda r: {t: sorted(({k: v for k, v in x.items() if k != 'version'} for x in r[t]), key=lambda x: x['id']) for t in sb.SIRA}
        self.assertEqual(sade(s.oku(ROL, None)), sade(once))
        with self.assertRaises(Conflict): s.yap('geri_al', geri=r1['islem'])  # ikinci kez
        # Geri alma başka bir kaydı bozacaksa bütünüyle iptal olur
        _, i = s.bagis(o['bos'], version=1, no='ÖRN-003', sart=o['egitim'], tarih='2026-12-03', tutar=5000); s.cikis(amac=o['egitim'], bagis=o['bos'], miktar=4000, makbuz='GM-ÖRN-30'); n = len(s.b.iz)
        with self.assertRaises(Conflict): s.yap('geri_al', geri=i)
        self.assertEqual((len(s.b.iz), next(b for b in s.oku(ROL, None)['bagis'] if b['id'] == o['bos'])['miktar']), (n, 5000))

    def test_geri_alma_araya_giren_islemi_bozmaz(self):
        # Tür ya da şart değişikliği: arada verildiyse geri alınmaz, önceden verilmişse alınır
        s, o = ornek(); k, _ = s.bagis(no='ÖRN-040', sart=o['gida'], tur='kart', adet=10, tutar=100); D = dict(no='ÖRN-040', sart=o['gida']); _, i = s.bagis(k, version=1, **{**D, 'tutar': 1000}); c, _ = s.cikis(amac=o['gida'], bagis=k, miktar=5.5, makbuz='GM-40')
        with self.assertRaises(Conflict): s.yap('geri_al', geri=i)
        # Silinen verilen kaydı: bağışın türü bu arada değiştiyse geri gelmez
        j = s.yap('cikis_sil', c, version=1)['islem']; s.bagis(k, version=2, **{**D, 'tur': 'kart', 'adet': 10, 'tutar': 100})
        with self.assertRaises(Conflict): s.yap('geri_al', geri=j)
        _, i = s.bagis(o['bos'], version=1, no='ÖRN-003', tarih='2026-12-03', sart=o['gida']); s.cikis(amac=o['gida'], bagis=o['bos'], miktar=1, makbuz='GM-41')
        with self.assertRaises(Conflict): s.yap('geri_al', geri=i)

    def test_degisiklik_yoksa_geri_al_yok(self):
        s, o = ornek(); self.assertIsNone(s.bagis(o['nakit'], version=1, sart=o['kis'])[1])

    def test_siralama_ekrandaki_gibi(self):
        self.assertEqual(sorted(['MK-10', 'Zeki', 'MK-2', 'Çelik', 'Işık', 'İnci', 'Kâmil', 'Kaan', 'Kamil', 'Kamile', 'Demir', 'Cem'], key=sb.sirali), ['Cem', 'Çelik', 'Demir', 'Işık', 'İnci', 'Kaan', 'Kamil', 'Kâmil', 'Kamile', 'MK-2', 'MK-10', 'Zeki'])

    def test_ayni_istek_iki_kez_yazilmaz(self):
        s, o = ornek(); i, x = kimlik(), kimlik(); d = dict(islem=x, version=None, tur='nakit', tarih='2026-12-01', no='ÖRN-020', bId='B', bAd='B', sart=o['gida'], adet=None, tutar=5)
        self.assertEqual(s.bagis_yaz('ben', ROL, None, i, d), s.bagis_yaz('ben', ROL, None, i, d)); self.assertEqual(len(s.oku(ROL, None)['bagis']), 4)
        n = len(s.b.iz); s.bagis_yaz('ben', ROL, None, i, {**d, 'islem': kimlik(), 'version': 1}); self.assertEqual(len(s.b.iz), n)  # değişiklik yoksa geçmişe yazılmaz

    def test_sart_tanimi(self):
        s, o = ornek(); self.hata('ad', s.sart, 'GIDA'); self.hata('ad', s.sart, ' '); self.hata('ad', s.sart, 'x' * 61)
        s.sart('Gıda', False, o['gida'], 1); self.hata('sart', s.bagis, no='ÖRN-030', sart=o['gida']); s.bagis(o['kart'], version=1, no='ÖRN-002', tarih='2026-12-02', tur='kart', adet=11, tutar=2500, sart=o['gida'])

    def test_yetki(self):
        s, o = ornek(); Y, O = s._yazar, s._okur
        Y(ROL, None); Y(ROL, Karar('u', [({APP + 'tahsis': 2}, None, 'tam')])); self.assertEqual(O(ROL, Karar('u', [({APP + 'tahsis': 1}, None, 'tam')]))[0], False)
        for roller, k in (({'portal-access'}, None), (ROL, Karar('u', [({APP + 'tahsis': 1}, None, 'tam')])), (ROL, Karar('u', [({APP + 'tahsis': 2}, None, 'salt')])), (ROL, Karar('u', [({'ik/ik-paneli': 3}, None, 'tam')])), (ROL, Karar('u', [({APP + 'tahsis': 2}, frozenset({'x'}), 'tam')]))): self.assertRaises(Forbidden, Y, roller, k)
        for f in (lambda: s.oku({'portal-access'}, None), lambda: s.bagis_raporu({'portal-access'}, None, o['nakit'], 'pdf'), lambda: s.sablon({'portal-access'}, None, 'bagis')): self.assertRaises(Forbidden, f)


def B(*a): return list(a)


class Aktarim(unittest.TestCase):
    def test_sayi_ve_tarih(self):
        for v, n in (('2.500', '2500'), ('2500', '2500'), ('2.500,50 TL', '2500.50'), ('2500.5', '2500.5'), (2500.5, '2500.5')): self.assertEqual(sb.sayi(v), Decimal(n), v)
        for v in ('', 'x', '1,2,3', '2.50.0', '-5'): self.assertIsNone(sb.sayi(v), v)
        for v in (46361, '05.12.2026', '5/12/2026', '2026-12-05'): self.assertEqual(sb.gun(sb.tarih_oku(v)), '05.12.2026')
        for v in ('', '31.02.2026', 'dün', 1): self.assertIsNone(sb.tarih_oku(v))

    def test_bagis_ve_verilen_aktarimi(self):
        s, o = ornek(); L = [B(2, '05.12.2026', 'ÖRN-010', 'B-10', 'Örnek Bağışçı 10', 'gıda', '', '2.500'), B(3, 46361, 'ÖRN-011', 'B-11', 'Örnek Bağışçı 11', 'Gıda', 10, 250), B(4, '', 'ÖRN-001', 'B', 'B', 'Yok', 1.5, 'x'), B(5, '05.12.2026', 'örn-010', 'B', 'B', 'Gıda', '', 5)]
        d = s.aktar_denetle('ben', ROL, None, {'tur': 'bagis', 'paket': paket(L)})
        self.assertEqual((d['uygun'], d['hatali'], [r['s'] for r in d['satir']]), (2, 2, [4, 5, 2, 3])); self.assertEqual(d['satir'][3]['h'][-1], '10 × 250 TL')
        for m in ('Tarih boş', 'daha önce girilmiş', '"Yok" şartı listede yok', 'tam sayı', 'Tutar okunamadı'): self.assertIn(m, d['satir'][0]['sonuc'])
        with self.assertRaises(Conflict): s.yap('aktar', tur='bagis', paket=paket(L), uygun=3)
        r = s.yap('aktar', tur='bagis', paket=paket(L), uygun=2); self.assertEqual(len(r['degisen']['bagis']), 2)
        C = [B(2, '06.12.2026', 'ÖRN-011', 'A-1', 'Örnek Aile', 'Gıda', 6, 'GM-1'), B(3, '06.12.2026', 'ÖRN-011', 'A-2', 'Örnek Aile', 'Gıda', 5, 'GM-1'), B(4, '06.12.2026', 'ÖRN-010', 'A-2', 'Örnek Aile', 'Kış yardımı', 5, 'GM-2'), B(5, '06.12.2026', 'ÖRN-010', 'A-2', 'Örnek Aile', 'Gıda', 5, 'GM-1'), B(6, '06.12.2026', 'YOK', 'A', 'A', 'Gıda', 1, 'G'), B(7, '06.12.2026', 'ÖRN-011', 'A-1', 'Örnek Aile', 'GIDA', 6, 'GM-1')]
        d = s.aktar_denetle('ben', ROL, None, {'tur': 'cikis', 'paket': paket(C)}); m = {r['s']: r['sonuc'] for r in d['satir']}
        self.assertEqual((d['uygun'], m[3], m[4]), (1, 'Bu bağıştan 4 kart kaldı.', 'Bağışın şartı Gıda, Kış yardımı için verilemez.')); self.assertIn('başka bir bağışa', m[5]); self.assertIn('bağış yok', m[6]); self.assertIn('daha önce girilmiş', m[7])
        c = s.yap('aktar', tur='cikis', paket=paket(C), uygun=1)
        with self.assertRaises(Conflict): s.yap('geri_al', geri=r['islem'])
        s.yap('geri_al', geri=c['islem']); s.yap('geri_al', geri=r['islem']); self.assertEqual(len(s.oku(ROL, None)['bagis']), 3)

    def test_bozuk_paket(self):
        for v in (None, '', 'x', paket([]), paket({}), paket([[1, 2]]), paket([['a'] + [''] * 7]), paket([[1, None] + [''] * 6]), paket([[1] + [''] * 7] * 5001)): self.assertRaises(Invalid, sb.paket_ac, v)
        import base64, gzip; self.assertRaises(Invalid, sb.paket_ac, base64.b64encode(gzip.compress(b' ' * (sb.PAKET_ACIK + 1))).decode())


class Dosyalar(unittest.TestCase):
    def test_raporlar(self):
        try: import reportlab  # noqa: F401
        except ImportError: self.skipTest('reportlab yok')
        s, o = ornek(); d = dict(ara='', bas='', son='', sira='', yon=1); metin = lambda v: ''.join(zipfile.ZipFile(io.BytesIO(v)).read(n).decode() for n in zipfile.ZipFile(io.BytesIO(v)).namelist() if n.endswith('.xml'))
        for x in (s.bagis_raporu(ROL, None, o['nakit'], 'pdf'), s.bagis_raporu(ROL, None, o['bos'], 'pdf'), s.belge_raporu(ROL, None, d, 'pdf')): self.assertTrue(x[2].startswith(b'%PDF')); self.assertTrue(x[0].endswith('.pdf'))
        m = metin(s.bagis_raporu(ROL, None, o['kart'], 'xlsx')[2]); self.assertIn('GM-ÖRN-02', m); self.assertIn('10 × 2.500 TL', m)
        m = metin(s.belge_raporu(ROL, None, d, 'xlsx')[2]); self.assertIn('Teslim edilmedi', m); self.assertIn('alınan 11.500,5 TL, teslim edilen 4.000 TL, kalan 7.500,5 TL', m)
        m = metin(s.belge_raporu(ROL, None, {**d, 'ara': 'gm-örn-02'}, 'xlsx')[2]); self.assertIn('ÖRN-002', m); self.assertNotIn('ÖRN-001', m)
        for k in ({'sira': 'x'}, {'yon': 0}, {'bas': 'x'}, {'ara': 'x' * 121}): self.assertRaises(Invalid, s.belge_raporu, ROL, None, {**d, **k}, 'xlsx')
        self.assertRaises(Invalid, s.bagis_raporu, ROL, None, o['nakit'], 'doc'); self.assertRaises(Missing, s.bagis_raporu, ROL, None, kimlik(), 'pdf')

    def test_sablon(self):
        s, o = ornek(); s.sart('Eğitim', False, o['egitim'], 1)
        for tur in ('bagis', 'cikis'):
            ad, _, v = s.sablon(ROL, None, tur); z = zipfile.ZipFile(io.BytesIO(v)); self.assertIsNone(z.testzip()); m = z.read('xl/worksheets/sheet3.xml').decode(); self.assertIn('Gıda', m); self.assertNotIn('Eğitim', m); self.assertIn('Şartlar!$A$2:$A$3', z.read('xl/worksheets/sheet1.xml').decode())
        self.assertRaises(Missing, s.sablon, ROL, None, 'x'); self.assertRaises(Invalid, Servis().sablon, ROL, None, 'bagis')


if __name__ == '__main__':
    unittest.main()
