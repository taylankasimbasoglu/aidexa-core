"""EXA-144: Araç ve Filo uçları; gerçek uç ve gerçek PostgreSQL (GitHub kontrolünde, tek kullanımlık veritabanı). Bütün kayıtlar uydurmadır."""
import base64, io, os, tempfile, unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import uuid4
import psycopg
from aidexa_people import yetki_kapi as kapi
from aidexa_people.domain import today

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR:
    import hassas_ornek as O
    import test_yetki_kapi as T
    from aidexa_people.filo import eposta
    from aidexa_people.hr_records import HrRecords
ROL, SURUCU = ('portal-access', 'access-fleet-management'), ('portal-access',)
SIG = dict(karsi='', tutanak='Yok', sigorta='', dosya='')
SASI = 'WVWZZZ1JZXW000001'
g = lambda n=0: (today() + timedelta(days=n)).isoformat()


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class FiloPostgres(unittest.TestCase):
    kok, rol, al = (T.Uygulama.kok, T.Uygulama.rol, T.Uygulama.al) if HAZIR else (None,) * 3

    def setUp(self):
        T.Uygulama.setUp(self); self.tmp = tempfile.TemporaryDirectory(); self.anahtar = O.anahtar_yaz(Path(self.tmp.name) / 'anahtar', O.anahtar()); self.temizle(); self.dem = {}
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")
            for k in ('ast', 'yan'): c.execute("INSERT INTO aidexa_people.vehicle_authority(subject,manual_status,manual_reason,manual_by,manual_at) VALUES(%s,'aktif','Deneme','test-admin',now())", (self.k[k],))
        self.filo, self.sur = self.istemci('ben'), self.istemci('ast', SURUCU)

    def tearDown(self): self.temizle(); self.tmp.cleanup(); T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            for t in ('eposta', 'bildirim', 'gecmis', 'iptal', 'dosya', 'hareket', 'lastik', 'hasar', 'ceza', 'gider', 'yakit', 'islem', 'gorev', 'telefon', 'zimmet', 'parca', 'servis', 'tarih', 'km', 'arac', 'firma'): c.execute('DELETE FROM aidexa_people.filo_' + t)
            c.execute("UPDATE aidexa_people.filo_ayar SET gun='{30,7,1}',eposta_gun=2,km=1000,kime='{sorumlu,zimmetli}',sorumlular='{}',onaycilar='{}',version=1")
            c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('zdemirbas','zkalem','zkat') AND id=ANY(%s)", (list(getattr(self, 'dem', {}).values()),)); c.execute('DELETE FROM aidexa_people.hassas_anahtar'); c.execute('DELETE FROM aidexa_people.person_detail WHERE subject=ANY(%s)', (list(self.k.values()),)); c.execute('DELETE FROM aidexa_people.vehicle_authority WHERE subject=ANY(%s)', (list(self.k.values()),))

    def istemci(self, kim, roller=ROL, acik='1'):
        with mock.patch.dict(os.environ, {'AIDEXA_FILO_ACIK': acik, 'AIDEXA_FILO_HATIRLATICI': '0', 'AIDEXA_HASSAS_ANAHTAR_DOSYASI': str(self.anahtar)}): c = T.Uygulama.istemci(self, kim, roller)
        c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; return c

    def is_(self, islem, kod=200, c=None, /, *, _c=None, istek=None, **veri):
        r = (c or _c or self.filo).post(self.e.P + '/filo/islem', json=dict(istek=istek or str(uuid4()), islem=islem, veri=veri), headers=self.e.H); self.assertEqual(r.status_code, kod, (islem, r.get_data(as_text=True)[:300])); return r.get_json()
    def hata(self, metin, islem, kod=400, /, **k): self.assertIn(metin, self.is_(islem, kod, **k)['error'])
    def oku(self, c=None): return self.al(c or self.filo, '/filo')
    def bir(self, liste, c=None, **k): return next(x for x in self.oku(c)[liste] if all(x[a] == b for a, b in k.items()))

    ARAC = dict(id=None, s=None, ad='Deneme Araç', tip='Otomobil', yil=2020, yakit='Dizel', birim=None, km=1000, aktif=True, sasi='', motor='', tescil='', sahip='Dernek malı', sahipAd='', dn='', muayene='', sigorta='', bakim='', **{'not': ''})
    def arac(self, plaka='99 TST 001', **k): self.is_('aracYaz', **dict(self.ARAC, plaka=plaka, **k)); return self.bir('v', plaka=plaka)['id']
    def zimmet(self, v, kim='ast', km=1000, **k): return self.is_('zimmetVer', **dict(dict(v=v, kisi=self.k[kim], tarih=g(), km=km, mal=[], dem=[]), **k))['git'][7:]
    def demirbas(self):
        kat, kalem, dem = (str(uuid4()) for _ in range(3)); self.hr = HrRecords(self.s); self.no = int(self.x, 16) % 9000000 + 1; self.dem = dict(d=dem, k=kalem, t=kat)
        self.zd = dict(no=self.no, k=kalem, seri='SN-' + self.x, d=g(-1), st='Depoda', tut='—', alis='2026-01-05', bedel=10.5, loc=self.b['ust'], raf='', used=False, yen=None, tpl=None, rtpl=None, hg='')
        self.panel(('zkat', kat, None, None, dict(ad='K' + self.x, ac='', on=True)), ('zkalem', kalem, None, None, dict(cat=kat, ad='Telsiz' + self.x, marka='A', model='B', on=True)), ('zdemirbas', dem, None, None, self.zd)); return dem
    def panel(self, *l): return self.hr.save('test-admin', 'zimmet', dict(changes=[dict(kind=k, id=i, version=v, subject=s, sort=0, data=d) for k, i, v, s, d in l], topic='Zimmet', summary='Deneme'))
    def dkayit(self): return next(r for r in self.hr.listing('zimmet')['items'] if r['id'] == self.dem['d'])

    def test_kapaliyken_uc_yok(self): self.al(self.istemci('ben', acik=''), '/filo', 404)

    def test_yetki(self):
        v = self.arac(); w = self.arac('99 TST 002'); self.al(self.istemci('vekil', SURUCU), '/filo', 403); self.assertEqual(self.oku()['rol'], 'filo'); r = self.oku(self.sur); self.assertEqual((r['rol'], r['p'], r['birimler']), ('surucu', [], []))
        self.assertEqual({tuple(sorted(x)) for x in r['v']}, {('ad', 'aktif', 'id', 'km', 'musait', 'plaka')})  # sürücü başkasının aracında yalnız bunları görür
        self.hata('yetkiniz yok', 'aracYaz', 403, _c=self.sur, **dict(self.ARAC, plaka='99 X 1')); self.hata('üzerinize kayıtlı değil', 'yakit', 403, _c=self.sur, v=v, tarih=g(), km=1100, cins='Dizel', lt='10', tutar='500', dolu=True, ist='')
        self.zimmet(v); self.is_('yakit', _c=self.sur, v=v, tarih=g(), km=1100, cins='Dizel', lt='10.5', tutar='500', dolu=True, ist=''); self.is_('kmYaz', 403, self.sur, v=w, tarih=g(), km=2000)
        self.assertEqual(self.bir('v', self.sur, id=v)['tip'], 'Otomobil'); self.assertEqual(self.bir('y')['lt'], 10.5)
        self.assertEqual(self.filo.post(self.e.P + '/filo/islem', json=dict(istek=str(uuid4()), islem='firmaEkle', veri=dict(ad='X', tel='', **{'is': ''})), headers={'Origin': 'https://kotu.example'}).status_code, 403)

    def telefon_istemcisi(self):
        c = self.istemci('ben').application.test_client(); c.basla = {'Origin': self.e.H['Origin'], 'Sec-Fetch-Site': 'same-origin'}; return c
    def tel(self, c, yol='', kod=200, veri=None, **b):
        r = c.get(self.e.P + '/filo/telefon') if veri is None else c.post(self.e.P + '/filo/telefon' + yol, json=veri, headers={**c.basla, **b}); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return r.get_json()
    KAYIT = dict(ad='ast', soyad='Deneme', birim='Lojistik', lokasyon='Merkez')

    def test_telefon_kaydi(self):
        v = self.arac(); self.zimmet(self.arac('99 TST 002'), 'yan'); c = self.telefon_istemcisi(); bas = lambda km=1005, **k: dict(istek=str(uuid4()), islem='gorevBasla', veri=dict(v=v, km=km, tarih='', saat='', amac='Yardım dağıtımı', **k))
        self.assertEqual(self.tel(c), {'durum': 'yok'}); self.tel(c, '/islem', 403, bas()); self.tel(c, '/kayit', 400, dict(self.KAYIT, birim=' ')); self.tel(c, '/kayit', 403, self.KAYIT, Origin='https://kotu.example'); self.tel(c, '/kayit', 403, self.KAYIT, **{'Sec-Fetch-Site': 'cross-site'})
        r = c.post(self.e.P + '/filo/telefon/kayit', json=self.KAYIT, headers=c.basla); cerez = r.headers['Set-Cookie']; [self.assertIn(x, cerez) for x in ('__Host-aidexa-telefon=', 'Secure', 'HttpOnly', 'SameSite=Strict', 'Path=/')]; self.assertEqual(r.get_json(), {'durum': 'bekliyor', 'ad': 'ast Deneme'})
        self.assertEqual(self.tel(c), {'durum': 'bekliyor', 'ad': 'ast Deneme'}); self.tel(c, '/islem', 403, bas()); self.tel(c, '/kayit', 200, dict(self.KAYIT, lokasyon='Depo')); t, = self.oku()['tf']; self.assertEqual((t['lok'], t['durum'], t['k']), ('Depo', 'Bekliyor', ''))
        with self.kok() as d: self.assertNotIn(cerez.split('=', 1)[1].split(';')[0], str(d.execute('SELECT * FROM aidexa_people.filo_telefon').fetchall()))  # anahtarın kendisi saklanmaz
        self.assertEqual(self.oku(self.sur)['tf'], []); self.is_('telefonOnayla', 403, self.sur, id=t['id'], s=t['s'], kisi=self.k['ast']); self.hata('sürücü yetkisi pasif', 'telefonOnayla', 409, id=t['id'], s=t['s'], kisi=self.k['vekil']); self.is_('telefonOnayla', id=t['id'], s=t['s'], kisi=self.k['ast'])
        o = self.tel(c); self.assertEqual((o['durum'], [a['plaka'] for a in o['araclar']], o['gorev']), ('onayli', ['99 TST 001', '99 TST 002'], None)); self.assertEqual({*o}, {'durum', 'ad', 'simdi', 'zimmet', 'gorev', 'araclar', 'isler', 'arizalar', 'yakitAraclar', 'cinsler', 'hasarlar', 'tutanaklar', 'fotograf'}); self.assertEqual((o['yakitAraclar'], o['fotograf'], o['cinsler']), ([], True, ['Dizel', 'Benzin', 'LPG', 'AdBlue']))
        self.tel(c, '/islem', 400, dict(istek=str(uuid4()), islem='gider', veri={})); self.assertEqual(c.get(self.e.P + '/filo').status_code, 401); self.tel(c, '/kayit', 409, self.KAYIT)  # telefon yalnız görev formunu kullanır
        i = bas(); self.tel(c, '/islem', 200, i); self.tel(c, '/islem', 200, i); d, = self.oku()['d']; self.assertEqual((d['ks'], d['bt'], d['bkm']), (self.k['ast'], g(), 1005)); o = self.tel(c)['gorev']; self.assertEqual((o['plaka'], o['km']), ('99 TST 001', 1005))
        self.tel(c, '/islem', 200, dict(istek=str(uuid4()), islem='gorevBitir', veri=dict(id=o['id'], km=1050, tarih='', saat='', amac=o['amac'], **{'not': ''}))); self.assertEqual((self.bir('v', id=v)['km'], self.bir('d')['birim'][:4]), (1050, 'Kapı'))
        with self.kok() as d: d.execute("UPDATE aidexa_people.vehicle_authority SET manual_status='pasif' WHERE subject=%s", (self.k['ast'],))
        self.assertEqual(self.tel(c)['durum'], 'yetkisiz'); self.tel(c, '/islem', 403, bas(1060))
        with self.kok() as d: d.execute("UPDATE aidexa_people.vehicle_authority SET manual_status='aktif' WHERE subject=%s", (self.k['ast'],))
        t, = self.oku()['tf']; self.assertTrue(t['son']); self.is_('telefonKapat', id=t['id'], s=t['s']); self.assertEqual(self.tel(c), {'durum': 'yok'}); self.tel(c, '/islem', 403, bas(1060)); self.assertEqual(self.oku()['tf'], [])

    def test_telefondan_fis_ve_kaza(self):
        v, w = self.arac(), self.arac('99 TST 002'); c = self.telefon_istemcisi(); self.tel(c, '/kayit', 200, self.KAYIT); t, = self.oku()['tf']; self.is_('telefonOnayla', id=t['id'], s=t['s'], kisi=self.k['ast'])
        is_ = lambda ad, kod=200, **k: self.tel(c, '/islem', kod, dict(istek=str(uuid4()), islem=ad, veri=k)); fis = lambda arac=v, kod=200, **k: is_('yakit', kod, **dict(dict(v=arac, tarih='', km=1100, cins='AdBlue', lt=12.5, tutar=600, dolu=True, ist=''), **k))
        dos = lambda bag, tur, kod=200, arac=v: self.tel(c, '/dosya', kod, dict(id=str(uuid4()), v=arac, bag=bag, tur=tur, ad='fis.png', icerik=base64.b64encode(O.png()).decode()))
        self.assertIn('üzerinize kayıtlı değil', fis(kod=403)['error']); is_('gorevBasla', v=v, km=1000, tarih='', saat='', amac='Diğer'); self.assertEqual([a['id'] for a in self.tel(c)['yakitAraclar']], [v]); fis(kod=400, cins='Gazyağı'); fis(w, 403)
        b = fis()['dosya']; dos(b['bag'], 'Yakıt fişi'); fis(cins='Dizel', km=1110, lt=40, tutar=2000); y = sorted(self.oku()['y'], key=lambda x: x['km']); self.assertEqual([(x['cins'], x['lt'], x['km'], x['tarih']) for x in y], [('AdBlue', 12.5, 1100, g()), ('Dizel', 40.0, 1110, g())]); self.assertEqual(self.bir('v', id=v)['km'], 1110)
        h = is_('hasarYaz', v=v, tur='Trafik kazası', tarih='', saat='', yer='Kavşak', ac='Tampon', karsi='', tutanak='Yok', sigorta='', dosya='')['dosya']; dos(h['bag'], 'Hasar fotoğrafı'); dos('', 'Hasar fotoğrafı', 400); dos('ISL-0001', 'Hasar fotoğrafı', 400); dos('HSR-9999', 'Hasar fotoğrafı', 403, w)
        self.assertEqual({(f['bag'], f['tur']) for f in self.oku()['dosya']}, {(b['bag'], 'Yakıt fişi'), (h['bag'], 'Hasar fotoğrafı')}); self.assertEqual(self.bir('ha')['ks'], self.k['ast'])

    def test_telefondan_ariza(self):
        """FLO-K31: telefondan bildirilen arıza firmasız servis talebi açar; açık kayıt varsa ona eklenir. Firma seçilmeden servise teslim edilemez."""
        v, w = self.arac(), self.arac('99 TST 002'); c = self.telefon_istemcisi(); self.tel(c, '/kayit', 200, self.KAYIT); t, = self.oku()['tf']; self.is_('telefonOnayla', id=t['id'], s=t['s'], kisi=self.k['ast'])
        with self.kok() as d: d.execute('UPDATE aidexa_people.filo_ayar SET sorumlular=ARRAY[%s]', (self.k['ben'],))
        is_ = lambda ad, kod=200, **k: self.tel(c, '/islem', kod, dict(istek=str(uuid4()), islem=ad, veri=k)); ariza = lambda kod=200, **k: is_('arizaBildir', kod, **dict(dict(v=v, yer='Fren/lastik', ac='Fren sesi var', durdu=False), **k))
        dos = lambda bag, kod=200, arac=v, c=c: self.tel(c, '/dosya', kod, dict(id=str(uuid4()), v=arac, bag=bag, tur='Servis fotoğrafı', ad='a.png', icerik=base64.b64encode(O.png()).decode()))
        self.assertIn('üzerinize kayıtlı değil', ariza(403)['error']); a = self.tel(c)['arizalar']; self.assertIn('Fren/lastik', a); self.assertFalse({'Periyodik bakım', 'Muayene öncesi kontrol'} & {*a})
        is_('gorevBasla', v=v, km=1000, tarih='', saat='', amac='Diğer'); ariza(403, v=w); ariza(400, yer='Periyodik bakım'); ariza(400, yer='Yok'); ariza(400, ac=' '); ariza(400, durdu='evet'); self.assertEqual(self.oku()['s'], [])
        y = ariza(durdu=True); self.assertEqual(y['dosya'], {'v': v, 'bag': 'SRV-0001'}); dos('SRV-0001'); s = self.bir('s'); self.assertEqual((s['durum'], s['firma'], s['neden'], s['acanS'], s['sikayet']), ('Açıldı', '', ['Fren/lastik'], self.k['ast'], 'Fren sesi var\nAraç bu hâlde kullanılamaz.'))
        ariza(yer='Diğer', ac='Klima çalışmıyor'); s, = self.oku()['s']; self.assertIn('Diğer: Klima çalışmıyor', s['sikayet']); self.assertEqual(s['s'], 2); ariza(ac='x' * 1000); self.assertIn('yer kalmadı', ariza(409, ac='x' * 1000)['error'])
        with self.kok() as d: m = [r[0] for r in d.execute("SELECT metin FROM aidexa_people.filo_bildirim WHERE kisi=%s AND anahtar LIKE 'SRV-%%' ORDER BY id", (self.k['ben'],))]
        self.assertEqual(len(m), 3); self.assertTrue(m[0].endswith('SRV-0001 kaydı onay bekliyor. Araç bu hâlde kullanılamaz.'), m[0])
        # Başkasının servis kaydına fotoğraf eklenemez; bildiren kişi kaydın öteki belgelerini göremez.
        self.is_('firmaEkle', ad='Deneme Servis', tel='', **{'is': ''}); self.is_('servisAc', v=w, firma='Deneme Servis', neden=['Diğer'], sikayet='x'); dos('SRV-0002', 403, w); dos('SRV-0002', 403)
        kod, yol = self.dosya(self.filo, v, 'SRV-0001', 'Servis fotoğrafı'); self.assertEqual((kod, self.sur.get(yol).status_code, self.filo.get(yol).status_code), (200, 404, 200))
        i = s['id']; self.is_('gorevBitir', _c=self.sur, id=self.bir('d')['id'], km=1000, tarih='', saat='', amac='Diğer', **{'not': ''}); self.is_('servisOnayla', id=i, s=3); gon = dict(id=i, tarih=g(), km=1000, yakit='½', anahtar=1, ekip=[], sinir='Yalnız onaylanan iş', hasar='')
        self.hata('servis firmasını seçin', 'servisGonder', 409, **gon, s=4); self.is_('servisFirma', 403, self.sur, id=i, s=4, firma='Deneme Servis'); self.hata('listeden seçin', 'servisFirma', id=i, s=4, firma='Yok'); self.is_('servisFirma', id=i, s=4, firma='Deneme Servis'); self.hata('zaten seçili', 'servisFirma', 409, id=i, s=5, firma='Deneme Servis')
        self.is_('servisGonder', **gon, s=5); self.assertEqual((self.bir('s', id=i)['firma'], self.bir('s', id=i)['durum']), ('Deneme Servis', 'Serviste'))

    def test_islem_gecmisi(self):
        v = self.arac(muayene=g(5)); w = self.arac('99 TST 002'); self.zimmet(v); b = self.bir('b', tur='Muayene'); r = self.is_('tarihYenile', id=b['id'], s=b['s'], bitis=g(400), pol='', sir='', km=None, tutar=900); self.assertTrue(r['dosya']['bag'].startswith('ISL-'))
        r = self.is_('islemYaz', _c=self.sur, v=v, tarih=g(-1), b='Kapı kilidi ayarlandı', ac='Parça değişmedi'); self.is_('islemYaz', 403, self.sur, v=w, tarih=g(), b='x', ac=''); self.hata('Gelecek', 'islemYaz', v=v, tarih=g(1), b='x', ac='')
        self.assertEqual([(x['b'], x['tarih']) for x in self.oku()['is']], [('Kapı kilidi ayarlandı', g(-1)), ('Muayene yenilendi', g())]); x = self.bir('is', no=r['dosya']['bag']); self.is_('kayitIptal', k='is', id=x['id'], neden='Yanlış araç'); self.assertEqual((len(self.oku()['is']), self.oku()['ip'][0]['tur']), (1, 'Yapılan işlem'))

    def test_telefon_bekleyen_siniri(self):
        with mock.patch('aidexa_people.filo.telefon.BEKLEYEN', 2): [self.tel(self.telefon_istemcisi(), '/kayit', k, self.KAYIT) for k in (200, 200, 409)]

    def test_rol_duzeyi(self):
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")
        E = 'app/fleet-management/'; self.rol('yan', 'gor', screens={E + 'arac-kayitlari': 1}); self.rol('vekil', 'onay', screens={E + 'arac-kayitlari': 2, E + 'bakim': 3})
        y, o = self.istemci('yan', SURUCU), self.istemci('vekil', SURUCU); r = self.oku(y); self.assertEqual((r['rol'], r['onayci'], r['p']), ('onay', False, []))
        self.is_('firmaEkle', 403, y, ad='X', tel='', **{'is': ''}); r = self.oku(o); self.assertEqual((r['rol'], r['onayci']), ('filo', True)); self.is_('firmaEkle', _c=o, ad='X', tel='', **{'is': ''})

    def test_arac_kurallari_ve_tekrar(self):
        v = self.arac(sasi=SASI, bakim=g(20)); self.assertEqual([(b['tur'], b['bitis']) for b in self.oku()['b']], [('Yıllık bakım', g(20))])
        self.hata('plaka zaten', 'aracYaz', 409, **dict(self.ARAC, plaka='99TST001')); self.hata('şasi', 'aracYaz', 409, **dict(self.ARAC, plaka='99 A 1', sasi=SASI)); self.hata('17 karakter', 'aracYaz', **dict(self.ARAC, plaka='99 A 1', sasi='ABC'))
        self.hata('sahibini', 'aracYaz', **dict(self.ARAC, plaka='99 A 1', sahip='Kiralık')); self.hata('listesinden', 'aracYaz', **dict(self.ARAC, plaka='99 A 1', tip='Uçak'))
        i = str(uuid4())
        for _ in range(2): self.is_('kmYaz', istek=i, v=v, tarih=g(), km=1500)  # aynı istek iki kez gelirse tek kayıt
        self.assertEqual(sum(k['km'] == 1500 for k in self.oku()['k']), 1); self.is_('kmYaz', 409, self.sur, istek=i, v=v, tarih=g(), km=1500)
        self.hata('küçük olamaz', 'kmYaz', v=v, tarih=g(), km=1499); self.hata('Gelecek', 'kmYaz', v=v, tarih=g(1), km=1600); self.hata('önce olamaz', 'kmYaz', v=v, tarih=g(-1), km=1600)
        k = self.bir('k', km=1500); self.is_('kayitIptal', k='k', id=k['id'], neden='Yanlış yazıldı'); self.assertEqual(self.bir('v', id=v)['km'], 1000); self.assertEqual(self.oku()['ip'][0]['neden'], 'Yanlış yazıldı'); self.is_('kayitIptal', 409, k='k', id=k['id'], neden='Yine')
        a = self.bir('v', id=v); d = dict(self.ARAC, id=v, plaka='99 TST 001', ad='Yeni ad', aktif=False); self.is_('aracYaz', **dict(d, s=a['s'])); self.is_('aracYaz', 409, **dict(d, s=a['s'])); self.hata('pasif', 'kmYaz', 409, v=v, tarih=g(), km=3000)

    def test_tarih_sorumlu_hatirlatma_eposta(self):
        v = self.arac(muayene=g(2)); b = self.bir('b'); y = dict(id=b['id'], bitis=g(300), pol='', sir='', km='', tutar='')
        self.is_('sorumluAta', id=b['id'], s=1, kisi=self.k['yan'], **{'not': 'Randevu alın'}); self.assertEqual(self.bir('b')['sor']['not'], 'Randevu alın')
        with self.kok() as c:
            c.execute('INSERT INTO aidexa_people.person_detail(subject,work_email,updated_by) VALUES(%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET work_email=EXCLUDED.work_email', (self.k['yan'], 'yan@ornek.test', 'test-admin'))
            c.execute('UPDATE aidexa_people.filo_ayar SET sorumlular=ARRAY[%s]', (self.k['ben'],))
        with self.s.tx() as c:
            self.assertEqual(eposta.uret(c, False, 'https://x.test'), {'panel': 2, 'eposta': 0}); self.assertEqual(eposta.uret(c, True, 'https://x.test'), {'panel': 0, 'eposta': 1}); self.assertEqual(eposta.uret(c, True, 'https://x.test'), {'panel': 0, 'eposta': 0})
            for n in (3, 4): self.assertEqual(eposta.uret(c, True, 'https://x.test', today() + timedelta(days=n)), {'panel': 2, 'eposta': 1})  # tarih geçince her gün
        giden = []
        class Sahte:
            acik = True
            def ac(self): return mock.Mock(send_message=giden.append)
            ileti = eposta.Posta.ileti; gonderen = 'filo@ornek.test'
        h = eposta.Hatirlatici(self.s, 'https://x.test', Sahte()); h.gonder(); h.gonder(); self.assertEqual([m['To'] for m in giden], ['yan@ornek.test'] * 3); self.assertIn('Randevu alın', giden[0].get_content())
        n = self.al(self.istemci('yan', SURUCU), '/me/bildirimler'); f = next(x for x in n['gruplar'] if x['id'] == 'filo'); self.assertEqual(f['okunmamis'], 4)
        c = self.istemci('yan', SURUCU); self.assertEqual(c.put(self.e.P + '/me/bildirimler', json=dict(grup='filo', anahtar=None), headers=self.e.H).status_code, 200); self.assertEqual(next(x for x in self.al(c, '/me/bildirimler')['gruplar'] if x['id'] == 'filo')['okunmamis'], 0)
        self.hata('size verilmemiş', 'sorumluYapti', 403, _c=self.sur, id=b['id']); self.is_('sorumluYapti', _c=c, id=b['id']); b = self.bir('b'); self.assertEqual(b['sor']['yap'], g())
        self.hata('bugünden sonra', 'tarihYenile', **dict(y, bitis=g(), s=b['s'])); self.is_('tarihYenile', **dict(y, tutar='1250.50', s=b['s'])); self.assertEqual((self.bir('b')['bitis'], self.bir('b')['sor']['yap'], self.bir('g')['tutar']), (g(300), '', 1250.5))
        self.is_('tarihEkle', v=v, tur='Kasko', bitis=g(5), pol='P-1', sir='Şirket', km=''); k = self.bir('b', tur='Kasko'); self.hata('eski poliçenin', 'tarihYenile', **dict(y, id=k['id'], s=1, pol='p-1', sir='Şirket'))
        # KAR-062: süresi geçen iş acildir; birden çok günün yalnız en yenisi, tarih yenilenince hiçbiri
        with self.s.tx() as c: eposta.uret(c, False, 'https://x.test', today() + timedelta(days=400)); eposta.uret(c, False, 'https://x.test', today() + timedelta(days=401))
        yan = self.istemci('yan', SURUCU); F = lambda: next(x for x in self.al(yan, '/me/bildirimler')['gruplar'] if x['id'] == 'filo')['satirlar']; A = [x for x in F() if x['acil']]; self.assertEqual([(x['simge'], x['okundu'], x['modul']) for x in A], [('gecikme', False, 'Araç ve Filo')])
        U = self.e.P + '/me/bildirimler'; self.assertEqual(yan.put(U + '/ayar', json=dict(kapali=['filo']), headers=self.e.H).status_code, 200); self.assertEqual([x['anahtar'] for x in F()], [A[0]['anahtar']]); yan.put(U + '/ayar', json=dict(kapali=[]), headers=self.e.H)
        for ok in (True, False): self.assertEqual(yan.put(U, json=dict(grup='filo', anahtar=A[0]['anahtar'], okundu=ok), headers=self.e.H).status_code, 200); self.assertEqual(next(x for x in F() if x['anahtar'] == A[0]['anahtar'])['okundu'], ok)
        b = self.bir('b', id=b['id']); self.is_('tarihYenile', **dict(y, bitis=g(500), s=b['s'])); self.assertEqual([x for x in F() if x['acil']], [])

    def test_gorev_ceza_hasar(self):
        v = self.arac(); b = dict(v=v, km=1010, tarih=g(-1), saat='08:00', amac='Diğer'); self.is_('gorevBasla', _c=self.sur, **b); self.hata('Açık bir göreviniz', 'gorevBasla', 409, _c=self.sur, **b)
        yan = self.istemci('yan', SURUCU); self.hata('görevde', 'gorevBasla', 409, _c=yan, **b); self.hata('görevde', 'zimmetVer', 409, v=v, kisi=self.k['yan'], tarih=g(), km=1010, mal=[], dem=[])
        d = self.bir('d', self.sur); s = dict(id=d['id'], km=1060, tarih=g(-1), saat='17:30', amac='Malzeme taşıma'); self.is_('gorevBitir', 409, yan, **s, **{'not': ''}); self.hata('başlangıçtan önce', 'gorevBitir', _c=self.sur, **dict(s, saat='07:00'), **{'not': ''}); self.assertIn('50 km', self.is_('gorevBitir', _c=self.sur, **s, **{'not': 'Fren sesi'})['ileti'])
        self.assertEqual(self.oku(yan)['d'], []); self.hata('önceki görevinin', 'gorevBasla', _c=yan, **dict(b, km=1060, saat='17:00'))
        ce = dict(v=v, no='TT-1', tarih=g(-1), ihlal='Hız', yer='', tutar='900', odeme='Ödenecek'); self.assertIn('ast', self.is_('cezaYaz', **ce, saat='12:00')['ileti']); self.hata('zaten kayıtlı', 'cezaYaz', 409, **dict(ce, no='tt-1'), saat='12:00'); self.assertIn('bulunamadı', self.is_('cezaYaz', **dict(ce, no='TT-2'), saat='19:00')['ileti'])
        self.is_('cezaOde', id=self.bir('c', no='TT-1')['id']); self.assertEqual(self.bir('c', no='TT-1')['odeme'], 'Ödendi')
        h = self.is_('hasarYaz', _c=self.sur, v=v, tur='Trafik kazası', tarih=g(-1), saat='12:00', yer='Yol', ac='Tampon', **SIG)['git'][6:]; x = self.bir('ha', no=h); u = dict(id=x['id'], s=1, durum='Kapandı', srv='', **SIG); self.hata('sonucu yazın', 'hasarGuncelle', **u, sonuc=''); self.is_('hasarGuncelle', **u, sonuc='Onarıldı'); self.is_('hasarGuncelle', 409, **dict(u, s=2), sonuc='x')
        self.assertEqual(self.bir('d', id=d['id'])['amac'], 'Malzeme taşıma'); self.hata('listesinden seçin', 'gorevBasla', _c=yan, **dict(b, km=1060, tarih='', saat='', amac=''))
        self.is_('kayitIptal', k='d', id=d['id'], neden='Yanlış araç'); self.assertEqual((self.bir('v', id=v)['km'], self.oku()['d']), (1000, []))
        self.is_('gorevBasla', _c=yan, **dict(b, km=1010, tarih='', saat='')); o = self.bir('d', yan); self.assertEqual(o['bt'], g()); self.is_('gorevBitir', _c=yan, id=o['id'], km=1020, tarih='', saat='', amac='Diğer', **{'not': ''})  # boş tarih: sunucu saati
        with self.kok() as c: c.execute("UPDATE aidexa_people.vehicle_authority SET manual_status='pasif' WHERE subject=%s", (self.k['yan'],))
        self.al(yan, '/filo', 403)

    def test_onaylayan_secilmemisse_sorumluya_gider(self):
        v = self.arac(); self.is_('firmaEkle', ad='F1', tel='', **{'is': ''}); alan = lambda: [r['kisi'] for r in self._bil()]
        for s, o, kime in (([], [], []), (['ben'], [], ['ben']), (['ben'], ['yan'], ['yan'])):
            with self.kok() as c: c.execute('DELETE FROM aidexa_people.filo_bildirim'); c.execute("UPDATE aidexa_people.filo_servis SET durum='İptal',iptal_neden='x' WHERE durum='Açıldı'"); c.execute('UPDATE aidexa_people.filo_ayar SET sorumlular=%s,onaycilar=%s', ([self.k[x] for x in s], [self.k[x] for x in o]))
            self.is_('servisAc', v=v, firma='F1', neden=['Diğer'], sikayet='x'); self.assertEqual(alan(), [self.k[x] for x in kime])

    def _bil(self):
        with self.s.tx() as c: return c.execute("SELECT kisi FROM aidexa_people.filo_bildirim WHERE anahtar LIKE 'SRV-%%'").fetchall()

    def test_servis(self):
        v = self.arac(bakim=g(10)); self.is_('firmaEkle', ad='Deneme Servis', tel='', **{'is': ''}); self.is_('firmaEkle', 409, ad='DENEME SERVİS', tel='', **{'is': ''}); self.is_('servisAc', v=v, firma='Deneme Servis', neden=['Periyodik bakım'], sikayet='Yağ'); self.is_('servisAc', 409, v=v, firma='Deneme Servis', neden=['Diğer'], sikayet='x'); s = self.bir('s'); i = s['id']
        gon = dict(id=i, tarih=g(), km=1100, yakit='½', anahtar=1, ekip=['Ruhsat'], sinir='Yalnız onaylanan iş', hasar=''); self.is_('servisGonder', 409, **gon, s=1); self.is_('servisOnayla', id=i, s=1); self.is_('servisOnayla', 409, id=i, s=1); self.is_('servisGonder', **gon, s=2); self.is_('servisIptal', 409, id=i, s=3, neden='x')
        self.hata('serviste', 'gorevBasla', 409, _c=self.sur, v=v, km=1100, tarih=g(), saat='00:00', amac='Diğer')
        al = dict(id=i, s=3, tarih=g(), km=1105, islem=[dict(tur='Periyodik bakım', ac='Bakım')], parca=[dict(ad='Filtre', adet='1', tur='Muadil', tutar='100.10')], iscilik='50', diger='', kdv='30.02', fatura='', ftar='', odeme='Ödenecek', uneden='', kontrol=['Kontrol edildi'], snt='', snk='', kalan='')
        self.hata('Kontrol edildi', 'servisAl', **dict(al, kontrol=[])); self.hata('fatura no', 'servisAl', **dict(al, odeme='Ödendi')); self.hata('Ücretsiz işte', 'servisAl', **dict(al, odeme='Ücretsiz', uneden='Garanti')); self.hata('büyük olmalı', 'servisAl', **dict(al, snk=1105)); self.is_('servisAl', **al)
        s = self.bir('s'); self.assertEqual((s['toplam'], s['durum'], s['parca'][0]['tutar']), (180.12, 'Tamamlandı', 100.1)); self.assertEqual(self.bir('b')['bitis'][:4], str(today().year + 1)); self.is_('servisOde', id=i, s=4, fatura='F-1', ftar=g())
        self.is_('faturaDuzelt', id=i, s=5, fatura='F-1', ftar=g(), parca=['110'], iscilik='50', diger='', kdv='0', neden='Tutar yanlış'); self.assertEqual((self.bir('s')['toplam'], self.oku()['ip'][0]['tutar']), (160, 180.12))

    def test_lastik_ve_tanim(self):
        v = self.arac(); t = [dict(k='Sol ön', no='205/55r16 91v', sem='Yok', dot='')]; d = dict(id=None, s=None, v=v, marka='Marka', yer='', t=t); self.is_('lastikYaz', **d, ad='Yaz lastiği', tak=1)
        self.hata('kış lastiğinde', 'lastikYaz', **dict(d, yer='Depo'), ad='Kış lastiği', tak=1); k = dict(d, t=[dict(t[0], sem='M+S')]); self.hata('saklanacak', 'lastikYaz', **k, ad='Kış lastiği', tak=1); self.is_('lastikYaz', **dict(k, yer='Depo 1'), ad='Kış lastiği', tak=1)
        y = self.bir('l', ad='Yaz lastiği'); self.assertEqual((y['tak'], y['yer'], y['t'][0]['no']), (0, 'Depo 1', '205/55 R16 91V')); self.is_('lastikTak', id=y['id'], s=y['s'], yer='Depo 2'); self.assertEqual(self.bir('l', ad='Kış lastiği')['yer'], 'Depo 2'); self.assertEqual(len(self.oku()['lh']), 3)
        T0 = next(x for x in self.oku()['tn']['arac'] if x['ad'] == 'Otomobil'); self.hata('Kullanılmış', 'tanimYaz', 409, liste='arac', id=T0['id'], s=T0['s'], ad='Oto', on=True, oto=True); K0 = next(x for x in self.oku()['tn']['is'] if x['ad'] == 'Periyodik bakım'); self.hata('sistem', 'tanimYaz', 409, liste='is', id=K0['id'], s=1, ad='X', on=True, oto=False); self.hata('zaten var', 'tanimYaz', 409, liste='arac', id=None, s=None, ad='OTOBÜS', on=True, oto=False)
        a = dict(s=1, gun=[7, 30], mail=2, km=500, kisi=['sorumlu'], sorumlular=[self.k['ben']], onaycilar=[self.k['ben']]); self.hata('listeden', 'ayar', **dict(a, mail=5)); self.is_('ayar', **a); r = self.oku(); self.assertEqual((r['ht']['gun'], r['ht']['sorumlular'][0]['id'], r['onayci']), ([30, 7], self.k['ben'], True))

    def test_arac_zimmeti_ve_demirbas(self):
        v, w = self.arac(), self.arac('99 TST 002'); i = self.demirbas(); no = self.zimmet(v, mal=[dict(ad='Ruhsat', adet=1), dict(ad='Üçgen reflektör', adet=2)], dem=[i])
        r = self.dkayit(); self.assertEqual((r['subject'], r['data']['arac'], r['data']['tut'], r['data']['st']), (None, v, 'İmza bekliyor', 'Zimmette')); z = self.bir('t', no=no); self.is_('zimmetImza', id=z['id'], s=1); self.assertEqual(self.dkayit()['data']['tut'], 'İmzalı')
        b = self.sur.get(self.e.P + '/me/assets').get_json()['items']; self.assertEqual({x['id'] for x in b}, {no, i})  # kişi aracı ve araçtaki demirbaşı kendi zimmetlerinde görür
        L = self.hr.listing('zimmet'); self.assertEqual((L['araclar'][str(v)], L['aracZimmetleri'][0]['no']), ('99 TST 001', no)); self.hata('zimmetli demirbaş', 'aracYaz', 409, **dict(self.ARAC, plaka='99 TST 002', id=w, s=1, aktif=False)) if self.is_('demirbasAktar', id=i, s=r['version'] + 1, v=w, tarih=g()) else None
        s = self.bir('z', id=i)['s']; self.is_('demirbasAktar', id=i, s=s, v=v, tarih=g()); self.is_('demirbasAktar', 409, id=i, s=s, v=w, tarih=g())
        self.is_('iadeAl', id=z['id'], s=2, tarih=g(), km=1200, mal=[0], dem=[]); t = self.bir('t', no=no); self.assertEqual(t['eksik'], ['Üçgen reflektör (2)', f'ZMT-{self.no} Telsiz{self.x}']); self.assertEqual(self.dkayit()['data']['aracDurum'], 'Eksik')
        r = self.dkayit(); self.panel(('zdemirbas', i, r['version'], None, dict(self.zd, used=True, d=g()))); self.assertNotIn('arac', self.dkayit()['data']); self.assertIn('Zimmet Paneli üzerinden', self.oku()['h'][-1]['ac'])
        r = self.dkayit()
        with self.assertRaisesRegex(Exception, 'Araç ve Filo ekranından'): self.panel(('zdemirbas', i, r['version'], None, dict(self.zd, used=True, st='Zimmette', tut='İmza bekliyor', arac=v)))
        self.panel(('zdemirbas', i, r['version'], self.k['yan'], dict(self.zd, used=True, st='Zimmette', tut='İmzalı', d=g()))); self.is_('demirbasVer', id=i, s=r['version'] + 1, v=v, tarih=g()); r = self.dkayit(); self.assertEqual((r['subject'], r['data']['arac']), (None, v))
        self.hata('açıklamaya', 'demirbasIade', id=i, s=r['version'], tarih=g(), dur='Hasarlı', **{'not': ''}); self.is_('demirbasIade', id=i, s=r['version'], tarih=g(), dur='Sağlam', **{'not': ''}); self.assertEqual(self.dkayit()['data']['st'], 'Depoda')
        self.hata('pasif', 'zimmetVer', 409, v=v, kisi=self.k['ben'], tarih=g(), km=1200, mal=[], dem=[])

    def aktar(self, tur, *L, onizle=False, kod=200, c=None, istek=None):
        from aidexa_people.filo.aktarim import TUR
        r = (c or self.filo).post(self.e.P + '/filo/aktar', json=dict(istek=istek or str(uuid4()), tur=tur, onizle=onizle, satirlar=[dict(s=i + 2, d={**dict.fromkeys(TUR[tur][1], ''), **d}) for i, d in enumerate(L)]), headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return r.get_json()

    def test_excelden_aktarim(self):
        A = dict(plaka='99 xls 01', ad='Deneme', tip='OTOMOBİL', yil=2020, yakit='dizel', km='85.000', muayene=today().toordinal() - 693594 + 30, birim='kapı üst'.replace('üst', 'ust') + self.x); L = [A, dict(A, plaka='99XLS01'), dict(A, plaka='99 XLS 02', tip='Uçak'), dict(A, plaka='99 XLS 03', birim='Yok')]
        o = self.aktar('arac', *L, onizle=True); self.assertEqual(self.oku()['v'], []); self.assertEqual((o['kaydedilen'], [h['s'] for h in o['hatalar']]), (1, [3, 4, 5])); self.assertIn('zaten kayıtlı', o['hatalar'][0]['hata']); self.assertIn('Araç türleri', o['hatalar'][1]['hata'])
        i = str(uuid4()); self.assertEqual(self.aktar('arac', *L, istek=i), o); self.assertEqual(self.aktar('arac', *L, istek=i), o); v = self.oku()['v'][0]; self.assertEqual((v['plaka'], v['km'], v['tip'], v['birimId']), ('99 XLS 01', 85000, 'Otomobil', self.b['ust'])); self.assertEqual(self.bir('b')['bitis'], g(30))
        t = lambda n: '.'.join(reversed(g(n).split('-'))); y = [dict(cins='Dizel', plaka='99 XLS 01', tarih=t(-5), km=80500, lt='40,5', tutar='1.900,50', dolu='Evet'), dict(cins='Dizel', plaka='99 XLS 01', tarih=t(-20), km=80000, lt=38.25, tutar=1800, dolu='hayır'), dict(cins='Dizel', plaka='99 XLS 01', tarih=t(-10), km=81000, lt=10, tutar=500), dict(cins='Dizel', plaka='99 YOK 1', tarih=t(-1), km=1, lt=1, tutar=1), dict(cins='Dizel', plaka='99 XLS 01', tarih='dün', km=1, lt=1, tutar=1)]
        o = self.aktar('yakit', *y); self.assertEqual([h['s'] for h in o['hatalar']], [2, 5, 6]); self.assertIn('daha eski', o['hatalar'][0]['hata']); self.assertEqual(self.bir('v')['km'], 85000)  # eski kayıtlar güncel kilometreyi değiştirmez
        self.assertEqual(self.aktar('yakit', y[1])['hatalar'][0]['hata'], 'Bu yakıt kaydı zaten kayıtlı'); G = dict(plaka='99 XLS 01', tur='otoyol ve köprü', tarih=t(-1), tutar='100'); self.assertEqual(self.aktar('gider', G, G)['kaydedilen'], 2); self.assertEqual(self.aktar('gider', G)['kaydedilen'], 0)
        self.assertEqual(self.aktar('tarih', dict(plaka='99 XLS 01', tur='kasko', bitis=t(40), pol='K-1', sir='Şirket'), dict(plaka='99 XLS 01', tur='Kasko', bitis=t(40)))['kaydedilen'], 1); self.assertEqual(self.aktar('firma', dict(ad='Usta', tel=5551112233))['kaydedilen'], 1); self.assertEqual(self.oku()['f'][0]['tel'], '5551112233')
        self.aktar('firma', dict(ad='X'), c=self.sur, kod=403); self.aktar('firma', kod=400)

    def test_dosya(self):
        from PIL import Image
        v = self.arac(); o = io.BytesIO(); Image.new('RGB', (4, 4)).save(o, 'JPEG'); i = str(uuid4()); d = dict(v=v, bag='', tur='Ruhsat', ad='ruhsat.jpg', icerik=base64.b64encode(o.getvalue()).decode()); yol = self.e.P + '/filo/dosya/' + i
        for _ in range(2): r = self.filo.put(yol, json=d, headers=self.e.H); self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        f = self.bir('dosya'); self.assertEqual((f['ad'], f['resim'], f['bag']), ('ruhsat.jpg', True, 'v')); r = self.filo.get(yol); self.assertEqual(r.data, o.getvalue()); self.assertIn('attachment', r.headers['Content-Disposition']); self.assertIn('sandbox', r.headers['Content-Security-Policy']); self.assertNotIn('Content-Disposition', self.filo.get(yol + '?goster=1').headers)
        self.assertEqual(self.sur.get(yol).status_code, 404); self.assertEqual(self.sur.put(self.e.P + '/filo/dosya/' + str(uuid4()), json=d, headers=self.e.H).status_code, 403); self.assertEqual(self.filo.put(self.e.P + '/filo/dosya/' + str(uuid4()), json=dict(d, icerik='eA=='), headers=self.e.H).status_code, 400)
        with self.kok() as c: self.assertNotIn(b'ruhsat', bytes(c.execute('SELECT ad FROM aidexa_people.filo_dosya').fetchone()[0]))

    # ---- bağımsız denetim bulguları (EXA-147, 31.12.2026)
    def dosya(self, c, v, bag, tur='Diğer'):
        i = str(uuid4()); r = c.put(self.e.P + '/filo/dosya/' + i, json=dict(v=v, bag=bag, tur=tur, ad='a.pdf', icerik=base64.b64encode(b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer<<>>\n%%EOF').decode()), headers=self.e.H); return r.status_code, self.e.P + '/filo/dosya/' + i

    def test_onayci_yalniz_onaylar(self):
        v = self.arac(); self.is_('firmaEkle', ad='F1', tel='', **{'is': ''})
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")
        E = 'app/fleet-management/'; self.rol('vekil', 'onay', screens={E + 'arac-kayitlari': 1, E + 'bakim': 3}); self.rol('yan', 'gid', screens={E + 'gider': 2}); N = {'not': ''}
        for c in (self.istemci('vekil', SURUCU), self.istemci('yan', SURUCU)):
            self.is_('kmYaz', 403, c, v=v, tarih=g(), km=1100); self.is_('yakit', 403, c, v=v, tarih=g(), km=1100, cins='Dizel', lt=1, tutar=1, dolu=True, ist=''); self.is_('gider', 403, c, v=v, tur='Diğer', tarih=g(), tutar=1, **N)
            self.is_('islemYaz', 403, c, v=v, tarih=g(), b='x', ac=''); self.is_('servisAc', 403, c, v=v, firma='F1', neden=['Diğer'], sikayet='x'); self.assertEqual(self.dosya(c, v, '')[0], 403)
        with self.kok() as c: self.assertEqual([c.execute('SELECT count(*) FROM aidexa_people.filo_' + t).fetchone()[0] for t in ('yakit', 'gider', 'islem', 'servis', 'dosya')], [0] * 5)

    def test_onceki_kisinin_kaydi_gorunmez(self):
        v = self.arac(); N = {'not': ''}; yan = self.istemci('yan', SURUCU); no = self.zimmet(v, 'yan'); self.is_('gorevBasla', _c=yan, v=v, km=1000, tarih=g(), saat='00:00', amac='Diğer'); d = self.bir('d'); self.is_('gorevBitir', _c=yan, id=d['id'], km=1010, tarih=g(), saat='00:00', amac='Diğer', **N)
        self.is_('cezaYaz', v=v, no='C-1', tarih=g(), saat='00:00', ihlal='Hız', yer='', tutar=70, odeme='Ödenecek'); L = [self.dosya(self.filo, v, b) for b in (no, d['no'], 'C-1')]; ortak = self.dosya(self.filo, v, ''); self.assertEqual({k for k, _ in (*L, ortak)}, {200})
        self.assertEqual(len(self.oku(yan)['c']), 1); self.assertEqual([yan.get(y).status_code for _, y in L[:2]], [200, 200])
        z = self.bir('t'); self.is_('iadeAl', id=z['id'], s=z['s'], tarih=g(), km=1010, mal=[], dem=[]); self.zimmet(v, 'ast', 1010); r = self.oku(self.sur)
        self.assertEqual((r['c'], [x['bag'] for x in r['dosya']]), ([], ['v'])); self.assertEqual([self.sur.get(y).status_code for _, y in (*L, ortak)], [404, 404, 404, 200]); self.assertEqual(self.dosya(self.sur, v, no)[0], 403)
        self.is_('cezaYaz', v=v, no='C-2', tarih=g(), saat='00:01', ihlal='Hız', yer='', tutar=70, odeme='Ödenecek'); self.assertEqual(self.bir('c', no='C-2')['k'], 'Bulunamadı'); self.is_('kayitIptal', k='c', id=self.bir('c', no='C-2')['id'], neden='x')  # aynı gün iki zimmet
        self.is_('kayitIptal', k='c', id=self.bir('c')['id'], neden='Yanlış'); self.assertEqual((self.oku(self.sur)['ip'], len(self.oku()['ip'])), ([], 2)); self.assertEqual(self.dosya(self.filo, v, 'SRV-9999')[0], 400)

    def test_duzeltilen_ceza_surucusune_gorunur(self):
        v = self.arac(); yan = self.istemci('yan', SURUCU); C = dict(v=v, no='C-1', tarih=g(-1), ihlal='Hız', yer='', tutar=70, odeme='Ödenecek')
        for c, b, s in ((yan, '08:00', '09:00'), (self.sur, '10:00', '11:00')): self.is_('gorevBasla', _c=c, v=v, km=1000, tarih=g(-1), saat=b, amac='Diğer'); self.is_('gorevBitir', _c=c, id=next(d['id'] for d in self.oku()['d'] if not d['et']), km=1000, tarih=g(-1), saat=s, amac='Diğer', **{'not': ''})
        self.zimmet(v); self.is_('cezaYaz', **C, saat='08:30'); self.assertEqual(self.oku(self.sur)['c'], []); self.is_('kayitIptal', k='c', id=self.bir('c')['id'], neden='Saat yanlış'); self.is_('cezaYaz', **C, saat='10:30')
        k, y = self.dosya(self.filo, v, 'C-1'); self.assertEqual((k, len(self.oku(self.sur)['c']), self.sur.get(y).status_code), (200, 1, 200))

    def test_salt_okunur_rol_kendi_gorevini_acar(self):
        v = self.arac()
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")
        self.rol('ast', 'gor', screens={'app/fleet-management/arac-kayitlari': 1}); kisi = self.istemci('ast', SURUCU); r = self.oku(kisi); self.assertEqual((r['rol'], r['surer']), ('onay', True))
        self.is_('gorevBasla', _c=kisi, v=v, km=1000, tarih='', saat='', amac='Diğer'); self.is_('kmYaz', 403, kisi, v=v, tarih=g(), km=1100); self.hata('çok büyük', 'gorevBitir', _c=kisi, id=self.bir('d', kisi)['id'], km=9999999, tarih='', saat='', amac='Diğer', **{'not': ''})

    def test_gorev_eski_gune_bitmez(self):
        v = self.arac(); self.is_('gorevBasla', _c=self.sur, v=v, km=1000, tarih=g(-3), saat='08:00', amac='Diğer'); self.is_('yakit', v=v, tarih=g(-1), km=1100, cins='Dizel', lt=1, tutar=1, dolu=True, ist=''); d = dict(id=self.bir('d')['id'], km=1200, saat='09:00', amac='Diğer', **{'not': ''})
        self.hata('Bitiş, aracın son', 'gorevBitir', _c=self.sur, tarih=g(-2), **d); self.is_('gorevBitir', _c=self.sur, tarih=g(-1), **d)

    def test_eposta_sirasi_takilmaz_ve_iki_kez_gitmez(self):
        v = self.arac(muayene=g(2)); w = self.arac('99 TST 002', muayene=g(2)); giden = []
        with self.kok() as c:
            for k in ('ben', 'yan'): c.execute('INSERT INTO aidexa_people.person_detail(subject,work_email,updated_by) VALUES(%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET work_email=EXCLUDED.work_email', (self.k[k], k + '@ornek.test', 'test-admin'))
            c.execute('UPDATE aidexa_people.filo_ayar SET sorumlular=ARRAY[%s,%s]', (self.k['ben'], self.k['yan']))
        class Sahte:
            acik = True; ileti = eposta.Posta.ileti; gonderen = 'filo@ornek.test'
            def ac(self): return mock.Mock(send_message=giden.append)
        with self.s.tx() as c: self.assertEqual(eposta.uret(c, True, 'https://x.test')['eposta'], 4)
        with self.kok() as c: c.execute("UPDATE aidexa_people.person_detail SET work_email='' WHERE subject=(SELECT kisi FROM aidexa_people.filo_eposta ORDER BY id LIMIT 1)")  # sıranın başındaki kişiye gönderilemez
        b = self.bir('b', v=w); self.is_('tarihYenile', id=b['id'], s=b['s'], bitis=g(300), pol='', sir='', km='', tutar='')
        h = eposta.Hatirlatici(self.s, 'https://x.test', Sahte()); asil = h._bitir
        with mock.patch.object(h, '_bitir', side_effect=RuntimeError('veritabanı')), self.assertRaises(RuntimeError): h.gonder()
        self.assertEqual(len(giden), 1); self.assertIn('99 TST 001', giden[0]['Subject'])
        with self.kok() as c: c.execute("UPDATE aidexa_people.filo_eposta SET sonraki=now() WHERE durum='gonderiliyor'")
        h.gonder(); self.assertEqual(len(giden), 1)
        with self.kok() as c: self.assertEqual(sorted(r['durum'] if isinstance(r, dict) else r[0] for r in c.execute('SELECT durum FROM aidexa_people.filo_eposta').fetchall()), ['gonderildi', 'hata', 'hata', 'hata'])

    def test_zimmet_paneli_konu_metniyle_araca_yazamaz(self):
        v = self.arac(); i = self.demirbas(); r = self.dkayit()
        with self.assertRaisesRegex(Exception, 'Araç ve Filo ekranından'): self.hr.save('test-admin', 'zimmet', dict(changes=[dict(kind='zdemirbas', id=i, version=r['version'], subject=None, sort=0, data=dict(self.zd, used=True, st='Zimmette', tut='İmza bekliyor', arac=v))], topic='Araç ve Filo', summary='x'))


if __name__ == '__main__': unittest.main()
