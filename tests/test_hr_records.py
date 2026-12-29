"""EXA-121: Performans ve Zimmet Paneli kayıt kuralları (veritabanı gerekmez: coz + uygula)."""
import unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people import hr_records as H
from aidexa_people.domain import Conflict, Forbidden, Invalid, today


def gun(n): return (today() + timedelta(days=n)).isoformat()


class Defter:
    """Kaydı bellekte tutar; yalnız kurallardan geçen istek işlenir."""
    def __init__(self, area): self.area, self.d = area, {}
    def degis(self, tur, data, ident=None, sub=None, surum='oto', sort=0):
        i = ident or str(uuid4())
        return dict(kind=tur, id=i, version=(self.d[i]['version'] if i in self.d else None) if surum == 'oto' else surum, subject=sub, sort=sort, data=data)
    def yaz(self, *degisiklik, actor='yonetici', ik=False):
        _, _, istek = H.coz(self.area, dict(changes=list(degisiklik), topic='', summary=''))
        for tur, ident, e, y in H.uygula(self.area, dict(self.d), istek, actor, ik):
            if y is None: del self.d[ident]
            else: self.d[ident] = dict(y, version=e['version'] + 1 if e else 1)
        return degisiklik[0]['id']
    def koy(self, tur, data, sub=None, **k): return self.yaz(self.degis(tur, data, sub=sub, **k))
    def al(self, i): return dict(self.d[i]['data'])


class Zimmet(unittest.TestCase):
    def setUp(self):
        self.z = z = Defter('zimmet'); self.birim = str(uuid4())
        self.kat = z.koy('zkat', dict(ad='Bilgisayar', ac='', on=True))
        self.kalem = z.koy('zkalem', dict(cat=self.kat, ad='Dizüstü', marka='A', model='B', on=True))
        self.dem = z.koy('zdemirbas', self.d())
    def d(self, **k):
        return dict(dict(no=1001, k=self.kalem, seri='SN-1', d=gun(-10), st='Depoda', tut='—', alis=gun(-10), bedel=10, loc=self.birim, raf='', used=False, yen=None, tpl=None, rtpl=None, hg=''), **k)
    def ver(self, sub='kisi-1', **k): return self.z.degis('zdemirbas', self.d(st='Zimmette', tut='İmza bekliyor', d=gun(0), used=True), self.dem, sub, **k)

    def test_give_and_return(self):
        z = self.z; z.yaz(self.ver())
        with self.assertRaises(Conflict): z.yaz(z.degis('zdemirbas', dict(z.al(self.dem)), self.dem, 'kisi-2'))
        with self.assertRaises(Conflict): z.yaz(z.degis('zdemirbas', None, self.dem))
        with self.assertRaises(Invalid): z.yaz(z.degis('zdemirbas', dict(z.al(self.dem)), self.dem))  # zimmette ama kişi yok
        z.yaz(z.degis('zdemirbas', self.d(used=True), self.dem))
        with self.assertRaises(Conflict): z.yaz(z.degis('zdemirbas', None, self.dem))  # geçmişi var

    def test_version_and_own_record(self):
        for v in (None, 7):
            with self.assertRaises(Conflict): self.z.yaz(self.ver(surum=v))
        with self.assertRaises(Forbidden): self.z.yaz(self.ver('kisi-1'), actor='KISI-1', ik=True)
        self.z.yaz(self.ver('kisi-1'), actor='kisi-1')  # portal yöneticisi

    def test_service_moves_together(self):
        z = self.z; ser = self.d(st='Serviste', used=True)
        s = dict(no=1, item=self.dem, giris=gun(-1), neden='Ekran', firma='', bedel=0, durum='Açık', cikis=None, sonuc='')
        with self.assertRaises(Conflict): z.yaz(z.degis('zdemirbas', ser, self.dem))
        with self.assertRaises(Conflict): z.koy('zservis', s)
        sid = str(uuid4()); z.yaz(z.degis('zdemirbas', ser, self.dem), z.degis('zservis', s, sid))
        z.yaz(z.degis('zdemirbas', self.d(used=True), self.dem), z.degis('zservis', dict(s, durum='Kapalı', cikis=gun(0), sonuc='Onarıldı'), sid))
        with self.assertRaises(Conflict): z.yaz(z.degis('zservis', dict(s), sid))

    def test_definitions(self):
        z = self.z
        for f in (lambda: z.koy('zkat', dict(ad='BİLGİSAYAR', ac='', on=True)), lambda: z.yaz(z.degis('zkalem', None, self.kalem)), lambda: z.yaz(z.degis('zkat', None, self.kat)),
                  lambda: z.koy('zdemirbas', self.d(no=1002)), lambda: z.koy('zdemirbas', self.d(seri='SN-2')), lambda: z.koy('ztutanak', {'tur': 'İade', 'ad': 'T', 'metin': '[KİŞİ] [DEMİRBAŞ] ' + 'x' * 30, 'on': True, 'def': False})):
            with self.assertRaises(Conflict): f()
        with self.assertRaises(Invalid): z.koy('zdemirbas', self.d(no=1002, seri='SN-2', alis=gun(1)))

    def test_closed_kinds(self):
        """İSG tanımları buradan yazılmaz; sağlık kaydı ve belge dosyası için tür yoktur."""
        for tur in ('kk', 'gr', 'muayene', 'rapor', 'dosya', 'form', None, []):
            with self.assertRaises(Invalid): self.z.koy(tur, dict(ad='x'))
        with self.assertRaises(Invalid): self.z.koy('zkat', dict(ad='x', ac='', on=True, tani='x'))
        self.assertFalse([t for a in H.ALANLAR.values() for t in a if t in ('muayene', 'saglik', 'dosya')])

    def test_ppe_delivery(self):
        z = self.z; kk = str(uuid4()); z.d[kk] = dict(id=kk, kind='kk', subject=None, sort=0, version=1, data=dict(ad='Baret', kat='Baş', ay=12, std='', aktif=True))
        t = dict(no=1, k=kk, teslim=gun(0), yen=gun(365), tut='İmza bekliyor', tpl=None, durum='Aktif'); i = z.koy('kkt', t, 'kisi-1')
        with self.assertRaises(Conflict): z.koy('kkt', dict(t, no=2), 'kisi-1')
        with self.assertRaises(Conflict): z.yaz(z.degis('kkt', None, i))
        with self.assertRaises(Invalid): z.koy('kkt', dict(t, no=2, yen=gun(0)), 'kisi-2')
        with self.assertRaises(Invalid): z.koy('kkt', dict(t, no=2))
        z.yaz(z.degis('kkt', dict(t, durum='Yenilendi'), i, 'kisi-1'), z.degis('kkt', dict(t, no=2), sub='kisi-1'))


