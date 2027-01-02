"""EXA-114: Belge Koçan'da talep, transfer, kullanım, iade ve klasör; gerçek uç ve gerçek PostgreSQL. Bütün kişiler ve kayıtlar uydurmadır."""
import unittest
from datetime import timedelta
from test_belge_stok_postgres import HAZIR, KISI, Ortak
from aidexa_people.belge_kocan import aidexa as bag, kurallar as K
from aidexa_people.domain import today

GM, AY = 'Gider Makbuzu', 'Ayni Bağış Alındı Belgesi'


class Kural(unittest.TestCase):
    def test_sira_disi(self):
        g = today(); L = lambda *a: [(i + 1, g + timedelta(days=x)) for i, x in enumerate(a)]
        self.assertEqual(K.sira_disi(L(0, 1, 2, 2)), {}); self.assertEqual(K.sira_disi([]), {}); self.assertEqual(K.sira_disi(L(0, 9, 1, 2)), {2: (g, g + timedelta(days=1))}); self.assertEqual(set(K.sira_disi(L(5, 6, 0, 7))), {3})
    def test_yaprak(self):
        k, t = {'seri': 'A', 'ilk': 100001, 'son': 100050, 'hane': 6}, {'bicim': 'Cilt'}
        for y in ('A100007', 'a 100007', '100007', 'A-100007'): self.assertEqual(K.yaprak(t, k, y), (100007, 'A100007'))
        for y in ('B100007', 'A100051', 'A', 'A10x'): self.assertRaises(ValueError, K.yaprak, t, k, y)


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class BelgeAkis(Ortak, unittest.TestCase):
    def kur(self):
        super().kur()
        for b in ((GM, 'mali', 'lalt', 's1', 's1a', 't1'), (AY, 'lalt', 's1a', 't1')): self.is_('adm', 'kullanan', id=self.tur[b[0]], birimler=[self.u[x] for x in b[1:]])
        self.giris('mby', self.satir(son='100500')); self.giris('lby', self.satir(AY, '', '1', '2000'))
    def ver(self, kisi, rol, birim): self.is_('adm', 'rol_ver', kisi=self.k[kisi], verilen=rol, birim=self.u[birim])
    def talep(self, kim, alan, *kalem, nereden=None, kod=200, **k): return self.is_(kim, 'talep', kod, alan=self.u[alan], nereden=nereden and self.u[nereden], gerekce='', kalemler=[{'belge': self.tur[a], 'miktar': n} for a, n in kalem], **k)
    def bul(self, kim, liste, **k): return next((x for x in self.oku(kim)[liste] if all(x[a] == v for a, v in k.items())), None)
    def onayla(self, kim, no, *miktar): t = self.bul(kim, 'talepler', no=no); self.assertTrue(t['onay'], (kim, t['adimlar'])); self.is_(kim, 'talep_onay', id=t['id'], kalemler={str(x[0]): (miktar[i] if miktar else x[3] if x[3] is not None else x[2]) for i, x in enumerate(t['kalemler'])})
    def depoda(self, kim, tur, depo, n): d = self.oku(kim); p = next(x['id'] for x in d['depolar'] if x['birim'] == self.u[depo]); return [r[13] for r in sorted(d['kocan'], key=lambda r: (r[1], r[2])) if r[0] == self.tur[tur] and r[5] == p and r[6] == 'Stokta' and not r[14]][:n]
    def sevk(self, kim, no, tur, depo, n, **k): t = self.bul(kim, 'talepler', no=no); self.assertTrue(t['hazirla'], t); return self.is_(kim, 'transfer', talep=t['id'], kocanlar=self.depoda(kim, tur, depo, n), **k)['yeni'][0]
    def teslim(self, kim, no, atla=0): t = self.bul(kim, 'transferler', no=no); self.assertTrue(t['say'], t); return self.is_(kim, 'transfer_say', id=t['id'], gelen=[x[0] for x in t['kocan']][atla:], eksik='kayıp' if atla else '')
    def say(self, kim, liste): return [x['baslik'] for x in bag.Bildirimler(self.s).liste(self.k[kim])['satirlar'] if liste in x['baslik']]
    def subeye(self, n=2):
        """Şube Genel Merkez'den n koçan alır ve deposuna koyar; birini alt birim personeline verir."""
        no = self.talep('sby', 's1', (GM, n))['yeni'][0]; self.onayla('sbm', no); self.onayla('mby', no); self.onayla('mmd', no); tr = self.sevk('mby', no, GM, 'mali', n)
        self.is_('mmd', 'transfer_onay', id=self.bul('mmd', 'transferler', no=tr)['id']); self.teslim('sby', tr); self.is_('sbm', 'teslim_onay', id=self.bul('sbm', 'transferler', no=tr)['id']); return no, tr
    def zimmetle(self, kim='sby', alan='s1a', kisi='sal', depo='s1', yonetici='sbm', nereden='s1', tur=GM):
        no = self.talep(kisi, alan, (tur, 1), nereden=nereden)['yeni'][0]; self.onayla(kim, no); self.onayla(yonetici, no); tr = self.sevk(kim, no, tur, depo, 1, kisi=self.k[kisi]); self.teslim(kisi, tr); return next(r for r in self.oku(kisi)['kocan'] if r[18])

    def test_gm_talep_onay_ve_ic_transfer(self):
        self.kur(); self.ver('bos', 'gm.mud', 'loj'); no, = self.talep('lal', 'lalt', (AY, 2))['yeni']; self.assertEqual(no[0], 'R'); t = self.bul('lal', 'talepler', no=no); self.assertEqual([a['ad'] for a in t['adimlar']], ['Belge Yöneticisi', 'İlgili müdürlük müdürü'])
        self.assertIsNone(self.bul('mby', 'talepler', no=no)); self.assertEqual(self.say('lby', 'Talep onay'), ['Talep onayınızı bekliyor']); self.hata('sırası sizde değil', 'bos', 'talep_onay', 403, id=t['id'], kalemler={}); self.onayla('lby', no, 3); self.onayla('bos', no)
        t = self.bul('lby', 'talepler', no=no); self.assertEqual((t['durum'], t['kalemler'][0][2:]), ('onayli', [2, 3, 3])); self.hata('en çok 3', 'lby', 'transfer', talep=t['id'], kocanlar=self.depoda('lby', AY, 'loj', 4), kisi=self.k['lal'])
        self.hata('rolü verilmemiş', 'lby', 'transfer', talep=t['id'], kocanlar=self.depoda('lby', AY, 'loj', 1), kisi=self.k['mby']); tr = self.sevk('lby', no, AY, 'loj', 2, kisi=self.k['lal']); self.assertEqual(self.bul('lby', 'talepler', no=no)['durum'], 'kismen')
        self.assertEqual(len(self.depoda('lby', AY, 'loj', 9)), 2); r = self.teslim('lal', tr); self.assertEqual(r['yeni'][0][0], 'Z'); K_ = [x for x in self.oku('lal')['kocan'] if x[18]]; self.assertEqual([(x[6], x[19]) for x in K_], [('Aktif', True)] * 2)
        i = self.bul('lby', 'talepler', no=no)['id']; self.hata('sebebi zorunlu', 'lby', 'talep_kapat', id=i, sebep=''); self.is_('lby', 'talep_kapat', id=i, sebep='ihtiyaç kalmadı'); self.assertEqual(self.bul('lal', 'talepler', no=no)['durum'], 'kapali')

    def test_baska_mudurlugun_belgesi_ve_talep_kurallari(self):
        self.kur(); self.hata('rolü kimseye verilmemiş', 'lal', 'talep', alan=self.u['lalt'], nereden=None, gerekce='', kalemler=[{'belge': self.tur[GM], 'miktar': 1}]); self.ver('bos', 'gm.mud', 'loj')
        y = self.talep('lal', 'lalt', (GM, 1), (AY, 1))['yeni']; self.assertEqual(len(y), 2); self.assertEqual([a['ad'] for a in self.bul('lal', 'talepler', no=y[0])['adimlar']], ['İlgili müdürlük müdürü', 'Belge Yöneticisi', 'İlgili müdürlük müdürü']); self.onayla('bos', y[0]); self.onayla('mby', y[0])
        t = self.bul('mmd', 'talepler', no=y[0]); self.hata('sebebi zorunlu', 'mmd', 'talep_red', id=t['id']); self.is_('mmd', 'talep_red', id=t['id'], sebep='yok'); self.assertEqual(self.bul('lal', 'talepler', no=y[0])['sebep'], 'yok'); self.assertEqual(self.say('lal', 'reddedildi'), ['Talebiniz reddedildi'])
        self.is_('lal', 'talep_geri', id=self.bul('lal', 'talepler', no=y[1])['id']); self.talep('lal', 'mali', (GM, 1), kod=403); self.talep('lal', 'lalt', (GM, 0), kod=400); self.talep('lal', 'lalt', (AY, 1), (AY, 2), kod=400); self.talep('lal', 'lalt', ('Gider Pusulası', 1), kod=400); self.talep('mmd', 'mali', (GM, 1), kod=403)
        d, = self.talep('lal', 'lalt', (AY, 1), taslak=True)['yeni']; self.assertIsNone(self.bul('lby', 'talepler', no=d)); i = self.bul('lal', 'talepler', no=d)['id']; self.is_('lby', 'talep_gonder', 404, id=i); self.is_('lal', 'talep_gonder', id=i); self.is_('lal', 'talep_sil', 409, id=i)

    def test_sube_dis_transfer_kismi_kabul(self):
        self.kur(); self.talep('sal', 's1a', (GM, 1), kod=403); no, = self.talep('sby', 's1', (GM, 3))['yeni']; self.assertEqual([a['ad'] for a in self.bul('sby', 'talepler', no=no)['adimlar']], ['Şube birim müdürü', 'Belge Yöneticisi', 'İlgili müdürlük müdürü'])
        for k in ('sbm', 'mby', 'mmd'): self.onayla(k, no)
        tr = self.sevk('mby', no, GM, 'mali', 3); i = self.bul('mmd', 'transferler', no=tr)['id']; self.hata('sırası sizde değil', 'mby', 'transfer_onay', 403, id=i); self.is_('sby', 'transfer_say', 409, id=i, gelen=[]); self.is_('mmd', 'transfer_onay', id=i); self.assertEqual(self.say('sby', 'Teslim'), ['Teslim almanız gereken belgeler var'])
        self.hata('açıklama zorunlu', 'sby', 'transfer_say', id=i, gelen=[]); self.teslim('sby', tr, 1); self.is_('sbm', 'teslim_red', id=i, sebep='yeniden say'); self.teslim('sby', tr, 1); self.is_('sbm', 'teslim_onay', id=i); self.assertEqual(self.bul('sby', 'talepler', no=no)['durum'], 'kabul'); self.assertEqual((len(self.depoda('sby', GM, 's1', 9)), len(self.depoda('mby', GM, 'mali', 99))), (2, 8))
        tr2 = self.sevk('mby', no, GM, 'mali', 1); self.is_('mmd', 'transfer_red', id=self.bul('mmd', 'transferler', no=tr2)['id'], sebep='yanlış'); self.assertEqual(self.bul('sby', 'talepler', no=no)['durum'], 'kabul'); tr3 = self.sevk('mby', no, GM, 'mali', 1); i = self.bul('mmd', 'transferler', no=tr3)['id']; self.is_('mmd', 'transfer_onay', id=i); self.teslim('sby', tr3); self.is_('sbm', 'teslim_onay', id=i); self.assertEqual(self.bul('sby', 'talepler', no=no)['durum'], 'tamam')

    def test_talepsiz_ve_subeden_temsilcilige(self):
        self.kur(); d = self.oku('mby'); p = next(x['id'] for x in d['depolar'] if x['birim'] == self.u['mali']); g = dict(depo=p, alan=self.u['t1'], kocanlar=self.depoda('mby', GM, 'mali', 2)); self.hata('sebebi zorunlu', 'mby', 'transfer', **g); y, = self.is_('mby', 'transfer', sebep='açılış', **g)['yeni']; i = self.bul('mmd', 'transferler', no=y)['id']; self.is_('mmd', 'transfer_onay', id=i); self.teslim('tbs', y); self.is_('ttm', 'teslim_onay', id=i)
        self.subeye(); no, = self.talep('tbs', 't1', (GM, 1), nereden='s1')['yeni']; self.onayla('ttm', no); self.onayla('sby', no); self.onayla('sbm', no); tr = self.sevk('sby', no, GM, 's1', 1); self.is_('sbm', 'transfer_onay', id=self.bul('sbm', 'transferler', no=tr)['id']); self.teslim('tbs', tr); self.is_('ttm', 'teslim_onay', id=self.bul('ttm', 'transferler', no=tr)['id']); self.assertEqual(len(self.depoda('tbs', GM, 't1', 9)), 3)
        self.assertIsNone(self.bul('lby', 'transferler', no=tr)); self.assertIsNotNone(self.bul('den', 'transferler', no=tr)); self.is_('sby', 'transfer', 403, sebep='x', **{**g, 'kocanlar': [1]})

    def kayit(self, kim, k, ilk, son='', kayit='Kullanım', kod=200, tarih=None, **x): return self.is_(kim, 'kullanim', kod, kocan=k[13], ilk=ilk, son=son, kayit=kayit, tarih=(tarih or today()).isoformat(), aciklama='' if kayit == 'Kullanım' else 'bozuk', **x)
    def kayit_onayla(self, *kim):
        for k in kim: L = [r[0] for r in self.oku(k)['bekleyen'] if r[23]]; self.assertTrue(L, k); self.is_(k, 'kullanim_onay', ids=L)
    def donemde(self, kim): r = self.istemci(kim).get(f"{self.e.P}/belge-kocan/kullanim?bas={today() - timedelta(days=400)}&son={today()}"); self.assertEqual(r.status_code, 200); return r.get_json()['satirlar']

    def test_kullanim_celiski_iade(self):
        self.kur(); self.subeye(); k = self.zimmetle(); no = lambda n: K.numara(k[1], k[2] + n, k[4]); self.kayit('sal', k, no(0), no(9)); self.kayit('sal', k, no(5), kod=409); self.kayit('sal', k, 'B1', kod=400); self.kayit('mby', k, no(20), kod=404); self.is_('sal', 'kullanim', 400, kocan=k[13], ilk=no(11), kayit='Zayi', tarih=today().isoformat())
        self.assertEqual(self.donemde('sal'), []); self.hata('beklemiyor', 'sbm', 'kullanim_onay', 409, ids=[self.oku('sal')['bekleyen'][0][0]]); self.kayit_onayla('sby', 'sbm'); self.assertEqual(len(self.donemde('sal')), 10); z = next(r for r in self.oku('sal')['kocan'] if r[13] == k[13]); self.assertEqual((z[7], z[17]), (40, [10, 0, 0, 0]))
        self.kayit('sal', k, no(10).lower()); self.kayit('sal', k, no(11), no(48)); self.kayit('sal', k, no(49), kayit='İptal'); i = self.oku('sby')['bekleyen'][0][0]; self.is_('sby', 'kullanim_red', id=0, ids=[i], sebep='yanlış'); self.assertEqual(len(self.oku('sal')['reddedilen']), 1); n = self.oku('sal')['reddedilen'][0][2]; self.kayit('sal', k, K.numara(k[1], n, k[4]), kayit='İptal'); self.kayit_onayla('sby', 'sbm')
        z = next(r for r in self.oku('sal')['kocan'] if r[13] == k[13]); self.assertEqual((z[6], z[7]), ('Pasif', 0)); c = [x for x in self.oku('sal')['celiskiler']]; self.assertEqual([(x['tur'], x['yazilan'], x['dogru']) for x in c], [('yazım', no(10).lower(), no(10))]); self.assertIn('Çelişki raporu almalısınız', self.say('sal', 'Çelişki')); self.is_('mby', 'celiski_duzelt', 404, id=c[0]['id']); self.is_('sal', 'celiski_duzelt', id=c[0]['id']); self.assertEqual([x for x in self.oku('sal')['celiskiler'] if not x['duzeldi']], [])
        A = self.oku('sal')['iadeAday']; self.assertEqual((sum(x['c'] == 'yaprak' for x in A), sum(x['c'] == 'kocan' for x in A)), (50, 1)); g = {c: [x['i'] for x in A if x['c'] == c] for c in ('yaprak', 'kocan')}; y, = self.is_('sal', 'iade', **g)['yeni']; self.assertEqual(self.oku('sal')['iadeAday'], [])
        r = self.bul('sby', 'iadeler', no=y); self.assertTrue(r['say']); self.hata('açıklama zorunlu', 'sby', 'iade_say', id=r['id'], gelen=[]); z = self.is_('sby', 'iade_say', id=r['id'], gelen=[x[0] for x in r['kalemler']][2:], eksik='iki yaprak yok'); self.assertEqual(z['yeni'][0][:2], 'İZ'); self.assertEqual(len(self.oku('sal')['iadeAday']), 2)
        A = self.oku('sby')['iadeAday']; self.assertEqual(len(A), 49); self.assertEqual(sum(x['n'] for x in self.oku('mby')['donem']), 50); y, = self.is_('sby', 'iade', yaprak=[x['i'] for x in A if x['c'] == 'yaprak'], kocan=[x['i'] for x in A if x['c'] == 'kocan'])['yeni']; i = self.bul('sbm', 'iadeler', no=y)['id']; self.is_('mby', 'iade_say', 409, id=i, gelen=[])
        self.is_('sbm', 'iade_red', id=i, sebep='say'); self.is_('sby', 'iade_gonder', id=i); self.is_('sbm', 'iade_onay', id=i); r = self.bul('mby', 'iadeler', no=y); self.is_('mby', 'iade_say', id=i, gelen=[x[0] for x in r['kalemler']]); self.assertEqual(self.bul('sby', 'iadeler', no=y)['durum'], 'sayildi'); self.is_('mmd', 'iade_onay', id=i); self.assertEqual((self.bul('sby', 'iadeler', no=y)['durum'], sum(x['n'] for x in self.oku('mby')['donem'])), ('tamam', 2))

    def test_kullanim_gm_ve_excel(self):
        self.kur(); self.ver('bos', 'gm.mud', 'loj'); no, = self.talep('lal', 'lalt', (GM, 1))['yeni']; self.onayla('bos', no); self.onayla('mby', no); self.onayla('mmd', no); self.teslim('lal', self.sevk('mby', no, GM, 'mali', 1, kisi=self.k['lal'])); k = next(r for r in self.oku('lal')['kocan'] if r[18])
        s = lambda n, **x: {'belge': GM, 'no': K.numara(k[1], k[2] + n, k[4]), 'tarih': today().isoformat(), 'durum': 'Kullanıldı', 'aciklama': '', **x}; r = self.gonder('lal', '/denetle', {'ne': 'kullanim', 'satirlar': [s(0), s(0), s(60), s(1, durum='İptal edildi'), s(2, durum='?')]}).get_json()['hatalar']; self.assertEqual([bool(x) for x in r], [False, True, True, True, True])
        self.is_('lal', 'kullanim_aktar', 400, satirlar=[s(0), s(60)]); self.is_('lal', 'kullanim_aktar', satirlar=[s(0), s(1, durum='İptal edildi', aciklama='hatalı')]); self.kayit_onayla('lby', 'bos', 'mby', 'mmd'); self.assertEqual(sorted(x[3] for x in self.donemde('lal')), ['Kullanım', 'İptal']); self.assertEqual(self.donemde('sby'), [])

    def test_klasor_ve_ayarlar(self):
        self.kur(); self.subeye(); i, = self.is_('sby', 'sirtlik', birim=self.u['s1'], ad='Ayni Yardım Teslim Belgesi', kisa='')['yeni']; self.assertEqual(self.oku('sby')['sirtliklar'][0]['kisa'], 'AYTB'); self.is_('mby', 'sirtlik', 403, birim=self.u['s1'], ad='x', kisa=''); k = self.oku('sby')['kocan'][0]
        s = dict(sirtlik=i, belge=self.tur[GM], no=1, seri=k[1], ilk=100001, son=100050); self.is_('sby', 'klasor', satirlar=[s]); self.is_('sby', 'klasor', 409, satirlar=[{**s, 'no': 2, 'ilk': 100050, 'son': 100060}]); self.is_('sby', 'klasor', 400, satirlar=[{**s, 'ilk': 1, 'son': 3}]); self.is_('sby', 'klasor', 409, satirlar=[{**s, 'ilk': 100051, 'son': 100300}]); self.is_('sby', 'klasor', satirlar=[{**s, 'ilk': 100051, 'son': 100300}], sinir=True)
        a = self.oku('sby')['klasorler'][0]['aralik']; self.assertEqual(len(a), 2); self.is_('sby', 'klasor_sil', id=a[1][0]); k = self.zimmetle(); self.kayit('sal', k, 'A100001'); self.kayit_onayla('sby', 'sbm'); u = self.donemde('sby')[0]; self.is_('sby', 'dogrula', ids=[u[0]]); self.assertTrue(self.donemde('sby')[0][17]); self.is_('sal', 'dogrula', 403, ids=[u[0]])
        self.is_('adm', 'genel', degerler={'gecikme_saat': 48, 'bos_iade': True}); self.is_('adm', 'genel', 400, degerler={'gecikme_saat': 0}); self.assertEqual(self.oku('sby')['genel']['gecikme_saat'], 48); self.is_('mby', 'genel', 403, degerler={'bos_iade': True}); self.is_('adm', 'durumlar', satirlar=[{'ad': 'Yırtıldı', 'kayit': 'İptal'}]); self.is_('adm', 'durumlar', 409, satirlar=[{'ad': 'Kullanıldı', 'kayit': 'İptal'}])
        self.is_('adm', 'akis_ayar', akis='talep_dis', adimlar=['veren.by', 'veren.mud']); self.is_('adm', 'akis_ayar', 400, akis='teslim', adimlar=['alan.by']); no, = self.talep('sby', 's1', (GM, 1))['yeni']; self.assertEqual(len(self.bul('sby', 'talepler', no=no)['adimlar']), 2); self.is_('adm', 'bildirim_ayar', degerler={'talep': False}); self.assertFalse(self.oku()['bildirimAyar']['talep']['acik'])
        alan = lambda k_: dict(k=k_, x=10, y=10, w=50, h=8, b=10, kalin=False, italik=False, hiza='sol', gizli=False, metin=''); z = [alan(x) for x in ('no', 'tarih', 'yaprak', 'kocan', 'onay', 'eden', 'alan')]; self.is_('adm', 'form', form='zimmet', tasarim={'kagit': 'A4', 'yon': 'Dikey', 'alanlar': z}); self.hata('Zorunlu', 'adm', 'form', form='zimmet', tasarim={'kagit': 'A4', 'yon': 'Dikey', 'alanlar': z[1:]}); self.is_('adm', 'form', form='zimmet', tasarim=None); self.assertEqual([x['surum'] for x in self.oku('sal')['formlar']], [1, 2])
        import base64; png = base64.b64encode(b'\x89PNG\r\n\x1a\n' + b'0' * 20).decode(); self.is_('adm', 'logo', 400, veri='PHN2Zz4='); self.is_('adm', 'logo', veri=png); r = self.istemci('sal').get(self.e.P + '/belge-kocan/logo'); self.assertEqual((r.status_code, r.mimetype), (200, 'image/png')); self.assertEqual(self.gonder('sal', '/cikti', {'ad': 'Koçan listesi', 'bicim': 'PDF'}).status_code, 200)

    def test_gunluk_is_ve_giris_iptali(self):
        import os; from datetime import datetime; from unittest.mock import patch; from aidexa_people.belge_kocan.gunluk import zamanla; from aidexa_people.domain import TZ
        self.kur(); an = datetime.now(TZ).replace(hour=19); self.assertEqual(zamanla(self.s, an), {})
        self.subeye(); k = self.zimmetle(); self.kayit('sal', k, K.numara(k[1], k[2], k[4])); self.talep('sby', 's1', (GM, 1)); eski = today().replace(day=1) - timedelta(days=1)
        with self.kok() as c: c.execute("UPDATE aidexa_people.bky_kocan SET zimmet_tarih=%s WHERE id=%s", (eski - timedelta(days=5), k[13])); c.execute("UPDATE aidexa_people.bky_kullanim SET tarih=%s,at=at-interval '3 days'", (eski,)); c.execute("UPDATE aidexa_people.bky_talep SET son_at=son_at-interval '3 days'")
        with patch.dict(os.environ, {bag.ANAHTAR: '1'}):
            self.assertEqual(zamanla(self.s, an)['documentControlLate'], 2); self.assertEqual(len(self.say('sby', 'gecikti')), 1); self.assertEqual(len(self.say('sbm', 'gecikti')), 1); self.kayit_onayla('sby', 'sbm')
            with self.kok() as c: c.execute("UPDATE aidexa_people.bky_kullanim SET yazim='x'")
            self.assertEqual(zamanla(self.s, an)['documentControlConflicts'], 1); self.assertEqual(zamanla(self.s, an)['documentControlConflicts'], 0); self.assertIn('Çelişki raporu almalısınız', self.say('sal', 'Çelişki'))
            with patch('aidexa_people.belge_kocan.gunluk.today', lambda: today().replace(day=7)): zamanla(self.s, an.replace(day=7))
            self.assertIn('Dönemlik iade gecikti', self.say('sbm', 'iade'))
        g = self.oku('adm')['girisler']; self.assertEqual(len(g), 2); n = next(r[12] for r in self.oku('adm')['kocan'] if r[0] == self.tur[AY]); m = next(x for x in g if x != n); self.is_('lby', 'giris_iptal', 403, no=n, sebep='x'); self.hata('transfer edilmiş', 'adm', 'giris_iptal', 409, no=m, sebep='x'); self.hata('sebebi zorunlu', 'adm', 'giris_iptal', no=n, sebep='')
        self.is_('adm', 'giris_iptal', no=n, sebep='yanlış aralık'); d = self.oku('adm'); self.assertFalse([r for r in d['kocan'] if r[12] == n]); self.assertEqual(d['girisler'][n][6], 'yanlış aralık'); self.giris('lby', self.satir(AY, '', '1', '2000'))
