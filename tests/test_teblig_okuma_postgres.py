"""EXA-133 kabul: tebliğin okunması ve onayı, ekler, kısa sınav, imzalı belge, sorular, izin, hatırlatma ve gecikme. Gerçek PostgreSQL; veriler uydurmadır."""
import base64, os, tempfile, unittest
from datetime import timedelta
from unittest import mock
from uuid import uuid4
import hassas_ornek as O
import test_teblig_postgres as T

if T.importlib.util.find_spec('psycopg'):
    import psycopg
    from aidexa_people import teblig_okuma as okuma_modul
    from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
    from aidexa_people.hassas import Hassas, Kapali, Kasa
    from aidexa_people.teblig_okuma import PARCA, TebligOkuma, son_gun

SINAV = [{'s': 'Kapı kaçta açılır?', 'o': ['08.00', '09.00'], 'd': 1}, {'s': 'Kart zorunlu mu?', 'o': ['Evet', 'Hayır'], 'd': 0}]


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TebligOkumaPostgres(unittest.TestCase):
    for _a in ('kok', 'rol', 'h', 'veri', 'taslak', 'al', 'yap', 'karar', 'onayda', 'yayinda', 's_no', 'liste', 'adlar', 'sql', 'istemci', 'cag'): locals()[_a] = getattr(T.TebligPostgres, _a)

    @classmethod
    def setUpClass(cls):
        cls.dizin = tempfile.TemporaryDirectory(); cls.yol = O.anahtar_yaz(os.path.join(cls.dizin.name, 'anahtar'), O.anahtar())

    @classmethod
    def tearDownClass(cls): cls.dizin.cleanup()

    def setUp(self):
        self.anahtar_sil(); T.TebligPostgres.setUp(self); self.o = TebligOkuma(self.s, Hassas(self.s, Kasa(self.yol)))

    def tearDown(self):
        with self.kok() as c: c.execute("UPDATE aidexa_people.teblig_ayar SET ana_sn=60,bilgi_sn=60,onay_sn=90,dosya_mb=NULL,amir_gun=1,ik_gun=3,izin_gun=3,gozden_ay=12")
        T.TebligPostgres.tearDown(self); self.anahtar_sil()

    def anahtar_sil(self):
        with self.kok() as c: c.execute('DELETE FROM aidexa_people.hassas_anahtar a WHERE NOT EXISTS(SELECT 1 FROM aidexa_people.teblig_dosya_parca p WHERE p.anahtar_no=a.anahtar_no) AND NOT EXISTS(SELECT 1 FROM aidexa_people.hassas_belge b WHERE b.anahtar_no=a.anahtar_no) AND NOT EXISTS(SELECT 1 FROM aidexa_people.hassas_deger d WHERE d.anahtar_no=a.anahtar_no)')

    def yukle(self, kim, veri, ad='Ek.pdf', tur='ek', teblig=None):
        i = str(uuid4()); n = self.o.baslat(self.k[kim], i, dict(ad=ad, boyut=len(veri)), tur, teblig)['parca']
        for x in range(n): r = self.o.parca(self.k[kim], i, x, dict(icerik=base64.b64encode(veri[x * PARCA:(x + 1) * PARCA]).decode()), tur, teblig)
        self.assertTrue(r['hazir']); return i

    def gecir(self, i, kim, sn=600):
        with self.kok() as c: c.execute("UPDATE aidexa_people.teblig_okuma SET acildi_at=acildi_at-make_interval(secs=>%s) WHERE teblig=%s AND subject=%s", (sn, i, self.k[kim]))

    def oku(self, i, kim, belge=None, yanitlar=None, sona=True): return self.o.onayla(self.k[kim], i, dict(belge=belge or i, sona=sona, yanitlar=yanitlar))
    def ac(self, i, kim, belge=None): return self.o.ac(self.k[kim], i, dict(belge=belge or i))['kalan']
    def tamamla(self, i, kim): self.ac(i, kim); self.gecir(i, kim); return self.oku(i, kim)
    def durum(self, i, kim): return next(k for k in self.al(i)['kisiler'] if k['subject'] == self.k[kim])
    def bildirimler(self, kim, bas): return self.sql("SELECT title FROM aidexa_people.calendar_notification WHERE subject=%s AND title LIKE %s", self.k[kim], bas + '%' + self.x + '%')

    def gunu(self, n):
        g = today() + timedelta(days=n)
        with mock.patch.object(okuma_modul, 'today', lambda: g): r = self.o.zamanla()
        self.assertEqual(r['noticeFailed'], 0); return r

    def izin(self, kim, bas, bit):
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,charged,status) VALUES(%s,%s,%s,%s,1,1,'approved')", (uuid4(), self.k[kim], today() + timedelta(days=bas), today() + timedelta(days=bit)))

    def test_yalniz_kendi_tebligi(self):
        i = self.yayinda(); t = self.taslak(); self.assertEqual([x['id'] for x in self.o.benim(self.k['d1'])['items']], [i]); self.assertEqual(self.o.benim(self.k['r1'])['items'], []); self.assertEqual(len(self.bildirimler('d1', 'Yeni tebliğ')), 1)
        for kim, x in (('r1', i), ('haz', i), ('d1', t), ('d1', str(uuid4()))):
            with self.subTest(kim=kim), self.assertRaises(Missing): self.o.oku(self.k[kim], x)
            with self.subTest(kim=kim), self.assertRaises(Missing): self.ac(x, kim)
        with self.assertRaises(Missing): self.ac(i, 'd1', str(uuid4()))

    def test_sure_ve_sona_kaydirma_sarti(self):
        i = self.yayinda(imza=False)
        with self.assertRaisesRegex(Conflict, 'Önce belgeyi açın'): self.oku(i, 'd1')
        self.assertEqual(self.ac(i, 'd1'), 60)
        with self.assertRaisesRegex(Conflict, 'saniye kaldı'): self.oku(i, 'd1')
        self.gecir(i, 'd1', 30); self.assertLessEqual(self.ac(i, 'd1'), 30)  # yeniden açmak süreyi baştan başlatmaz
        with self.assertRaisesRegex(Conflict, 'saniye kaldı'): self.oku(i, 'd1')
        self.gecir(i, 'd1', 31)
        with self.assertRaisesRegex(Conflict, 'sonuna kadar'): self.oku(i, 'd1', sona=False)
        self.assertTrue(self.oku(i, 'd1')['onay']); self.assertEqual(self.durum(i, 'd1')['durum'], 'tamam'); self.assertEqual(self.durum(i, 's1')['durum'], 'yeni'); self.assertEqual(self.sql('SELECT beyan FROM aidexa_people.teblig_onay WHERE teblig=%s', i), [('Okudum, anladım, kabul ediyorum',)])
        with self.assertRaises(Conflict): self.oku(i, 'd1')
        for q in ('UPDATE aidexa_people.teblig_onay SET beyan=%s', 'DELETE FROM aidexa_people.teblig_onay WHERE beyan<>%s'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q, ('x',))

    def test_ekler_ve_kisisi(self):
        a, b = self.yukle('haz', O.pdf(), 'Kılavuz.pdf'), self.yukle('haz', O.png(), 'Plan.png'); E = [dict(dosya=a, tip='bilgi', kime=None), dict(dosya=b, tip='onay', kime=self.b['depo'])]
        with self.assertRaises(Invalid): self.taslak('md', self.h(kisiler=['s1']), ekler=E)  # başkasının dosyası bağlanmaz
        i = self.onayda(ekler=E); self.assertEqual([(e['ad'], e['tip']) for e in self.al(i)['ekler']], [('Kılavuz', 'bilgi'), ('Plan', 'onay')])
        self.assertEqual(b''.join(self.o.yonetim_dosyasi(self.t, self.k['yet'], i, a)[3]), O.pdf()); self.karar('yet', i)
        self.assertEqual([len(self.o.oku(self.k[k], i)['belgeler']) for k in ('d1', 's1')], [3, 2]); self.assertEqual(self.o.oku(self.k['d1'], i)['belgeler'][2]['kalan'], 90)
        self.assertEqual(self.o.dosyam(self.k['d1'], i, b)[:2], ('Plan.png', 'image/png'))
        for kim, d in (('s1', b), ('r1', a), ('d1', str(uuid4()))):
            with self.subTest(kim=kim), self.assertRaises(Missing): self.o.dosyam(self.k[kim], i, d)
        self.ac(i, 'd1'); self.gecir(i, 'd1'); self.assertEqual(self.oku(i, 'd1'), {'onay': False, 'kalan': 2}); self.ac(i, 'd1', a); self.ac(i, 'd1', b); self.gecir(i, 'd1'); self.oku(i, 'd1', b); self.assertTrue(self.oku(i, 'd1', a)['onay'])
        with self.assertRaises(psycopg.errors.RaiseException), self.s.tx() as c: c.execute('DELETE FROM aidexa_people.teblig_ek WHERE teblig=%s', (i,))
        j = str(uuid4()); self.t.yeni_surum(self.k['haz'], j, dict(kaynak=i, version=self.s_no(i))); self.assertEqual(len(self.al(j, 'haz')['ekler']), 2)
        self.t.kaydet(self.k['haz'], j, dict(version=1, veri=self.veri(self.h(kisiler=['d1', 's1']), ekler=E[:1], degisiklik='Plan eki kalktı'))); self.yap('haz', j, 'gonder'); self.karar('yet', j)
        self.assertEqual({x['id']: x['durum'] for x in self.o.benim(self.k['d1'])['items']}[j], 'yeni')  # yeni sürüm yeniden onay ister
        self.assertEqual([x['id'] for x in self.o.benim(self.k['s1'])['items']], [j])
        with self.assertRaises(Conflict): self.ac(i, 's1')
        k = self.taslak(hedef=self.h(kisiler=['s1']), ekler=[dict(dosya=a, tip='bilgi', kime=self.b['depo'])])
        with self.assertRaisesRegex(Invalid, 'muhatap yok'): self.yap('haz', k, 'gonder')

    def test_kisa_sinav(self):
        for q in ([dict(SINAV[0], d=2)], [dict(SINAV[0], o=['tek'])], SINAV * 2):
            with self.subTest(q), self.assertRaises(Invalid): self.taslak(sinav=q)
        i = self.taslak(sinav=[dict(SINAV[0], s='')])
        with self.assertRaises(Invalid): self.yap('haz', i, 'gonder')
        i = self.yayinda(sinav=SINAV, imza=False); self.assertEqual(self.o.oku(self.k['d1'], i)['sinav'], [{'s': q['s'], 'o': q['o']} for q in SINAV]); self.ac(i, 'd1'); self.gecir(i, 'd1')
        self.assertEqual(self.oku(i, 'd1'), {'onay': False, 'kalan': 0, 'sinav': True}); self.assertEqual(self.oku(i, 'd1', yanitlar=[0, 0])['yanlis'], 1)
        for y in ([1], [1, None], 'x', [True, 0]):
            with self.subTest(y), self.assertRaises(Invalid): self.oku(i, 'd1', yanitlar=y)
        self.assertEqual(self.durum(i, 'd1')['durum'], 'okunuyor'); self.assertTrue(self.oku(i, 'd1', yanitlar=[1, 0])['onay'])

    def test_imzali_belge(self):
        i = self.yayinda(self.h(kisiler=['d1', 'r1']))
        with self.assertRaisesRegex(Conflict, 'Önce tebliği'): self.yukle('d1', O.pdf(), tur='imza', teblig=i)
        self.tamamla(i, 'd1'); self.assertEqual((self.durum(i, 'd1')['durum'], self.al(i)['biten']), ('imza', 0)); a = self.yukle('d1', O.png(), 'Ad Soyad.png', 'imza', i); b = self.yukle('d1', O.pdf(), 'x', 'imza', i); k = self.durum(i, 'd1'); self.assertEqual((k['durum'], k['dosya'], self.al(i)['biten']), ('tamam', b, 1))
        self.assertRegex(self.o.dosyam(self.k['d1'], i, a)[0], r'^imzali-DFD-TBL-.*\.png$'); self.assertEqual(b''.join(self.o.yonetim_dosyasi(self.t, self.k['amir'], i, b)[3]), O.pdf())
        with self.assertRaises(Missing): self.o.dosyam(self.k['r1'], i, b)
        with self.assertRaises(Missing): self.o.yonetim_dosyasi(self.t, self.k['md'], i, b)
        j = self.yayinda(imza=False); self.tamamla(j, 'd1')
        with self.assertRaisesRegex(Conflict, 'istenmiyor'): self.yukle('d1', O.pdf(), tur='imza', teblig=j)

    def test_dosya_parca_ve_sinir(self):
        v = b'%PDF-1.4\n' + os.urandom(2 * PARCA) + b'\n%%EOF\n'; i = self.yukle('haz', v); t = self.taslak(ekler=[dict(dosya=i, tip='bilgi', kime=None)]); ad, bicim, n, akis = self.o.yonetim_dosyasi(self.t, self.k['haz'], t, i); self.assertEqual((bicim, n, b''.join(akis)), ('application/pdf', len(v), v))
        self.assertFalse(any(b'%PDF' in bytes(r[0]) for r in self.sql('SELECT veri FROM aidexa_people.teblig_dosya_parca WHERE dosya=%s', i)))
        for v in (b'PK\x03\x04 word', b'%PDF-1.4 yarim', b'\x89PNG\r\n\x1a\nbozuk', b'<html>'):
            with self.subTest(v), self.assertRaises(Invalid): self.yukle('haz', v)
        k = str(uuid4()); self.o.baslat(self.k['haz'], k, dict(ad='a.pdf', boyut=PARCA + 5), 'ek'); g = lambda b: dict(icerik=base64.b64encode(b).decode())  # noqa: E731
        for sira, b in ((1, b'x' * 5), (0, b'%PDF-')):
            with self.subTest(sira), self.assertRaises(Invalid): self.o.parca(self.k['haz'], k, sira, g(b), 'ek')
        with self.assertRaises(Missing): self.o.parca(self.k['yet'], k, 0, g(b'%PDF-'), 'ek')
        with self.assertRaises(Invalid): self.taslak(ekler=[dict(dosya=k, tip='bilgi', kime=None)])  # yüklemesi bitmeyen dosya
        self.ayar(dosya_mb=1)
        with self.assertRaisesRegex(Invalid, 'geçersiz'): self.o.baslat(self.k['haz'], str(uuid4()), dict(ad='a.pdf', boyut=10 ** 18), 'ek')
        with self.assertRaisesRegex(Invalid, 'en çok 1 MB'): self.o.baslat(self.k['haz'], str(uuid4()), dict(ad='a.pdf', boyut=1048577), 'ek')
        with self.assertRaises(Kapali): TebligOkuma(self.s, Hassas(self.s, Kasa(None))).parca(self.k['haz'], k, 0, g(b'%PDF-' + b'x' * (PARCA - 5)), 'ek')
        bos = self.yukle('haz', O.pdf())
        with self.kok() as c: c.execute("UPDATE aidexa_people.teblig_dosya SET created_at=now()-interval '3 days' WHERE created_by=%s", (self.k['haz'],))
        self.gunu(0); self.assertEqual({str(r[0]) for r in self.sql('SELECT id FROM aidexa_people.teblig_dosya WHERE created_by=%s', self.k['haz'])}, {i}); self.assertNotEqual(bos, i)

    def ayar(self, **k):
        with self.s.tx() as c: a = dict(okuma_modul.ayar(c))
        return self.o.ayarla(self.k['haz'], dict(a, **k))

    def test_ayar(self):
        self.ayar(ana_sn=0, dosya_mb=None, gozden_ay=None); i = self.yayinda(imza=False); self.assertEqual(self.ac(i, 'd1'), 0); self.assertTrue(self.oku(i, 'd1')['onay'])
        for k in (dict(ana_sn=-1), dict(dosya_mb=0), dict(amir_gun=5, ik_gun=2), dict(izin_gun='3'), dict(gozden_ay=0), dict(gozden_ay=121)):
            with self.subTest(k), self.assertRaises(Invalid): self.ayar(**k)
        with self.assertRaises(Conflict): self.ayar(version=1)
        self.t.kurum_ayari(self.k['haz'])
        for kim in ('md', 'amir'):
            with self.subTest(kim), self.assertRaises(Forbidden): self.t.kurum_ayari(self.k[kim])

    def test_soru_ve_yanit(self):
        i = self.yayinda(); s = str(uuid4()); self.o.sor(self.k['d1'], i, s, dict(soru='Cumartesi de geçerli mi?')); self.assertEqual(len(self.bildirimler('haz', 'Tebliğ sorusu')), 1); self.assertEqual(self.o.oku(self.k['s1'], i)['sorular'], [])
        self.assertEqual(self.al(i, 'md')['sorular'], [])  # şube müdürü başka birimin sorusunu görmez
        with self.assertRaises(Conflict): self.t.yanitla(self.k['amir'], i, s, dict(yanit='x'))
        self.t.yanitla(self.k['haz'], i, s, dict(yanit='Evet')); self.assertEqual((self.o.oku(self.k['d1'], i)['sorular'][0]['yanit'], len(self.bildirimler('d1', 'Tebliğ sorunuz'))), ('Evet', 1))
        with self.assertRaises(Conflict): self.t.yanitla(self.k['haz'], i, s, dict(yanit='Hayır'))
        with self.assertRaises(Invalid): self.o.sor(self.k['d1'], i, str(uuid4()), dict(soru=' '))
        with self.assertRaises(Missing): self.o.sor(self.k['r1'], i, str(uuid4()), dict(soru='a'))

    def test_izin_suresi(self):
        g = lambda s: okuma_modul.today().fromisoformat(s)  # noqa: E731
        self.assertEqual(son_gun(g('2026-06-10'), [(g('2026-06-08'), g('2026-06-12'))], 3), g('2026-06-18'))  # cuma biten izin: dönüş pazartesi
        self.assertEqual(son_gun(g('2026-06-10'), [(g('2026-06-11'), g('2026-06-12'))], 3), g('2026-06-10')); self.assertEqual(son_gun(g('2026-06-10'), [(g('2026-06-09'), g('2026-06-09'))], 0), g('2026-06-10')); self.assertEqual(son_gun(g('2026-06-10'), [(g('2026-06-08'), g('2026-06-12')), (g('2026-06-15'), g('2026-06-19'))], 3), g('2026-06-25'))
        i = self.yayinda(self.h(kisiler=['d1', 'r1'])); self.izin('d1', 2, 10); g = today() + timedelta(days=6)
        with mock.patch.object(okuma_modul, 'today', lambda: g): self.assertEqual([self.durum(i, k)['durum'] for k in ('d1', 'r1')], ['izinli', 'gecikti'])
        self.gunu(6); self.assertEqual(len(self.bildirimler('amir', 'Tebliğ gecikti')), 1); self.assertIn('1 kişi', self.bildirimler('amir', 'Tebliğ gecikti')[0][0]); self.assertEqual(self.bildirimler('d1', 'Tebliği tamamlamanız'), [])

    def test_hatirlatma_ve_gecikme(self):
        i = self.yayinda(self.h(kisiler=['d1', 'r1']), son=(today() + timedelta(days=9)).isoformat(), imza=False); self.tamamla(i, 'r1')
        self.gunu(1); self.assertEqual(self.bildirimler('d1', 'Tebliği tamamlamanız'), [])
        for n, beklenen in ((2, 1), (3, 1), (9, 2), (9, 2)): self.gunu(n); self.assertEqual(len(self.bildirimler('d1', 'Tebliği tamamlamanız')), beklenen, n)
        self.assertEqual(self.bildirimler('r1', 'Tebliği tamamlamanız'), []); self.assertEqual(self.bildirimler('amir', 'Tebliğ gecikti'), [])
        self.gunu(10); self.gunu(11); self.assertEqual(len(self.bildirimler('amir', 'Tebliğ gecikti')), 1); self.assertEqual(self.sql('SELECT subject,tur FROM aidexa_people.teblig_uyari WHERE teblig=%s', i), [(self.k['d1'], 'amir')])
        self.gunu(12); self.assertEqual({r[1] for r in self.sql('SELECT subject,tur FROM aidexa_people.teblig_uyari WHERE teblig=%s', i)}, {'amir', 'ik'})
        self.yap('yet', i, 'cek', 'Yanlış yayın'); self.assertEqual(self.durum(i, 'd1')['durum'], 'kapandi')

    def test_elle_hatirlatma(self):
        i = self.yayinda(self.h(kisiler=['d1', 'r1']), imza=False); self.tamamla(i, 'r1'); self.assertEqual(self.t.hatirlat(self.k['haz'], i, {}), {'sent': 1, 'waiting': 1}); self.assertEqual(self.t.hatirlat(self.k['haz'], i, {})['sent'], 0)
        with self.assertRaises(Conflict): self.t.hatirlat(self.k['amir'], i, {})
        with self.assertRaises(Missing): self.t.hatirlat(self.k['md'], i, {})

    def test_uclar(self):
        P = '/admin/hr/notice-files/'; v = b'%PDF-1.4\n' + b'x' * PARCA + b'\n%%EOF\n'; i = str(uuid4())
        with mock.patch.dict(os.environ, AIDEXA_HASSAS_ANAHTAR_DOSYASI=self.yol):
            for kim in ('d1', 'amir'): self.assertEqual(self.cag(kim, 'PUT', P + i, dict(ad='a.pdf', boyut=9))[0], 403)
            self.assertEqual(self.cag('haz', 'PUT', P + i, dict(ad='Büyük.pdf', boyut=len(v)))[1]['parca'], 2)
            for x in (0, 1): s, j = self.cag('haz', 'PUT', P + '%s/%d' % (i, x), dict(icerik=base64.b64encode(v[x * PARCA:(x + 1) * PARCA]).decode())); self.assertEqual(s, 200, j)
            t = self.yayinda(ekler=[dict(dosya=i, tip='onay', kime=None)], metin='Uzun satır.\n' * 1500); s, j = self.cag('d1', 'GET', '/me/notices/' + t); self.assertEqual((s, len(j['belgeler']), 'kisiler' in j), (200, 2, False))
            r = self.istemci('d1').get(self.e.P + '/me/notices/%s/files/%s' % (t, i)); self.assertEqual((r.data, r.mimetype, r.headers['Content-Length']), (v, 'application/pdf', str(len(v)))); self.assertIn('sandbox', r.headers['Content-Security-Policy'])
            self.assertEqual(self.cag('r1', 'GET', '/me/notices/' + t)[0], 404); self.assertEqual(self.cag('r1', 'GET', '/me/notices/%s/files/%s' % (t, i))[0], 404)
            self.assertEqual(self.cag('d1', 'PUT', '/me/notices/%s/open' % t, dict(belge=t))[1]['kalan'], 60); self.assertEqual(self.cag('d1', 'PUT', '/me/notices/%s/ack' % t, dict(belge=t, sona=True, yanitlar=None))[0], 409)
            self.assertEqual(self.cag('md', 'PUT', '/admin/hr/notice-settings', dict(self.cag('haz', 'GET', '/admin/hr/notices')[1]['ayar']))[0], 403); self.assertEqual(self.cag('haz', 'PUT', '/admin/hr/notice-settings', dict(self.cag('haz', 'GET', '/admin/hr/notices')[1]['ayar'], amir_gun=2))[0], 200)
            self.assertEqual(self.cag('haz', 'PUT', '/admin/hr/notices/%s/remind' % t, {})[1]['sent'], 2)


if __name__ == '__main__': unittest.main()