class Performans(unittest.TestCase):
    def setUp(self):
        self.p = p = Defter('performans'); f = lambda ad, k: p.koy('form', dict(ad=ad, kitle=k, aktif=True, bolumler=[dict(id='b', ad='B', ag=100, yet=[dict(id='y', ad='Y', ag=100, sorular=[dict(id='s', m='S')])])]))  # noqa: E731
        i = str(uuid4()); p.d[i] = dict(id=i, kind='hkategori', subject=None, sort=0, version=1, data=dict(ad='Tüm çalışanlar', tur='all', aktif=True)); self.kat = i
        self.f, self.fy = f('Çalışan', 'Tüm çalışanlar'), f('Yönetici', 'Yöneticiler'); self.don = p.koy('donem', self.donem())
    def donem(self, kay=0, **k):
        g = lambda n: gun(n + kay)  # noqa: E731
        return dict(dict(ad='D%d' % kay, bas=g(-30), bit=g(60), son=g(40), hB=g(-30), hS=g(-20), oB=g(-10), oS=g(5), yB=g(6), yS=g(15), tB=g(6), tS=g(20), kal=g(25), sonuc=g(45), form=self.f, formY=self.fy, durum='Planlandı'), **k)
    def deg(self, **k): return dict(dict(donem=self.don, hedef=0, oz=None, yon=None, durum='Başlamadı'), **{'not': '', **k})
    def ac(self): self.p.yaz(self.p.degis('donem', self.donem(durum='Açık'), self.don))

    def test_period(self):
        p = self.p
        with self.assertRaises(Conflict): p.koy('degerlendirme', self.deg(), 'kisi-1')  # açık dönem yok
        self.ac(); ikinci = p.koy('donem', self.donem(100))
        for f in (lambda: p.koy('donem', self.donem(10)), lambda: p.yaz(p.degis('donem', self.donem(100, durum='Açık'), ikinci)), lambda: p.yaz(p.degis('donem', None, self.don)), lambda: p.yaz(p.degis('form', None, self.f))):
            with self.assertRaises(Conflict): f()
        with self.assertRaises(Invalid): p.koy('donem', self.donem(300, kal=gun(300)))
        p.yaz(p.degis('donem', self.donem(durum='Kapandı'), self.don))
        with self.assertRaises(Conflict): p.yaz(p.degis('donem', self.donem(durum='Açık'), self.don))

    def test_review(self):
        p = self.p; self.ac(); i = p.koy('degerlendirme', self.deg(), 'kisi-1')
        with self.assertRaises(Conflict): p.koy('degerlendirme', self.deg(), 'kisi-1')
        for k in (dict(yon=4, durum='Tamamlandı'), dict(oz=4, durum='Tamamlandı'), dict(oz=6, durum='Yöneticide')):
            with self.assertRaises(Invalid): p.yaz(p.degis('degerlendirme', self.deg(**k), i, 'kisi-1'))
        with self.assertRaises(Forbidden): p.yaz(p.degis('degerlendirme', self.deg(oz=5, yon=5, durum='Tamamlandı'), i, 'kisi-1'), actor='kisi-1', ik=True)
        p.yaz(p.degis('degerlendirme', self.deg(oz=4, yon=4.5, durum='Tamamlandı'), i, 'kisi-1'))
        with self.assertRaises(Conflict): p.yaz(p.degis('degerlendirme', None, i))

    def test_goals_and_360(self):
        p = self.p; h = lambda ag: dict(ad='H', acik='', tip='Sayısal', kat=self.kat, birim=None, ag=ag, il=0, gercek='0 / 5')  # noqa: E731
        p.koy('hedef', h(60))
        with self.assertRaises(Conflict): p.koy('hedef', h(41))
        with self.assertRaises(Conflict): p.yaz(p.degis('hkategori', None, self.kat))
        g = dict(deg=180, kapsam='Birim', kisiler=[dict(s='kisi-1', il='Kendisi'), dict(s='kisi-2', il='Üst')], yanit=[]); i = p.koy('geri360', g, 'kisi-1')
        with self.assertRaises(Conflict): p.koy('geri360', g, 'kisi-1')
        with self.assertRaises(Invalid): p.koy('geri360', dict(g, deg=360), 'kisi-3')
        with self.assertRaises(Conflict): p.yaz(p.degis('geri360', dict(g, kisiler=g['kisiler'][:1], deg=90), i, 'kisi-1'))
        p.yaz(p.degis('geri360', dict(g, yanit=[dict(i=1, p=4, n='')]), i, 'kisi-1'))
        with self.assertRaises(Invalid): p.yaz(p.degis('geri360', g, i, 'kisi-1'))  # verilmiş yanıt geri alınmaz

    def test_separate_360_manager_closed(self):
        """A-277: amir organizasyondan gelir; eski kayıt durur, yenisi yazılmaz ve öteki kayıtları engellemez."""
        p = self.p; b = str(uuid4())
        with self.assertRaises(Conflict): p.koy('amir360', dict(birim=b), 'kisi-1')
        for i in ('e1', 'e2'): p.d[i] = dict(id=i, kind='amir360', subject='kisi-1', sort=0, version=1, data=dict(birim=b))
        self.ac(); self.assertIn('e1', p.d)


