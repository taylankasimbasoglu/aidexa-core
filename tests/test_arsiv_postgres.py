"""EXA-151: Arşiv Yönetimi uçları; gerçek uç ve gerçek PostgreSQL (tek kullanımlık veritabanı). Bütün kişiler ve kayıtlar uydurmadır."""
import os, threading, unittest
from datetime import timedelta
from unittest import mock
from uuid import uuid4
import psycopg
from aidexa_people import yetki_kapi as kapi
from aidexa_people.domain import today

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
ROL = ('portal-access', 'access-corporate-archive')
g = lambda n=0: (today() + timedelta(days=n)).isoformat()
tr = lambda n=0: (today() + timedelta(days=n)).strftime('%d.%m.%Y')
TABLO = 'islem bildirim hareket eski aktarim sayim talep imha_paket paket imha seri koli sandik raf oda depo form_surum kural_gecmis ayar rol'.split()
# ad: (rol, birim)
KISI = {'ay': ('ay_t', 't1'), 'tem': ('temsilci', 't1'), 'sor': ('birimsor', 't1'), 'mud': ('birimmud', 't1'), 'ay2': ('ay_t', 't2'), 'say': ('ay_s', 's1'), 'sid': ('subeidari', 's1'), 'smd': ('subemud', 's1'), 'sbs': ('subebsk', 's1'), 'gid': ('idari', 'gm'), 'dir': ('yhd', 'gm'), 'den': ('denetmen', 'gm'), 'bos': (None, 't1')}


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class ArsivPostgres(unittest.TestCase):
    kok, al, rolver = (T.Uygulama.kok, T.Uygulama.al, T.Uygulama.rol) if HAZIR else (None,) * 3

    def setUp(self):
        T.Uygulama.setUp(self); self.temizle(); self.u = {}; self.c = {}
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")
            tip = dict(c.execute('SELECT code,id FROM aidexa_people.unit_types').fetchall())
            self.kapali = [r[0] for r in c.execute("UPDATE aidexa_people.units SET active=false WHERE active AND unit_type_id=ANY(%s) RETURNING id", ([tip[x] for x in ('GENEL_MERKEZ', 'GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK') if x in tip],)).fetchall()]
            for ad, t, kod, isim in (('gm', 'GENEL_MUDURLUK', 'AG', 'Deneme Genel Müdürlük'), ('t1', 'TEMSILCILIK', 'A1', 'Deneme Temsilciliği'), ('t2', 'TEMSILCILIK', 'A2', 'Örnek Temsilciliği'), ('s1', 'SUBE', 'AS', 'Deneme Şubesi')):
                self.u[ad] = str(uuid4()); c.execute('INSERT INTO aidexa_people.units(id,parent_id,code,name,unit_type_id) VALUES(%s,%s,%s,%s,%s)', (self.u[ad], None if ad == 'gm' else self.u['gm'], kod + self.x, isim, tip[t]))
            for ad, (rol, b) in KISI.items():
                self.k[ad] = 'kapi-' + ad + self.x; c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,account_type,active,unit_id) VALUES(%s,%s,'Deneme','staff',true,%s)", (self.k[ad], ad, self.u[b]))
                if rol: c.execute("INSERT INTO aidexa_people.arsiv_rol(kisi,rol,birim,updated_by) VALUES(%s,%s,%s,'test')", (self.k[ad], rol, self.u[b]))
            self.tur = dict(c.execute('SELECT ad,id FROM aidexa_people.arsiv_tur').fetchall())

    def tearDown(self):
        self.temizle()
        with self.kok() as c:
            c.execute('DELETE FROM aidexa_people.staff_delegation WHERE principal=ANY(%s)', (list(self.k.values()),)); c.execute('DELETE FROM aidexa_people.person WHERE subject=ANY(%s)', ([self.k[a] for a in KISI],))
            c.execute('DELETE FROM aidexa_people.units WHERE id=ANY(%s)', ([v for k, v in self.u.items() if k != 'gm'],)); c.execute('DELETE FROM aidexa_people.units WHERE id=%s', (self.u['gm'],)); c.execute('UPDATE aidexa_people.units SET active=true WHERE id=ANY(%s)', (self.kapali,))
        T.Uygulama.tearDown(self)

    def temizle(self):
        with self.kok() as c:
            for t in TABLO: c.execute('DELETE FROM aidexa_people.arsiv_' + t)
            c.execute("DELETE FROM aidexa_people.arsiv_tur WHERE ad LIKE 'Deneme%'"); c.execute("UPDATE aidexa_people.arsiv_tur SET klasor=NULL,yil_ayri=false,saklama=NULL,aktif=true"); c.execute("UPDATE aidexa_people.arsiv_klasor SET kapasite=NULL,aktif=true"); c.execute("DELETE FROM aidexa_people.arsiv_klasor WHERE ad<>'Klasör'")

    def istemci(self, kim, roller=ROL, acik='1'):
        if (kim, roller, acik) not in self.c:
            with mock.patch.dict(os.environ, {'AIDEXA_ARSIV_ACIK': acik}): c = T.Uygulama.istemci(self, kim, roller)
            c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; self.c[kim, roller, acik] = c
        return self.c[kim, roller, acik]

    def is_(self, kim, tur, kod=200, /, islem=None, **d):
        r = self.istemci(kim).post(self.e.P + '/arsiv/islem', json={'islem': islem or str(uuid4()), 'tur': tur, **d}, headers=self.e.H); self.assertEqual(r.status_code, kod, (tur, r.get_data(as_text=True)[:400])); return r.get_json()
    def hata(self, metin, kim, tur, kod=400, /, **d): self.assertIn(metin, self.is_(kim, tur, kod, **d)['error'])
    def oku(self, kim='ay'): return self.al(self.istemci(kim), '/arsiv')
    def bul(self, liste, no, kim='ay'): return next(x for x in self.oku(kim)[liste] if x['id'] == no)
    def satir(self, **k): return dict(dict(tur='Gider Makbuzu', birim='Deneme Temsilciliği', on_ek='A', ilk='1', son='500', tarih=tr(), **{'not': ''}), **k)
    def aktar(self, kim='ay', **k): self.is_(kim, 'aktar', satirlar=[self.satir(**k)]); return max(self.oku(kim)['gelen'], key=lambda x: x['id'])
    def paketle(self, s, son, kim='ay', mod='yeni', yk=None, kod=200, **k): return self.is_(kim, 'paketle', kod, seri=s['id'], ilk=s['ilk'], son=son, mod=mod, **({'yapraklar': yk} if yk is not None else {}), **k)
    def depola(self, paketler, tur, kim='ay', raf=None):
        k = self.is_(kim, 'koli', belge_turu=self.tur[tur])['yeni'][0]; self.is_(kim, 'yerlestir', hedef_tur='koli', hedef=k, kodlar=paketler); s = self.is_(kim, 'sandik', adet=1)['yeni'][0]; self.is_(kim, 'yerlestir', hedef_tur='sandik', hedef=s, kodlar=[k])
        if raf: self.is_(kim, 'yerlestir', hedef_tur='raf', hedef=raf, kodlar=[s])
        return k, s
    def arsivle(self, **k):
        s = self.aktar(**k); p = self.paketle(s, s['son'], yk=[50] * 10)['yeni'][0]; r = self.raf(); k, _ = self.depola([p], 'Gider Makbuzu', raf=r); self.is_('ay', 'onaya', kayitlar=[p]); self.is_('tem', 'onay', kayitlar=[{'no': p, 'asama': 1}]); return p
    def raf(self, kim='ay'):
        d = self.oku(kim)['oda']
        if not d: self.is_(kim, 'depo', ad='Deneme deposu ' + kim, kod='', oda='Oda 1'); d = self.oku(kim)['oda']
        return self.is_(kim, 'raf', oda=d[0]['id'], ad='')['yeni'][0]

    def test_bastan_sona_arsivleme_ve_talep(self):
        p = self.arsivle(); o = self.oku(); x = o['paket'][0]; self.assertEqual((x['id'], x['on'], x['im'][0]['k']), ('P-0001', 2, 'Temsilci · tem Deneme')); self.assertEqual((o['gelen'], o['koli'][0]['durum'], o['sandik'][0]['raf']), ([], 'Tamamlandı', o['raf'][0]['id']))
        self.assertTrue(any(k['t'] == 'Arşivlendi: P-0001' for k in o['kutu'])); self.assertTrue(any(k['t'].startswith('Arşiv onayı bekliyor') for k in self.oku('tem')['kutu']))
        T_ = dict(belge_turu=self.tur['Gider Makbuzu'], nusha='Koçan seti', neden='Denetim', iade_plan=g(5)); t = self.is_('sor', 'talep_ac', sahip='Birim Sorumlusu', belge='a320', **T_)['yeni'][0]
        self.hata('süren bir talep var: TL-001', 'sor', 'talep_ac', 409, sahip='Birim Sorumlusu', belge='A0320', **T_); self.hata('arşivde bulunamadı', 'sor', 'talep_ac', sahip='Birim Sorumlusu', belge='A0999', **T_)
        self.is_('tem', 'talep_onay', 403, kayitlar=[{'no': t, 'asama': 0}]); self.is_('ay', 'talep_onay', kayitlar=[{'no': t, 'asama': 0}]); self.is_('tem', 'talep_onay', 409, kayitlar=[{'no': t, 'asama': 0}]); self.is_('tem', 'talep_onay', kayitlar=[{'no': t, 'asama': 1}])
        self.is_('sor', 'talep_teslim', 403, no=t, alan='Birim Sorumlusu'); self.is_('ay', 'talep_teslim', no=t, alan='Birim Sorumlusu'); self.assertEqual(self.bul('talep', t)['teslim'], {'alan': 'Birim Sorumlusu · sor Deneme', 'tarih': g()})
        self.is_('sor', 'talep_uzat', no=t, tarih=g(9), neden='Sürüyor'); self.assertEqual(self.bul('talep', t)['iadePlan'], g(5)); self.is_('tem', 'talep_uzat_karar', 403, no=t, onay=True); self.is_('ay', 'talep_uzat_karar', no=t, onay=True); self.assertEqual(self.bul('talep', t)['iadePlan'], g(9))
        self.hata('açıklaması zorunlu', 'ay', 'talep_iade', no=t, durum='Eksik'); self.is_('ay', 'talep_iade', no=t, durum='Eksik', aciklama='Bir yaprak yok'); self.assertEqual((self.bul('talep', t)['iade'], self.bul('talep', t)['iadeDr']), (g(), 'Eksik'))
        self.assertEqual(self.bul('talep', t)['konum'], f"Deneme deposu ay › Oda 1 › Raf R-01 › Sandık AS-001 › Koli K-001 › Paket {p}")
        h = self.al(self.istemci('ay'), '/arsiv/hareket?kayit=' + p)['satirlar']; self.assertIn('Bir yaprak yok', h[0]['o']); self.assertGreaterEqual(len(h), 6)

    def test_ust_amirin_talebi_ve_ret(self):
        self.arsivle(); T_ = dict(belge_turu=self.tur['Gider Makbuzu'], nusha='Koçan seti', neden='x', iade_plan=g())
        t = self.is_('tem', 'talep_ac', sahip='Temsilci', belge='A1', **T_)['yeni'][0]; self.assertEqual(self.bul('talep', t)['on'], 2); self.hata('geçersiz', 'tem', 'talep_ac', sahip='Birim Sorumlusu', belge='A2', **T_)
        t = self.is_('sor', 'talep_ac', sahip='Birim Sorumlusu', belge='A2', **T_)['yeni'][0]; self.hata('zorunlu', 'ay', 'talep_ret', no=t, asama=0, neden=' '); self.is_('ay', 'talep_ret', no=t, asama=0, neden='Kopyası var'); self.is_('ay', 'talep_onay', 403, kayitlar=[{'no': t, 'asama': 0}])
        self.assertTrue(any(x['t'] == 'Talep reddedildi: ' + t for x in self.oku('sor')['kutu'])); t = self.is_('sor', 'talep_ac', sahip='Birim Sorumlusu', belge='A2', **T_)['yeni'][0]; self.is_('sor', 'talep_cek', no=t, neden=''); self.assertTrue(self.bul('talep', t)['geri'])

    def test_kocan_sayimi_ve_eksik_kurali(self):
        s = self.aktar(); self.hata('Sayılmamış', 'ay', 'paketle', seri=s['id'], ilk=1, son=500, mod='yeni'); self.hata('fazla', 'ay', 'paketle', seri=s['id'], ilk=1, son=500, mod='yeni', yapraklar=[51] + [50] * 9)
        self.hata('Açıklama', 'ay', 'paketle', seri=s['id'], ilk=1, son=500, mod='yeni', yapraklar=[47] + [50] * 9); self.is_('den', 'kural', 403, kural='eksik', eski='ack', deger='yok'); self.is_('ay', 'kural', 403, kural='eksik', eski='ack', deger='yok')
        p = self.paketle(s, 500, yk=[47] + [50] * 9, neden='İptal tutanağı')['yeni'][0]; self.assertEqual((self.bul('paket', p)['eksikNe'], self.bul('paket', p)['yk'][0]), ('3 yaprak eksik: İptal tutanağı', 47))

    def test_acik_paket_devir_ve_cift_nusha(self):
        tur = 'Ayni Yardım Teslim Belgesi'; s = self.aktar(tur=tur, on_ek='T', son='200'); self.assertEqual(s['durum'], 'Birikiyor'); self.hata('doldurmuyor', 'ay', 'paketle', seri=s['id'], ilk=1, son=200, mod='yeni')
        ids = self.paketle(s, 200, mod='acik')['yeni']; self.assertEqual(ids, ['P-0001', 'P-0002']); s = self.aktar(tur=tur, on_ek='T', ilk='201', son='900'); self.paketle(s, 900, mod='ekle', kod=409); self.assertEqual(self.paketle(s, 500, mod='ekle')['yeni'], ids)
        x = self.bul('paket', 'P-0002'); self.assertEqual((x['nusha'], x['son'], x['yarim']), ('Suret', 500, False)); self.assertEqual([(r['ilk'], r['son'], r['durum']) for r in self.oku()['gelen']], [(501, 900, 'Birikiyor')])
        self.is_('ay', 'iptal', kayit_turu='paket', no='P-0001', neden='Yanlış'); o = self.oku(); self.assertEqual((o['paket'], [(r['ilk'], r['son']) for r in o['gelen']]), ([], [(501, 900), (1, 500)])); self.assertEqual(self.paketle(o['gelen'][1], 500)['yeni'], ['P-0003', 'P-0004'])

    def test_yil_ayrimi(self):
        y = today().year; tur = 'Ayni Bağış Alındı Belgesi'; self.is_('ay', 'tur', id=self.tur[tur], alan='yil_ayri', deger=True); s = self.aktar(tur=tur, on_ek='B', son='100', tarih=f'15.03.{y - 1}'); self.assertEqual(s['durum'], 'Paketlenebilir')
        ids = self.paketle(s, 100)['yeni']; self.assertFalse(self.bul('paket', ids[0])['yarim']); s = self.aktar(tur=tur, on_ek='B', ilk='101', son='150'); self.paketle(s, 150, mod='ekle', kod=409); self.assertEqual(self.bul('paket', ids[0])['yb'], [{'y': y - 1, 'son': 100}])
        self.is_('ay', 'tur', id=self.tur['Banka dekontu'], alan='yil_ayri', deger=True)
        self.hata('yıllar ayrılıyor', 'ay', 'mpaket', belge_turu=self.tur['Banka dekontu'], ilk_tarih=f'{y - 2}-12-01', son_tarih=f'{y - 1}-01-31', adet=5, aciklama='')

    def test_elle_paket_klasor_ve_cakisma(self):
        kl = self.oku()['klasorler'][0]['id']; D = dict(belge_turu=self.tur['Banka dekontu'], ilk_tarih='2026-01-02', son_tarih='2026-03-31', aciklama='Banka'); self.hata('kapasite girilmemiş', 'ay', 'mpaket', klasor=kl, adet=10, **D); self.is_('ay', 'klasor', id=kl, ad='Klasör', kapasite=300)
        self.hata('kapasitesi aşıldı', 'ay', 'mpaket', klasor=kl, adet=301, **D); self.assertEqual(self.is_('ay', 'mpaket', klasor=kl, adet=300, **D)['yeni'], ['KL-0001']); self.assertEqual(self.is_('ay', 'mpaket', adet=500, **D)['yeni'], ['P-0001']); self.hata('Paket adedi aşıldı', 'ay', 'mpaket', adet=501, **D)
        S = dict(D, belge_turu=self.tur['Satın alma dokümanı']); self.hata('zorunlu', 'ay', 'mpaket', adet=10, **S); self.is_('ay', 'mpaket', adet=10, on_ek='s', ilk=1, son=10, **S); self.hata('çakışıyor', 'ay', 'mpaket', 409, adet=5, on_ek='S', ilk=10, son=14, **S)

    def test_koli_sandik_raf_kurallari(self):
        a = self.paketle(self.aktar(), 500, yk=[50] * 10)['yeni'][0]; b = self.is_('ay', 'mpaket', belge_turu=self.tur['Banka dekontu'], ilk_tarih='2026-01-02', son_tarih='2026-03-31', adet=5, aciklama='')['yeni'][0]; k = self.is_('ay', 'koli', belge_turu=self.tur['Gider Makbuzu'])['yeni'][0]
        self.hata('koli Gider Makbuzu için', 'ay', 'yerlestir', hedef_tur='koli', hedef=k, kodlar=[a, b]); self.assertIsNone(self.bul('paket', a)['koli']); self.hata('paket yok', 'ay', 'yerlestir', hedef_tur='koli', hedef=k, kodlar=[])
        s = self.is_('ay', 'sandik', numara=7)['yeni'][0]; self.assertEqual(s, 'AS-007'); self.hata('zaten', 'ay', 'sandik', 409, numara=7); self.hata('tamamlanmamış', 'ay', 'yerlestir', hedef_tur='sandik', hedef=s, kodlar=[k])
        self.is_('ay', 'yerlestir', hedef_tur='koli', hedef=k, kodlar=[a]); self.hata('koli tamamlanmalı', 'ay', 'onaya', 409, kayitlar=[a]); self.hata('tamamlanmış', 'ay', 'iptal', 409, kayit_turu='paket', no=a, neden='x'); self.is_('ay', 'yerlestir', hedef_tur='sandik', hedef=s, kodlar=[k]); self.hata('boş değil', 'ay', 'iptal', 409, kayit_turu='koli', no=k, neden='x')
        self.is_('ay', 'onaya', kayitlar=[a]); self.hata('onay sırasında', 'ay', 'koli_ac', 409, no=k, neden='x'); self.is_('ay', 'onay_cek', no=a, neden='Yanlış koli'); self.is_('ay', 'koli_ac', no=k, neden='x'); self.is_('ay', 'paket_cikar', no=a, neden=''); self.is_('ay', 'yerlestir', hedef_tur='koli', hedef=k, kodlar=[a], tamamla=False); self.assertEqual(self.bul('koli', k)['durum'], 'Açık')
        self.hata('başka bir birime', 'ay2', 'paket_cikar', 403, no=a, neden=''); self.assertEqual(self.oku('ay2')['paket'], []); self.assertEqual(len(self.oku('den')['paket']), 2); self.is_('den', 'paket_cikar', 403, no=a, neden='')
        r = self.raf(); self.is_('ay', 'raf', eski=r, no='A1/03', ad='Orta'); self.hata('başka bir kayıtta', 'ay', 'raf', 409, eski='A1/03', no='P-0001', ad=''); self.is_('ay', 'yerlestir', hedef_tur='raf', hedef='A1/03', kodlar=[s]); self.hata('kod değişmez', 'ay', 'raf', 409, eski='A1/03', no='A1/04', ad='')
        no = self.is_('ay', 'sayim', raf='A1/03', beklenen=1, okunan=['AS-099'])['yeni'][0]; self.assertEqual((self.bul('sayim', no)['eksik'], self.bul('sayim', no)['fazla']), ([s], ['AS-099'])); r2 = self.raf(); self.is_('ay', 'sayim_tasi', sandik=s, raf=r2); self.assertEqual(self.bul('sandik', s)['raf'], r2)

    def test_geri_gonderme_kurali(self):
        s = self.aktar('say', birim='Deneme Şubesi'); p = self.paketle(s, 500, 'say', yk=[50] * 10)['yeni'][0]; self.depola([p], 'Gider Makbuzu', 'say'); self.is_('say', 'onaya', kayitlar=[p]); self.is_('smd', 'onay', 403, kayitlar=[{'no': p, 'asama': 1}]); self.is_('sid', 'onay', kayitlar=[{'no': p, 'asama': 1}]); self.is_('sbs', 'geri', no=p, asama=2, neden='Koli numarası yanlış')
        x = self.bul('paket', p, 'say'); self.assertEqual((x['on'], x['red']['don']), (0, 1)); self.is_('say', 'onaya', kayitlar=[p]); self.assertEqual(self.bul('paket', p, 'say')['on'], 1)
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.arsiv_ayar VALUES('kural','{\"geri\":\"kal\"}','test') ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger"); c.execute('UPDATE aidexa_people.arsiv_rol SET rol=NULL WHERE kisi=%s', (self.k['sid'],))
        self.is_('smd', 'onay', kayitlar=[{'no': p, 'asama': 1}]); self.is_('sbs', 'geri', no=p, asama=2, neden='x'); self.is_('say', 'onaya', kayitlar=[p]); x = self.bul('paket', p, 'say'); self.assertEqual((x['on'], x['im'][0]['k']), (2, 'Şube Müdürü · smd Deneme')); self.is_('sbs', 'onay', kayitlar=[{'no': p, 'asama': 2}])

    def test_vekil_onay_verir(self):
        s = self.aktar(); p = self.paketle(s, 500, yk=[50] * 10)['yeni'][0]; self.depola([p], 'Gider Makbuzu'); self.is_('ay', 'onaya', kayitlar=[p]); self.is_('bos', 'onay', 403, kayitlar=[{'no': p, 'asama': 1}]); self.assertNotIn('paket', self.oku('bos'))
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends) VALUES(%s,%s,%s,'assignment',%s,%s)", (uuid4(), self.k['tem'], self.k['bos'], g(), g(3)))
        o = self.oku('bos'); self.assertEqual((o['ben']['odunc'], o['ben']['rol'], len(o['paket'])), (True, 'temsilci', 1)); self.assertEqual(o['vekalet'][0]['vekilAd'], 'bos Deneme'); self.is_('bos', 'onay', kayitlar=[{'no': p, 'asama': 1}]); self.assertEqual(self.bul('paket', p)['im'][0]['k'], 'bos Deneme · Temsilci vekili (asıl: tem Deneme)')

    def test_imha(self):
        y = today().year; p = self.arsivle(tarih=f'10.05.{y - 7}'); self.hata('dolmamış', 'ay', 'imha_ac', 409, kayitlar=[p]); self.is_('ay', 'tur', id=self.tur['Gider Makbuzu'], alan='saklama', deger=5)
        T_ = dict(belge_turu=self.tur['Gider Makbuzu'], nusha='Koçan seti', neden='x', iade_plan=g(), sahip='Birim Sorumlusu'); t = self.is_('sor', 'talep_ac', belge='A5', **T_)['yeni'][0]; self.hata('süren talep', 'ay', 'imha_ac', 409, kayitlar=[p]); self.is_('sor', 'talep_cek', no=t, neden='')
        i = self.is_('ay', 'imha_ac', kayitlar=[p])['yeni'][0]; self.assertEqual(i, 'İM-001'); self.hata('imha listesinde', 'sor', 'talep_ac', 409, belge='A5', **T_); self.hata('hazır değil', 'ay', 'imha_bitir', 409, no=i, tarih=g(), yontem='Kıyım', taniklar='a, b'); self.is_('ay', 'imha_onay', 403, no=i, asama=1); self.is_('tem', 'imha_geri', no=i, asama=1, neden='Bekleyin')
        i = self.is_('ay', 'imha_ac', kayitlar=[p])['yeni'][0]; self.is_('tem', 'imha_onay', no=i, asama=1); self.is_('ay', 'imha_bitir', no=i, tarih=g(), yontem='Kıyım', taniklar='a, b'); o = self.oku(); self.assertEqual((o['paket'][0]['gone'], o['imha'][0]['yer'][p][:12]), (True, 'Deneme depos')); self.hata('imha edildi', 'sor', 'talep_ac', belge='A5', **T_)
        self.assertEqual(self.istemci('ay').post(self.e.P + '/arsiv/denetle', json={'satirlar': [self.satir()]}, headers=self.e.H).get_json(), {'hatalar': ['Numara aralığı zaten kayıtlı']})

    def test_excel_denetimi(self):
        L = [self.satir(), self.satir(ilk='400', son='600'), self.satir(tur='Yok', on_ek='B'), self.satir(birim='Örnek Temsilciliği', on_ek='C'), self.satir(ilk='9', son='8', on_ek='D'), self.satir(tarih=tr(1), on_ek='E'), self.satir(tarih='31.02.2026', on_ek='F'), self.satir(ilk='', on_ek='G'), self.satir(tur='Banka dekontu', on_ek='H'), self.satir(on_ek='1'), self.satir(tur='ayni bağış alındı belgesi', on_ek='')]
        r = self.istemci('ay').post(self.e.P + '/arsiv/denetle', json={'satirlar': L}, headers=self.e.H).get_json()['hatalar']; self.assertEqual([h[:22] for h in r], ['', 'Numara aralığı dosyada', 'Belge türü tanımlarda ', 'Başka birime ait', 'Son numara ilk numarad', 'Tarih bugünden sonra o', 'Tarih gün.ay.yıl olmal', 'Boş bırakılamaz: İlk n', 'Bu tür seri-sıra numar', 'Seri ön eki yalnız har', ''])
        self.hata('denetim sonucu değişti', 'ay', 'aktar', 409, satirlar=L); self.assertEqual(self.is_('ay', 'aktar', satirlar=L, hatali=9)['mesaj'], '2 satır aktarıldı, 9 hatalı satır aktarılmadı'); self.assertEqual(self.oku()['aktarim'][0]['n'], 2)

    def test_ayni_istek_ve_ayni_an(self):
        i = str(uuid4()); D = dict(belge_turu=self.tur['Gider Makbuzu'], islem=i); self.assertEqual(self.is_('ay', 'koli', **D)['yeni'], self.is_('ay', 'koli', **D)['yeni']); self.assertEqual(len(self.oku()['koli']), 1); self.is_('ay', 'sandik', 409, adet=1, islem=i)
        s = self.aktar(); kod = []; L = []
        for _ in range(3): self.c.clear(); L.append(self.istemci('ay'))
        def dene(c): kod.append(c.post(self.e.P + '/arsiv/islem', json={'islem': str(uuid4()), 'tur': 'paketle', 'seri': s['id'], 'ilk': 1, 'son': 500, 'mod': 'yeni', 'yapraklar': [50] * 10}, headers=self.e.H).status_code)
        t = [threading.Thread(target=dene, args=(c,)) for c in L]; [x.start() for x in t]; [x.join() for x in t]; self.assertEqual(sorted(kod), [200, 404, 404]); self.assertEqual(len(self.oku()['paket']), 1)

    def test_rol_ayar_ve_yetki(self):
        ad = lambda tur, kod=200, /, **d: self._admin(tur, kod, **d)
        self.is_('ay', 'rol', 403, kisi=self.k['bos'], rol='temsilci'); self.assertIn('zaten tem', ad('rol', 409, kisi=self.k['bos'], rol='temsilci')['error']); ad('rol', kisi=self.k['tem'], rol=None); ad('rol', kisi=self.k['bos'], rol='temsilci'); self.assertEqual(self.oku('bos')['ben']['rol'], 'temsilci'); self.assertIn('içindir', ad('rol', 400, kisi=self.k['bos'], rol='subemud')['error'])
        self.assertIn('kaldırıldı', ad('rol', kisi=self.k['bos'], rol='temsilci', birim=self.u['s1'])['mesaj']); ad('kural', kural='koli', eski='yok', deger='hep', neden='Deneme'); self.assertEqual(ad('kural', 409, kural='koli', eski='yok', deger='onay')['error'][:5], 'Kayıt')
        ad('numara', 409, kayit_turu='koli', deger=dict(pre='KL', sep='-', yil=False, birim=False, hane=3, bas=1)); ad('numara', kayit_turu='koli', deger=dict(pre='KO', sep='/', yil=True, birim=True, hane=4, bas=20)); self.assertEqual(self.is_('ay', 'koli', belge_turu=self.tur['Gider Makbuzu'])['yeni'], [f'KO/{today().year}/A1{self.x}/0020'])
        ad('bildirim', 400, olay='talep_ret', acik=False); ad('bildirim', olay='teslim', acik=False); ad('donem', ad='sandik', deger=5); ad('yetki', 400, degisen={'den': {}, 'denetmen': {'koli': 'İ'}}); ad('yetki', degisen={'birimsor': {'talep': '-', 'ytalep': '-', 'a-talep': '-'}}); self.is_('sor', 'talep_ac', 403); self.is_('ay', 'yetki', 403, degisen={'birimsor': {'talep': 'İ'}})
        ad('etiket', etiket_turu='koli', tasarim=dict(w=100, h=60, el=[dict(k='kod', x=1, y=2, fs=10, b=1, show=True)])); ad('etiket', 400, etiket_turu='koli', tasarim=dict(w=1, h=60, el=[])); ad('form', form='koli', tasarim=dict(kagit='A4', yon='Dikey', el=[dict(k='gorsel', src='data:image/png;base64,AAAA')])); ad('form', 400, form='koli', tasarim=dict(kagit='A4', el=[dict(src='data:text/html;base64,AAAA')]))
        o = self.oku(); self.assertEqual((o['donem']['sandik'], o['bildirimAyar']['teslim'], o['formSurum'][0]['no'], o['kuralGecmis'][0]['n']), (5, False, 1, 'Deneme')); self.assertEqual(self.al(self.istemci('ay'), '/arsiv/form/koli/1')['tasarim']['yon'], 'Dikey'); self.al(self.istemci('ay'), '/arsiv/form/koli/9', 404)
        self.is_('ay', 'tur_ekle', ad='Deneme türü', mudurluk='Mali ve Finans', nusha='Tek nüsha', kaynak='Manuel', seri=False, paket=100, olcu='sayfa', koli=5, yil_ayri=False); self.hata('zaten tanımlı', 'ay', 'tur_ekle', 409, ad='DENEME TÜRÜ', mudurluk='x', nusha='Tek nüsha', kaynak='Manuel', seri=False, paket=1, olcu='sayfa', koli=1, yil_ayri=False)
        self.is_('ay', 'eski', yil=2015, belge_turu=self.tur['Gider Makbuzu'], adet=1200); self.assertEqual(self.oku()['eski'][0]['adet'], 1200)

    def _admin(self, tur, kod=200, /, **d):
        r = self.istemci('ben', ('portal-access', 'portal-admin', 'access-corporate-archive')).post(self.e.P + '/arsiv/islem', json={'islem': str(uuid4()), 'tur': tur, **d}, headers=self.e.H); self.assertEqual(r.status_code, kod, (tur, r.get_data(as_text=True)[:300])); return r.get_json()

    def test_portal_yetkisi_ve_kapali_modul(self):
        self.al(self.istemci('ay', ('portal-access',)), '/arsiv', 403); self.al(self.istemci('ay', acik=''), '/arsiv', 404); self.assertEqual(self.istemci('ay').post(self.e.P + '/arsiv/islem', json={'islem': str(uuid4()), 'tur': 'koli'}, headers={'Origin': 'https://kotu.example'}).status_code, 403); self.hata('tanınmıyor', 'ay', '_satir'); self.hata('tanınmıyor', 'ay', 'yok')
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")
        ekran = next(u for u in T.ekran_listesi(T.KATALOG) if u['key'].startswith('app/corporate-archive/'))['key']; self.rolver('ay', 's', screens={ekran: 1}); self.c.clear(); self.assertEqual(self.oku('ay')['neden'], kapi.SALT); self.is_('ay', 'koli', 403, belge_turu=self.tur['Gider Makbuzu'])
        with self.kok() as c: c.execute('DELETE FROM aidexa_people.duty_assignment WHERE subject=%s', (self.k['ay'],))

    def test_hatirlatma_gunde_bir_kez(self):
        self.arsivle(); t = self.is_('tem', 'talep_ac', sahip='Temsilci', belge='A1', belge_turu=self.tur['Gider Makbuzu'], nusha='Koçan seti', neden='x', iade_plan=g(2))['yeni'][0]; self.is_('ay', 'talep_teslim', no=t, alan='Birim Sorumlusu')
        with self.kok() as c: c.execute("DELETE FROM aidexa_people.arsiv_ayar WHERE anahtar='gunluk'")
        self.assertEqual(sum(x['t'].startswith('İade tarihi yaklaşıyor') for x in self.oku('sor')['kutu']), 1)
        with self.kok() as c: c.execute("DELETE FROM aidexa_people.arsiv_ayar WHERE anahtar='gunluk'"); c.execute('UPDATE aidexa_people.arsiv_talep SET iade_plan=%s', (g(-1),))
        self.oku(); self.assertEqual(sum(x['t'].startswith('İade gecikti') for x in self.oku()['kutu']), 1); i = self.oku('sor')['kutu'][0]['id']; self.is_('sor', 'okundu', bildirim=i); self.assertTrue(next(x for x in self.oku('sor')['kutu'] if x['id'] == i)['ok'])

    def test_ortak_bildirim_zili(self):
        """KAR-062: Arşiv bildirimleri ortak zilde kendi grubunda görünür; okundu ve okunmadı yapılır, onay bekleyen iş "acil"dir."""
        from aidexa_people.arsiv.aidexa import Bildirimler
        self.arsivle(); t = self.is_('sor', 'talep_ac', sahip='Birim Sorumlusu', belge='A1', belge_turu=self.tur['Gider Makbuzu'], nusha='Koçan seti', neden='x', iade_plan=g(2))['yeni'][0]
        b = Bildirimler(self.s); kim = next(k for k in self.k.values() if any(x['baslik'] == 'Talep onayı bekliyor: ' + t for x in b.liste(k)['satirlar'])); once = b.liste(kim)
        r = next(x for x in once['satirlar'] if x['baslik'] == 'Talep onayı bekliyor: ' + t); self.assertEqual((b.grup, b.ad, r['acil'], r['okundu'], r['adres']), ('arsiv', 'Arşiv Yönetimi', True, False, '/arsiv#talep=' + t))
        b.okundu(kim, r['anahtar'], True); self.assertEqual(b.liste(kim)['okunmamis'], once['okunmamis'] - 1); b.okundu(kim, r['anahtar'], False); self.assertEqual(b.liste(kim)['okunmamis'], once['okunmamis'])
        b.okundu(kim, None, True); self.assertEqual(b.liste(kim)['okunmamis'], 0); b.okundu('baskasi', r['anahtar'], False); self.assertEqual(b.liste(kim)['okunmamis'], 0)

    def test_calisma_rolu_izi_degistiremez(self):
        for q in ('UPDATE aidexa_people.arsiv_hareket SET kim=kim', 'DELETE FROM aidexa_people.arsiv_hareket', 'DELETE FROM aidexa_people.arsiv_paket'):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q)


if __name__ == '__main__': unittest.main()
