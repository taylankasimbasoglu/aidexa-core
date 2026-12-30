"""EXA-117 (İSG-K11): İSG Yönetimi kayıtlarının kuralları; veritabanı gerekmez."""
import unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people import hr_records as h, isg_yonetim as i
from aidexa_people.domain import Conflict, Forbidden, Invalid, today
from aidexa_people.yetki_kapi import SALT, TANITIM, YOK, Karar

U = 'app/occupational-safety/genel'
ISG = {'portal-access', 'access-occupational-safety'}
gun = lambda n=0: (today() + timedelta(days=n)).isoformat()  # noqa: E731
AYAR = dict(tekrarYil=dict(cok=1, tehlikeli=2, az=3), temelSaat=dict(cok=16, tehlikeli=12, az=8), muayeneAy=dict(cok=12, tehlikeli=None, az=60), tatbikatAy=12, esik=[4, 9, 15])
DOF = dict(tespit=gun(-5), kaynak='denetim', aciklama='Koruyucu eksik', kok='', faaliyet='Takılacak', termin=gun(9), kapanis=None)


def satir(tur, data, sub=None, ident=None, surum=None): return dict(kind=tur, id=ident or str(uuid4()), version=surum, subject=sub, sort=0, data=data)
def istek(*l): return dict(changes=list(l), topic='İSG', summary='')


def uygula(*l, var=()):
    hepsi = {r['id']: r for r in var}
    return h.uygula(i.ALAN, hepsi, h.coz(i.ALAN, istek(*l))[2], 'ben')


