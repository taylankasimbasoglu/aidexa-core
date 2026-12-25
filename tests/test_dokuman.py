"""EXA-121: Doküman Yönetimi tanım kuralları ve istek denetimi (veritabanı gerekmez)."""
import unittest
from uuid import uuid4
from aidexa_people import dokuman, hr_records as H
from aidexa_people.domain import Conflict, Invalid, today
from test_hr_records import Defter, gun

HEDEF = dict(tum=False, birimler=[], unvanlar=[], loks=[], kisiler=[])


class Tanimlar(unittest.TestCase):
    def setUp(self):
        self.d = d = Defter('dokuman'); self.birim = str(uuid4())
        self.kat = d.koy('dkategori', self.k()); self.grup = d.koy('dgrup', dict(ad='Merkez', tur='Lokasyon', uye=[self.birim], on=True))
        self.klasor = d.koy('dklasor', self.f()); self.sablon = d.koy('dsablon', self.s())
    def k(self, **k): return dict(dict(ad='Prosedürler', acik='Açıklama', ic='file', okundu=True, on=True), **k)
    def f(self, **k): return dict(dict(kat=self.kat, ad='Disiplin', erisim=self.grup, okundu='devral', aciklama='', on=True), **k)
    def s(self, **k): return dict(dict(ad='Form', klasor=self.klasor, surum='1.0', dosya='form.docx', acik='', on=True), **k)
    def t(self, **k): return dict(dict(ad='Depo talimatı', tur='ozel', ozet='Özet', surum='1.0', dosya=str(uuid4()), yayin=gun(0), hedef=dict(HEDEF, birimler=[self.birim]), onay=True, sure=10, yeniden=True, on=True), **k)

    def test_ad_tekil_ve_kullanimdaki_silinmez(self):
        d = self.d
        for tur, v in (('dkategori', self.k(ad='PROSEDÜRLER')), ('dklasor', self.f(ad='disiplin')), ('dgrup', dict(ad='merkez', tur='Birim', uye=[self.birim], on=True)), ('dsablon', self.s(ad='FORM'))):
            with self.subTest(tur), self.assertRaises(Conflict): d.koy(tur, v)
        for tur, i in (('dkategori', self.kat), ('dklasor', self.klasor), ('dgrup', self.grup)):
            with self.subTest('sil ' + tur), self.assertRaises(Conflict): d.yaz(d.degis(tur, None, i))
        with self.assertRaises(Conflict): d.yaz(d.degis('dgrup', dict(d.al(self.grup), on=False), self.grup))
        d.yaz(d.degis('dsablon', None, self.sablon), d.degis('dklasor', None, self.klasor), d.degis('dgrup', None, self.grup))

    def test_son_aktif_kategori(self):
        d = self.d
        with self.assertRaises(Conflict): d.yaz(d.degis('dkategori', self.k(on=False), self.kat))
        d.koy('dkategori', self.k(ad='Politikalar')); d.yaz(d.degis('dkategori', self.k(on=False), self.kat))

    def test_grup_ve_sablon(self):
        d = self.d
        for v in (dict(ad='G', tur='Birim', uye=['x'], on=True), dict(ad='G', tur='Birim', uye=[], on=True), dict(ad='G', tur='Tümü', uye=[self.birim], on=True), dict(ad='G', tur='Birim', uye=[self.birim] * 2, on=True)):
            with self.subTest(v), self.assertRaises(Invalid): d.koy('dgrup', v)
        with self.assertRaises(Invalid): d.yaz(d.degis('dgrup', dict(d.al(self.grup), tur='Birim'), self.grup))
        for k in (dict(dosya='form.exe'), dict(surum='bir'), dict(surum='1.2.3.4')):
            with self.subTest(k), self.assertRaises(Invalid): d.koy('dsablon', self.s(ad='Yeni', **k))
        with self.assertRaises(Conflict): d.koy('dsablon', self.s(ad='Yeni', klasor=str(uuid4())))

    def test_talimat_hedefi_ve_onayi(self):
        d = self.d; d.koy('dtalimat', self.t())
        for k in (dict(hedef=HEDEF), dict(hedef=dict(HEDEF, tum=True)), dict(hedef=dict(HEDEF, tum=True, birimler=[self.birim]), tur='kural'), dict(sure=0), dict(sure=91), dict(onay=False), dict(onay=False, sure=0), dict(tur='diger')):
            with self.subTest(k), self.assertRaises(Invalid): d.koy('dtalimat', self.t(ad='Yeni talimat', **k))
        d.koy('dtalimat', self.t(ad='Duyuru', tur='kural', hedef=dict(HEDEF, tum=True), onay=False, sure=0, yeniden=False))

    def test_saklama_suresi_alani_yok(self):
        """Karar verilmedi: süre saklanamaz, kendiliğinden silme bağlanamaz."""
        for tur, v in (('dkategori', self.k(sak='10 yıl')), ('dklasor', self.f(sak='devral'))):
            with self.subTest(tur), self.assertRaises(Invalid): self.d.koy(tur, v)

    def test_kisi_ve_birim_baglari(self):
        h = dict(HEDEF, birimler=['b'], loks=['l'], kisiler=['k'])
        self.assertEqual((H.birimler('dtalimat', {'hedef': h}), H.kisiler('dtalimat', {'hedef': h})), ({'b', 'l'}, {'k'}))
        self.assertEqual((H.birimler('dgrup', dict(tur='Kişi grubu', uye=['k'])), H.kisiler('dgrup', dict(tur='Kişi grubu', uye=['k'])), H.birimler('dgrup', dict(tur='Görev yetkisi', uye=['ik']))), (set(), {'k'}, set()))


