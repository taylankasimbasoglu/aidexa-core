"""EXA-118: Beden Ölçü bağımsız denetiminde bulunan hatalar; gerçek PostgreSQL (CI). Bütün aileler uydurmadır."""
import unittest
import psycopg
from aidexa_people.beden_olcu import kurallar as K
from test_beden_olcu_postgres import Ortak, fert, form


class Kural(unittest.TestCase):
    def test_kontrol_nedeni_ad_tasimaz(self):
        l = [{'ad': 'Aoi Sato', **{k: 'M' for k in ('ust', 'alt', 'ayak', 'ic', 'mont', 'bBez', 'hBez')}}, *({'ad': ad, 'ust': 'UNKNOWN', 'alt': '', 'ayak': '', 'ic': '', 'mont': '', 'bBez': '', 'hBez': ''} for ad in ('Ren Sato', 'Mei Sato'))]
        m = K.kontrol_nedeni(l, 'Isparta / Merkez / Yeni Mah.'); self.assertNotIn('Sato', m); self.assertEqual(K.kontrol_adli(m, l), 'Ren Sato, Mei Sato için bilinmeyen beden var. Aile yeni adres bildirdi: Isparta / Merkez / Yeni Mah.')
        for x in ('', 'Aile yeni adres bildirdi: 3. kişi için'): self.assertEqual(K.kontrol_adli(x, l), x)


