"""EXA-114: Belge Koçan 1. aşama (tanımlar ve stok); gerçek uç ve gerçek PostgreSQL (tek kullanımlık veritabanı). Bütün kişiler ve kayıtlar uydurmadır."""
import os, threading, unittest
from unittest import mock
from uuid import uuid4
from aidexa_people import yetki_kapi as kapi
from aidexa_people.belge_kocan import aidexa as bag, kurallar as K
from aidexa_people.domain import today

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
ROL = ('portal-access', 'access-serial-document-control'); YONETICI = (*ROL, 'portal-admin')
TABLO = "celiski iade_kalem kullanim klasor_aralik klasor sirtlik form islem bildirim hareket transfer_kocan transfer talep_kalem talep iade kocan giris sayac ayar rol depo tur_birim".split()
# ad: (rol, birim)
KISI = {'adm': ('gm.adm', 'gm'), 'den': ('gm.den', 'gm'), 'mby': ('gm.by', 'mali'), 'mmd': ('gm.mud', 'mali'), 'lby': ('gm.by', 'loj'), 'lal': ('gm.alt', 'lalt'), 'sby': ('sube.sby', 's1'), 'sbm': ('sube.bm', 's1a'), 'ssm': ('sube.sm', 's1'), 'sal': ('sube.alt', 's1a'),
        'tbs': ('tem.bs', 't1'), 'ttm': ('tem.tm', 't1'), 'bos': (None, 'mali')}
BIRIM = (('gm', None, 'GENEL_MUDURLUK', 'BG', 'Deneme Genel Müdürlük'), ('mali', 'gm', None, 'BM', 'Deneme Mali İşler'), ('loj', 'gm', None, 'BL', 'Deneme Lojistik'), ('lalt', 'loj', None, 'BK', 'Deneme Mağaza'),
         ('s1', 'gm', 'SUBE', 'BS', 'Deneme Şubesi'), ('s1a', 's1', None, 'BA', 'Deneme Şube Birimi'), ('s2', 'gm', 'SUBE', 'B2', 'Öteki Şube'), ('t1', 'gm', 'TEMSILCILIK', 'BT', 'Deneme Temsilciliği'))


