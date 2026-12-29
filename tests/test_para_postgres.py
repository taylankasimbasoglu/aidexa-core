"""EXA-121: Personel Borçları, Harcama ve Avans, Bordro ve Puantaj, İK Bütçesi kabulü: gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, sys, tempfile, unittest
from calendar import monthrange
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hassas_ornek as O
from aidexa_people import para as P
from aidexa_people.bordro import Bordro
from aidexa_people.borc import Borc, taksitler
from aidexa_people.butce import AKIS, Butce
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.harcama import Harcama
from aidexa_people.hassas import Hassas, Kapali, Kasa

TABLO = ('para_kayit', 'para_log', 'puantaj_gun', 'puantaj_onay', 'butce_revizyon', 'butce_plan')


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class ParaTaban(unittest.TestCase):
    """Bordro bütün kadroya bakar: sınıf süresince yalnız testin kişileri çalışır, sonra eski durum ve tanımlar geri konur."""
    @classmethod
    def setUpClass(cls):
        import psycopg
        cls.owner = os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']; cls.dizin = tempfile.TemporaryDirectory(); cls.yol = O.anahtar_yaz(os.path.join(cls.dizin.name, 'anahtar'), O.anahtar())
        with psycopg.connect(cls.owner) as c:
            cls.aktif = [r[0] for r in c.execute("SELECT subject FROM aidexa_people.person WHERE active AND account_type='staff'").fetchall()]
            cls.cikis = c.execute('SELECT subject,leave_date FROM aidexa_people.person_detail WHERE leave_date IS NOT NULL').fetchall()  # bu ay ayrılan da bordroya girer
            cls.tanim = c.execute('SELECT ekran,tur,id,sira,veri,version FROM aidexa_people.para_tanim').fetchall()

    @classmethod
    def temizle(cls, son=False):
        import json, psycopg
        with psycopg.connect(cls.owner) as c:
            for t in TABLO + ('hassas_deger', 'hassas_belge', 'hassas_anahtar', 'para_tanim'): c.execute('DELETE FROM aidexa_people.' + t)
            for r in cls.tanim: c.execute('INSERT INTO aidexa_people.para_tanim(ekran,tur,id,sira,veri,version) VALUES(%s,%s,%s,%s,%s,%s)', (*r[:4], json.dumps(r[4]), r[5]))
            c.execute("DELETE FROM aidexa_people.duty_assignment WHERE duty_code='ik'"); c.execute("DELETE FROM aidexa_people.duty WHERE code='ik'")
            c.execute("UPDATE aidexa_people.person SET active=%s WHERE subject=ANY(%s)", (son, cls.aktif))
            for sub, t in cls.cikis: c.execute('UPDATE aidexa_people.person_detail SET leave_date=%s WHERE subject=%s', (t if son else None, sub))
            c.execute("UPDATE aidexa_people.person SET active=false WHERE subject LIKE 'para-%%'")

    @classmethod
    def tearDownClass(cls): cls.temizle(True); cls.dizin.cleanup()

    def setUp(self):
        self.temizle(); self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.h = Hassas(self.s, Kasa(self.yol)); self.units = [u for u in self.s.list_units() if u['active']][:2]
        from aidexa_people.titles import Titles
        self.title = str(Titles(self.s).catalog()['items'][0]['id']); p = P.Para(self.s, self.h); self.B, self.H, self.D, self.U = Borc(p), Harcama(p), Bordro(p), Butce(p)
        self.ik, self.ik2, self.u = self.kisi('İpek'), self.kisi('İlke'), self.kisi('Umut'); self.yetki(self.ik); self.yetki(self.ik2)

    def kisi(self, ad='Test', unit=0, giris='2020-01-01', brut='60000'):
        sub = 'para-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first=ad, last='Deneme', title='', unitId=str(self.units[unit]['id']), start=giris, type='staff', active=True, version=None, titleIds=[self.title]))
        if brut:
            with self.s.tx() as c: self.h._ucret_yaz(c, 'test', sub, brut + '.00')
        return sub

    def yetki(self, sub, birim=None, yaz=True, onay=True, kapat=True, sil=True):
        import psycopg
        with psycopg.connect(self.owner) as c:
            c.execute("INSERT INTO aidexa_people.duty(code,name,active,can_edit,can_approve,can_close,can_delete) VALUES('ik','İK',true,%s,%s,%s,%s) ON CONFLICT(code) DO UPDATE SET can_edit=EXCLUDED.can_edit,can_approve=EXCLUDED.can_approve,can_close=EXCLUDED.can_close,can_delete=EXCLUDED.can_delete", (yaz, onay, kapat, sil))
            c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,unit_id,starts,reason,assigned_by) VALUES(%s,%s,'ik',%s,%s,'Deneme','test')", (uuid4(), sub, birim, today()))

    def sql(self, q, *a):
        import psycopg
        with psycopg.connect(self.owner) as c:
            x = c.execute(q, a); return x.fetchall() if x.description else None

    def b(self, islem, kim=None, **k): return self.B.yaz(kim or self.ik, dict(islem=islem, **k))
    def hr(self, islem, kim=None, **k): return self.H.yaz(kim or self.ik, dict(islem=islem, **k))
    def bo(self, islem, kim=None, **k): return self.D.yaz(kim or self.ik, dict(islem=islem, **k))
    def bu(self, islem, kim=None, **k): return self.U.yaz(kim or self.ik, dict(islem=islem, **k))
    def plan(self, sub=None, acik=True): return [p for p in self.B.liste(self.ik)['plan'] if p['subject'] == (sub or self.u) and p['acik'] is acik]
    def kalem(self, sub=None, acik=True): return [p for p in self.B.liste(self.ik)['kalem'] if p['subject'] == (sub or self.u) and p['acik'] is acik]
    def borc(self, tur='avans', tutar=1_200_000, taksit=4, **k): return self.b('kayit-ekle', **{**dict(subject=self.u, tur=tur, tutar=tutar, taksit=taksit, gerekce='Deneme kaydı', belge='Avans talep formu'), **k})
    def donem(self): return P.donem(P.ay_no(today()))

    def donem_ac(self, ay=0, kim=None):
        i = P.ay_no(today()) + ay; k = P.donem(i); son = monthrange(i // 12, i % 12 + 1)[1]
        self.bo('donem-yaz', kim=kim, id=None, version=None, veri=dict(ay=k, bas=k + '-01', bit='%s-%02d' % (k, son), kap=3)); return k


class BorcPostgres(ParaTaban):
    def test_taksit_dagilimi(self):
        for t, n in ((1000, 3), (100, 6), (999, 12), (5, 5)):
            L = taksitler(t, n, 10); self.assertEqual(sum(x['t'] for x in L), t); self.assertEqual([x['ay'] for x in L], list(range(10, 10 + n))); self.assertTrue(all(x['t'] > 0 for x in L), (t, n))

    def test_yetki_ve_goruntuleme(self):
        self.borc(); yok = self.kisi('Yetkisiz'); j = self.B.liste(yok); self.assertFalse(j['acik']); self.assertEqual((j['plan'], j['kalem'], j['kisiler'], j['log']), ([], [], [], []))
        with self.assertRaises(Forbidden): self.borc(kim=yok, tur='fazla', belge='')
        with self.assertRaises(Forbidden): self.borc(subject=self.ik)
        with self.assertRaises(Forbidden): self.B.sinir(yok, self.u)
        n = self.sql("SELECT count(*) FROM aidexa_people.hassas_goruntuleme WHERE actor=%s AND subject=%s AND alan='borc'", self.ik, self.u)[0][0]; self.B.liste(self.ik)
        self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.hassas_goruntuleme WHERE actor=%s AND subject=%s AND alan='borc'", self.ik, self.u)[0][0], n + 1)
        self.assertEqual(self.B.sinir(self.ik, self.u), {'net': 4_290_000}); self.assertIn('Borç ve alacak kayıtları', {x['alan_ad'] for x in self.h.goruntulemeler(self.u)['items']})

    def test_birim_kapsami(self):
        self.borc(); s = self.kisi('Birimci'); self.yetki(s, birim=self.units[1]['id']); o = self.kisi('Öteki', 1); j = self.B.liste(s)
        self.assertTrue(j['acik']); self.assertEqual((j['plan'], j['log'], j['kisiler'], j['kurum']), ([], [], [o], False))
        with self.assertRaises(Forbidden): self.borc(kim=s, tur='fazla', belge='')
        self.borc(kim=s, subject=o); self.assertEqual(len(self.B.liste(s)['plan']), 1)
        with self.assertRaises(Forbidden): self.b('tur-sira', kim=s, id='avans', yon=1)

    def test_tutar_sifreli_ve_logda_yok(self):
        self.borc(tutar=1_234_500); r = self.sql('SELECT veri FROM aidexa_people.para_kayit')[0][0]; self.assertNotIn(b'1234500', bytes(r)); self.assertNotIn(b'Deneme', bytes(r))
        L = self.B.liste(self.ik)['log']; self.assertEqual((L[0]['islem'], L[0]['kisi'], L[0]['kim']), ('Yeni avans kaydı', 'Umut Deneme', 'İpek Deneme')); self.assertFalse(any('12.345' in x['islem'] for x in L))

    def test_anahtar_yoksa_kapali(self):
        self.borc(); kapali = Borc(P.Para(self.s, Hassas(self.s, Kasa('')))); j = kapali.liste(self.ik); self.assertFalse(j['acik']); self.assertIn('anahtar', j['neden']); self.assertEqual(j['plan'], [])
        with self.assertRaises(Kapali): kapali.yaz(self.ik, dict(islem='kayit-ekle', subject=self.u, tur='fazla', tutar=1000, taksit=1, gerekce='Deneme', belge=''))

    def test_kurallar(self):
        for hata, k in (('azami tutar', dict(tutar=3_000_001)), ('Taksit sayısı', dict(taksit=7)), ('Gerekçe', dict(gerekce='kısa')), ('belge', dict(belge='')), ('sıfırdan büyük', dict(tutar=0)), ('sıfırdan büyük', dict(tutar=12.5)), ('Tür seçin', dict(tur='yok')),
                        ('Personel seçin', dict(subject='para-yok')), ("%25'ini", dict(tutar=3_000_000, taksit=2))):
            with self.subTest(hata), self.assertRaisesRegex(Invalid, hata): self.borc(**k)
        self.borc()
        with self.assertRaisesRegex(Conflict, 'açık avans var'): self.borc()
        s = self.kisi('Ücretsiz', brut=None)
        with self.assertRaisesRegex(Conflict, 'brüt ücret kayıtlı değil'): self.borc(subject=s)
        self.borc(subject=s, tur='harcama', taksit=1); self.assertEqual(self.kalem(s)[0]['src'], 'Harcama iadesi · Deneme kaydı')

    def test_plan_akisi(self):
        self.borc(); p, = self.plan(); ay = self.B.liste(self.ik)['ay']; self.assertEqual([t['ay'] for t in p['taksit']], [ay + i for i in (1, 2, 3, 4)])
        self.b('erte-iste', id=p['id'], version=p['version'])
        with self.assertRaises(Conflict): self.b('erte-iste', id=p['id'], version=p['version'])
        with self.assertRaises(Conflict): self.b('erte-iste', id=p['id'], version=p['version'] + 1)
        self.b('erte-karar', id=p['id'], version=p['version'] + 1, onay=True); p, = self.plan(); self.assertEqual((p['erte'], p['taksit'][0]['ay']), (1, ay + 2))
        with self.assertRaisesRegex(Conflict, 'elle ödenecek taksit yok'): self.b('taksit-elle', id=p['id'], version=p['version'])
        self.b('plan-mod', id=p['id'], version=p['version'], mode='elle'); self.b('plan-kapat', id=p['id'], version=p['version'] + 1); self.assertEqual(self.plan(), [])
        k, = self.plan(acik=False); self.assertEqual(k['kapali']['sekil'], 'Erken kapatıldı'); self.b('geri-al', id=k['id'], version=k['version']); self.assertEqual(len(self.plan()), 1)

    def test_elle_odeme_ve_geri_alma(self):
        self.borc(tutar=600_000, taksit=2); p, = self.plan(); self.b('plan-mod', id=p['id'], version=1, mode='elle'); ileri = P.ay_no(today()) + 5
        with mock.patch.object(P.Defter, 'bu_ay', lambda d: ileri):
            self.b('taksit-elle', id=p['id'], version=2); self.b('taksit-elle', id=p['id'], version=3); k, = self.plan(acik=False); self.assertEqual(k['kapali']['sekil'], 'Elle ödendi')
            self.borc(tutar=100_000, taksit=1)
            with self.assertRaisesRegex(Conflict, 'açık avans var'): self.b('geri-al', id=k['id'], version=k['version'])
            y, = self.plan(); self.b('plan-kapat', id=y['id'], version=y['version']); self.b('geri-al', id=k['id'], version=k['version']); self.assertEqual([t['d'] for t in self.plan()[0]['taksit']], ['elle', 'acik'])

    def test_mahsup(self):
        self.borc(tutar=1_200_000, taksit=4); self.borc(tur='fazla', tutar=100_000, taksit=1, belge=''); self.borc(tur='harcama', tutar=500_000, taksit=1)
        with self.assertRaises(Conflict): self.b('mahsup', subject=self.u, toplam=1)
        self.b('mahsup', subject=self.u, toplam=500_000); self.assertEqual(self.kalem(), [])
        self.assertEqual(sum(t['t'] for p in self.plan() for t in p['taksit'] if t['d'] == 'acik'), 800_000); k = self.kalem(acik=False)[0]; self.assertEqual(k['kapali']['sekil'], 'Mahsup edildi')
        with self.assertRaisesRegex(Conflict, 'geri alınamaz'): self.b('geri-al', id=k['id'], version=k['version'])

    def test_kismi_mahsup_alacagi_boler(self):
        self.borc(tur='mesai', tutar=900_000, taksit=1, belge=''); self.borc(tur='avans', tutar=300_000, taksit=1); self.b('mahsup', subject=self.u, toplam=300_000)
        self.assertEqual(([k['tutar'] for k in self.kalem()], [k['tutar'] for k in self.kalem(acik=False)], self.plan()), ([600_000], [300_000], []))

    def test_kalem_duzenle_kapat_sil(self):
        self.borc(tur='mesai', tutar=50_000, taksit=1, belge=''); k, = self.kalem(); self.b('kalem-yaz', id=k['id'], version=1, tutar=60_000, gerekce='Düzeltilen tutar'); self.assertEqual(self.kalem()[0]['tutar'], 60_000)
        self.b('kalem-kapat', id=k['id'], version=2); k, = self.kalem(acik=False); self.assertEqual(k['kapali']['sekil'], 'Ödendi'); self.b('geri-al', id=k['id'], version=k['version'])
        self.yetki(self.kisi(), sil=False)
        with self.assertRaises(Forbidden): self.b('kalem-sil', id=k['id'], version=4)
        self.yetki(self.kisi()); self.b('kalem-sil', id=k['id'], version=4); self.assertEqual(self.kalem() + self.kalem(acik=False), [])

    def test_tur_tanimlari(self):
        v = dict(ad='Eğitim gideri', yon='borc', yontem='bordro', azami=20, limit=1_000_000, maxT=3, mahsup='oto', belge=False); i = self.b('tur-yaz', id=None, version=None, veri=v)['id']
        for hata, k in (('en az 3', dict(ad='Eğ')), ('genel kesinti sınırını', dict(azami=26)), ('1 ile 12', dict(maxT=13)), ('sıfırdan büyük', dict(limit=0))):
            with self.subTest(hata), self.assertRaisesRegex(Invalid, hata): self.b('tur-yaz', id=None, version=None, veri={**v, 'ad': 'Başka tür', **k})
        with self.assertRaisesRegex(Conflict, 'Aynı adla'): self.b('tur-yaz', id=None, version=None, veri={**v, 'ad': 'EĞİTİM gideri'})
        self.borc(tur=i, tutar=300_000, taksit=2, belge='')
        with self.assertRaisesRegex(Conflict, 'yönü değiştirilemez'): self.b('tur-yaz', id=i, version=1, veri={**v, 'yon': 'alacak', 'azami': None})
        with self.assertRaisesRegex(Conflict, 'kullanımda'): self.b('tur-sil', id=i, version=1)
        with self.assertRaisesRegex(Conflict, 'sistem türüdür'): self.b('tur-sil', id='avans', version=1)
        self.b('tur-sira', id=i, yon=-1); self.assertEqual([t['id'] for t in self.B.liste(self.ik)['turler']][4], i); self.b('tur-aktif', id='avans', version=1)
        with self.assertRaisesRegex(Invalid, 'Tür seçin'): self.borc(subject=self.ik2)


class HarcamaPostgres(ParaTaban):
    FIS = property(lambda s: dict(ad='fiş.pdf', icerik=O.b64(O.pdf())))

    def ekle(self, **k): return self.hr('harcama-ekle', k.pop('kim', None), **{**dict(subject=self.u, kat='2', birim=str(self.units[0]['id']), tarih=today().isoformat(), tutar=40_000, ack='Öğle yemeği', bk='', fis=None, ek=None), **k})
    def kayit(self, i): return next(x for x in self.H.liste(self.ik)['items'] if x['id'] == i)

    def test_gonderme_kurallari(self):
        for hata, k in (('Kategori', dict(kat='99')), ('Tutarı girin', dict(tutar=0)), ('bugün ya da daha önce', dict(tarih=(today() + timedelta(days=1)).isoformat())), ('Açıklama yazın', dict(ack=' ')), ('fiş zorunludur', dict(tutar=60_000)), ('bütçe kodu', dict(kat='4')),
                        ('Ek belge gerekir: Yol', dict(kat='1')), ('en az 20 karakterle', dict(tutar=46_000)), ('PDF, JPEG', dict(fis=dict(ad='a.exe', icerik=O.b64(b'MZxx'))))):
            with self.subTest(hata), self.assertRaisesRegex(Invalid, hata): self.ekle(**k)
        self.assertEqual(self.H.liste(self.ik)['items'], []); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.hassas_belge')[0][0], 0)

    def test_birim_ik_kaydindan(self):  # A-283
        v = self.kayit(self.ekle()['id']); self.assertEqual((v['birim'], v['birimId']), (self.units[0]['name'], str(self.units[0]['id'])))
        for kotu in (self.units[0]['name'], str(uuid4()), 5, ['x']):
            with self.subTest(kotu), self.assertRaisesRegex(Invalid, 'Birimi listeden'): self.ekle(birim=kotu)
        self.assertEqual(self.kayit(self.ekle(birim='')['id'])['birim'], '')

    def test_fis_onay_alacak_odeme(self):
        i = self.ekle(tutar=60_000, ack='Saha ekibi için toplu öğle yemeği alındı', fis=self.FIS)['id']; ad, bicim, veri = self.H.belge(self.ik, i, 'fis'); self.assertEqual((ad, bicim, veri), ('fiş.pdf', 'application/pdf', O.pdf()))
        with self.assertRaises(Forbidden): self.H.belge(self.kisi('Yetkisiz'), i, 'fis')
        with self.assertRaises(Missing): self.H.belge(self.ik, i, 'ek')
        self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.hassas_goruntuleme WHERE alan='belge:harcama_fis' AND subject=%s", self.u)[0][0], 1); self.assertEqual(self.h.ozet(self.ik, self.u)['belgeler'], [])
        self.hr('onayla', id=i, version=1); k, = self.kalem(); self.assertEqual((k['tur'], k['tutar'], k['kaynak']), ('harcama', 60_000, str(i)))
        with self.assertRaisesRegex(Conflict, 'Harcama ve Avans'): self.b('kalem-yaz', id=k['id'], version=1, tutar=1, gerekce='Deneme')
        self.hr('odeme', kayitlar=[dict(id=str(i), version=2)], durum='odenecek')
        with self.assertRaises(Conflict): self.hr('odeme', kayitlar=[dict(id=str(i), version=3)], durum='odenecek')
        self.hr('odeme', kayitlar=[dict(id=str(i), version=3)], durum='odendi'); self.assertEqual(self.kalem(), []); self.assertEqual((self.kayit(i)['durum'], self.kayit(i)['od']), ('odendi', today().isoformat()))

    def test_borc_ekranindan_odeme_ve_geri_alma(self):
        i = self.ekle()['id']; self.hr('onayla', id=i, version=1); k, = self.kalem(); self.b('kalem-kapat', id=k['id'], version=1); self.assertEqual(self.kayit(i)['durum'], 'odendi')
        self.b('geri-al', id=k['id'], version=2); self.assertEqual(self.kayit(i)['durum'], 'onay'); self.borc(tutar=30_000, taksit=1)
        self.b('mahsup', subject=self.u, toplam=30_000); self.assertEqual((self.kayit(i)['durum'], self.kayit(i)['mahsup'], self.kalem()[0]['tutar']), ('onay', 30_000, 10_000))

    def test_eksik_belge_onayi_durdurur(self):
        i = self.ekle(kat='1', tutar=20_000, ek=self.FIS)['id']; K = next(k for k in self.H.liste(self.ik)['kategoriler'] if k['id'] == '1'); v = K['veri']
        self.hr('kategori-yaz', id='1', version=1, veri={**v, 'fis': 0})
        with self.assertRaisesRegex(Conflict, 'Fiş olmadan'): self.hr('onayla', id=i, version=1)
        self.hr('belge-ekle', id=i, version=1, alan='fis', dosya=self.FIS); self.hr('onayla', id=i, version=2)
        with self.assertRaisesRegex(Conflict, 'kullanımda'): self.hr('kategori-sil', id='1', version=2)

    def test_kendi_talebi(self):
        i = self.ekle(subject=self.ik)['id']
        with self.assertRaises(Forbidden): self.hr('onayla', id=i, version=1)
        with self.assertRaises(Forbidden): self.hr('reddet', id=i, version=1, gerekce='Deneme gerekçe')
        self.hr('onayla', kim=self.ik2, id=i, version=1)

    def test_avans(self):
        i = self.hr('avans-ekle', subject=self.u, tutar=1_200_000, taksit=4)['id']
        with self.assertRaisesRegex(Conflict, 'sonuçlanmamış'): self.hr('avans-ekle', subject=self.u, tutar=100_000, taksit=1)
        with self.assertRaisesRegex(Conflict, 'kural içinde'): self.hr('istisna', id=i, version=1)
        self.hr('onayla', id=i, version=1); p, = self.plan(); self.assertEqual((p['toplam'], p['n'], p['kaynak'], p['taksit'][0]['ay']), (1_200_000, 4, str(i), self.H.liste(self.ik)['ay'] + 1))
        j = self.hr('avans-ekle', subject=self.u, tutar=100_000, taksit=1)['id']
        with self.assertRaisesRegex(Conflict, 'kural dışı'): self.hr('onayla', id=j, version=1)
        self.hr('istisna', id=j, version=1); self.hr('onayla', id=j, version=2); self.assertEqual(len(self.plan()), 2); self.assertEqual(self.kayit(j)['not'], 'İstisna onayı verildi')

    def test_net_asimi_kural_disidir(self):
        s = self.kisi('Azücretli', brut='20000'); i = self.hr('avans-ekle', subject=s, tutar=500_000, taksit=1)['id']; self.assertTrue(self.kayit(i)['netAsim'])
        with self.assertRaisesRegex(Conflict, 'kural dışı'): self.hr('onayla', id=i, version=1)
        with self.assertRaisesRegex(Invalid, 'en az 5'): self.hr('reddet', id=i, version=1, gerekce='yok')
        self.hr('reddet', id=i, version=1, gerekce='Kesinti sınırı aşılıyor'); self.assertEqual((self.kayit(i)['durum'], self.kayit(i)['not']), ('red', 'Kesinti sınırı aşılıyor'))

    def test_tanimlar(self):
        j = self.H.liste(self.ik); c = j['cfg']; A = {k: c[k] for k in ('maxTutar', 'maxTaksit', 'maxAylik', 'kesintiOran', 'ilkAy', 'acikAvans', 'istisna')}
        with self.assertRaisesRegex(Invalid, 'Aylık kesinti'): self.hr('cfg-yaz', bolum='avans', version=j['cfgSurum'], veri={**A, 'maxAylik': 4_000_000})
        self.hr('cfg-yaz', bolum='avans', version=j['cfgSurum'], veri={**A, 'ilkAy': 2})
        with self.assertRaises(Conflict): self.hr('cfg-yaz', bolum='avans', version=j['cfgSurum'], veri=A)
        with self.assertRaisesRegex(Invalid, 'Tanımsız değişken: {xx}'): self.hr('cfg-yaz', bolum='uyari', version=j['cfgSurum'] + 1, veri=dict(minAsim=20, fisUyari='{xx} fiş', asimUyari='Aşım'))
        with self.assertRaises(Invalid): self.hr('cfg-yaz', bolum='akis', version=j['cfgSurum'] + 1, veri=dict(hAkis='Serbest', aAkis='Serbest'))
        v = dict(ad='Kargo', limit=None, ltur='Limitsiz', fis=0, kural='ops', bk=False, ek='', aktif=True); i = self.hr('kategori-yaz', id=None, version=None, veri=v)['id']
        with self.assertRaisesRegex(Conflict, 'başka bir kategori'): self.hr('kategori-yaz', id=None, version=None, veri={**v, 'ad': 'YEMEK'})
        self.hr('kategori-aktif', id=i, version=1); self.hr('kategori-sil', id=i, version=2); self.assertEqual(len(self.H.liste(self.ik)['kategoriler']), 6)


class BordroPostgres(ParaTaban):
    def satir(self, sub=None, donem=None): return next(x for x in self.D.liste(self.ik, donem)['satirlar'] if x['subject'] == (sub or self.u))
    def isgunu(self):
        """Bu ayın bugüne kadarki son iş günü ve son hafta sonu günü (yoksa None)."""
        T = [today().replace(day=n) for n in range(1, today().day + 1)]; hol = set()
        with self.s.tx() as c: hol = P.Defter(c, self.h, self.ik).tatiller(T[0], T[-1])
        return next((t for t in reversed(T) if t.weekday() < 5 and t not in hol), None), next((t for t in reversed(T) if t.weekday() >= 5 and t not in hol), None)

    def test_bos_ve_yetkisiz(self):
        j = self.D.liste(self.ik); self.assertEqual((j['acik'], j['donem'], j['donemler'], j['satirlar']), (True, None, [], [])); self.assertEqual([t['id'] for t in j['tanimlar'] if t['tur'] == 'kalem'], ['k1', 'k2', 'k3', 'k4', 'k5'])
        y = self.kisi('Yetkisiz'); j = self.D.liste(y); self.assertFalse(j['acik']); self.assertEqual(j['ucretler'], []); t = self.D.tutar(y); self.assertEqual((t['satirlar'], t['ucretler']), ({}, {})); self.assertTrue(t['neden'])
        with self.assertRaises(Forbidden): self.donem_ac(kim=y)

    def test_puantaj_kaynaklari(self):
        k = self.donem_ac(); g, hs = self.isgunu()
        if not g: self.skipTest('Ayın ilk iş gününden önce')
        def gun(t, sub=None): return next(x for x in self.satir(sub)['gunler'] if x['t'] == t)
        self.assertEqual(gun(g)['k'], 'C')
        if hs: self.assertEqual(gun(hs)['k'], 'H')
        self.sql("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,charged,status,version,kind) VALUES(%s,%s,%s,%s,1,1,'approved',1,'unpaid')", uuid4(), self.u, g, g); self.assertEqual((gun(g)['k'], self.satir()['uz'], self.satir()['iz']), ('I', 1, 0))
        self.sql("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,charged,status,version,kind) VALUES(%s,%s,%s,%s,1,1,'pending',1,'annual')", uuid4(), self.ik2, g, g); self.assertTrue(self.satir(self.ik2)['pend']); self.assertFalse(self.satir()['pend'])
        with self.assertRaisesRegex(Conflict, 'onay bekliyor'): self.bo('kapat', donem=k)
        self.bo('onay', donem=k, subject=self.ik2); self.assertFalse(self.satir(self.ik2)['pend'])
        self.bo('gun-yaz', donem=k, subject=self.u, gun=g.isoformat(), kod='M', dakika=150); x = self.satir(); self.assertEqual((gun(g)['k'], gun(g)['elle'], x['ms'], x['pend']), ('M', True, 150, True))
        for hata, kw in ((Invalid, dict(kod='M', dakika=0)), (Invalid, dict(kod='P', dakika=0)), (Missing, dict(kod='zz', dakika=0)), (Invalid, dict(kod='C', dakika=0, gun=(today() + timedelta(days=1)).isoformat()))):
            with self.subTest(kw), self.assertRaises(hata): self.bo('gun-yaz', **{**dict(donem=k, subject=self.u, gun=g.isoformat()), **kw})
        with self.assertRaises(Forbidden): self.bo('gun-yaz', donem=k, subject=self.ik, gun=g.isoformat(), kod='C', dakika=0)
        with self.assertRaises(Forbidden): self.bo('onay', donem=k, subject=self.ik)
        self.bo('gun-yaz', donem=k, subject=self.u, gun=g.isoformat(), kod=None, dakika=0); self.assertEqual(gun(g)['k'], 'I')

    def test_tutar_hesabi_ve_gorunurluk(self):
        k = self.donem_ac(); L = self.D.liste(self.ik); self.assertNotIn('brut', str(L)); once = self.sql("SELECT count(*) FROM aidexa_people.hassas_goruntuleme WHERE alan='bordro'")[0][0]
        t = self.D.tutar(self.ik, k); self.assertEqual(t['satirlar'][self.u], dict(brut=6_000_000, mesai=0, kes=0, net=4_290_000)); self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.hassas_goruntuleme WHERE alan='bordro'")[0][0], once + 3)
        self.assertEqual(t['ucretler'][self.u][0]['brut'], 6_000_000)

    def test_bordro_dondurur_ve_geri_acar(self):
        k = self.donem_ac(); self.borc(tur='avans', tutar=2_000_000, taksit=2)
        with mock.patch.object(P.Defter, 'bu_ay', lambda d: P.ay_no(today()) - 1): self.borc(subject=self.ik2, tutar=1_000_000, taksit=1)
        yok = self.kisi('Ücretsiz', brut=None)
        self.bo('kapat', donem=k); self.bo('aktar', donem=k)
        with self.assertRaisesRegex(Conflict, '1 personelin brüt ücreti kayıtlı değil: Ücretsiz Deneme'): self.bo('hazirla', donem=k)
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', yok); self.bo('hazirla', donem=k); j = self.D.liste(self.ik); self.assertEqual(j['donemler'][0]['adim'], 4)
        t = self.D.tutar(self.ik)['satirlar'][self.ik2]; self.assertEqual((t['kes'], t['net']), (1_000_000, 3_290_000)); p, = self.plan(self.ik2, False); self.assertEqual(p['kapali']['sekil'], 'Taksitlerle tamamlandı')
        self.assertEqual(self.B.liste(self.ik)['ay'], P.ay_no(today()) + 1)
        self.h.yaz(self.ik, self.ik2, 'ucret_brut', dict(version=1, deger='99000')); self.assertEqual(self.D.tutar(self.ik)['satirlar'][self.ik2]['brut'], 6_000_000)
        self.bo('yeniden-ac', donem=k); self.assertEqual([x['d'] for x in self.plan(self.ik2)[0]['taksit']], ['acik']); self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.para_kayit WHERE tur='bordro'")[0][0], 0)

    def test_kesinti_siniri_sonraki_aya_kayar(self):
        k = self.donem_ac(); n = P.ay_no(today())
        with mock.patch.object(P.Defter, 'bu_ay', lambda d: n - 1): self.borc(tutar=1_050_000, taksit=1)
        self.h.yaz(self.ik, self.u, 'ucret_brut', dict(version=1, deger='30000')); self.assertEqual(self.D.liste(self.ik)['dusen'], 1); self.bo('kapat', donem=k); self.bo('aktar', donem=k); self.bo('hazirla', donem=k)
        p, = self.plan(); self.assertEqual([(t['ay'], t['t'], t['d']) for t in p['taksit']], [(n, 536_250, 'kesildi'), (n + 1, 513_750, 'acik')])
        self.b('erte-iste', id=p['id'], version=p['version'])
        with self.assertRaisesRegex(Conflict, 'borç planı bordro hazırlandıktan sonra değişti'): self.bo('yeniden-ac', donem=k)

    def test_adimlar_sirayla_ve_yetkiyle(self):
        k = self.donem_ac()
        with self.assertRaises(Conflict): self.bo('hazirla', donem=k)
        self.yetki(self.kisi(), kapat=False)
        with self.assertRaises(Forbidden): self.bo('kapat', donem=k)
        self.yetki(self.kisi(), onay=False); self.bo('kapat', donem=k)
        with self.assertRaises(Forbidden): self.bo('aktar', donem=k)
        with self.assertRaises(Conflict): self.bo('onay', kim=self.ik, donem=k, subject=self.u)

    def test_ucret_gecmisi(self):
        self.donem_ac(); y = (today() + timedelta(days=40)).isoformat(); e = lambda **k: self.bo('ucret-ekle', **{**dict(subject=self.u, brut=7_000_000, tarih=today().isoformat(), gerekce='Yıllık artış'), **k})
        for hata, kw in (('sıfırdan büyük', dict(brut=0)), ('1.000.000', dict(brut=100_000_001)), ('Kapanmış dönemlere', dict(tarih='2020-01-01')), ('aynı', dict(brut=6_000_000)), ('gerekçesi', dict(gerekce='yok'))):
            with self.subTest(hata), self.assertRaisesRegex(Invalid, hata): e(**kw)
        with self.assertRaises(Forbidden): e(subject=self.ik)
        e(); self.assertEqual(self.h.goster(self.ik, self.u, 'ucret_brut')['deger'], '70000.00')
        with self.assertRaisesRegex(Conflict, 'daha ileri bir tarihte'): e(brut=7_100_000)
        e(brut=8_000_000, tarih=y); self.assertEqual(self.h.goster(self.ik, self.u, 'ucret_brut')['deger'], '70000.00'); u = next(x for x in self.D.liste(self.ik)['ucretler'] if x['subject'] == self.u); self.assertEqual((u['n'], u['plan'].isoformat()), (3, y))
        self.assertEqual([h['brut'] for h in self.D.tutar(self.ik)['ucretler'][self.u]], [6_000_000, 7_000_000, 8_000_000])
        with mock.patch('aidexa_people.hassas.today', lambda: today() + timedelta(days=41)), self.s.tx() as c: self.h.ucret_vadesi(c)
        self.assertEqual(self.h.goster(self.ik, self.u, 'ucret_brut')['deger'], '80000.00')
        v = self.sql("SELECT version FROM aidexa_people.hassas_deger WHERE subject=%s AND alan='ucret_brut'", self.u)[0][0]; self.h.yaz(self.ik, self.u, 'ucret_brut', dict(version=v, deger=None)); self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.para_kayit WHERE tur='ucret'")[0][0], 0)

    def test_kart_kaydi_gecmise_islenir(self):
        self.bo('ucret-ekle', subject=self.u, brut=7_000_000, tarih=today().isoformat(), gerekce='Yıllık artış'); self.h.yaz(self.ik, self.u, 'ucret_brut', dict(version=2, deger='71000,50'))
        self.assertEqual([(h['brut'], h['gerekce']) for h in self.D.tutar(self.ik)['ucretler'][self.u]], [(6_000_000, 'Personel Kartı kaydı'), (7_100_050, 'Personel Kartı kaydı')])

    def test_donem_tanimi(self):
        k = self.donem_ac(); i = P.ay_no(today())
        with self.assertRaisesRegex(Conflict, 'dönem zaten var'): self.donem_ac()
        n = self.donem_ac(1); S = {x['id']: x['durum'] for x in self.D.liste(self.ik)['donemler']}; self.assertEqual(S, {k: 'acik', n: 'planli'})
        for hata, kw in (('1 ile 28', dict(kap=29)), ('ayında olmalı', dict(bas=k + '-01')), ('önce olamaz', dict(bit=n + '-01', bas=n + '-02'))):
            with self.subTest(hata), self.assertRaisesRegex(Invalid, hata): self.bo('donem-yaz', id=n, version=1, veri={**dict(ay=n, bas=n + '-01', bit=n + '-20', kap=3), **kw})
        u = self.donem_ac(2)
        with self.assertRaisesRegex(Conflict, 'çakışıyor'): self.bo('donem-yaz', id=n, version=1, veri=dict(ay=n, bas=n + '-01', bit=u + '-05', kap=3))
        with self.assertRaisesRegex(Conflict, 'silinemez'): self.bo('sil', tur='donem', id=k, version=1)
        self.bo('sil', tur='donem', id=n, version=1); self.assertEqual(self.D.liste(self.ik, k)['acikDonem'], k)

    def test_tanimlar(self):
        kal = lambda **k: self.bo('kalem-yaz', id=k.pop('id', None), version=k.pop('version', None), veri={**dict(kod='prm', ad='Prim ödemesi', tur='ek', vergi=True, sgk=True, tutar=50_000), **k}); i = kal()['id']; self.donem_ac()
        self.assertEqual(self.D.tutar(self.ik)['satirlar'][self.u]['net'], 4_340_000)
        for hata, kw in ((Invalid, dict(kod='p')), (Conflict, dict(kod='BRT')), (Conflict, dict(kod='PR2', ad='prim ödemesi')), (Invalid, dict(kod='PR2', ad='Yeni', tutar=10_000_001))):
            with self.subTest(kw), self.assertRaises(hata): kal(**kw)
        kal(id='k1', version=1, kod='XXX', ad='Brüt aylık'); self.assertEqual(next(t['veri'] for t in self.D.liste(self.ik)['tanimlar'] if t['id'] == 'k1')['kod'], 'BRT')
        kd = dict(harf='Ü', ad='Ücretsiz izin', ucretli=False, kat='', kalem=i, renk='R'); j = self.bo('kod-yaz', id=None, version=None, veri=kd)['id']
        with self.assertRaisesRegex(Conflict, 'kullanımda: Ücretsiz izin'): self.bo('sil', tur='kalem', id=i, version=1)
        with self.assertRaisesRegex(Conflict, 'katsayısı kullanımda'): self.bo('sil', tur='kat', id='fm', version=1)
        self.bo('sil', tur='kod', id=j, version=1); self.bo('aktif', tur='kalem', id=i, version=1); self.bo('sil', tur='kalem', id=i, version=2)
        with self.assertRaisesRegex(Conflict, 'sistem kodudur'): self.bo('aktif', tur='kod', id='C', version=1)
        self.bo('kat-yaz', id='fm', version=1, veri=dict(ad='Fazla mesai', deger=1.75))
        with self.assertRaises(Invalid): self.bo('kat-yaz', id=None, version=None, veri=dict(ad='Gece', deger=3.5))
        T = dict(bas=today().isoformat(), bit=(today() + timedelta(days=9)).isoformat(), tutar=100); t = self.bo('tav-yaz', id=None, version=None, veri=T)['id']
        with self.assertRaisesRegex(Conflict, 'çakışıyor'): self.bo('tav-yaz', id=None, version=None, veri=T)
        with self.assertRaisesRegex(Conflict, 'Bugün geçerli'): self.bo('sil', tur='tav', id=t, version=1)
        self.bo('par-yaz', version=1, kes=20, bolen=225); self.assertEqual(self.B.liste(self.ik)['genel'], 20)
        with self.assertRaisesRegex(Invalid, 'Değişiklik yok'): self.bo('par-yaz', version=2, kes=20, bolen=225)


class ButcePostgres(ParaTaban):
    Y = property(lambda s: today().year)
    def p(self, y=None): return next(p for p in self.U.liste(self.ik)['planlar'] if p['yil'] == (y or self.Y))
    def kal(self, y=None, **k):
        y = y or self.Y; return self.bu('kalem-yaz', yil=y, version=self.p(y)['version'], id=k.pop('id', None), veri={**dict(ad='Eğitim', tur='Eğitim', baz='sabit', yillik=1000, kisi=0, dagit='esit', w=[], aktif=True), 'not': '', **k})['id']

    def test_plan_ve_yetki(self):
        self.assertEqual([(p['yil'], p['durum'], p['kalemler']) for p in self.U.liste(self.ik)['planlar']], [(self.Y + 1, 'Taslak', []), (self.Y, 'Taslak', []), (self.Y - 1, 'Kapalı', [])])
        y = self.kisi('Yetkisiz'); j = self.U.liste(y); self.assertFalse(j['yaz']); self.assertTrue(j['neden']); self.assertEqual(j['gercek'], {})
        with self.assertRaises(Forbidden): self.bu('kopya', kim=y, yil=self.Y, version=None)
        with self.assertRaises(Conflict): self.bu('onayla', yil=self.Y, version=None)
        a = self.kal(); b = self.kal(ad='Kadro', baz='norm', yillik=0, kisi=10); j = self.U.liste(self.ik); self.assertEqual([k['tutar'] for k in self.p()['kalemler']], [1000, 10 * j['norm']]); self.assertGreaterEqual(j['norm'], 4)
        for hata, kw in ((Conflict, dict(ad='eğitim')), (Invalid, dict(ad='X', yillik=0)), (Invalid, dict(ad='X', dagit='elle', w=[50] * 12)), (Invalid, dict(ad='X', tur='Yok'))):
            with self.subTest(kw), self.assertRaises(hata): self.kal(**kw)
        with self.assertRaises(Conflict): self.bu('kalem-sira', yil=self.Y, version=1, id=b, yon=-1)
        self.bu('kalem-sira', yil=self.Y, version=2, id=b, yon=-1); self.bu('kalem-aktif', yil=self.Y, version=3, id=a)
        with self.assertRaisesRegex(Conflict, 'En az bir aktif'): self.bu('kalem-aktif', yil=self.Y, version=4, id=b)
        self.bu('onayla', yil=self.Y, version=4); eski = self.p()['kalemler'][0]['tutar']; self.kisi('Yeni'); self.assertEqual(self.p()['kalemler'][0]['tutar'], eski)
        with self.assertRaisesRegex(Conflict, 'onaylı'): self.kal(ad='Geç kalem')
        self.bu('kopya', yil=self.Y + 1, version=None); self.assertEqual(self.p(self.Y + 1)['kalemler'][0]['tutar'], eski + 10)
        self.bu('pay-yaz', yil=self.Y, version=5, pay=dict(loc={'gm': 60, 'x1': 40}, dir={'a': 100}))
        with self.assertRaisesRegex(Invalid, 'toplamı 100'): self.bu('pay-yaz', yil=self.Y, version=6, pay=dict(loc={'gm': 60}, dir={'a': 100}))

    def test_revizyon(self):
        a = self.kal(yillik=100_000); self.bu('onayla', yil=self.Y, version=1); r = dict(yil=self.Y, kalem=a, eski=100_000, yeni=105_000, gerekce='Ek kontenjan için bütçe artışı gerekiyor', akis=0); R = lambda: self.U.liste(self.ik)['revizyonlar']
        for hata, kw in ((Invalid, dict(yeni=100_000)), (Invalid, dict(gerekce='kısa')), (Invalid, dict(yeni=120_000)), (Conflict, dict(eski=1)), (Conflict, dict(yil=self.Y + 1))):
            with self.subTest(kw), self.assertRaises(hata): self.bu('rev-ekle', **{**r, **kw})
        self.assertEqual(self.bu('rev-ekle', **r)['no'], 'REV-%d-01' % self.Y)
        with self.assertRaisesRegex(Conflict, 'bekleyen bir revizyon'): self.bu('rev-ekle', **r)
        with self.assertRaises(Forbidden): self.bu('rev-onay', yil=self.Y, sira=1, version=1)
        with self.assertRaises(Forbidden): self.bu('rev-geri', kim=self.ik2, yil=self.Y, sira=1, version=1)
        self.assertEqual(self.bu('rev-onay', kim=self.ik2, yil=self.Y, sira=1, version=1)['sonraki'], AKIS[0][1][1]); self.assertEqual(self.p()['kalemler'][0]['tutar'], 100_000)
        self.bu('rev-onay', kim=self.ik2, yil=self.Y, sira=1, version=2); self.assertEqual((self.p()['kalemler'][0]['tutar'], R()[0]['durum'], R()[0]['kim']), (105_000, 'onaylandi', 'İpek Deneme'))
        self.bu('rev-ekle', **{**r, 'eski': 105_000, 'yeni': 90_000, 'akis': 1}); self.bu('rev-red', kim=self.ik2, yil=self.Y, sira=2, version=1, gerekce='Şimdilik gerekli değil'); self.assertEqual(R()[0]['durum'], 'reddedildi')
        self.bu('rev-ekle', **{**r, 'eski': 105_000, 'yeni': 106_000}); self.bu('rev-geri', yil=self.Y, sira=3, version=1); self.assertEqual(R()[0]['durum'], 'geri')

    def test_gerceklesen_yalniz_hazirlanan_bordrodan(self):
        self.assertEqual(self.U.liste(self.ik)['gercek'], {}); k = self.donem_ac()
        for a in ('kapat', 'aktar', 'hazirla'): self.bo(a, donem=k)
        self.assertEqual(self.U.liste(self.ik)['gercek'], {str(self.Y): {str(today().month - 1): {'ucret': 180_000, 'mesai': 0, 'kisi': 3}}})


if __name__ == '__main__': unittest.main()
