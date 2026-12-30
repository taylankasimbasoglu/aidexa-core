"""EXA-130: Giyim Performans uçları; gerçek uç ve gerçek PostgreSQL (GitHub kontrolünde, tek kullanımlık veritabanı)."""
import os, unittest
import psycopg
from aidexa_people import yetki_kapi as kapi

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
ROL = ('portal-access', 'access-clothing-performance')
UC = '/giyim-performans'
Y28 = dict(hedef=10, arefe=False, ramazan='2028-02-26', kurban='2028-05-05')


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class GiyimPostgres(unittest.TestCase):
    kok, rol, al = (T.Uygulama.kok, T.Uygulama.rol, T.Uygulama.al) if HAZIR else (None,) * 3

    def setUp(self): T.Uygulama.setUp(self); self.duzen(False); self.temizle()
    def tearDown(self): self.temizle(); T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            for t in ('giyim_gecmis', 'giyim_hafta', 'giyim_yil WHERE yil>2027'): c.execute('DELETE FROM aidexa_people.' + t)
            c.execute("UPDATE aidexa_people.giyim_yil SET hedef=9,arefe=true,resmi=NULL,kapali='[]',version=1,updated_by=NULL")
            c.execute("UPDATE aidexa_people.giyim_ayar SET hedef_renk='#1d63ed',verilen_renk='#c2410c',version=1,updated_by=NULL")

    def duzen(self, etkin):
        with self.kok() as c: c.execute('UPDATE aidexa_people.yetki_duzeni SET durum=%s', ('etkin' if etkin else 'hazirlik',))

    def istemci(self, kim='ben', roller=ROL):
        c = T.Uygulama.istemci(self, kim, roller); c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; return c

    def yaz(self, yontem, yol, d, kod=200, c=None):
        r = (c or self.istemci()).open(self.e.P + UC + yol, method=yontem, json=d, headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return r.get_json()

    def oku(self, c=None): r = self.al(c or self.istemci(), UC); return r, {y['yil']: y for y in r['yillar']}
    def gecmis(self):
        with self.kok() as c: return c.execute('SELECT yil,konu,eski,yeni,kim FROM aidexa_people.giyim_gecmis ORDER BY id').fetchall()

    def test_baslangic_yili(self):
        r, y = self.oku(); self.assertTrue(r['yaz']); self.assertEqual(list(y), [2027])
        self.assertEqual({k: y[2027][k] for k in ('hedef', 'arefe', 'ramazan', 'kurban', 'resmi', 'kapali', 'version', 'giris')},
                         dict(hedef=9, arefe=True, ramazan='2027-03-09', kurban='2027-05-16', resmi=None, kapali=[], version=1, giris={}))

    def test_hafta_yaz_degistir_sil_cakisma(self):
        h = '/hafta/2027-01-04'
        self.yaz('PUT', h, dict(eski=None, adet=50)); self.yaz('PUT', h, dict(eski=None, adet=50))  # aynı istek ikinci kez gelirse tek kayıt
        self.assertEqual(self.oku()[1][2027]['giris'], {'2027-01-04': 50}); self.assertEqual(len(self.gecmis()), 1)
        self.assertIn('değiştirildi', self.yaz('PUT', h, dict(eski=None, adet=60), 409)['error']); self.assertEqual(self.oku()[1][2027]['giris'], {'2027-01-04': 50})
        self.yaz('PUT', h, dict(eski=50, adet=0)); self.assertEqual(self.oku()[1][2027]['giris'], {'2027-01-04': 0}); self.yaz('PUT', h, dict(eski=0, adet=None)); self.assertEqual(self.oku()[1][2027]['giris'], {})
        self.assertEqual([(x[2]['adet'], x[3]['adet'], x[4]) for x in self.gecmis()], [(None, 50, self.k['ben']), (50, 0, self.k['ben']), (0, None, self.k['ben'])])
        with self.kok() as c: self.assertEqual(c.execute("SELECT count(*) FROM aidexa_people.audit WHERE actor=%s AND target='giyim-performans:2027' AND action='giyim.hafta'", (self.k['ben'],)).fetchone()[0], 3)
        for yol, d in ((h, dict(eski=None, adet=-1)), (h, dict(eski=None, adet=1.5)), (h, dict(adet=1)), ('/hafta/2027-01-05', dict(eski=None, adet=1)), ('/hafta/2027-08-01', dict(eski=None, adet=1))): self.yaz('PUT', yol, d, 400)
        self.yaz('PUT', '/hafta/2028-01-03', dict(eski=None, adet=1), 404)

    def test_tatil_ve_ayar_surumu(self):
        L = [dict(t='2027-01-01', ad='Yılbaşı', yarim=False)]; K = [dict(t='2027-05-05', ad='İdari izin')]
        self.assertEqual(self.yaz('PUT', '/yil/2027/tatil', dict(version=1, resmi=L, kapali=K))['version'], 2)
        self.assertEqual(self.yaz('PUT', '/yil/2027/tatil', dict(version=1, resmi=L, kapali=K))['version'], 2)
        self.yaz('PUT', '/yil/2027/tatil', dict(version=1, resmi=None, kapali=[]), 409); self.yaz('PATCH', '/yil/2027', dict(version=1, hedef=12, arefe=True), 409)
        self.assertEqual(self.yaz('PATCH', '/yil/2027', dict(version=2, hedef=12, arefe=False))['version'], 3)
        y = self.oku()[1][2027]; self.assertEqual((y['resmi'], y['kapali'], y['hedef'], y['arefe'], y['version']), (L, K, 12, False, 3))
        self.yaz('PUT', '/yil/2027/tatil', dict(version=3, resmi=None, kapali=K)); self.assertIsNone(self.oku()[1][2027]['resmi']); self.assertEqual([x[1] for x in self.gecmis()], ['tatil', 'ayar', 'tatil'])
        self.yaz('PUT', '/yil/2027/tatil', dict(version=4, resmi=None, kapali=[dict(t='2028-05-05', ad='x')]), 400)

    def test_grafik_renkleri(self):
        self.assertEqual(self.oku()[0]['renk'], dict(hedef='#1d63ed', verilen='#c2410c', version=1)); d = dict(version=1, hedef='#6d28d9', verilen='#c2410c')
        for _ in range(2): self.assertEqual(self.yaz('PUT', '/renk', d)['version'], 2)
        self.yaz('PUT', '/renk', dict(d, hedef='#15803d'), 409); self.yaz('PUT', '/renk', dict(d, version=2, hedef='#c2410c'), 400); self.yaz('PUT', '/renk', dict(d, version=2, hedef='#ffffff'), 400)
        self.assertEqual(self.oku()[0]['renk'], dict(hedef='#6d28d9', verilen='#c2410c', version=2)); self.assertEqual([(x[0], x[1]) for x in self.gecmis()], [(None, 'renk')])

    def test_yil_acma(self):
        self.yaz('PUT', '/yil/2029', dict(Y28, ramazan='2029-02-14', kurban='2029-04-24'), 400)  # sırayla açılır
        self.yaz('PUT', '/hafta/2027-01-04', dict(eski=None, adet=50)); once = self.oku()[1][2027]
        self.yaz('PUT', '/yil/2028', Y28); self.yaz('PUT', '/yil/2028', Y28); self.yaz('PUT', '/yil/2028', dict(Y28, hedef=11), 409)
        y = self.oku()[1]; self.assertEqual(y[2027], once); self.assertEqual({k: y[2028][k] for k in Y28}, Y28); self.assertEqual([x[1] for x in self.gecmis()], ['hafta', 'yil_ac'])

    def test_yetki(self):
        for r in (('portal-access',), ('portal-access', 'access-occupational-safety')):
            c = self.istemci(roller=r); self.al(c, UC, 403); self.yaz('PUT', '/hafta/2027-01-04', dict(eski=None, adet=1), 403, c)
        self.assertEqual(self.istemci().put(self.e.P + UC + '/hafta/2027-01-04', json=dict(eski=None, adet=1), headers={'Origin': 'https://kotu.example'}).status_code, 403)
        self.duzen(True); self.rol('ben', 's', screens={'app/clothing-performance/hedefler': 1}); self.rol('ast', 'y', screens={'app/clothing-performance/hedefler': 2})
        c = self.istemci('ben', ('portal-access',)); r = self.oku(c)[0]; self.assertEqual((r['yaz'], r['neden']), (False, kapi.SALT))
        for yontem, yol, d in (('PUT', '/hafta/2027-01-04', dict(eski=None, adet=1)), ('PATCH', '/yil/2027', dict(version=1, hedef=1, arefe=True)), ('PUT', '/yil/2027/tatil', dict(version=1, resmi=None, kapali=[])), ('PUT', '/yil/2028', Y28), ('PUT', '/renk', dict(version=1, hedef='#6d28d9', verilen='#c2410c'))): self.yaz(yontem, yol, d, 403, c)
        self.assertEqual(self.gecmis(), []); self.yaz('PUT', '/hafta/2027-01-04', dict(eski=None, adet=1), c=self.istemci('ast', ('portal-access',)))

    def test_calisma_rolu_gecmisi_degistiremez(self):
        self.yaz('PUT', '/hafta/2027-01-04', dict(eski=None, adet=5))
        for q in ('UPDATE aidexa_people.giyim_gecmis SET kim=kim', 'DELETE FROM aidexa_people.giyim_gecmis', 'DELETE FROM aidexa_people.giyim_yil'):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q)


if __name__ == '__main__': unittest.main()