class Isg(unittest.TestCase):
    def setUp(self):
        self.z = z = Defter('isg')
        # Sunucuda göçle gelen kilitli tanımlar (057); ad katalogdan.
        for tur, d in (('egturu', dict(kid=str(uuid4()), ad='Temel', per='sinif', ay=0, zor=True, hedef='all', aktif=True)), ('mturu', dict(ad='Periyodik', kay='sinif', ay=0, ozel6=True, aktif=True)),
                       ('uyari', dict(ad='SGK', key='sgk', yasal='', gun=[2, 1, 0], birim='iş günü', roller=['isg'], kanal=['portal'], aktif=True))):
            i = str(uuid4()); z.d[i] = dict(id=i, kind=tur, subject=None, sort=0, data=d, version=1); setattr(self, tur, i)
        self.kk = z.koy('kk', dict(ad='Baret', kat='Baş koruma', ay=60, std='', aktif=True))
    def olay(self, **k): return dict(dict(tur='Ramak kala', d=gun(-3), loc=str(uuid4()), yer='', t='Islak zemin', sgk=None, dof='Yok', ter=None, akt=''), **k)

    def test_locked(self):
        z = self.z
        for i, d in ((self.egturu, dict(aktif=False)), (self.egturu, dict(ad='Başka')), (self.egturu, dict(per='sabit', ay=12)), (self.mturu, dict(aktif=False)), (self.uyari, dict(aktif=False)), (self.uyari, dict(ad='Başka')), (self.uyari, None)):
            with self.assertRaises(Conflict): z.yaz(z.degis(z.d[i]['kind'], None if d is None else dict(z.al(i), **d), i))
        z.yaz(z.degis('uyari', dict(z.al(self.uyari), gun=[3, 1]), self.uyari)); z.yaz(z.degis('egturu', dict(z.al(self.egturu), hedef='loj'), self.egturu))
        with self.assertRaises(Conflict): z.koy('egturu', dict(kid=None, ad='İkinci temel', per='sinif', ay=0, zor=True, hedef='all', aktif=True))
        with self.assertRaises(Conflict): z.koy('uyari', dict(z.al(self.uyari), ad='Sahte yasal'))
        with self.assertRaises(Invalid): z.koy('egturu', dict(kid=str(uuid4()), ad='x', per='sabit', ay=12, zor=True, hedef='all', aktif=True))

    def test_event(self):
        z = self.z; z.koy('olay', self.olay())
        dof = dict(dof='Açık', ter=gun(5), akt='Kaplama')
        for sub, k in ((None, dict(tur='İş kazası')), (None, dict(d=gun(1))), (None, dict(sgk=gun(-1))), (None, dof), ('kisi-1', {}), ('kisi-1', dict(dof, ter=gun(-9))), ('kisi-1', dict(dof, tur='İş kazası', sgk=gun(-5)))):
            with self.assertRaises(Invalid): z.koy('olay', self.olay(**k), sub)
        z.koy('olay', self.olay(**dof, tur='İş kazası', sgk=gun(-2)), 'kisi-1')

    def test_hazard_and_workplace(self):
        z = self.z; i = z.koy('tehlike', dict(sinif='tehlikeli', gerekce='Depoda çalışıyor'), 'kisi-1')
        with self.assertRaises(Invalid): z.yaz(z.degis('tehlike', dict(sinif='tehlikeli', gerekce='x'), i, 'kisi-1'))
        with self.assertRaises(Conflict): z.yaz(z.degis('tehlike', None, i))
        with self.assertRaises(Conflict): z.koy('tehlike', dict(sinif='az_tehlikeli', gerekce='Ofiste çalışıyor'), 'kisi-1')
        with self.assertRaises(Forbidden): z.yaz(z.degis('tehlike', dict(sinif=None, gerekce=''), i, 'kisi-1'), actor='kisi-1', ik=True)
        z.yaz(z.degis('tehlike', dict(sinif=None, gerekce=''), i, 'kisi-1'))
        b = str(uuid4()); z.koy('isyeri', dict(birim=b, nace='88.99.07', resmi='Az tehlikeli'))
        for n, r, x in ((b, 'Tehlikeli', '88.99'), (str(uuid4()), '', '88.99'), (str(uuid4()), 'Tehlikeli', '8899')):
            with self.assertRaises((Conflict, Invalid)): z.koy('isyeri', dict(birim=n, nace=x, resmi=r))

    def test_ppe_and_programme(self):
        z = self.z; z.koy('gr', dict(ad='Saha', risk='Düşen cisim', hedef='loj', items=[self.kk], per=[dict(k=self.kk, ay=6)]))
        with self.assertRaises(Conflict): z.yaz(z.degis('kk', None, self.kk))
        with self.assertRaises(Invalid): z.koy('gr', dict(ad='Ofis', risk='Yok', hedef='all', items=[], per=[dict(k=self.kk, ay=6)]))
        z.koy('kkt', dict(no=1, k=self.kk, teslim=gun(0), yen=gun(30), tut='İmza bekliyor', tpl=None, durum='Aktif'), 'kisi-1')
        t = z.koy('egturu', dict(kid=None, ad='Sürüş', per='sabit', ay=36, zor=True, hedef='arac', aktif=True))
        z.koy('program', dict(yil=2027, ay=2, egt=t, ad='Sürüş', hedef='Şoförler', kisi=5, dur='Planlandı'))
        with self.assertRaises(Conflict): z.yaz(z.degis('egturu', None, t))

    def test_no_health_records(self):
        """Muayene kaydı ve rapor/test talebi için tür yoktur; olay kaydında yaralanan için alan yoktur."""
        for tur in ('muayene', 'sg', 'rt', 'rapor', 'talep'): self.assertFalse(any(tur == k for a in H.ALANLAR.values() for k in a))


