"""EXA-16: Dokümantasyon Yönetimi uçları, 1. aşama; gerçek uç ve gerçek PostgreSQL (tek kullanımlık veritabanı). Bütün kişiler, birimler ve kayıtlar uydurmadır."""
import os, sys, threading, unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import uuid4
import psycopg
from aidexa_people.domain import today

sys.path.append(str(Path(__file__).resolve().parents[1] / 'portal'))
HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
KALITE, PERSONEL, ADMIN = ('portal-access', 'access-quality-management'), ('portal-access',), ('portal-access', 'access-quality-management', 'portal-admin')
g = lambda n=0: (today() + timedelta(days=n)).isoformat()
TABLO = 'islem bildirim hareket talep talepci yetki klasor dolap oda ayar'.split()
# kısa ad: (ad soyad, unvan, birim, portal rolleri)
KISI = {'gm': ('Kenji Sato', 'Genel Müdür', 'gm', KALITE), 'dy': ('Yuki Tanaka', 'Kalite Uzmanı', 'gm', KALITE), 'sef': ('Haruto Mori', 'Lojistik Müdürü', 'lo', KALITE), 'ipk': ('Aiko Kondo', 'Satın Alma Müdürü', 'sa', KALITE),
        'per': ('Ren Ito', 'Depo Görevlisi', 'lo', PERSONEL), 'per2': ('Sora Abe', 'Depo Görevlisi', 'lo', KALITE), 'dis': ('Mei Ono', 'Satın Alma Uzmanı', 'sa', PERSONEL)}


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class DokumantasyonPostgres(unittest.TestCase):
    kok, al = (T.Uygulama.kok, T.Uygulama.al) if HAZIR else (None,) * 2

    def setUp(self):
        T.Uygulama.setUp(self); self.temizle(); self.u, self.c = {}, {}
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")
            tip = dict(c.execute('SELECT code,id FROM aidexa_people.unit_types').fetchall()); self.assertIn('GENEL_MUDURLUK', tip); baska = next(v for k, v in sorted(tip.items()) if k not in ('GENEL_MUDURLUK', 'GENEL_MERKEZ'))
            self.kapali = [r[0] for r in c.execute("UPDATE aidexa_people.units SET active=false WHERE active AND unit_type_id=ANY(%s) RETURNING id", ([tip[x] for x in ('GENEL_MERKEZ', 'GENEL_MUDURLUK') if x in tip],)).fetchall()]
            for b, ad, ust in (('gm', 'Deneme Genel Müdürlük', None), ('lo', 'Deneme Lojistik', 'gm'), ('sa', 'Deneme Satın Alma', 'gm'), ('alt', 'Deneme Depo', 'lo')):
                self.u[b] = str(uuid4()); c.execute('INSERT INTO aidexa_people.units(id,parent_id,code,name,unit_type_id) VALUES(%s,%s,%s,%s,%s)', (self.u[b], self.u.get(ust), 'DK' + b + self.x, ad, tip['GENEL_MUDURLUK'] if b == 'gm' else baska))
            for k, (ad, unvan, b, _) in KISI.items():
                self.k[k] = 'dok-' + k + self.x; i, s = ad.split(); c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,title,account_type,active,unit_id) VALUES(%s,%s,%s,%s,'staff',true,%s)", (self.k[k], i, s, unvan, self.u[b]))
            for b, k in (('gm', 'gm'), ('lo', 'sef'), ('sa', 'ipk')): c.execute('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', (self.k[k], self.u[b]))

    def tearDown(self):
        self.temizle()
        with self.kok() as c:
            L = [self.k[k] for k in KISI]
            c.execute('DELETE FROM aidexa_people.leave_request WHERE subject=ANY(%s)', (L,)); c.execute('DELETE FROM aidexa_people.staff_delegation WHERE principal=ANY(%s)', (L,)); c.execute('UPDATE aidexa_people.units SET manager_subject=NULL WHERE id=ANY(%s)', (list(self.u.values()),)); c.execute('DELETE FROM aidexa_people.person WHERE subject=ANY(%s)', (L,))
            for b in ('alt', 'lo', 'sa', 'gm'): c.execute('DELETE FROM aidexa_people.units WHERE id=%s', (self.u[b],))
            c.execute('UPDATE aidexa_people.units SET active=true WHERE id=ANY(%s)', (self.kapali,))
        T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            for t in TABLO: c.execute('DELETE FROM aidexa_people.dokumantasyon_' + t)

    def istemci(self, kim, roller=None, acik='1'):
        roller = roller or (ADMIN if kim == 'ben' else KISI[kim][3])
        if (kim, roller, acik) not in self.c:
            with mock.patch.dict(os.environ, {'AIDEXA_DOKUMANTASYON_ACIK': acik}): self.c[kim, roller, acik] = T.Uygulama.istemci(self, kim, roller)
        return self.c[kim, roller, acik]
    def is_(self, kim, tur, kod=200, /, islem=None, **d):
        r = self.istemci(kim).post(self.e.P + '/dokumantasyon/islem', json={'islem': islem or str(uuid4()), 'tur': tur, **d}, headers=self.e.H); self.assertEqual(r.status_code, kod, (kim, tur, r.get_data(as_text=True)[:400])); return r.get_json()
    def hata(self, metin, kim, tur, kod=400, /, **d): self.assertIn(metin, self.is_(kim, tur, kod, **d)['error'])
    def oku(self, kim, **k): return self.al(self.istemci(kim, **k), '/dokumantasyon')
    def sor(self, q, *a):
        with self.kok() as c: return c.execute(q, a).fetchall()

    # ---- hazır kayıtlar
    def tip(self, *ad): return [r[0] for r in self.sor('SELECT id FROM aidexa_people.dokumantasyon_tip WHERE ad=ANY(%s) ORDER BY id', list(ad) or ['Prosedür', 'Talimat'])]
    def kur(self, yetki=None, dolap='Lojistik Dolabı'):
        """Doküman yöneticisi seçilir, oda ve dolap açılır, birim yöneticisi yetkileri verir."""
        self.is_('ben', 'doky', kisi=self.k['dy']); self.is_('dy', 'oda', ad='Kalite Odası', aciklama='Deneme'); oda = self.oku('dy')['odalar'][0]['id']
        self.is_('dy', 'dolap_ekle', ad=dolap, oda=oda, birim=self.u['lo'], tipler=self.tip()); d = self.oku('dy')['yapi']['dolaplar'][0]
        if yetki is not None: self.is_('sef', 'yetki', dolap=d['id'], surum=d['surum'], yetkiler={self.k[k]: z for k, z in yetki.items()})
        return oda, d['id']
    def talepli(self, tur='Dolap', ad='Sözleşmeler'):
        self.is_('sef', 'talepci', birim=self.u['lo'], kisi=self.k['per']); self.is_('per', 'talep_ac', birim=self.u['lo'], talep_tur=tur, ad=ad, neden='Yeni sözleşmeler için gerekli'); return self.oku('per')['talepler'][0]['id']
    def izin(self, kim, vekil):
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,2,2,'approved',%s)", (str(uuid4()), self.k[kim], g(), g(2), vekil and self.k[vekil]))

    # ---- oda, dolap, klasör
    def test_oda_dolap_ve_klasor(self):
        oda, d = self.kur({'sef': 'tam', 'ipk': 'oku'}); o = self.oku('sef'); x = o['dolaplar'][0]
        self.assertEqual((x['ad'], x['birim'], x['duzey'], x['yetkilerim'], [k['ad'] for k in x['klasorler']], x['tipler']), ('Lojistik Dolabı', 'Deneme Lojistik', 'tam', True, ['Genel'], ['Prosedür', 'Talimat']))
        self.is_('sef', 'klasor', dolap=d, ad='2027  Yılı'); self.hata('aynı adda klasör', 'sef', 'klasor', 409, dolap=d, ad='2027 YILI'); self.assertEqual([k['ad'] for k in self.oku('ipk')['dolaplar'][0]['klasorler']], ['2027 Yılı', 'Genel'])
        self.hata('tam yetkilisi', 'ipk', 'klasor', 403, dolap=d, ad='Başka'); self.hata('bulunamadı', 'gm', 'klasor', 404, dolap=d, ad='Başka')
        self.hata('Bu adda bir oda', 'dy', 'oda', 409, ad='KALİTE ODASI', aciklama=''); self.hata('aynı adda bir dolap', 'dy', 'dolap_ekle', 409, ad='lojistik dolabı', oda=oda, birim=self.u['lo'], tipler=self.tip())
        y = self.oku('dy')['yapi']['dolaplar'][0]; self.assertEqual(y['yoneten'], 'Haruto Mori')
        self.is_('dy', 'dolap_degis', dolap=d, surum=y['surum'], ad='Depo Dolabı', oda=oda, tipler=self.tip('Sözleşme')); self.hata('sırada değişti', 'dy', 'dolap_degis', 409, dolap=d, surum=y['surum'], ad='Depo Dolabı', oda=oda, tipler=self.tip())
        self.assertEqual((self.oku('sef')['dolaplar'][0]['ad'], self.oku('sef')['dolaplar'][0]['tipler']), ('Depo Dolabı', ['Sözleşme']))

    def test_odayi_ve_dolabi_yalniz_dokuman_yoneticisi_acar(self):
        self.hata('doküman yöneticisi', 'dy', 'oda', 403, ad='Kalite Odası', aciklama=''); self.is_('ben', 'oda', ad='Arşiv Odası', aciklama='')  # portal yöneticisi de açabilir
        oda, _ = self.kur()
        for kim in ('sef', 'gm', 'per'): self.hata('doküman yöneticisi', kim, 'dolap_ekle', 403, ad='Dolap 2', oda=oda, birim=self.u['lo'], tipler=self.tip())
        for k in ('dy', 'sef'): self.hata('portal yöneticisi seçer', k, 'doky', 403, kisi=self.k['sef'])
        self.hata('En az bir', 'dy', 'dolap_ekle', ad='Dolap 2', oda=oda, birim=self.u['lo'], tipler=[]); self.hata('tipi geçersiz', 'dy', 'dolap_ekle', ad='Dolap 2', oda=oda, birim=self.u['lo'], tipler=[999999]); self.hata('en az 3', 'dy', 'dolap_ekle', ad='a', oda=oda, birim=self.u['lo'], tipler=self.tip())
        self.assertIsNone(self.oku('sef')['yapi']); self.assertIsNone(self.oku('dy')['yapi']['dokyAday']); self.assertIsNotNone(self.oku('ben')['yapi']['dokyAday'])

    # ---- yetki
    def test_yetkisiz_dolap_hicbir_listede_yoktur(self):
        self.kur({'sef': 'tam'}, 'Gizli Dolap')
        for kim in ('ipk', 'gm', 'per2', 'dis'): self.assertNotIn('Gizli Dolap', str(self.oku(kim)), kim)
        self.assertEqual(self.oku('dy')['dolaplar'], [])  # doküman yöneticisi yapıyı yönetir, dolaba giremez (DOC-K25)
        self.assertEqual((self.oku('per')['kalite'], self.oku('per')['dolaplar'], self.oku('per')['odalar']), (False, [], []))

    def test_yetkiyi_birim_yoneticisi_yalniz_yoneticiye_verir(self):
        _, d = self.kur(); s = self.oku('sef')['yetki']['birimler']; B = next(b for b in s if b['ad'] == 'Deneme Lojistik'); n = B['dolaplar'][0]['surum']
        self.assertEqual({k['ad'] for k in self.oku('sef')['yetki']['yoneticiler']} & {v[0] for v in KISI.values()}, {'Kenji Sato', 'Yuki Tanaka', 'Haruto Mori', 'Aiko Kondo'})
        y = lambda **k: {self.k[a]: z for a, z in k.items()}
        self.hata('yalnız yöneticilere', 'sef', 'yetki', dolap=d, surum=n, yetkiler=y(sef='tam', per2='oku')); self.hata('en az bir tam', 'sef', 'yetki', dolap=d, surum=n, yetkiler=y(sef='oku')); self.hata('geçersiz', 'sef', 'yetki', dolap=d, surum=n, yetkiler=y(sef='sahip'))
        for kim in ('dy', 'ben'): self.hata('birimin yöneticisi', kim, 'yetki', 403, dolap=d, surum=n, yetkiler=y(sef='tam'))
        for kim in ('ipk', 'gm', 'dis'): self.assertEqual(self.is_(kim, 'yetki', 404, dolap=d, surum=n, yetkiler=y(sef='tam')), self.is_(kim, 'yetki', 404, dolap=d + 9999, surum=n, yetkiler=y(sef='tam')))  # dolabın varlığı sızmaz
        self.is_('sef', 'yetki', dolap=d, surum=n, yetkiler=y(sef='tam', ipk='oku')); self.hata('sırada değişti', 'sef', 'yetki', 409, dolap=d, surum=n, yetkiler=y(sef='tam')); self.assertEqual(self.oku('ipk')['dolaplar'][0]['duzey'], 'oku')
        self.assertIn('Aiko Kondo: Yok, yeni Salt okunur', self.sor("SELECT islem FROM aidexa_people.dokumantasyon_hareket WHERE islem LIKE 'Yetkiler%%'")[0][0])
        with self.kok() as c: c.execute('UPDATE aidexa_people.units SET manager_subject=NULL WHERE id=%s', (self.u['sa'],))
        self.assertEqual(self.oku('ipk')['dolaplar'], [])  # yöneticiliği biten kişi giremez

    def test_alt_birimin_yetkisini_bagli_oldugu_birimin_yoneticisi_belirler(self):
        oda, _ = self.kur(); self.is_('dy', 'dolap_ekle', ad='Depo', oda=oda, birim=self.u['alt'], tipler=self.tip()); self.assertIn('Deneme Depo', [b['ad'] for b in self.oku('sef')['yetki']['birimler']])
        self.assertEqual([x['yoneten'] for x in self.oku('dy')['yapi']['dolaplar']], ['Haruto Mori'] * 2)

    # ---- talep
    def test_talep_birim_yoneticisi_genel_mudur_dokuman_yoneticisi(self):
        oda, _ = self.kur({'sef': 'tam'}); t = self.talepli(); D = lambda kim: next((x for x in self.oku(kim)['talepler'] if x['id'] == t), None)
        self.assertEqual((D('per')['durum'], D('per')['sira']['ad'], D('sef')['id'], D('gm'), D('dy'), D('ipk')), ('birim', 'Haruto Mori', t, None, None, None))
        for kim in ('gm', 'dy', 'ipk'): self.is_(kim, 'talep_onay', 404, talep=t, durum='birim')
        self.hata('onayınızda değil', 'per', 'talep_onay', 403, talep=t, durum='birim'); self.is_('sef', 'talep_onay', talep=t, durum='birim'); self.hata('sırada değişti', 'sef', 'talep_onay', 409, talep=t, durum='birim'); self.assertEqual(self.oku('gm')['bekleyen'], [t])
        self.hata('sırada değişti', 'gm', 'talep_onay', 409, talep=t, durum='birim'); self.is_('gm', 'talep_onay', talep=t, durum='gm'); self.assertEqual((self.oku('dy')['bekleyen'], self.oku('gm')['bekleyen']), ([t], []))
        self.hata('açılır ya da', 'dy', 'talep_onay', talep=t, durum='dy'); self.hata('talebi açan birim', 'dy', 'dolap_ekle', ad='Sözleşmeler', oda=oda, birim=self.u['sa'], tipler=self.tip(), talep=t)
        self.is_('dy', 'dolap_ekle', ad='Sözleşmeler', oda=oda, birim=self.u['lo'], tipler=self.tip(), talep=t); self.assertEqual((D('per')['durum'], [(o['asil'], o['vekil']) for o in D('per')['onaylar']]), ('acildi', [('Haruto Mori', False), ('Kenji Sato', False)]))
        self.hata('sırada değişti', 'dy', 'dolap_ekle', 409, ad='Başka', oda=oda, birim=self.u['lo'], tipler=self.tip(), talep=t)

    def test_talep_reddedilir_ve_oda_acilir(self):
        self.kur({'sef': 'tam'}); t = self.talepli('Oda', 'Proje Odası'); self.hata('en az 5', 'sef', 'talep_ret', talep=t, durum='birim', neden='yok'); self.is_('sef', 'talep_ret', talep=t, durum='birim', neden='Mevcut oda yeterli'); x = self.oku('per')['talepler'][0]
        self.assertEqual((x['durum'], x['ret'], x['reddeden'], x['sira']), ('ret', 'Mevcut oda yeterli', 'Haruto Mori', None)); t = self.talepli('Oda', 'Proje Odası')
        self.is_('sef', 'talep_onay', talep=t, durum='birim'); self.is_('gm', 'talep_onay', talep=t, durum='gm'); self.is_('dy', 'oda', ad='Proje Odası', aciklama='', talep=t); self.assertEqual(self.oku('per')['talepler'][0]['durum'], 'acildi')

    def test_talep_rolu_birim_yoneticisinden(self):
        self.kur({'sef': 'tam'})
        for kim in ('per', 'sef', 'dis'): self.hata('talep rolünüz yok', kim, 'talep_ac', 403, birim=self.u['lo'], talep_tur='Dolap', ad='Yeni dolap', neden='Gerekli oldu')
        for kim in ('dy', 'ipk', 'per'): self.hata('birimin yöneticisi', kim, 'talepci', 403, birim=self.u['lo'], kisi=self.k['per'])
        for k in ('dis', 'sef'): self.hata('biriminizdeki', 'sef', 'talepci', birim=self.u['lo'], kisi=self.k[k])
        self.is_('sef', 'talepci', birim=self.u['lo'], kisi=self.k['per']); self.assertEqual([b['ad'] for b in self.oku('per')['talepci']], ['Deneme Lojistik']); self.assertIn('dolap-talebi="1"', self.istemci('per').get('/benim-sayfam').get_data(as_text=True)); self.assertIn('dolap-talebi="1"', self.istemci('sef').get('/benim-sayfam').get_data(as_text=True)); self.assertNotIn('dolap-talebi', self.istemci('dis').get('/benim-sayfam').get_data(as_text=True))
        self.is_('sef', 'talepci', birim=self.u['lo'], kisi=None); self.assertEqual(self.oku('per')['talepci'], [])

    def test_genel_mudurun_birimi_ikinci_kez_sorulmaz(self):
        self.kur({'sef': 'tam'})
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET unit_id=%s WHERE subject=%s', (self.u['gm'], self.k['per2']))
        b = next(b for b in self.oku('gm')['yetki']['birimler'] if b['ad'] == 'Deneme Genel Müdürlük'); self.assertEqual([k['ad'] for k in b['adaylar']], ['Sora Abe'])  # yönetici ve doküman yöneticisi aday değildir
        self.is_('gm', 'talepci', birim=self.u['gm'], kisi=self.k['per2']); self.is_('per2', 'talep_ac', birim=self.u['gm'], talep_tur='Dolap', ad='Yönetim', neden='Yönetim belgeleri'); t = self.oku('gm')['bekleyen'][0]; self.is_('gm', 'talep_onay', talep=t, durum='birim'); self.assertEqual(self.oku('dy')['bekleyen'], [t])

    def test_izindeki_onaylayanin_vekili(self):
        self.kur({'sef': 'tam'}); t = self.talepli(); self.izin('sef', 'ipk'); s = self.oku('per')['talepler'][0]['sira']; self.assertEqual((s['izinli'], s['vekil']), (True, 'Aiko Kondo')); self.assertEqual((self.oku('ipk')['bekleyen'], self.oku('ipk')['vekil'][0]['ad']), ([t], 'Haruto Mori'))
        self.is_('ipk', 'talep_onay', talep=t, durum='birim'); o = self.oku('per')['talepler'][0]['onaylar'][0]; self.assertEqual((o['asil'], o['yapan'], o['vekil']), ('Haruto Mori', 'Aiko Kondo', True))

    def test_vekil_kendi_talebini_onaylamaz(self):
        self.kur({'sef': 'tam'}); t = self.talepli(); self.izin('sef', 'per'); self.assertEqual((self.oku('per')['bekleyen'], self.oku('per')['talepler'][0]['sira']['vekil']), ([], None)); self.hata('onayınızda değil', 'per', 'talep_onay', 403, talep=t, durum='birim')

    def test_talep_acan_sonradan_yonetici_olursa_onay_amirine_gecer(self):
        self.kur({'sef': 'tam'}); t = self.talepli()
        with self.kok() as c: c.execute('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', (self.k['per'], self.u['lo']))
        self.assertEqual((self.oku('per')['bekleyen'], self.oku('per')['talepler'][0]['sira']['ad'], self.oku('gm')['bekleyen']), ([], 'Kenji Sato', [t]))

    # ---- bildirim, tekrar ve kapalı hâl
    def test_bildirimler(self):
        self.kur({'sef': 'tam', 'ipk': 'oku'}); self.talepli(); zil = lambda kim: next(x for x in self.al(self.istemci(kim), '/me/bildirimler')['gruplar'] if x['id'] == 'dokuman')
        s = zil('sef'); self.assertEqual((s['ad'], s['satirlar'][0]['metin'], s['satirlar'][0]['adres']), ('Dokümantasyon Yönetimi', 'Sözleşmeler: Dolap talebi onayınızı bekliyor', '/benim-sayfam?ekran=dokumanlar#talep')); self.assertEqual(zil('ipk')['satirlar'][0]['adres'], '/kalite/dokumanlar#kutuphane'); self.assertEqual(zil('dis')['satirlar'], [])
        r = self.istemci('sef').post(self.e.P + '/me/bildirimler/okundu', json={'grup': 'dokuman', 'anahtar': s['satirlar'][0]['anahtar'], 'okundu': True}, headers=self.e.H)
        if r.status_code == 200: self.assertEqual(zil('sef')['okunmamis'], s['okunmamis'] - 1)

    def test_onaylayan_sonradan_degisirse_yenisi_haber_alir(self):
        self.kur({'sef': 'tam'}); self.talepli(); zil = lambda kim: [s['metin'] for s in next(x for x in self.al(self.istemci(kim), '/me/bildirimler')['gruplar'] if x['id'] == 'dokuman')['satirlar'] if 'onayınızı' in s['metin']]
        self.assertEqual((zil('dis'), len(zil('sef'))), ([], 1)); self.izin('sef', 'dis'); self.assertEqual(zil('dis'), ['Sözleşmeler: Dolap talebi onayınızı bekliyor (Haruto Mori vekili)']); self.assertEqual((len(zil('dis')), len(zil('sef')), zil('per')), (1, 1, []))

    def test_kendi_talebini_son_adimda_da_sonuclandiramaz(self):
        oda, _ = self.kur({'sef': 'tam'}); t = self.talepli(); self.is_('sef', 'talep_onay', talep=t, durum='birim'); self.is_('gm', 'talep_onay', talep=t, durum='gm')
        with self.kok() as c: c.execute('UPDATE aidexa_people.dokumantasyon_talep SET kisi=%s WHERE id=%s', (self.k['dy'], t))
        self.assertEqual(self.oku('dy')['bekleyen'], []); self.hata('Kendi talebinizi', 'dy', 'dolap_ekle', 403, ad='Sözleşmeler', oda=oda, birim=self.u['lo'], tipler=self.tip(), talep=t); self.is_('dy', 'talep_ret', 403, talep=t, durum='dy', neden='Kendi talebim'); self.assertEqual(self.oku('ben')['bekleyen'], [t])
        self.is_('ben', 'doky', 404, kisi=[self.k['dy']])

    def test_ayni_istek_iki_kez_gelirse_bir_kez_yapilir(self):
        self.kur(); i = str(uuid4()); a = self.is_('dy', 'oda', islem=i, ad='Tek Oda', aciklama=''); b = self.is_('dy', 'oda', islem=i, ad='Tek Oda', aciklama=''); self.assertEqual(a['mesaj'], b['mesaj']); self.assertEqual(self.sor("SELECT count(*) FROM aidexa_people.dokumantasyon_oda WHERE ad='Tek Oda'")[0][0], 1)

    def test_es_zamanli_onay_bir_kez_gecer(self):
        self.kur({'sef': 'tam'}); t = self.talepli()
        from aidexa_people.dokumantasyon.hizmet import Dokumantasyon
        from aidexa_people.domain import Conflict
        h, bas, out = Dokumantasyon(self.s), threading.Barrier(2), []
        def onayla():
            bas.wait()
            try: h.islem(self.k['sef'], set(KALITE), None, {'islem': str(uuid4()), 'tur': 'talep_onay', 'talep': t, 'durum': 'birim'}); out.append('tamam')
            except Conflict: out.append('eski')
        L = [threading.Thread(target=onayla) for _ in range(2)]; [x.start() for x in L]; [x.join() for x in L]; self.assertEqual(sorted(out), ['eski', 'tamam'])

    def test_kapaliyken_uc_yoktur(self):
        self.assertEqual(self.istemci('sef', acik='').get(self.e.P + '/dokumantasyon').status_code, 404); self.assertEqual(self.istemci('sef').post(self.e.P + '/dokumantasyon/islem', json={}).status_code, 403)  # CSRF
        for d in ({}, {'islem': 'x', 'tur': 'oda'}, {'islem': str(uuid4()), 'tur': 'yok'}, {'islem': str(uuid4()), 'tur': ['oda']}): self.assertEqual(self.istemci('dy').post(self.e.P + '/dokumantasyon/islem', json=d, headers=self.e.H).status_code, 400, d)
        self.assertEqual(self.istemci('per', acik='').get('/benim-sayfam?ekran=dokumanlar').get_data(as_text=True).count('dokumantasyon/kabuk.js'), 0); self.assertIn('dokumantasyon/kabuk.js', self.istemci('per').get('/benim-sayfam?ekran=dokumanlar').get_data(as_text=True))

    def test_calisan_hesap_gecmisi_silemez(self):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_TEST_DSN']) as c:
            for q in ('DELETE FROM aidexa_people.dokumantasyon_hareket', "UPDATE aidexa_people.dokumantasyon_hareket SET kim='x'", 'DELETE FROM aidexa_people.dokumantasyon_talep', 'DELETE FROM aidexa_people.dokumantasyon_dolap'):
                with self.assertRaises(psycopg.errors.InsufficientPrivilege), c.transaction(): c.execute(q)


if __name__ == '__main__': unittest.main()