class Istekler(unittest.TestCase):
    """Biçimi bozuk istek veritabanına ulaşmadan reddedilir."""
    def setUp(self):
        class Store:
            def tx(self): raise AssertionError('veritabanına ulaştı')
        self.m = dokuman.Dokumanlar(Store(), None); self.i = str(uuid4())
    def test_personel(self):
        d = dict(subject='kisi-1', tur='Sözleşme', baslik='İş sözleşmesi', surum='1.0', imza=gun(0), imzaTur='Islak imza', ad='a.pdf', icerik='x')
        for k in (dict(subject='a b'), dict(tur='Diğer'), dict(baslik='İş'), dict(surum='v1'), dict(imza=gun(1)), dict(imza='1989-12-31'), dict(imzaTur='Mühür'), dict(ek=1)):
            with self.subTest(k), self.assertRaises(Invalid): self.m.personel('ik', self.i, dict(d, **k))
        with self.assertRaises(AssertionError): self.m.personel('ik', self.i, d)
        for k in (dict(action='void', version=1, reason='kısa'), dict(action='sil', version=1), dict(action='edit', version=1, subject='x')):
            with self.subTest(k), self.assertRaises(Invalid): self.m.personel_degis('ik', self.i, k)
    def test_kurum(self):
        d = dict(klasor=self.i, surum='1.0', kitle=None, okundu=True, sablon=None, ad='a.pdf', icerik='x')
        for k in (dict(kitle=[]), dict(kitle='tum'), dict(okundu=1), dict(klasor='F1'), dict(surum='')):
            with self.subTest(k), self.assertRaises(Invalid): self.m.yukle('ik', self.i, dict(d, **k))
        with self.assertRaises(Invalid): self.m.dosya('ik', self.i, 'yazdir')
        with self.assertRaises(Invalid): self.m.talimat('ik', self.i, dict(id=self.i, version=1, data={}, note='kısa', ad='a.pdf', icerik='x'))
    def test_surum_sirasi(self): self.assertTrue(H.surum_sirasi('1.10') > H.surum_sirasi('1.9') and H.surum_sirasi('2') == H.surum_sirasi('2.0.0'))


if __name__ == '__main__': unittest.main()
