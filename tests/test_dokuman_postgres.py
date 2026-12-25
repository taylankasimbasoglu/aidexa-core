"""EXA-121 Doküman Yönetimi kabul: gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from uuid import uuid4
import psycopg
import hassas_ornek as O
import test_hassas_postgres as T
from aidexa_people.dokuman import Dokumanlar
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.hassas import Hassas, Kapali, Kasa

HEDEF = dict(tum=True, birimler=[], unvanlar=[], loks=[], kisiler=[])


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class DokumanPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        T.HassasPostgres.setUpClass.__func__(cls)
    @classmethod
    def tearDownClass(cls):
        with psycopg.connect(cls.owner) as c: c.execute('DELETE FROM aidexa_people.dokuman_erisim'); c.execute('DELETE FROM aidexa_people.dokuman_dosya'); c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('dtalimat','dsablon','dklasor','dgrup','dkategori')")
        T.HassasPostgres.tearDownClass.__func__(cls)
    kisi, yetki = T.HassasPostgres.kisi, T.HassasPostgres.yetki
    def setUp(self):
        T.HassasPostgres.setUp(self); self.d = Dokumanlar(self.s, self.h); self.yetki(self.ik); self.x = uuid4().hex[:8]; self.kat, self.kl = str(uuid4()), str(uuid4())
        self.yaz(('dkategori', self.kat, None, dict(ad='K' + self.x, acik='a', ic='file', okundu=True, on=True)), ('dklasor', self.kl, None, self.klasor()))
    def klasor(self, **k): return dict(dict(kat=self.kat, ad='F' + self.x, erisim=None, okundu='devral', aciklama='', on=True), **k)
    def yaz(self, *l, ik=False): return self.d.yapi(self.ik, dict(changes=[dict(kind=k, id=i, version=v, subject=None, sort=0, data=d) for k, i, v, d in l], topic='Yapı', summary='Deneme ' + self.x), ik)
    def belge(self, actor=None, ident=None, **k):
        i = ident or str(uuid4()); self.d.yukle(actor or self.ik, i, dict(dict(klasor=self.kl, surum='1.0', kitle=None, okundu=True, sablon=None, ad='Yönetmelik.docx', icerik=O.b64(O.pdf())), **k)); return i
    def pb(self, sub=None, actor=None, **k):
        i = str(uuid4()); self.d.personel(actor or self.ik, i, dict(dict(subject=sub or self.u, tur='Sözleşme', baslik='İş sözleşmesi', surum='1.0', imza=today().isoformat(), imzaTur='Islak imza', ad='imzali ad.pdf', icerik=O.b64(O.pdf())), **k)); return i
    def satir(self, i, actor=None): return next((r for r in self.d.listele(actor or self.ik)['dosyalar'] if str(r['id']) == i), None)
    def tablo(self, sorgu, *a):
        with psycopg.connect(self.owner) as c: return c.execute(sorgu, a).fetchall()

    def test_kurum_belgesi_sifreli_ve_kayitli(self):
        i = self.belge(); r = self.satir(i); self.assertEqual((r['dosya'], r['yer'], str(r['hedef']), r['kitle'], r['yaz']), ('Yönetmelik.pdf', 'klasor', self.kl, None, True)); self.assertNotIn('bilgi', r); self.assertNotIn('veri', r)
        (veri, bilgi), = self.tablo('SELECT veri,bilgi FROM aidexa_people.dokuman_dosya WHERE id=%s', i); self.assertNotIn(b'%PDF', bytes(veri)); self.assertNotIn(b'netmelik', bytes(bilgi))
        self.assertEqual(self.d.dosya(self.ik, i, 'goruntule'), ('Yönetmelik.pdf', 'application/pdf', O.pdf())); self.d.dosya(self.ik, i, 'indir')
        self.assertEqual(self.tablo('SELECT actor,islem FROM aidexa_people.dokuman_erisim WHERE dosya=%s ORDER BY id', i), [(self.ik, 'goruntule'), (self.ik, 'indir')])
        self.assertEqual([x['summary'].split(':')[0] for x in self.d.listele(self.ik)['log'][:3]], ['Belge indirildi', 'Belge görüntülendi', 'Belge yüklendi'])
        with self.assertRaises(Conflict): self.belge(ident=i)
        with self.assertRaises(Invalid): self.belge(icerik=O.b64(b'<html>'))
        with self.assertRaises(Invalid): self.belge(klasor=str(uuid4()))
        with self.assertRaises(Invalid): self.belge(kitle=[str(uuid4())])

    def test_gorev_yetkisi_olmadan_dosya_yok(self):
        i = self.belge(); s = self.kisi(); l = self.d.listele(s); self.assertEqual((l['dosyalar'], l['yaz']), ([], False)); self.assertIn('görev yetkisi', l['kapali'])
        for f in (lambda: self.d.dosya(s, i, 'goruntule'), lambda: self.belge(s), lambda: self.pb(actor=s), lambda: self.d.personel_degis(s, i, dict(version=1, action='void', reason='Deneme gerekçesi'))):
            with self.assertRaises(Forbidden): f()
        self.assertFalse(self.tablo('SELECT 1 FROM aidexa_people.dokuman_erisim WHERE dosya=%s', i))
        self.yetki(s, yaz=False); self.d.dosya(s, i, 'indir')
        with self.assertRaises(Forbidden): self.belge(s)

    def test_personel_belgesi_kapsam_ve_kendi_kaydi(self):
        i = self.pb(); k = self.kisi(1); j = self.pb(k); dar = self.kisi(); self.yetki(dar, birim=self.units[0]['id'])
        self.assertTrue(self.satir(i, dar)); self.assertIsNone(self.satir(j, dar)); self.assertFalse([x for x in self.d.listele(dar)['log'] if x['topic'] == k])
        for f in (lambda: self.d.dosya(dar, j, 'goruntule'), lambda: self.pb(k, dar), lambda: self.pb(self.ik), lambda: self.d.personel_degis(dar, j, dict(version=1, action='void', reason='Deneme gerekçesi'))):
            with self.assertRaises(Forbidden): f()
        self.d.dosya(dar, i, 'goruntule'); g = self.h.goruntulemeler(self.u)['items'][0]; self.assertEqual((g['actor'], g['alan_ad'], str(g['kayit'])), (dar, 'Personel belgesi (Doküman Yönetimi)', i))
        self.assertNotIn('İş sözleşmesi', ' '.join(x[0] for x in self.tablo('SELECT summary FROM aidexa_people.hr_record_log')))

    def test_personel_belgesi_duzenle_gecersiz(self):
        i = self.pb(); e = dict(version=1, action='edit', tur='Protokol', baslik='Araç protokolü', surum='1.1', imza='2026-01-05', imzaTur='Mobil imza')
        with self.assertRaises(Conflict): self.pb(baslik='İŞ SÖZLEŞMESİ')
        with self.assertRaises(Invalid): self.pb(surum='2.0', icerik=O.b64(O.png()))
        self.d.personel_degis(self.ik, i, e); r = self.satir(i); self.assertEqual((r['baslik'], r['tur'], r['dosya'], r['version']), ('Araç protokolü', 'Protokol', 'imzali ad.pdf', 2))
        with self.assertRaises(Conflict): self.d.personel_degis(self.ik, i, e)
        self.d.personel_degis(self.ik, i, dict(version=2, action='void', reason='Yanlış kişiye taranmış')); r = self.satir(i); self.assertEqual((r['gecerli'], r['neden']), (False, 'Yanlış kişiye taranmış'))
        with self.assertRaises(Conflict): self.d.personel_degis(self.ik, i, dict(e, version=3))
        self.assertEqual(self.d.dosya(self.ik, i, 'goruntule')[2], O.pdf()); self.pb(tur='Protokol', baslik='Araç protokolü', surum='1.1')

    def test_talimat_surumleri(self):
        t, a, b = (str(uuid4()) for _ in range(3)); v = dict(ad='Talimat ' + self.x, tur='kural', ozet='Özet', surum='1.0', hedef=HEDEF, onay=True, sure=10, yeniden=True, on=True)
        g = lambda i, ver, veri, **k: self.d.talimat(self.ik, i, dict(dict(id=t, version=ver, data=veri, note='' if ver is None else 'Yeni bölüm eklendi', ad='t.pdf', icerik=O.b64(O.pdf())), **k))  # noqa: E731
        with self.assertRaises(Invalid): g(a, None, v, icerik=O.b64(O.png()))
        al = lambda: next((r for r in self.d.listele(self.ik)['items'] if r['id'] == t), None); self.assertIsNone(al())  # noqa: E731
        g(a, None, v); r = al(); self.assertEqual((r['data']['dosya'], r['data']['yayin']), (a, today().isoformat()))
        for ver, s in ((1, '1.0'), (1, '0.9')):
            with self.assertRaises(Invalid): g(b, ver, dict(v, surum=s))
        with self.assertRaises(Conflict): g(b, 7, dict(v, surum='1.1'))
        g(b, 1, dict(v, surum='1.10')); self.assertEqual(al()['data']['dosya'], b); self.assertEqual([self.satir(i)['surum'] for i in (a, b)], ['1.0', '1.10']); self.assertEqual(self.satir(b)['not'], 'Yeni bölüm eklendi')
        for d in (dict(al()['data'], surum='3.0'), dict(al()['data'], dosya=a)):
            with self.assertRaises(Invalid): self.yaz(('dtalimat', t, 2, d))
        self.yaz(('dtalimat', t, 2, dict(al()['data'], on=False)))
        with self.assertRaises(Conflict): self.yaz(('dtalimat', t, 3, None))
        with self.assertRaises(Conflict): g(str(uuid4()), 3, dict(v, surum='2.0', on=False))
        with self.assertRaises(Invalid): self.yaz(('dtalimat', str(uuid4()), None, dict(al()['data'], ad='Dosyasız')))

    def test_dosyali_tanim_silinmez(self):
        g, s = str(uuid4()), str(uuid4()); self.yaz(('dgrup', g, None, dict(ad='G' + self.x, tur='Kişi grubu', uye=[self.u], on=True)), ('dsablon', s, None, dict(ad='S', klasor=self.kl, surum='1.0', dosya='a.xlsx', acik='', on=True)))
        i = self.belge(kitle=[g], sablon=s); self.assertEqual((self.satir(i)['kitle'], str(self.satir(i)['sablon'])), ([g], s))
        for k, j in (('dgrup', g), ('dsablon', s)):
            with self.subTest(k), self.assertRaises(Conflict): self.yaz((k, j, 1, None))
        with self.assertRaises(Conflict): self.yaz(('dsablon', s, 1, None), ('dklasor', self.kl, 1, None))
        self.yaz(('dklasor', self.kl, 1, self.klasor(on=False)))
        with self.assertRaises(Invalid): self.belge()
        self.assertTrue(self.d.dosya(self.ik, i, 'goruntule'))
        for u in (['yok-' + self.x], ['ik', 'yok-' + self.x]):
            with self.assertRaises(Invalid): self.yaz(('dgrup', str(uuid4()), None, dict(ad='Y' + self.x, tur='Görev yetkisi', uye=u, on=True)))
        self.yaz(('dgrup', str(uuid4()), None, dict(ad='Y' + self.x, tur='Görev yetkisi', uye=['ik'], on=True)))

    def test_anahtarsiz_kapali(self):
        i = self.belge(); d = Dokumanlar(self.s, Hassas(self.s, Kasa(''))); l = d.listele(self.ik); self.assertEqual(l['dosyalar'], []); self.assertIn('anahtar', l['kapali']); self.assertTrue(l['items'])
        with self.assertRaises(Kapali): d.dosya(self.ik, i, 'indir')
        with self.assertRaises(Kapali): d.yukle(self.ik, str(uuid4()), dict(klasor=self.kl, surum='1.0', kitle=None, okundu=True, sablon=None, ad='a.pdf', icerik=O.b64(O.pdf())))
        with self.assertRaises(Missing): self.d.dosya(self.ik, str(uuid4()), 'indir')

    def test_uygulama_rolu_silemez_ve_dosyayi_degistiremez(self):
        i = self.belge()
        for q in ('DELETE FROM aidexa_people.dokuman_dosya WHERE id=%s', "UPDATE aidexa_people.dokuman_dosya SET veri=veri WHERE id=%s", 'UPDATE aidexa_people.dokuman_dosya SET subject=subject WHERE id=%s', 'DELETE FROM aidexa_people.dokuman_erisim WHERE dosya=%s'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with self.s.tx() as c: c.execute(q, (i,))


if __name__ == '__main__': unittest.main()