class Denetim(Ortak):
    def test_kisi_adi_sifresiz_yazilmaz(self):
        n = self.nokta(); d = self.dagitim(); a = self.aile(d); self.gonder(a, fert(), fert('Ren Tanaka', ayak='UNKNOWN'), nokta=n)
        self.assertIn('Ren Tanaka için bilinmeyen beden', self.tek(d, a['id'])['kontrol']); self.assertNotIn('Tanaka', self.sql('SELECT kontrol FROM aidexa_people.beden_aile WHERE id=%s', (a['id'],))[0][0])

    def test_kapali_dagitim_iptal_denmez(self):
        d = self.dagitim(); a, b = self.aile(d), self.aile(d); self.yap('toplu', dag=d, **{'is': 'iptal'}, ids=[b['id']], neden='taşındı artık'); self.yap('dagitim_kapat', dag=d)
        for x, kapali in ((a, True), (b, False)): o = self.aile_form('ac', t=x['tk']); self.assertEqual((o['durum'], o['dagitimKapali']), ('kapali', kapali))

    def test_gecersiz_nokta_turu(self):
        self.nokta(); d = self.dagitim(); a = self.aile(d)
        for n in ([], {}, True, 'x', None): self.assertEqual(self.aile_form('gonder', 400, t=a['tk'], **form(nokta=n))['kod'], 'hata')

    def test_noktasiz_dagitimda_aile_ortada_kalmaz(self):
        t = self.birim('Noktasız Temsilcilik', 'TEMSILCILIK'); d = self.dagitim(birim=t, kim=self.yon); a = self.aile(d, kim=self.yon); m = dict(dag=d, ids=[a['id']])
        self.yap('mesaj_hazirla', self.yon, 409, **m); self.yap('mesaj_gonderildi', self.yon, 409, dag=d, id=a['id'], kanal='', tip='')
        n = self.nokta(birim=t, kim=self.yon); self.yap('mesaj_hazirla', self.yon, **m); self.yap('nokta_aktif', self.yon, 409, id=n, aktif=False); self.assertTrue(next(x for x in self.oku(kim=self.yon)['N'] if x['id'] == n)['aktif'])
        self.nokta('İkinci Nokta', birim=t, kim=self.yon); self.yap('nokta_aktif', self.yon, id=n, aktif=False)

    def ayar(self, d, nokta): return dict(dag=d, nokta=nokta, nk=None, ic=False, sure='7', **{k: v for k, v in next(x for x in self.oku(d, self.yon)['D'] if x['id'] == d).items() if k in ('mesaj', 'sms', 'hat', 'tesM')})

    def test_ayar_degisince_noktasiz_kalmaz(self):
        t = self.birim('Ayar Temsilcilik', 'TEMSILCILIK'); d = self.dagitim('personel', birim=t, kim=self.yon); a = self.aile(d, kim=self.yon); self.yap('mesaj_hazirla', self.yon, dag=d, ids=[a['id']])
        self.yap('dagitim_ayar', self.yon, 409, **self.ayar(d, 'aile')); self.yap('dagitim_ayar', self.yon, **self.ayar(d, 'personel'))
        n = self.nokta(birim=t, kim=self.yon); self.yap('dagitim_ayar', self.yon, **self.ayar(d, 'aile')); self.gonder(a, fert(), nokta=n)

    def test_yeniden_acilan_dagitim_noktasiz_kalmaz(self):
        t = self.birim('Geri Temsilcilik', 'TEMSILCILIK'); n = self.nokta(birim=t, kim=self.yon); d = self.dagitim(birim=t, kim=self.yon); a = self.aile(d, kim=self.yon); self.yap('dagitim_kapat', self.yon, dag=d)
        self.yap('nokta_aktif', self.yon, id=n, aktif=False); self.yap('dagitim_geri', self.yon, 409, dag=d); self.yap('nokta_aktif', self.yon, id=n, aktif=True); self.yap('dagitim_geri', self.yon, dag=d); self.gonder(a, fert(), nokta=n)

    def test_iptali_geri_alinan_aile_noktasiz_kalmaz(self):
        t = self.birim('İptal Temsilcilik', 'TEMSILCILIK'); n = self.nokta(birim=t, kim=self.yon); d = self.dagitim(birim=t, kim=self.yon); a = self.aile(d, kim=self.yon); x = lambda ne: {'dag': d, 'is': ne, 'ids': [a['id']], 'neden': 'yanlışlıkla iptal'}
        self.yap('toplu', self.yon, **x('iptal')); self.yap('nokta_aktif', self.yon, id=n, aktif=False); self.yap('toplu', self.yon, 409, **x('geri')); self.assertEqual(self.tek(d, a['id'], self.yon)['durum'], 'İptal')
        self.yap('nokta_aktif', self.yon, id=n, aktif=True); self.yap('toplu', self.yon, **x('geri')); self.gonder(a, fert(), nokta=n)

    def test_yeniden_acilan_form_noktasiz_kalmaz(self):
        t = self.birim('Form Temsilcilik', 'TEMSILCILIK'); n = self.nokta(birim=t, kim=self.yon); d = self.dagitim(birim=t, kim=self.yon); a = self.aile(d, kim=self.yon); self.gonder(a, fert(), nokta=n); ac = dict(dag=d, id=a['id'], gun='3', neden='ölçü düzeltilecek')
        self.yap('nokta_aktif', self.yon, id=n, aktif=False); self.yap('yeniden_ac', self.yon, 409, **ac); self.yap('nokta_aktif', self.yon, id=n, aktif=True)
        self.yap('yeniden_ac', self.yon, **ac); self.yap('nokta_aktif', self.yon, 409, id=n, aktif=False); self.yap('izin_kapat', self.yon, dag=d, id=a['id']); self.yap('nokta_aktif', self.yon, id=n, aktif=False)


    def test_kapanistan_alti_ay_sonra_silinir(self):
        n = self.nokta(); eski, yeni, acik = (self.dagitim() for _ in range(3)); A = {d: self.aile(d) for d in (eski, yeni, acik)}
        for a in A.values(): self.gonder(a, fert(), nokta=n)
        self.isle(); self.yap('pdf_yap', dag=eski, nokta=n); self.isle()
        for d in (eski, yeni): self.yap('dagitim_kapat', dag=d)
        for d, gun in ((eski, 186), (yeni, 170), (acik, 400)): self.sql("UPDATE aidexa_people.beden_dagitim SET kapanis_at=clock_timestamp()-make_interval(days=>%s) WHERE id=%s", (gun, d))  # acik: önce kapatılıp yeniden açılmış
        self.kuyruk.temizle(); say = lambda d: [self.sql(f'SELECT count(*) FROM aidexa_people.{t} WHERE dagitim=%s', (d,))[0][0] for t in ('beden_aile', 'beden_rapor', 'beden_is')]
        self.assertEqual(say(eski), [0, 0, 0]); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.beden_gecmis WHERE aile=%s', (A[eski]['id'],))[0][0], 0); self.assertEqual((say(yeni)[0], say(acik)[0]), (1, 1))
        D = {x['id']: x for x in self.oku()['D']}; self.assertTrue(D[eski]['silindi']); self.assertFalse(D[yeni]['silindi']); self.assertTrue(D[yeni]['silinecek']); self.assertEqual(self.oku(eski)['A'], [])
        self.yap('dagitim_geri', beklenen=409, dag=eski); self.aile_form('ac', 404, t=A[eski]['tk']); self.yap('dagitim_geri', dag=yeni); self.assertEqual(self.tek(yeni, A[yeni]['id'])['uyeler'][0]['ad'], 'Aoi Sato')
        self.assertEqual(self.sql("SELECT actor FROM aidexa_people.audit WHERE target=%s AND action='beden.sure_doldu_sil'", ('beden:%d' % eski,)), [('sistem',)]); self.kuyruk.temizle()

    def test_kvkk_metni_ayari(self):
        self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim'); a = self.aile(self.dagitim()); b = self.aile(self.dagitim(birim=self.t2, kim=self.per2), kim=self.per2); g = self.oku()['G'][self.t1]
        self.assertEqual(g['kvkk'], 'kapali'); self.assertFalse(self.aile_form('ac', t=a['tk'])['kvkkYayin'])
        for x in ('', True, 'evet'): self.yap('genel_yaz', beklenen=400, birim=self.t1, veri={**g, 'kvkk': x})
        self.yap('genel_yaz', birim=self.t1, veri={**g, 'kvkk': 'yayinda'}); self.assertTrue(self.aile_form('ac', t=a['tk'])['kvkkYayin']); self.assertFalse(self.aile_form('ac', t=b['tk'])['kvkkYayin'])  # yalnız o temsilcilikte
        self.yap('genel_yaz', birim=self.t1, veri=g); self.assertFalse(self.aile_form('ac', t=a['tk'])['kvkkYayin'])

    def test_acik_riza(self):
        self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim'); n = self.nokta(); d = self.dagitim(); hasta = fert(bakim='DISABLED', bezKul='YES', hBez='M'); g = self.oku()['G'][self.t1]; self.assertEqual(g['riza'], 'kapali')
        a = self.aile(d); self.gonder(a, hasta, nokta=n); self.assertIsNone(self.tek(d, a['id'])['riza'])  # ayar kapalıyken istenmez, alınmış gibi yazılmaz
        self.yap('genel_yaz', beklenen=400, birim=self.t1, veri={**g, 'riza': 'evet'}); self.yap('genel_yaz', birim=self.t1, veri={**g, 'riza': 'yayinda'}); a, b, c = (self.aile(d) for _ in range(3)); self.assertTrue(self.aile_form('ac', t=a['tk'])['rizaYayin'])
        for f in (hasta, fert(ozel=['DISABILITY_CLOTHING_NEED'])):
            for r in ({}, {'riza': False}, {'riza': 'x'}): self.assertEqual(self.aile_form('gonder', 400, t=a['tk'], **form(f, nokta=n, **r))['kod'], 'riza')
        self.aile_form('gonder', t=a['tk'], **form(hasta, nokta=n, dil='so', riza=True)); x = self.tek(d, a['id'])['riza']; self.assertIn('Waxaan si cad u oggolaanayaa', x['metin']); self.assertEqual(x['kim'], 'aile')
        self.yap('form', dag=d, id=a['id'], duzelt=True, neden='telefonla teyit', form=form(hasta)); self.assertEqual(self.tek(d, a['id'])['riza'], x)  # düzeltme ailenin rızasını değiştirmez
        self.yap('form', dag=d, id=a['id'], duzelt=True, neden='telefonla teyit', form=form()); self.assertIsNone(self.tek(d, a['id'])['riza'])
        self.gonder(b, nokta=n); self.assertIsNone(self.tek(d, b['id'])['riza'])  # sağlık bilgisi yoksa istenmez
        self.yap('form', beklenen=400, dag=d, id=c['id'], duzelt=False, neden='', form=form(hasta, nokta=n)); self.yap('form', dag=d, id=c['id'], duzelt=False, neden='', form=form(hasta, nokta=n, riza=True)); self.assertEqual(self.tek(d, c['id'])['riza']['kim'], 'personel')

    def test_uygulama_rolu_aileyi_kendisi_silemez(self):
        with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute('DELETE FROM aidexa_people.beden_aile')


if __name__ == '__main__': unittest.main()