class Kurallar(unittest.TestCase):
    def ret(self, metin, *l, var=(), tur=(Invalid, Conflict)):
        with self.assertRaises(tur) as e: uygula(*l, var=var)
        self.assertIn(metin, str(e.exception))

    def test_ayri_alan(self):
        self.assertNotIn(i.ALAN, h.ALANLAR); self.assertFalse(set(i.TURLER) & {t for a in h.ALANLAR.values() for t in a})
        self.assertTrue(all(len(t) <= 24 and t.isalnum() for t in i.TURLER)); self.assertLessEqual(len(i.ALAN), 16)
        for tur in ('olay', 'isyeri', 'kkt'):
            with self.assertRaises(Invalid): h.coz(i.ALAN, istek(satir(tur, {})))
        # TC, ücret, sağlık alanı hiçbir türde yok
        for ad, (d, _) in i.TURLER.items():
            with self.assertRaises(Invalid, msg=ad): d({'tc': '00000000000'})

    def test_gecerli_kayitlar(self):
        self.assertEqual(len(uygula(satir('iyayar', AYAR), satir('iydof', DOF, 'a'), satir('iytemsilci', dict(baslangic=None), 'a'))), 3)

    def test_ret(self):
        self.ret('sıralı', satir('iyayar', dict(AYAR, esik=[9, 4, 15]))); self.ret('zaten kayıtlı', satir('iyayar', AYAR), satir('iyayar', AYAR))
        self.ret('Personel seçimi', satir('iydof', DOF)); self.ret('Termin', satir('iydof', dict(DOF, termin=gun(-9), tespit=gun(-1)), 'a'))
        self.ret('zaten çalışan temsilcisi', satir('iytemsilci', dict(baslangic=None), 'a'), satir('iytemsilci', dict(baslangic=None), 'a'))
        f = satir('iyfaaliyet', dict(kod='88.99', tanim='Yardım', sinif='az', asil=True)); r = satir('iyrisk', dict(tehlike='Düşme', faaliyet=f['id'], o=2, s=3, onlem=''))
        self.assertEqual(len(uygula(f, r)), 2); self.ret('Bu faaliyet', r); self.ret('asıl iş', f, satir('iyfaaliyet', f['data']))
        kayitli = [dict(f, version=1), dict(r, version=1)]; self.ret('Bu faaliyet', dict(f, version=1, data=None), var=kayitli)
        self.ret('değişti', dict(r, version=3), var=kayitli); self.ret('silinemez', dict(satir('iyayar', AYAR), version=1, data=None))
        self.ret('https', satir('iymevek', dict(kod='X1', ad='A', tarih='T', kapsam='', durum='', link='javascript:alert(1)')))
        kapali = dict(satir('iydof', dict(DOF, kapanis=gun(-1)), 'a'), version=1); self.ret('Kapanmış', dict(kapali, data=DOF), var=[kapali])

    def test_eklenen_alanlar_istege_bagli(self):
        kkt = dict(no=1, k=str(uuid4()), teslim=gun(-3), yen=gun(90), tut='Eksik', tpl=None, durum='Aktif'); d = h.ZIMMET['kkt'][0]
        self.assertEqual(d(kkt), kkt); self.assertEqual(d(dict(kkt, adet=2, model='42', egitim=True))['adet'], 2)
        for x in (dict(adet=0), dict(egitim='evet'), dict(baska=1)):
            with self.assertRaises(Invalid): d(dict(kkt, **x))
        # Yeni alanı bilmeyen ekran kaydı değiştirince eski değer kalır
        eski = dict(id=str(uuid4()), kind='kkt', subject='a', sort=0, version=1, data=dict(kkt, adet=3, model='L')); yeni = {'id': eski['id'], 'kind': 'kkt', 'subject': 'a', 'sort': 0, 'data': d(dict(kkt, tut='İmzalı'))}
        try: h.uygula('zimmet', {eski['id']: eski}, [('kkt', eski['id'], 1, yeni)], 'ben')
        except (Invalid, Conflict): pass  # kalem tanımı bu örnekte yok; değerin korunması kuraldan önce yapılır
        self.assertEqual((yeni['data']['adet'], yeni['data']['model'], yeni['data']['tut']), (3, 'L', 'İmzalı'))

    def test_meslek_hastaligi(self):
        o = dict(tur='Meslek hastalığı şüphesi', d=gun(-4), loc=str(uuid4()), yer='', t='Şüphe', sgk=gun(-2), dof='Yok', ter=None, akt=''); yaz = lambda **k: h.uygula('isg', {}, h.coz('isg', istek(satir('olay', dict(o, **k))))[2], 'ben')  # noqa: E731
        self.assertEqual(len(yaz()), 1); self.assertEqual(len(yaz(kolluk=True)), 1)
        with self.assertRaises(Invalid): yaz(tur='Ramak kala')
        with self.assertRaises(Invalid): yaz(tur='Ramak kala', sgk=None, kolluk=True)
        with self.assertRaises(Invalid): yaz(tur='İş kazası')  # iş kazası DÖF ister

    def test_ad_ayirma(self):
        R = [dict(i='1', ad='Aiko Tanaka', no='A1'), dict(i='2', ad='aiko tanaka', no='A2'), dict(i='3', ad='Ren Sato', no=''), dict(i='4', ad='Ren Sato', no='')]
        d = i.ayri(R, lambda r: r['i'], lambda r: r['ad'], lambda r: r['no']); self.assertEqual((d['1'], d['2']), ('Aiko Tanaka (A1)', 'aiko tanaka (A2)')); self.assertEqual(len({x.casefold() for x in d.values()}), 4)


class Yetki(unittest.TestCase):
    def k(self, *l): return Karar('ben', list(l))

    def test_eski_duzen(self):
        self.assertTrue(i.yetki(ISG, None)[0])
        for r in ({'portal-access'}, {'portal-access', 'access-human-resources'}, {'portal-access', 'portal-admin'}):
            with self.assertRaises(Forbidden): i.yetki(r, None)

    def test_yetki_duzeni(self):
        self.assertEqual(i.yetki(ISG, self.k(({U: 2}, None, 'tam')))[:3], (True, '', None)); self.assertEqual(i.yetki(ISG, self.k(({U: 1}, None, 'tam')))[:2], (False, SALT))
        self.assertEqual(i.yetki(ISG, self.k(({U: 1}, None, 'salt')))[:2], (False, SALT)); self.assertEqual(i.yetki(ISG, self.k(({U: 1}, None, 'tanitim')))[:2], (False, TANITIM))
        y = i.yetki(ISG, self.k(({U: 1}, None, 'salt'), ({U: 2}, frozenset({'a'}), 'tam'))); self.assertEqual((y[0], y[2], y[3].sinir), (True, None, frozenset({'a'})))
        with self.assertRaises(Forbidden) as e: i.yetki(ISG, self.k(({'ik/personel': 2}, None, 'tam')))
        self.assertEqual(str(e.exception), YOK)


if __name__ == '__main__': unittest.main()
