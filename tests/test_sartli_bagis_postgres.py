"""EXA-137: Şartlı Bağış uçları; gerçek uç ve gerçek PostgreSQL (GitHub kontrolünde, tek kullanımlık veritabanı). Adlar uydurmadır."""
import os, threading, unittest
import psycopg
from aidexa_people import yetki_kapi as kapi
from sartli_bagis_fixture import kimlik, paket

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
ROL = ('portal-access', 'access-restricted-donation')
UC = '/sartli-bagis'


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class SartliPostgres(unittest.TestCase):
    kok, rol, al = (T.Uygulama.kok, T.Uygulama.rol, T.Uygulama.al) if HAZIR else (None,) * 3

    def setUp(self): T.Uygulama.setUp(self); self.duzen(False); self.temizle(); self.sart = kimlik(); self.yaz('PUT', '/sart/' + self.sart, dict(version=None, ad='Gıda', aktif=True))
    def tearDown(self): self.temizle(); T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            for t in ('gecmis', 'cikis', 'bagis', 'sart'): c.execute('DELETE FROM aidexa_people.sartli_' + t)

    def duzen(self, etkin):
        with self.kok() as c: c.execute('UPDATE aidexa_people.yetki_duzeni SET durum=%s', ('etkin' if etkin else 'hazirlik',))

    def istemci(self, kim='ben', roller=ROL):
        c = T.Uygulama.istemci(self, kim, roller); c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; return c

    def yaz(self, yontem, yol, d, kod=200, c=None):
        r = (c or self.istemci()).open(self.e.P + UC + yol, method=yontem, json={'islem': kimlik(), **d}, headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return r.get_json()

    def bagis(self, i=None, kod=200, **d): i = i or kimlik(); return i, self.yaz('PUT', '/bagis/' + i, dict(dict(version=None, tur='nakit', tarih='2026-12-01', no='ÖRN-001', bId='B-1', bAd='Örnek Bağışçı', sart=self.sart, adet=None, tutar=1000.5), **d), kod)
    def cikis(self, b, i=None, kod=200, c=None, **d): i = i or kimlik(); return i, self.yaz('PUT', '/cikis/' + i, dict(dict(version=None, amac=self.sart, bagis=b, tarih='2026-12-05', aId='A-1', aAd='Örnek Aile', miktar=600, makbuz='GM-1'), **d), kod, c)
    def oku(self, c=None): return self.al(c or self.istemci(), UC)

    def test_bagis_ver_duzelt_sil_geri_al(self):
        b, r = self.bagis(); self.assertEqual(r['degisen']['bagis'][0]['miktar'], 1000.5); c, _ = self.cikis(b); k, _ = self.bagis(no='ÖRN-002', tur='kart', adet=10, tutar=2500)
        self.assertEqual(self.bagis(no='örn-002', kod=400)[1]['code'], 'no'); self.assertEqual(self.cikis(b, kod=400)[1]['code'], 'miktar'); self.assertEqual(self.cikis(k, miktar=1, kod=400)[1]['code'], 'makbuz')
        self.assertEqual(self.bagis(b, version=1, tutar=500, kod=400)[1]['code'], 'tutar'); self.bagis(b, version=1, tutar=900); self.bagis(b, version=1, tutar=901, kod=409)
        self.yaz('DELETE', '/bagis/' + b, dict(version=2), 409); s = self.yaz('DELETE', '/cikis/' + c, dict(version=1)); self.assertEqual(self.oku()['cikis'], [])
        self.yaz('POST', '/geri-al', dict(geri=s['islem'])); self.assertEqual([(x['id'], x['miktar'], x['makbuz']) for x in self.oku()['cikis']], [(c, 600, 'GM-1')]); self.yaz('POST', '/geri-al', dict(geri=s['islem']), 409)
        with self.kok() as q:
            self.assertEqual([x[0] for x in q.execute('SELECT konu FROM aidexa_people.sartli_gecmis ORDER BY id')], ['sart', 'bagis', 'cikis', 'bagis', 'bagis', 'cikis_sil', 'geri'])
            self.assertEqual([(float(e), float(y), kim) for e, y, kim in q.execute("SELECT eski->>'tutar',yeni->>'tutar',kim FROM aidexa_people.sartli_gecmis WHERE konu='bagis' AND eski IS NOT NULL")], [(1000.5, 900, self.k['ben'])])
            self.assertGreaterEqual(q.execute("SELECT count(*) FROM aidexa_people.audit WHERE actor=%s AND action LIKE 'sartli.%%'", (self.k['ben'],)).fetchone()[0], 7)

    def test_araya_giren_verme_geri_almayi_durdurur(self):
        b, _ = self.bagis(); s2 = kimlik(); self.yaz('PUT', '/sart/' + s2, dict(version=None, ad='Eğitim', aktif=True)); _, r = self.bagis(b, version=1, sart=s2); self.cikis(b, amac=s2, miktar=1); self.yaz('POST', '/geri-al', dict(geri=r['islem']), 409)
        self.assertIsNone(self.bagis(b, version=2, sart=s2)[1]['islem'])

    def test_ayni_anda_gelen_iki_verme_kalani_asamaz(self):
        b, _ = self.bagis(); L = [self.istemci() for _ in range(4)]; kod = []
        def ver(c, n): kod.append(c.put(self.e.P + UC + '/cikis/' + kimlik(), json=dict(islem=kimlik(), version=None, amac=self.sart, bagis=b, tarih='2026-12-05', aId='A-%d' % n, aAd='Örnek Aile', miktar=600, makbuz='GM-%d' % n), headers=self.e.H).status_code)
        T_ = [threading.Thread(target=ver, args=(c, n)) for n, c in enumerate(L)]; [t.start() for t in T_]; [t.join() for t in T_]
        self.assertEqual(sorted(kod), [200, 400, 400, 400]); self.assertEqual(len(self.oku()['cikis']), 1)

    def test_aktarim_ve_dosyalar(self):
        p = paket([[n, '05.12.2026', 'ÖRN-%d' % n, 'B-%d' % n, 'Örnek Bağışçı %d' % n, 'Gıda', '', '1.250,50'] for n in range(2, 5002)]); self.assertGreater(len(p), 16384)  # genel 16 KB sınırı bu uçta geçerli değildir
        c = self.istemci(); r = c.post(self.e.P + UC + '/aktar/denetle', json=dict(tur='bagis', paket=p), headers=self.e.H); self.assertEqual((r.status_code, r.get_json()['uygun'], r.get_json()['hatali']), (200, 5000, 0))
        r = self.yaz('POST', '/aktar', dict(tur='bagis', paket=p, uygun=5000)); self.assertEqual(len(self.oku()['bagis']), 5000); b = r['degisen']['bagis'][0]['id']
        for yol, bas in (('/rapor/bagis/%s/pdf' % b, b'%PDF'), ('/rapor/bagis/%s/xlsx' % b, b'PK'), ('/sablon/bagis', b'PK'), ('/sablon/cikis', b'PK')): r2 = c.get(self.e.P + UC + yol); self.assertEqual((r2.status_code, r2.data[:len(bas)]), (200, bas), yol); self.assertIn('attachment', r2.headers['Content-Disposition'])
        r2 = c.post(self.e.P + UC + '/rapor/belge/xlsx', json=dict(ara='', bas='', son='', sira='', yon=1), headers=self.e.H); self.assertEqual((r2.status_code, r2.data[:2]), (200, b'PK'))
        self.yaz('POST', '/geri-al', dict(geri=r['islem'])); self.assertEqual(self.oku()['bagis'], [])

    def test_yetki(self):
        b, _ = self.bagis()
        for r in (('portal-access',), ('portal-access', 'access-occupational-safety')):
            c = self.istemci(roller=r); self.al(c, UC, 403); self.al(c, UC + '/rapor/bagis/%s/pdf' % b, 403); self.cikis(b, kod=403, c=c)
        self.assertEqual(self.istemci().put(self.e.P + UC + '/sart/' + kimlik(), json=dict(islem=kimlik(), version=None, ad='x', aktif=True), headers={'Origin': 'https://kotu.example'}).status_code, 403)
        self.duzen(True); self.rol('ben', 's', screens={'app/restricted-donation/tahsis': 1}); self.rol('ast', 'y', screens={'app/restricted-donation/tahsis': 2})
        c = self.istemci('ben', ('portal-access',)); r = self.oku(c); self.assertEqual((r['yaz'], r['neden'], len(r['bagis'])), (False, kapi.SALT, 1)); self.cikis(b, kod=403, c=c); self.yaz('DELETE', '/bagis/' + b, dict(version=1), 403, c)
        self.cikis(b, c=self.istemci('ast', ('portal-access',)))

    def test_calisma_rolu_gecmisi_degistiremez(self):
        for q in ('UPDATE aidexa_people.sartli_gecmis SET kim=kim', 'DELETE FROM aidexa_people.sartli_gecmis'):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q)


if __name__ == '__main__': unittest.main()
