"""A-272: anahtar yedeği. Dosya biçimi, parola kuralı, geri yükleme aracı ve uçların yetkisi. Anahtarlar bu testte üretilir."""
import base64, json, os, stat, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aidexa_people import anahtar_yedek as Y
from aidexa_people.domain import Invalid
KOK = Path(__file__).resolve().parents[1]; PAROLA = 'deneme parolası 42'


class Dosya(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.k = [os.urandom(32), os.urandom(32)]; cls.d = Y.kilitle(cls.k, PAROLA)

    def test_butun_satirlar_sirasiyla_doner(self): self.assertEqual(Y.coz(self.d, PAROLA), self.k)

    def test_dosyada_acik_anahtar_ve_parola_yok(self):
        for k in self.k:
            for iz in (k, base64.b64encode(k), k.hex().encode()): self.assertNotIn(iz, self.d)
        self.assertNotIn(PAROLA.encode(), self.d); self.assertEqual(set(json.loads(self.d)), {'bicim', 'tarih', 'kdf', 'tuz', 'nonce', 'veri'})
        self.assertNotEqual(self.d, Y.kilitle(self.k, PAROLA))

    def test_yanlis_parola_ve_bozuk_dosya(self):
        d = json.loads(self.d); bozuk = [self.d[:-40], b'', b'[]', b'\xff\xfe', b'x' * (Y.DOSYA_BAYT + 1), b'[' * 20000]
        for alan, deger in (('tarih', '2020-01-01T00:00:00+00:00'), ('bicim', 'baska/1'), ('tuz', 'AAAA'), ('nonce', None), ('veri', 'AAAA'), ('kdf', {**Y.KDF, 'n': 2 ** 24}), ('kdf', {**Y.KDF, 'n': 2})): bozuk.append(json.dumps({**d, alan: deger}).encode())
        for b in bozuk:
            with self.subTest(b[:60]), self.assertRaises(Y.Acilamadi): Y.coz(b, PAROLA)
        with self.assertRaises(Y.Acilamadi) as e: Y.coz(self.d, PAROLA + 'x')
        self.assertNotIn(PAROLA, str(e.exception))

    def test_ozet_anahtar_degisince_degisir(self):
        a, b = ('a' * 16, b''), ('b' * 16, b''); self.assertEqual(len({Y.ozet([a]), Y.ozet([b]), Y.ozet([a, b]), Y.ozet([b, a])}), 4)

    def test_parola_kurali(self):
        self.assertEqual(Y.parola_oku('x' * 12), 'x' * 12)
        for v in (None, 123456789012, '', 'x' * 11, 'x' * 257, ' ' + 'x' * 12, 'x' * 12 + '\n', 'x' * 6 + '\0' + 'x' * 6, 'x' * 12 + '\ud800'):
            with self.subTest(v), self.assertRaises(Invalid): Y.parola_oku(v)

    def test_geri_yukleme(self):
        with tempfile.TemporaryDirectory() as t:
            y, h = Path(t, 'a.yedek'), Path(t, 'anahtar'); y.write_bytes(self.d)
            with self.assertRaises(Y.Acilamadi): Y.geri_yukle(y, h, 'yanlis parola 1')
            self.assertFalse(h.exists()); self.assertEqual(Y.geri_yukle(y, h, PAROLA), 2)
            self.assertEqual(stat.S_IMODE(h.stat().st_mode), 0o400)
            from aidexa_people.hassas import Kasa
            self.assertEqual([k for _, k in Kasa(str(h)).anahtarlar()], self.k)
            with self.assertRaises(FileExistsError): Y.geri_yukle(y, h, PAROLA)
            with mock.patch('getpass.getpass', return_value=PAROLA), mock.patch('builtins.print') as p: Y.main(['geri-yukle', str(y), str(Path(t, 'b'))])
            self.assertNotIn(base64.b64encode(self.k[0]).decode(), str(p.call_args_list))
            with mock.patch('getpass.getpass', return_value=PAROLA), self.assertRaises(SystemExit) as e: Y.main(['geri-yukle', str(y), str(h)])
            self.assertIn('zaten var', str(e.exception))

    def test_arac_veritabani_ve_web_kutuphanesi_istemez(self):
        r = subprocess.run([sys.executable, '-c', "import sys;sys.modules['psycopg']=sys.modules['flask']=None;import aidexa_people.anahtar_yedek as y;y.main([])"], cwd=KOK, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1); self.assertIn('Kullanım', r.stderr)


class Uclar(unittest.TestCase):
    P = '/panel/people-v1/admin/sifreli'
    def istemci(self, **kw):
        from test_ik_erisim import ERISIM, YONETICI, make
        return make([ERISIM, YONETICI], **kw)
    def al(self, c, d=None, **h):
        from test_ik_erisim import H
        return c.post(self.P + '/yedek', json=d or {'parola': PAROLA}, headers={**H, **h})

    def test_taze_sifre_gerekir(self):
        """Kayan pencere açık olsa da 5 dakikadan eski giriş yedek almaya yetmez; hiçbir şey yazılmaz."""
        for yas, izin in ((10, True), (290, True), (310, False), (3600, False)):
            with self.subTest(yas), mock.patch.object(Y.AnahtarYedek, 'yedekle', return_value=('a.yedek', b'dosya')) as f:
                c = self.istemci(auth_age=yas); c.application.extensions['aidexa_admin_session_v1'] = {'seen': time.time, 'max_age': lambda: 7200, 'touch': lambda: None}
                r = self.al(c); self.assertEqual(f.called, izin)
                if izin: self.assertEqual((r.status_code, r.data, r.headers['Content-Disposition']), (200, b'dosya', 'attachment; filename=a.yedek')); self.assertIn('no-store', r.headers['Cache-Control'])
                else: self.assertEqual((r.status_code, r.get_json()['code']), (403, 'yeniden_dogrula'))

    def test_baska_kaynaktan_ve_csrfsiz_istek(self):
        with mock.patch.object(Y.AnahtarYedek, 'yedekle') as f, mock.patch.object(Y.AnahtarYedek, 'denetle') as d:
            c = self.istemci()
            for h in ({'Origin': 'https://baska.test'}, {'X-CSRF-Token': 'd' * 32}, {'X-CSRF-Token': ''}, {'Sec-Fetch-Site': 'cross-site'}): self.assertEqual(self.al(c, **h).status_code, 403)
            self.assertEqual(c.post(self.P + '/denetle', json={}).status_code, 403); f.assert_not_called(); d.assert_not_called()

    def test_bildirim_yalniz_portal_yoneticisine(self):
        from test_ik_erisim import ERISIM, P, YONETICI, make
        for roller, var in (([ERISIM, YONETICI], True), ([ERISIM], False)):
            with self.subTest(roller), mock.patch.object(Y.AnahtarYedek, 'bildirimler', return_value=[{'id': 1, 'message': 'x'}]):
                st = mock.MagicMock(); st.snapshot.return_value = {}; r = make(roller, store=st).get(P + '/me'); self.assertEqual(r.status_code, 200); self.assertEqual('adminNotices' in r.get_json(), var)

    def test_ekran_dosyasi_sunulur_ve_imaja_girer(self):
        self.assertIn("'sifreli.js'", (KOK / 'portal/admin_backend.py').read_text(encoding='utf-8')); self.assertIn('portal/sifreli.js', (KOK / 'portal/Dockerfile').read_text(encoding='utf-8'))
        js = (KOK / 'portal/sifreli.js').read_text(encoding='utf-8'); self.assertNotIn('localStorage', js); self.assertEqual(js.count('sessionStorage.setItem'), 1)


if __name__ == '__main__': unittest.main()
