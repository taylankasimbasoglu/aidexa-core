"""EXA-118: Beden Ölçü bağımsız denetiminde bulunan hatalar; gerçek PostgreSQL (CI). Bütün aileler uydurmadır."""
import unittest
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


if __name__ == '__main__': unittest.main()
