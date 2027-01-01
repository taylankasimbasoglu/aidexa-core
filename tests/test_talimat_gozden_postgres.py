"""EXA-150 kabul: talimatların gözden geçirme tarihi ve personelin Onayladıklarım listesi. Gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from datetime import timedelta
from uuid import uuid4
import psycopg
import hassas_ornek as O
import test_dokuman_postgres as D
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.okundu import Okundu
from aidexa_people.onayladiklarim import Onayladiklarim
from aidexa_people.talimat_gozden import TalimatGozden
from aidexa_people.teblig_okuma import TebligOkuma


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TalimatGozdenPostgres(unittest.TestCase):
    setUpClass = classmethod(D.DokumanPostgres.setUpClass.__func__)
    kisi, yetki, klasor, yaz, belge, satir, tablo = (getattr(D.DokumanPostgres, k) for k in ('kisi', 'yetki', 'klasor', 'yaz', 'belge', 'satir', 'tablo'))

    @classmethod
    def temizle(cls):
        with psycopg.connect(cls.owner) as c:
            c.execute('SET LOCAL session_replication_role=replica')
            for t in ('talimat_gozden', 'talimat_aralik', 'talimat_no', 'dokuman_onay', 'dokuman_erisim', 'dokuman_dosya'): c.execute('DELETE FROM aidexa_people.' + t)
            c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('dtalimat','dsablon','dklasor','dgrup','dkategori')"); c.execute('UPDATE aidexa_people.teblig_ayar SET gozden_ay=12')

    @classmethod
    def tearDownClass(cls): cls.temizle(); D.T.HassasPostgres.tearDownClass.__func__(cls)

    def setUp(self):
        D.DokumanPostgres.setUp(self); self.temizle(); self.yaz(('dkategori', self.kat, None, dict(ad='K' + self.x, acik='a', ic='file', okundu=True, on=True)), ('dklasor', self.kl, None, self.klasor()))
        self.g, self.ok, self.on = TalimatGozden(self.s, self.d), Okundu(self.s, self.d), Onayladiklarim(self.s, self.d, TebligOkuma(self.s, self.h)); self.p = self.kisi()

    def talimat(self, t=None, ver=None, surum='1.0', **k):
        t, i = t or str(uuid4()), str(uuid4())
        self.d.talimat(self.ik, i, dict(id=t, version=ver, data=dict(dict(ad='Talimat ' + t[:6], tur='kural', ozet='Özet', surum=surum, hedef=D.HEDEF, onay=True, sure=10, yeniden=True, on=True), **k), note='' if ver is None else 'Yeni bölüm eklendi', ad='t.pdf', icerik=O.b64(O.pdf())))
        return t, i

    def yayin(self, t, gun):
        with psycopg.connect(self.owner) as c: c.execute("UPDATE aidexa_people.hr_record SET data=jsonb_set(data,'{yayin}',to_jsonb(%s::text)) WHERE id=%s", (gun.isoformat(), t))

    def al(self, t): return self.d.listele(self.ik)['gozden'].get(t)
    def bildirim(self, kisi): return [r[0] for r in self.tablo("SELECT title FROM aidexa_people.calendar_notification WHERE subject=%s AND title LIKE 'Talimatı gözden%%'", kisi)]

    def test_tarih_aralik_ve_degisiklik_yok(self):
        t, i = self.talimat(); ay = lambda n: self.tablo('SELECT (%s::date+make_interval(months=>%s))::date', today(), n)[0][0]  # noqa: E731
        self.assertEqual((self.al(t)['sonraki'], self.al(t)['ozel'], self.al(t)['kontroller']), (ay(12), None, []))
        self.assertEqual(self.g.aralik(self.ik, t, {'ay': 6})['sonraki'], ay(6)); self.assertIsNone(self.g.aralik(self.ik, t, {'ay': 0})['sonraki']); self.assertEqual(self.g.aralik(self.ik, t, {'ay': None})['sonraki'], ay(12))
        for a in (-1, 121, '6', True):
            with self.subTest(a), self.assertRaises(Invalid): self.g.aralik(self.ik, t, {'ay': a})
        self.yayin(t, today() - timedelta(days=400)); self.assertLess(self.al(t)['kalan'], 0)
        r = self.g.tamam(self.ik, t, {'dosya': i, 'not': 'Mevzuata bakıldı'}); self.assertEqual((r['sonraki'], r['kontroller'][0]['gun'], r['kontroller'][0]['not']), (ay(12), today(), 'Mevzuata bakıldı'))
        with self.assertRaises(Conflict): self.g.tamam(self.ik, t, {'dosya': i, 'not': ''})
        with self.assertRaises(Conflict): self.g.tamam(self.ik, t, {'dosya': str(uuid4()), 'not': ''})
        with self.assertRaises(Missing): self.g.tamam(self.ik, str(uuid4()), {'dosya': i, 'not': ''})
        for f in (lambda: self.g.tamam(self.p, t, {'dosya': i, 'not': ''}), lambda: self.g.aralik(self.p, t, {'ay': 3})):
            with self.assertRaises(Forbidden): f()

    def test_gozden_gecirme_onay_istemez_yeni_surum_tarihi_yeniler(self):
        t, i = self.talimat(); self.ok.onayla(self.p, i, {}); self.yayin(t, today() - timedelta(days=350)); self.g.tamam(self.ik, t, {'dosya': i, 'not': ''})
        self.assertTrue(next(x for x in self.ok.benim(self.p)['items'] if x['id'] == i)['onaylandi'])
        self.yayin(t, today() - timedelta(days=350)); v = self.tablo('SELECT version FROM aidexa_people.hr_record WHERE id=%s', t)[0][0]; self.talimat(t, v, '1.1')
        self.assertGreater(self.al(t)['kalan'], 360)

    def test_ayar_bos_ve_yayindan_kalkan(self):
        t, _ = self.talimat()
        with psycopg.connect(self.owner) as c: c.execute('UPDATE aidexa_people.teblig_ayar SET gozden_ay=NULL')
        self.assertIsNone(self.al(t)['sonraki']); self.assertTrue(self.g.aralik(self.ik, t, {'ay': 3})['sonraki'])
        r = next(x for x in self.d.listele(self.ik)['items'] if x['id'] == t); self.yaz(('dtalimat', t, r['version'], dict(r['data'], on=False))); self.assertIsNone(self.al(t))
        with self.assertRaises(Conflict): self.g.aralik(self.ik, t, {'ay': 6})

    def test_hatirlatma_bir_kez(self):
        t, _ = self.talimat(); self.assertEqual(self.g.zamanla(), {'reviewDue': 0}); self.g.aralik(self.ik, t, {'ay': 1}); self.assertEqual(self.g.zamanla(), {'reviewDue': 0})
        self.g.aralik(self.ik, t, {'ay': None}); self.yayin(t, today() - timedelta(days=345)); self.assertLessEqual(self.al(t)['kalan'], 30)
        self.assertGreaterEqual(self.g.zamanla()['reviewDue'], 1); self.assertEqual(len(self.bildirim(self.ik)), 1); self.assertEqual(self.g.zamanla(), {'reviewDue': 0}); self.assertEqual(self.bildirim(self.p), [])
        self.yayin(t, today() - timedelta(days=500)); self.g.zamanla(); self.g.zamanla(); self.assertEqual(len(self.bildirim(self.ik)), 2)

    def test_kayit_degismez(self):
        t, i = self.talimat(); self.g.tamam(self.ik, t, {'dosya': i, 'not': ''})
        for q in ("UPDATE aidexa_people.talimat_gozden SET aciklama='x'", 'DELETE FROM aidexa_people.talimat_gozden'):
            with self.assertRaises(psycopg.Error), psycopg.connect(self.owner) as c: c.execute(q)

    def test_onayladiklarim_kalici(self):
        t, a = self.talimat(); self.ok.onayla(self.p, a, {}); al = lambda: {x['id']: x['durum'] for x in self.on.listele(self.p)['items']}  # noqa: E731
        x = self.on.listele(self.p)['items'][0]; self.assertEqual((x['cesit'], x['surum'], x['durum']), ('talimat', 'v1.0', 'yururlukte')); self.assertTrue(x['no'])
        _, b = self.talimat(t, 1, '1.1'); self.assertEqual(al(), {a: 'yenilendi'}); self.assertNotIn(a, [y['id'] for y in self.ok.benim(self.p)['items']])
        with self.assertRaises(Missing): self.ok.dosya(self.p, a, 'goruntule')
        self.assertEqual(self.on.dosya(self.p, a, 'goruntule')[2], O.pdf()); self.assertEqual(self.tablo('SELECT actor,islem FROM aidexa_people.dokuman_erisim WHERE dosya=%s', a), [(self.p, 'goruntule')])
        for k, i in ((self.p, b), (self.kisi(), a)):
            with self.assertRaises(Missing): self.on.dosya(k, i, 'goruntule')
        self.ok.onayla(self.p, b, {}); self.assertEqual(al(), {a: 'yenilendi', b: 'yururlukte'})
        r = next(y for y in self.d.listele(self.ik)['items'] if y['id'] == t); self.yaz(('dtalimat', t, r['version'], dict(r['data'], hedef=dict(D.HEDEF, tum=False, kisiler=[self.ik])))); self.assertEqual(al()[b], 'gorev_disi')
        self.yaz(('dtalimat', t, r['version'] + 1, dict(r['data'], on=False))); self.assertEqual(al(), {a: 'kalkti', b: 'kalkti'})
        self.assertEqual(self.on.listele(self.ik)['items'], [])

    def test_onaylanan_kurum_belgesi(self):
        a = self.belge(); self.ok.onayla(self.p, a, {}); al = lambda: {x['id']: (x['ad'], x['surum'], x['durum']) for x in self.on.listele(self.p)['items']}  # noqa: E731
        self.assertEqual(al(), {a: ('Yönetmelik', 'v1.0', 'yururlukte')}); self.belge(surum='2.0'); self.assertEqual(al()[a][2], 'yenilendi')
        r = next(y for y in self.d.listele(self.ik)['items'] if y['id'] == self.kl); self.yaz(('dklasor', self.kl, r['version'], dict(r['data'], on=False))); self.assertEqual(al()[a][2], 'kalkti'); self.assertTrue(self.on.dosya(self.p, a, 'indir'))


if __name__ == '__main__': unittest.main()