class Ortak:
    """Kişiler, birimler ve istek yardımcıları; öteki Belge Koçan testleri de kullanır."""
    kok, al = (T.Uygulama.kok, T.Uygulama.al) if HAZIR else (None,) * 2

    def setUp(self):
        T.Uygulama.setUp(self); self.temizle(); self.u = {}; self.c = {}
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'"); tip = dict(c.execute('SELECT code,id FROM aidexa_people.unit_types').fetchall())
            self.kapali = [r[0] for r in c.execute("UPDATE aidexa_people.units SET active=false WHERE active AND unit_type_id=ANY(%s) RETURNING id", ([tip[x] for x in ('GENEL_MERKEZ', 'GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK') if x in tip],)).fetchall()]
            for ad, ust, t, kod, isim in BIRIM: self.u[ad] = str(uuid4()); c.execute('INSERT INTO aidexa_people.units(id,parent_id,code,name,unit_type_id) VALUES(%s,%s,%s,%s,%s)', (self.u[ad], ust and self.u[ust], kod + self.x, isim, t and tip[t]))
            for ad, (rol, b) in KISI.items():
                self.k[ad] = 'kapi-' + ad + self.x; c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,account_type,active,unit_id) VALUES(%s,%s,'Deneme','staff',true,%s)", (self.k[ad], ad, self.u[b]))
                if rol: c.execute("INSERT INTO aidexa_people.bky_rol(kisi,rol,birim,updated_by) VALUES(%s,%s,%s,'test')", (self.k[ad], rol, self.u[b]))
            self.tur = dict(c.execute('SELECT ad,id FROM aidexa_people.bky_tur').fetchall())

    def tearDown(self):
        self.temizle()
        with self.kok() as c:
            c.execute('DELETE FROM aidexa_people.person WHERE subject=ANY(%s)', ([self.k[a] for a in KISI],))
            for ad, *_ in reversed(BIRIM): c.execute('DELETE FROM aidexa_people.units WHERE id=%s', (self.u[ad],))
            c.execute('UPDATE aidexa_people.units SET active=true WHERE id=ANY(%s)', (self.kapali,))
        T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            c.execute('TRUNCATE ' + ','.join('aidexa_people.bky_' + t for t in TABLO))
            c.execute("DELETE FROM aidexa_people.bky_tur WHERE ad LIKE 'Deneme%'"); c.execute('UPDATE aidexa_people.bky_tur SET sahip=NULL,aktif=true')

    def istemci(self, kim, roller=ROL, acik='1'):
        if (kim, roller, acik) not in self.c:
            with mock.patch.dict(os.environ, {bag.ANAHTAR: acik}): c = T.Uygulama.istemci(self, kim, roller)
            c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; self.c[kim, roller, acik] = c
        return self.c[kim, roller, acik]

    def gonder(self, kim, yol, g, roller=ROL): return self.istemci(kim, roller).post(self.e.P + '/belge-kocan' + yol, json=g, headers=self.e.H)
    def is_(self, kim, tur, kod=200, /, islem=None, **d):
        r = self.gonder(kim, '/islem', {'islem': islem or str(uuid4()), 'tur': tur, **d}); self.assertEqual(r.status_code, kod, (tur, r.get_data(as_text=True)[:400])); return r.get_json()
    def hata(self, metin, kim, tur, kod=400, /, **d): self.assertIn(metin, self.is_(kim, tur, kod, **d)['error'])
    def oku(self, kim='adm', gorev=None): return self.al(self.istemci(kim), '/belge-kocan' + ('' if gorev is None else f'?gorev={gorev}'))
    def belge(self, belge, sahip, kod=200, **k): t = next(x for x in self.oku()['turler'] if x['ad'] == belge); return self.is_('adm', 'belge_turu', kod, **{**{x: t[x] for x in ('id', 'ad', 'bicim', 'nusha', 'adet', 'aktif')}, 'sahip': self.u[sahip], **k})
    def kur(self):
        """Belgelerin sahibi ve dört depo."""
        for ad in ('Gider Makbuzu', 'Gider Pusulası', 'Dernek Gelirleri Alındı Belgesi', 'Gider Makbuzu A4'): self.belge(ad, 'mali')
        for ad in ('Ayni Yardım Teslim Belgesi', 'Ayni Bağış Alındı Belgesi'): self.belge(ad, 'loj')
        for b, ad in (('mali', 'Mali İşler deposu'), ('loj', 'Lojistik deposu'), ('s1', 'Şube deposu'), ('t1', 'Temsilcilik deposu')): self.is_('adm', 'depo', birim=self.u[b], ad='Deneme ' + ad, sorumlu=None, sorumlu2=None, aktif=True)
    def satir(self, belge='Gider Makbuzu', seri='A', ilk='100001', son='100100', **k): return {'belge': self.tur[belge], 'seri': seri, 'ilk': ilk, 'son_seri': seri, 'son': son, **k}
    def giris(self, kim='mby', *satirlar, yer=None, kod=200, **k): return self.is_(kim, 'giris', kod, karar_no='2027/1', karar_tarih=today().isoformat(), yer=yer and self.u[yer], satirlar=list(satirlar) or [self.satir()], **k)
    def giris_hata(self, metin, kim='mby', *satirlar, kod=400, **k): self.assertIn(metin, self.giris(kim, *satirlar, kod=kod, **k)['error'])
    def dsatir(self, **k): return {**dict(belge='Gider Makbuzu', seri='E', ilk='1', son='50', depo='Deneme Mali İşler deposu', karar_no='', karar_tarih='', zimmet_birim='', zimmet_sicil='', kalan=None), **k}


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class BelgeStokPostgres(Ortak, unittest.TestCase):
    def test_stok_girisi_ve_numara(self):
        self.giris_hata('sahibi olan müdürlük', 'adm'); self.belge('Gider Makbuzu', 'mali'); self.giris_hata('depo tanımlı değil'); self.kur()
        y = self.giris('adm', self.satir(), self.satir('Ayni Bağış Alındı Belgesi', '', '600001', '601000')); gg = today().strftime('%d%m%y'); self.assertEqual(y['yeni'], [f'S{gg}0001', f'S{gg}0002'])
        o = self.oku(); self.assertEqual(sorted((r[0] == self.tur['Gider Makbuzu'], r[1], r[2], r[3], r[6], r[7]) for r in o['kocan']), [(False, '', 600001, 600500, 'Stokta', 500), (False, '', 600501, 601000, 'Stokta', 500), (True, 'A', 100001, 100050, 'Stokta', 50), (True, 'A', 100051, 100100, 'Stokta', 50)])
        b = bag.Bildirimler(self.s).liste(self.k['lby']); self.assertEqual((b['okunmamis'], b['satirlar'][0]['baslik'], b['satirlar'][0]['adres']), (1, 'Belgeler GM stoğuna alındı', '/belge-kocan/kocan-belge-listesi')); self.assertEqual(bag.Bildirimler(self.s).liste(self.k['sby'])['okunmamis'], 0)
        self.is_('adm', 'numara', kod='S', harf='s', sonraki=40); self.hata('verildi', 'adm', 'numara', 409, kod='S', harf='S', sonraki=12); self.hata('başka bir kayıtta', 'adm', 'numara', 409, kod='S', harf='R', sonraki=50)
        self.assertEqual(self.giris('mby', self.satir(ilk='100101', son='100150'))['yeni'], [f'S{gg}0040']); self.is_('adm', 'numara', kod='S', harf='ST', sonraki=41); self.assertEqual(self.giris('mby', self.satir(ilk='100151', son='100200'))['yeni'], [f'ST{gg}0041'])

    def test_kocan_kurali_ve_cakisma(self):
        self.kur()
        for m, k in (('başlangıcı olmalı (…01 veya …51)', dict(ilk='100002')), ('bitişi olmalı (…50 veya …00)', dict(son='100099')), ('küçük olamaz', dict(ilk='100101', son='100050')), ('ilk koçan sıra no girilmedi', dict(ilk='')), ('sıra no girilmedi', dict(son='12a')), ('aynı seride', dict(son_seri='B')), ('yalnız harflerden', dict(seri='A1', son_seri='A1'))): self.giris_hata(m, 'mby', self.satir(**k))
        self.giris_hata('ikinci kez var', 'mby', self.satir(), self.satir(ilk='100051', son='100150')); self.giris_hata('bitişi olmalı', 'lby', self.satir('Ayni Bağış Alındı Belgesi', '', '1', '450'))
        self.assertEqual(self.oku()['kocan'], []); self.giris(); self.giris_hata('zaten kayıtlı', kod=409); self.giris('mby', self.satir(seri='B')); self.giris('mby', self.satir('Gider Pusulası'))
        self.giris('mby', self.satir(seri='SF', ilk='000001', son='000050')); self.assertIn(6, [r[4] for r in self.oku()['kocan'] if r[1] == 'SF'])
        for a in ({'karar_no': ' '}, {'karar_tarih': '2099-01-01'}, {'karar_tarih': 'x'}): self.is_('mby', 'giris', 400, **{**dict(karar_no='1', karar_tarih=today().isoformat(), yer=None, satirlar=[self.satir(seri='Z')]), **a})

    def test_ayni_istek_iki_kez_yazilmaz(self):
        self.kur(); i = str(uuid4()); a = self.giris(islem=i); self.assertEqual(self.giris(islem=i)['yeni'], a['yeni']); self.assertEqual(len(self.oku()['kocan']), 2)
        L = []; T_ = [threading.Thread(target=lambda: L.append(self.gonder('mby', '/islem', {'islem': str(uuid4()), 'tur': 'giris', 'karar_no': '1', 'karar_tarih': today().isoformat(), 'yer': None, 'satirlar': [self.satir(seri='P')]}).status_code)) for _ in range(4)]
        self.istemci('mby'); [t.start() for t in T_]; [t.join() for t in T_]; self.assertEqual(sorted(L), [200, 409, 409, 409])

    def test_yetki_ve_kapsam(self):
        self.kur(); self.giris('mby'); self.giris('lby', self.satir('Ayni Bağış Alındı Belgesi', '', '1', '500')); self.giris('sby', self.satir(seri='C'), yer='s1')
        self.giris_hata('başka bir müdürlüğün', 'mby', self.satir('Ayni Bağış Alındı Belgesi', '', '501', '1000'), kod=403); self.giris_hata('kendi şubenize', 'sby', self.satir(seri='D'), kod=403); self.giris_hata('kendi şubenize', 'sby', self.satir(seri='D'), yer='s2', kod=403); self.giris_hata('bir şubeye', 'adm', self.satir(seri='D'), yer='t1')
        for kim in ('ssm', 'sal', 'tbs', 'ttm', 'den', 'lal', 'bos'): self.giris(kim, self.satir(seri='D'), kod=403)
        say = lambda kim: len(self.oku(kim)['kocan']); self.assertEqual({k: say(k) for k in ('adm', 'den', 'mby', 'mmd', 'lby', 'lal', 'sby', 'sbm', 'ssm', 'sal', 'tbs', 'ttm')}, dict(adm=5, den=5, mby=4, mmd=4, lby=1, lal=0, sby=2, sbm=2, ssm=2, sal=0, tbs=0, ttm=0))
        self.assertIsNone(self.oku('bos')['gorev']); self.assertNotIn('kocan', self.oku('bos')); self.assertNotIn('kisiler', self.oku('mby')); self.assertEqual(self.oku('sal')['asgari'], {})
        for tur in ('belge_turu', 'kullanan', 'depo', 'rol_ver', 'rol_al', 'yetkiler', 'asgari', 'numara', 'devir'): self.is_('mby', tur, 403)
        self.assertEqual(self.gonder('mby', '/denetle', {'satirlar': [self.dsatir()]}).status_code, 403); self.assertEqual(self.istemci('mby', ('portal-access',)).get(self.e.P + '/belge-kocan').status_code, 403)

    def test_gorev_secimi_ve_portal_yoneticisi(self):
        self.kur(); self.giris('mby'); self.giris('sby', self.satir(seri='C'), yer='s1'); self.is_('adm', 'rol_ver', kisi=self.k['mby'], verilen='sube.sby', birim=self.u['s1']); o = self.oku('mby'); self.assertEqual([x['rol'] for x in o['gorevler']], ['gm.by', 'sube.sby'])
        s = o['gorevler'][1]['id']; self.assertEqual({r[1] for r in self.oku('mby', s)['kocan']}, {'C'}); self.assertEqual(self.oku('mby', 999999)['gorev'], o['gorev'])
        self.giris_hata('kendi şubenize', 'mby', self.satir(seri='F'), gorev=s, kod=403); baska = self.oku('sby')['gorev']; self.giris_hata('size ait değil', 'mby', self.satir(seri='F'), gorev=baska, kod=403)
        r = self.istemci('bos', YONETICI).get(self.e.P + '/belge-kocan').get_json(); self.assertEqual((r['gorev'], r['gorevler'][0]['rol']), (0, 'gm.adm'))

    def test_roller(self):
        self.hata('Temsilcilik birimine', 'adm', 'rol_ver', kisi=self.k['bos'], verilen='tem.tm', birim=self.u['s1']); self.hata('biriminin kendisine', 'adm', 'rol_ver', kisi=self.k['bos'], verilen='sube.sm', birim=self.u['s1a']); self.hata('Müdürlük ya da birim', 'adm', 'rol_ver', kisi=self.k['bos'], verilen='gm.by', birim=self.u['gm'])
        self.hata('zaten var', 'adm', 'rol_ver', 409, kisi=self.k['mby'], verilen='gm.by', birim=self.u['mali']); self.hata('çalışanlar arasından', 'adm', 'rol_ver', kisi='yok', verilen='gm.by', birim=self.u['mali']); self.is_('adm', 'rol_ver', kisi=self.k['bos'], verilen='gm.adm')
        o = self.oku('bos'); self.assertEqual(o['gorevler'][0]['rol'], 'gm.adm'); self.hata('kendiniz kaldıramazsınız', 'bos', 'rol_al', 409, id=o['gorev']); self.is_('adm', 'rol_al', id=o['gorev']); self.assertIsNone(self.oku('bos')['gorev']); self.is_('bos', 'rol_al', 403, id=1)

    def test_tanimlar_ve_ayarlar(self):
        self.kur(); self.giris(); self.belge('Gider Makbuzu', 'mali', 409, adet=100); self.belge('Gider Makbuzu', 'loj', 409); self.belge('Gider Pusulası', 'mali', adet=100); self.belge('Gider Pusulası', 's1', 400); self.belge('Gider Pusulası', 'mali', 400, nusha='Asıl + Suret'); self.belge('Gider Pusulası', 'mali', 409, ad='gider  MAKBUZU')
        self.is_('adm', 'belge_turu', ad='Deneme belgesi', sahip=self.u['loj'], bicim='Cilt', nusha='3 nüsha', adet=25, aktif=True); i = next(t['id'] for t in self.oku()['turler'] if t['ad'] == 'Deneme belgesi'); self.is_('adm', 'kullanan', id=i, birimler=[self.u['loj'], self.u['mali']]); self.is_('adm', 'kullanan', id=i, birimler=[self.u['mali']]); self.assertEqual(self.oku()['kullanan'], {str(i): [self.u['mali']]})
        D = {p['ad']: p for p in self.oku()['depolar']}; m = D['Deneme Mali İşler deposu']; self.hata('kapatılamaz', 'adm', 'depo', 409, id=m['id'], ad=m['ad'], aktif=False); self.hata('açık bir depo', 'adm', 'depo', 409, birim=self.u['mali'], ad='Deneme yeni', aktif=True); self.hata('müdürlüğüne, şubeye', 'adm', 'depo', birim=self.u['s1a'], ad='Deneme yeni', aktif=True)
        self.hata('aynı kişi', 'adm', 'depo', id=m['id'], ad=m['ad'], sorumlu=self.k['mby'], sorumlu2=self.k['mby'], aktif=True); self.is_('adm', 'depo', id=m['id'], ad=m['ad'], sorumlu=self.k['mby'], sorumlu2=self.k['mmd'], aktif=True)
        t = str(self.tur['Gider Makbuzu']); self.is_('adm', 'asgari', birim=self.u['mali'], degerler={t: 5}); self.assertEqual(self.oku()['asgari'], {self.u['mali']: {t: 5}}); self.is_('adm', 'asgari', birim=self.u['mali'], degerler={t: None}); self.assertEqual(self.oku()['asgari'], {}); self.is_('adm', 'asgari', 400, birim=self.u['mali'], degerler={t: -1})

    def test_rol_yetkileri(self):
        self.kur(); t = K.tablo(); t['stok-girisi']['sube.sm'] = 'i'; t['stok-girisi']['sube.sby'] = 'g'; self.is_('adm', 'yetkiler', tablo=t); self.giris('ssm', self.satir(seri='D'), yer='s1'); self.giris('sby', self.satir(seri='E'), yer='s1', kod=403)
        for e, r, v in (('stok-girisi', 'gm.den', 'i'), ('tanimlar', 'gm.by', 'g'), ('stok-girisi', 'tem.tm', 'i'), ('zimmetli', 'gm.adm', '')): x = K.tablo(); x[e][r] = v; self.is_('adm', 'yetkiler', 400, tablo=x)
        self.is_('adm', 'yetkiler', 400, tablo={}); self.is_('adm', 'yetkiler', tablo=K.tablo()); self.giris('ssm', self.satir(seri='F'), yer='s1', kod=403)

    def test_devir(self):
        self.kur()
        with self.kok() as c: c.execute("UPDATE aidexa_people.person SET registry_no='P9999001' WHERE subject=%s", (self.k['sal'],))
        S = [self.dsatir(), self.dsatir(ilk='51', son='150', karar_no='2025/9', karar_tarih='2025-03-01'), self.dsatir(ilk='151', son='200', depo='Deneme Şube deposu', zimmet_birim='deneme şube birimi', zimmet_sicil='p9999001', kalan=12)]
        K_ = [self.dsatir(belge='Yok'), self.dsatir(depo='Yok'), self.dsatir(ilk='2'), self.dsatir(ilk='201', son='250', kalan=5), self.dsatir(ilk='201', son='300', zimmet_birim='BA' + self.x, kalan=5), self.dsatir(ilk='301', son='350', zimmet_birim='Yok'), self.dsatir(ilk='351', son='400', zimmet_sicil='YOK'), self.dsatir(ilk='401', son='450', karar_no='5'), self.dsatir(ilk='1', son='50'), self.dsatir(), 5]
        h = self.gonder('adm', '/denetle', {'satirlar': S + K_}).get_json()['hatalar']; self.assertEqual(h[:3], [''] * 3); self.assertTrue(all(h[3:]), h); self.assertEqual(self.oku()['kocan'], [])
        self.hata('hiçbir satır aktarılmadı', 'adm', 'devir', satirlar=S + K_); self.assertEqual(self.oku()['kocan'], []); self.assertEqual(len(self.is_('adm', 'devir', satirlar=S)['yeni']), 3)
        z = [r for r in self.oku()['kocan'] if r[8]]; self.assertEqual([(r[2], r[6], r[7], r[8], r[9]) for r in z], [(151, 'Aktif', 12, self.u['s1a'], 'sal Deneme')]); self.assertEqual(len(self.oku('sal')['kocan']), 1); self.assertEqual(len(self.oku('sbm')['kocan']), 1); self.assertEqual(len(self.oku('tbs')['kocan']), 0)
        self.assertEqual(self.gonder('adm', '/denetle', {'satirlar': S}).get_json()['hatalar'][0][:20], 'Gider Makbuzu: E1 – ')

    def test_kapaliyken_uc_ve_bildirim_yok(self): self.assertEqual(self.istemci('adm', ROL, '').get(self.e.P + '/belge-kocan').status_code, 404)


class Kurallar(unittest.TestCase):
    def test_aralik(self):
        t = {'adet': 50, 'bicim': 'Cilt'}; self.assertEqual((K.aralik(t, 100001, 100100), K.parcala(t, 1, 100)), (2, [(1, 50), (51, 100)])); self.assertEqual(K.aralik({'adet': 500, 'bicim': 'A4'}, 501, 1500), 2)
        for a, b in ((2, 50), (1, 49), (51, 50)): self.assertRaises(ValueError, K.aralik, t, a, b)
    def test_varsayilan_yetki(self):
        t = K.tablo({'zimmetli': {'gm.adm': '', 'gm.den': 'i', 'yok': 'i'}, 'tanimlar': {'gm.by': 'i'}}); self.assertEqual(t, K.tablo()); self.assertEqual({r for r in K.ROL if t['stok-girisi'][r] == 'i'}, {'gm.by', 'gm.mud', 'gm.adm', 'sube.sby', 'sube.bm'}); self.assertEqual(t['stok-girisi']['gm.den'], 'g'); self.assertEqual({r for r in K.ROL if t['ayarlar'][r]}, {'gm.adm'})


if __name__ == '__main__': unittest.main()