class Egitim(unittest.TestCase):
    def setUp(self):
        self.z = z = Defter('egitim')
        self.al = z.koy('egtalan', dict(ad='İdari İşler', acik='', aktif=True))
        self.yt = z.koy('egtyetkinlik', dict(kid=None, ad='Raporlama', acik='', alan=self.al, aktif=True))
        self.sv = [z.koy('egtseviye', dict(ad=a, acik='')) for a in ('Başlangıç', 'Yetkin', 'Usta')]
        self.ad = [z.koy('egtadim', dict(ad=a, acik='', hafta=2)) for a in ('Uyum', 'Uygulama', 'Belge')]
        self.don = z.koy('egtdonem', self.d())
    def d(self, **k): return dict(dict(ad='Güz', bas=gun(-30), bit=gun(60), sinav=[dict(tarih=gun(-5), gecme=70), dict(tarih=gun(30), gecme=70)], alanlar=[self.al], norm=[dict(b=str(uuid4()), a=self.al, n=3)]), **k)
    def esle(self, sub='kisi-1', **k): return self.z.koy('egtesle', dict(dict(donem=self.don, mentor='kisi-2', yet=[self.yt], adim=self.ad[0], bas=gun(-20)), **k), sub)

    def test_period(self):
        z = self.z
        for k in (dict(bit=gun(-31)), dict(sinav=[dict(tarih=gun(30), gecme=70), dict(tarih=gun(-5), gecme=70)]), dict(alanlar=[str(uuid4())]), dict(bas=gun(-90), bit=gun(-1), sinav=[dict(tarih=gun(-80), gecme=70), dict(tarih=gun(-20), gecme=70)])):
            with self.assertRaises(Invalid): z.koy('egtdonem', self.d(ad='Başka', **k))
        with self.assertRaises(Conflict): z.koy('egtdonem', self.d(ad='Çakışan', bas=gun(50), bit=gun(90), sinav=[dict(tarih=gun(55), gecme=70), dict(tarih=gun(70), gecme=70)]))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtdonem', None, self.don))
        z.d[self.don]['data'].update(bas=gun(-90), bit=gun(-1), sinav=[dict(tarih=gun(-80), gecme=70), dict(tarih=gun(-20), gecme=70)])
        with self.assertRaises(Conflict): z.yaz(z.degis('egtdonem', self.d(), self.don))
        with self.assertRaises(Conflict): self.esle()

    def test_match_and_result(self):
        z = self.z; sonuc = dict(donem=self.don, sinav=1, puan=80)
        with self.assertRaises(Invalid): z.koy('egtsonuc', sonuc, 'kisi-1')
        with self.assertRaises(Invalid): self.esle(mentor='kisi-1')
        self.esle(); r = z.koy('egtsonuc', sonuc, 'kisi-1')
        with self.assertRaises(Conflict): self.esle(mentor='kisi-3')
        with self.assertRaises(Conflict): z.koy('egtsonuc', sonuc, 'kisi-1')
        with self.assertRaises(Forbidden): z.yaz(z.degis('egtsonuc', dict(sonuc, puan=100), r, 'kisi-1'), actor='kisi-1', ik=True)
        with self.assertRaises(Invalid): z.yaz(z.degis('egtsonuc', dict(sonuc, puan=101), r, 'kisi-1'))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtyetkinlik', None, self.yt))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtadim', None, self.ad[0]))
        z.yaz(z.degis('egtsonuc', None, r))

    def test_catalogs(self):
        z = self.z
        with self.assertRaises(Conflict): z.yaz(z.degis('egtalan', None, self.al))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtalan', dict(ad='İdari İşler', acik='', aktif=False), self.al))
        with self.assertRaises(Conflict): z.koy('egtseviye', dict(ad='USTA', acik=''))
        z.koy('egtayar', dict(hedef=self.sv[1]))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtseviye', None, self.sv[1]))
        z.yaz(z.degis('egtseviye', None, self.sv[0]))
        with self.assertRaises(Conflict): z.yaz(z.degis('egtseviye', None, self.sv[2]))
        with self.assertRaises(Invalid): z.yaz(z.degis('egtyetkinlik', dict(z.al(self.yt), kid=str(uuid4())), self.yt))


if __name__ == '__main__': unittest.main()
