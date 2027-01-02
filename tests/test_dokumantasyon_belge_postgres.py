"""EXA-16: doküman, yükleme, virüs taraması, sürüm, kilit ve onay; gerçek uç ve gerçek PostgreSQL (tek kullanımlık veritabanı), clamd taklidiyle. Bütün kişiler ve kayıtlar uydurmadır."""
import base64, os, secrets, sys, tempfile, unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import uuid4

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_dokumantasyon_postgres as A  # noqa: E402
from dokumantasyon_clamd import VIRUS, Clamd  # noqa: E402
from aidexa_people.dokumantasyon import tarama  # noqa: E402
from aidexa_people.hassas import Kapali  # noqa: E402

g = A.g
PDF, DOCX, JPG = b'%PDF-1.4\ndeneme\n%%EOF', b'PK\x03\x04deneme', b'\xff\xd8\xff\xe0deneme'
ORTAK = ('kok', 'al', 'is_', 'hata', 'oku', 'sor', 'tip', 'talepli', 'izin')


class Kurulum:
    """test_dokumantasyon_postgres'in kişileri; üstüne dolap, yetkiler, onay tanımı, şifreleme anahtarı ve clamd taklidi."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); y = Path(d.name) / 'anahtar'; y.write_text(base64.b64encode(secrets.token_bytes(32)).decode() + '\n'); y.chmod(0o600)
        self.clamd = Clamd().__enter__(); self.addCleanup(self.clamd.__exit__)
        for x in (mock.patch.dict(os.environ, {'AIDEXA_HASSAS_ANAHTAR_DOSYASI': str(y), tarama.ANAHTAR: self.clamd.yer}),): x.start(); self.addCleanup(x.stop)
        A.DokumantasyonPostgres.setUp(self); self.addCleanup(A.DokumantasyonPostgres.tearDown, self)
        with self.kok() as c: self.anahtarlar = [r[0] for r in c.execute('DELETE FROM aidexa_people.hassas_anahtar RETURNING anahtar_no').fetchall()]
        self.addCleanup(self.anahtar_geri)
    def anahtar_geri(self):
        with self.kok() as c:
            c.execute('DELETE FROM aidexa_people.hassas_anahtar')
            for n in self.anahtarlar: c.execute('INSERT INTO aidexa_people.hassas_anahtar(anahtar_no) VALUES(%s)', (n,))
    def temizle(self):
        with self.kok() as c:
            for t in ('surum', 'dokuman', 'dosya'): c.execute('DELETE FROM aidexa_people.dokumantasyon_' + t)
            c.execute("UPDATE aidexa_people.dokumantasyon_tip SET onaylayanlar='{}',onay_tur='Sıralı',onay_gun=5"); c.execute("DELETE FROM aidexa_people.dokumantasyon_tip WHERE sira>160"); c.execute("UPDATE aidexa_people.dokumantasyon_tip SET kod='SOZ' WHERE ad='Sözleşme'")
        A.DokumantasyonPostgres.temizle(self)
    istemci = A.DokumantasyonPostgres.istemci

    def kur(self, yetki=None, onay=('sef',), tur='Sıralı'):
        """Lojistik Dolabı: Prosedür (kalite), Talimat (kalite), Sözleşme."""
        self.oda, self.dolap = A.DokumantasyonPostgres.kur(self, yetki or {'sef': 'tam', 'ipk': 'tam', 'gm': 'oku'}); self.T = {x['ad']: x for x in self.oku('dy')['yapi']['tipler']}
        x = self.oku('dy')['yapi']['dolaplar'][0]; self.is_('dy', 'dolap_degis', dolap=self.dolap, surum=x['surum'], ad=x['ad'], oda=self.oda, tipler=[self.T[t]['id'] for t in ('Prosedür', 'Talimat', 'Sözleşme')])
        for t in ('Prosedür', 'Sözleşme'): self.tanim(t, onay, tur)
        self.klasor = self.oku('sef')['dolaplar'][0]['klasorler'][0]['id']
    def tanim(self, ad, onay, tur='Sıralı', gun=5, **k):
        t = next(x for x in self.oku('dy')['yapi']['tipler'] if x['ad'] == ad); return self.is_('dy', 'tip', tip=t['id'], surum=t['surum'], kod=k.get('kod', t['kod']), kalite=k.get('kalite', t['kalite']), onay_tur=tur, onaylayanlar=[self.k[x] for x in onay], onay_gun=gun)
    def baslat(self, kim, ad, n, kod=200, ident=None):
        ident = ident or str(uuid4()); r = self.istemci(kim).post(self.e.P + '/dokumantasyon/dosya', json={'id': ident, 'ad': ad, 'boyut': n}, headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return ident, r.get_json()
    def parca(self, kim, ident, i, b, kod=200):
        r = self.istemci(kim).post(self.e.P + f'/dokumantasyon/dosya/{ident}/{i}', json={'icerik': base64.b64encode(b).decode()}, headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return r.get_json()
    def yukle(self, kim, ad='Belge.pdf', b=PDF):
        ident, j = self.baslat(kim, ad, len(b)); n = j['parcaBoyu']
        for i in range(j['parca']): son = self.parca(kim, ident, i, b[i * n:(i + 1) * n])
        self.assertEqual(son, {'hazir': True}); return ident
    def yeni(self, kim='sef', tip='Sözleşme', dosya='Belge.pdf', icerik=PDF, kod=200, **k):
        return self.is_(kim, 'dok_yeni', kod, dosya=k.pop('ident', None) or self.yukle(kim, dosya, icerik), **{'ad': 'Taşıma Sözleşmesi', 'dolap': self.dolap, 'klasor': self.klasor, 'tip': self.T[tip]['id'], 'sorumlu': self.k['sef'], 'firma': '', 'gecer': None, 'arsiv_no': '', 'hassas': False, 'ozel': False, **k})
    def dok(self, kim, no): return next((x for x in self.oku(kim)['dokumanlar'] if x['id'] == no), None)
    def ayrinti(self, kim, no): return self.al(self.istemci(kim), f'/dokumantasyon?dokuman={no}')['dokuman']
    def yap(self, kim, tur, no, kod=200, **d):
        x = self.sor('SELECT surum FROM aidexa_people.dokumantasyon_dokuman WHERE id=%s', no)[0][0]; return self.is_(kim, tur, kod, dokuman=no, **{'surum': x, **d})
    def olmaz(self, metin, kim, tur, no, kod=403, **d): self.assertIn(metin, self.yap(kim, tur, no, kod, **d)['error'])
    def ac(self, kim, surum, islem='gor', kod=200, **h):
        r = self.istemci(kim).get(self.e.P + f'/dokumantasyon/dosya/{surum}?islem={islem}', headers=h); self.assertEqual(r.status_code, kod, r.data[:200]); return r
    def yayinda(self, **k): no = self.yeni(**k)['dokuman']; self.yap('sef', 'dok_gonder', no); self.yap('gm', 'dok_onayla', no); return no
    def zil(self, kim): return [(r[0], r[1]) for r in self.sor('SELECT baslik,metin FROM aidexa_people.dokumantasyon_bildirim WHERE kisi=%s ORDER BY id', self.k[kim])]


@unittest.skipUnless(A.HAZIR, 'Dedicated PostgreSQL test database not configured')
class Belge(Kurulum, unittest.TestCase):
    for _ad in ORTAK: locals()[_ad] = getattr(A.DokumantasyonPostgres, _ad)
    del _ad

    # ---- yükleme ve tarama
    def test_parcali_yukleme_sifreli_saklanir_ve_taranir(self):
        self.kur(); b = b'%PDF-1.4\n' + secrets.token_bytes(1_500_000) + b'%%EOF'; f, j = self.baslat('sef', 'Büyük.pdf', len(b)); n = j['parcaBoyu']; self.assertEqual(j['parca'], 3)
        self.assertEqual(self.parca('sef', f, 0, b[:n]), {'hazir': False}); self.assertEqual(self.parca('sef', f, 0, b[:n]), {'hazir': False}); self.parca('sef', f, 2, b[2 * n:], 400); self.parca('sef', f, 1, b[n:n + 5], 400); self.parca('ipk', f, 1, b[n:2 * n], 404)
        self.parca('sef', f, 1, b[n:2 * n]); self.assertEqual(self.clamd.gelen, []); self.assertIn('bulunamadı', self.yeni(ident=f, kod=400)['error'])  # taranmamış dosya bağlanamaz
        self.assertEqual(self.parca('sef', f, 2, b[2 * n:]), {'hazir': True}); self.assertEqual(self.clamd.gelen, [b]); self.assertEqual(self.parca('sef', f, 2, b[2 * n:]), {'hazir': True}); self.assertEqual(len(self.clamd.gelen), 1)
        self.assertNotIn(b'%PDF', bytes(self.sor('SELECT veri FROM aidexa_people.dokumantasyon_dosya_parca WHERE dosya=%s AND sira=0', f)[0][0]))
        no = self.yeni(ident=f)['dokuman']; self.assertIn('bulunamadı', self.yeni(ident=f, kod=400)['error'])  # bir dosya bir kez bağlanır
        r = self.ac('sef', self.ayrinti('sef', no)['surumler'][0]['id']); self.assertEqual((r.data, r.mimetype), (b, 'application/pdf')); self.assertIn('sandbox', r.headers['Content-Security-Policy'])

    def test_viruslu_dosya_saklanmaz(self):
        self.kur(); b = b'%PDF-' + VIRUS; f, _ = self.baslat('sef', 'Kötü.pdf', len(b)); self.assertIn('virüs bulundu', self.parca('sef', f, 0, b, 400)['error'])
        self.assertEqual(self.sor('SELECT count(*) FROM aidexa_people.dokumantasyon_dosya'), [(0,)]); self.assertEqual(self.sor('SELECT count(*) FROM aidexa_people.dokumantasyon_dosya_parca'), [(0,)])
        self.assertTrue(any('virüs' in m for _, m in self.zil('dy'))); self.assertEqual(self.sor("SELECT count(*) FROM aidexa_people.dokumantasyon_hareket WHERE konu='dosya'"), [(1,)])

    def test_tarama_yoksa_ya_da_bozuksa_dosya_kabul_edilmez(self):
        self.kur(); f, _ = self.baslat('sef', 'A.pdf', len(PDF))
        for y in (b'', b'stream: INSTREAM size limit exceeded. ERROR\0', b'sacma\0'): self.clamd.yanit = y; self.parca('sef', f, 0, PDF, 503); self.assertEqual(self.sor('SELECT durum FROM aidexa_people.dokumantasyon_dosya'), [('yukleniyor',)])
        self.clamd.yanit = None; self.assertEqual(self.parca('sef', f, 0, PDF), {'hazir': True})  # aynı parça yeniden gelince tarama yinelenir
        with mock.patch.dict(os.environ, {tarama.ANAHTAR: ''}): self.assertIn('virüs taraması kurulu değil', self.baslat('sef', 'B.pdf', 5, 503)[1]['error']); self.assertFalse(self.oku('sef')['yukleme'])
        for yer in ('127.0.0.1:1', '/yok/soket', 'bozuk'): self.assertRaises(Kapali, tarama.tara, [b'x'], yer, 1)

    def test_dosya_turu_boyutu_ve_yukleyen(self):
        self.kur({'sef': 'tam', 'ipk': 'oku'}); self.baslat('sef', 'zararli.exe', 5, 400); self.baslat('sef', 'uzantisiz', 5, 400); self.baslat('sef', 'bos.pdf', 0, 400); self.assertIn('50 MB', self.baslat('sef', 'A.pdf', 50 * 1048576 + 1, 400)[1]['error']); self.baslat('sef', 'A.pdf', 50 * 1048576)
        f, _ = self.baslat('sef', 'Sahte.pdf', 6); self.assertIn('uyuşmuyor', self.parca('sef', f, 0, b'MZ1234', 400)['error']); self.baslat('ipk', 'A.pdf', 5, 403); self.baslat('per', 'A.pdf', 5, 403)
        self.is_('dy', 'ayar', dosya_mb=1, onay_hatirlat=True); self.assertIn('1 MB', self.baslat('sef', 'A.pdf', 1048577, 400)[1]['error']); self.is_('sef', 'ayar', 403, dosya_mb=5, onay_hatirlat=True); self.is_('dy', 'ayar', 400, dosya_mb=0, onay_hatirlat=True)

    # ---- yaşam döngüsü
    def test_taslak_onay_yayin_ve_yeni_surum(self):
        self.kur(); r = self.yeni(); no = r['dokuman']; self.assertEqual((r['durum']['dokuman']['no'], r['durum']['dokuman']['durum'], r['durum']['dokuman']['eylem']), ('SOZ-0001', 'taslak', ['gonder', 'al', 'yetki', 'sorumlu']))
        self.assertEqual((self.dok('gm', no), self.ayrinti('gm', no)), (None, None))  # salt okunur, yayınlanmamışı görmez
        self.assertIn('Kenji Sato', self.yap('sef', 'dok_gonder', no)['mesaj']); self.assertEqual(self.dok('gm', no)['eylem'], ['onayla', 'geri']); self.assertIn(('Taşıma Sözleşmesi', 'Onayınızı bekliyor'), self.zil('gm'))  # hazırlayan Haruto onay listesindeydi, adım amirine geçti
        self.olmaz('açık değil', 'sef', 'dok_onayla', no); self.assertIn('R0 yayınlandı', self.yap('gm', 'dok_onayla', no)['mesaj']); self.assertEqual((self.dok('gm', no)['durum'], self.dok('gm', no)['yayin']['no'], self.dok('gm', no)['eylem']), ('yayinda', 0, []))
        self.yap('ipk', 'dok_al', no); self.assertEqual((self.dok('ipk', no)['durum'], self.dok('sef', no)['calisan'], self.dok('gm', no)['durum'], self.dok('gm', no)['calisan']), ('calisma', 'Aiko Kondo', 'yayinda', ''))
        self.olmaz('üzerinde çalışıyor', 'sef', 'dok_al', no, 409); self.olmaz('en az 5', 'ipk', 'dok_ver', no, 400, aciklama='kısa'[:3], gecer=None); self.olmaz('bugünden sonra', 'ipk', 'dok_ver', no, 400, aciklama='Madde 4 değişti', gecer=g())
        self.yap('ipk', 'dok_ver', no, aciklama='Madde 4 değişti', gecer=g(90), dosya=self.yukle('ipk', 'Yeni.docx', DOCX)); self.assertIsNone(self.dok('sef', no)['gecer']); self.yap('ipk', 'dok_gonder', no); self.assertEqual(self.dok('gm', no)['durum'], 'yayinda'); self.yap('sef', 'dok_onayla', no)
        x = self.ayrinti('gm', no); self.assertEqual([(s['no'], s['durum'], s['tur']) for s in x['surumler']], [(1, 'yayinda', 'word'), (0, 'eski', 'pdf')]); self.assertEqual((x['gecer'], x['tur']), (g(90), 'word')); self.assertEqual([h['islem'] for h in x['hareket']], ['R1 yayınlandı', 'R0 yayınlandı'])
        self.ac('gm', x['surumler'][0]['id'], 'gor', 400); self.assertEqual(self.ac('gm', x['surumler'][0]['id'], 'indir').data, DOCX); self.assertEqual(self.ac('gm', x['surumler'][1]['id']).data, PDF); self.assertIn('R0 görüntülendi', [h['islem'] for h in self.ayrinti('sef', no)['hareket']])
        self.assertEqual(self.yeni()['durum']['dokuman']['no'], 'SOZ-0002')

    def test_kalite_dokumani_genel_mudur_ve_yayinlayan(self):
        self.kur(onay=('ipk', 'gm')); no = self.yeni(tip='Prosedür')['dokuman']; self.assertEqual(self.dok('sef', no)['no'], 'PRO-0001'); self.yap('sef', 'dok_gonder', no)
        self.assertEqual([a['asil'] for a in self.ayrinti('sef', no)['onay']['adimlar']], ['Aiko Kondo', 'Kenji Sato']); self.assertIsNone(self.dok('gm', no)); self.yap('ipk', 'dok_onayla', no); r = self.yap('gm', 'dok_onayla', no); self.assertIn('Yayınlayacak kişi: Kenji Sato', r['mesaj'])  # Haruto hazırladı, amiri yayınlar
        self.assertEqual((self.dok('sef', no)['durum'], self.dok('sef', no)['eylem']), ('yayin', ['yetki', 'sorumlu'])); self.olmaz('açık değil', 'sef', 'dok_yayinla', no); self.olmaz('açık değil', 'ipk', 'dok_yayinla', no)
        self.assertIn('R0 yayınlandı', self.yap('gm', 'dok_yayinla', no)['mesaj']); self.assertIn(('Taşıma Sözleşmesi', 'R0 yayınlandı'), self.zil('sef'))

    def test_genel_mudur_hazirlarsa_son_onay_dokuman_yoneticisinde(self):
        self.kur({'gm': 'tam', 'sef': 'tam'}); no = self.yeni('gm', 'Prosedür')['dokuman']; self.yap('gm', 'dok_gonder', no); self.yap('sef', 'dok_onayla', no); self.assertIsNotNone(self.dok('dy', no)); self.yap('dy', 'dok_onayla', no); self.yap('dy', 'dok_yayinla', no); self.assertIsNone(self.dok('dy', no))  # yalnız kendisine gelen dokümanı, geldiği sürece görür

    def test_onay_sirasi_ayni_anda_ve_karisik(self):
        self.kur({'sef': 'tam', 'gm': 'oku'}, onay=('ipk', 'gm', 'dy'), tur='Aynı anda'); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no); self.assertTrue(all(self.dok(k, no)['sira'] for k in ('ipk', 'gm', 'dy'))); self.yap('dy', 'dok_onayla', no); self.assertIsNone(self.dok('dy', no))
        self.tanim('Sözleşme', ('ipk', 'gm', 'dy'), 'Karışık'); n2 = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', n2); self.assertEqual([bool(self.dok(k, n2)) for k in ('ipk', 'gm', 'dy')], [True, False, False]); self.yap('ipk', 'dok_onayla', n2); self.assertEqual([bool(self.dok(k, n2)) for k in ('gm', 'dy')], [True, True])
        self.assertEqual([bool(self.dok(k, no)) for k in ('ipk', 'gm')], [True, True])  # önceki doküman gönderildiği sırayla sürer

    def test_geri_gonderme_ve_yeniden_gonderme(self):
        self.kur(); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no); self.olmaz('Gerekçeyi', 'gm', 'dok_geri', no, 400, neden='yok'); self.yap('gm', 'dok_geri', no, neden='Ek eksik, ekleyin'); x = self.ayrinti('sef', no); self.assertEqual((x['durum'], x['calis']['geri'], x['onay']['adimlar']), ('taslak', 'Ek eksik, ekleyin', [])); self.assertIsNone(self.dok('gm', no))
        self.yap('sef', 'dok_al', no); self.yap('sef', 'dok_ver', no, aciklama='Ek eklendi', gecer=None); self.assertEqual([(s['no'], s['durum']) for s in self.ayrinti('sef', no)['surumler']], [(0, 'taslak'), (0, 'birakildi')]); self.yap('sef', 'dok_gonder', no); self.assertEqual(self.zil('gm').count(('Taşıma Sözleşmesi', 'Onayınızı bekliyor')), 2); self.yap('gm', 'dok_onayla', no)

    def test_yayinlayan_da_geri_gonderebilir(self):
        self.kur(onay=('ipk',)); no = self.yeni(tip='Prosedür')['dokuman']; self.yap('sef', 'dok_gonder', no); self.yap('ipk', 'dok_onayla', no); self.yap('gm', 'dok_onayla', no); self.yap('gm', 'dok_geri', no, neden='Tarih yanlış'); self.assertEqual(self.dok('sef', no)['durum'], 'taslak')

    def test_kilit_baskasi_acar_calisma_saklanir(self):
        self.kur({'sef': 'tam', 'ipk': 'tam', 'gm': 'oku'}); no = self.yayinda(); self.yap('ipk', 'dok_al', no); self.olmaz('başka bir tam yetkilisi', 'gm', 'dok_kilit', no); self.olmaz('açar', 'ipk', 'dok_kilit', no); self.assertEqual([x['no'] for x in self.oku('sef')['yetki']['birimler'][0]['kilitli']], ['SOZ-0001'])
        self.yap('sef', 'dok_kilit', no); self.assertEqual([(s['no'], s['durum']) for s in self.ayrinti('sef', no)['surumler']], [(1, 'birakildi'), (0, 'yayinda')]); self.assertTrue(any('kilidi açtı' in m for _, m in self.zil('ipk'))); self.yap('sef', 'dok_al', no); self.assertEqual(self.dok('sef', no)['durum'], 'calisma')
        n2 = self.yeni()['dokuman']; self.olmaz('üzerinde çalışıyor', 'ipk', 'dok_al', n2, 409); self.yap('sef', 'dok_al', n2); self.yap('ipk', 'dok_kilit', n2); self.yap('ipk', 'dok_al', n2); self.assertEqual(self.dok('ipk', n2)['calisan'], 'Aiko Kondo')  # hiç yayınlanmamış doküman ortada kalmaz

    def test_birim_yoneticisi_yetkisi_olmadan_kilidi_acar_ama_dokumani_gormez(self):
        self.kur({'ipk': 'tam', 'sef': 'tam'}); no = self.yeni('ipk', sorumlu=self.k['ipk'])['dokuman']; self.yap('ipk', 'dok_al', no); d = self.oku('sef')['yetki']['birimler'][0]['dolaplar'][0]; self.is_('sef', 'yetki', dolap=self.dolap, surum=d['surum'], yetkiler={self.k['ipk']: 'tam'})
        self.assertIsNone(self.dok('sef', no)); self.olmaz('bulunamadı', 'dy', 'dok_kilit', no, 404); self.yap('sef', 'dok_kilit', no); self.assertEqual(self.dok('ipk', no)['durum'], 'taslak')

    # ---- vekil
    def test_izindeki_onaylayanin_vekili(self):
        self.kur(onay=('ipk',)); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no); self.assertIsNone(self.dok('dis', no)); self.izin('ipk', 'dis'); x = self.oku('dis'); self.assertEqual((x['kalite'], [(d['id'], d['eylem']) for d in x['dokumanlar']]), (False, [(no, ['onayla', 'geri'])]))  # Kalite yetkisi olmayan vekil yalnız o dokümanı görür
        self.assertEqual(self.ayrinti('sef', no)['onay']['adimlar'][0]['sira'], {'izinli': True, 'vekil': 'Mei Ono'}); s = self.ayrinti('dis', no); self.assertIsNone(s['gorenler']); self.ac('dis', s['surumler'][0]['id']); self.yap('dis', 'dok_onayla', no)
        a = self.sor("SELECT onaylar FROM aidexa_people.dokumantasyon_surum WHERE dokuman=%s", no)[0][0][0]; self.assertEqual((a['asil_ad'], a['yapan_ad']), ('Aiko Kondo', 'Mei Ono')); self.assertIn('vekili, asıl: Aiko Kondo', self.ayrinti('sef', no)['hareket'][1]['islem'] + self.ayrinti('sef', no)['hareket'][0]['islem'] + self.ayrinti('sef', no)['hareket'][2]['islem']); self.ac('dis', s['surumler'][0]['id'], kod=404)

    def test_vekil_kendi_hazirladigini_onaylayamaz(self):
        self.kur(onay=('ipk',)); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no); self.izin('ipk', 'sef'); self.assertEqual((self.dok('sef', no)['sira'], self.ayrinti('sef', no)['onay']['adimlar'][0]['sira']['vekil']), (False, None)); self.olmaz('açık değil', 'sef', 'dok_onayla', no)

    def test_onaylayan_ayrilirsa_dokuman_yoneticisine_gecer(self):
        self.kur(onay=('ipk',)); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no)
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['ipk'],))
        self.assertTrue(self.dok('dy', no)['sira']); self.assertTrue(self.al(self.istemci('dy'), '/me/bildirimler')); self.assertIn(('Taşıma Sözleşmesi', 'Onayınızı bekliyor'), self.zil('dy')); self.yap('dy', 'dok_onayla', no); self.assertIn('ayrılan personel', self.yap('sef', 'dok_gonder', self.yeni()['dokuman'], 400)['error'])

    # ---- yetki
    def test_kisiye_ozel_ve_hassas(self):
        self.kur({'sef': 'tam', 'ipk': 'tam', 'gm': 'oku'}); no = self.yayinda(ozel=True, hassas=True); self.assertEqual((self.dok('ipk', no), self.dok('gm', no)), (None, None)); s = self.ayrinti('sef', no)['surumler'][0]; self.assertEqual((s['acilir'], s['iner']), (True, False)); self.ac('sef', s['id']); self.ac('sef', s['id'], 'indir', 403); self.ac('ipk', s['id'], kod=404); self.ac('gm', s['id'], kod=404)
        K = [self.k[x] for x in ('sef', 'ipk', 'gm')]; self.olmaz('Kendi erişiminizi', 'sef', 'dok_yetki', no, 400, kisiler=K[1:], hassas=True); self.olmaz('geçersiz', 'sef', 'dok_yetki', no, 400, kisiler=K + [self.k['per']], hassas=True); self.yap('sef', 'dok_yetki', no, kisiler=K[:2], hassas=True); self.assertIsNotNone(self.dok('ipk', no)); self.assertIsNone(self.dok('gm', no))
        self.yap('sef', 'dok_yetki', no, kisiler=K, hassas=False); self.assertFalse(self.dok('gm', no)['ozel']); self.ac('gm', s['id'], 'indir'); self.olmaz('Sorumlunun', 'ipk', 'dok_yetki', no, 400, kisiler=K[1:], hassas=False)
        self.assertIn('PDF, JPG', self.yeni(dosya='A.docx', icerik=DOCX, hassas=True, kod=400)['error']); n2 = self.yeni(dosya='A.docx', icerik=DOCX)['dokuman']; self.olmaz('PDF, JPG', 'sef', 'dok_yetki', n2, 400, kisiler=K, hassas=True)

    def test_dolap_yetkisi_olmayan_hicbir_sey_gormez(self):
        self.kur({'sef': 'tam'}); no = self.yayinda(); s = self.ayrinti('sef', no)['surumler'][0]['id']
        for kim in ('ipk', 'per2', 'dis', 'dy'): x = self.oku(kim); self.assertEqual((x['dokumanlar'], x['sonHareket'], self.ayrinti(kim, no)), ([], [], None), kim); self.ac(kim, s, kod=404); self.olmaz('bulunamadı', kim, 'dok_al', no, 404)
        y = {'dosya': str(uuid4()), 'dolap': self.dolap}; self.is_('dis', 'dok_yeni', 403, **y); self.assertIn('Dolap bulunamadı', self.is_('ipk', 'dok_yeni', 404, **y)['error']); self.ac('sef', 2 ** 62, kod=404)

    def test_sorumlu_ve_yetki_degisikligi(self):
        self.kur(); no = self.yeni(sorumlu=self.k['ipk'])['dokuman']; self.assertIn('tam yetkili', self.yeni(sorumlu=self.k['gm'], kod=400)['error']); self.assertIn(('Taşıma Sözleşmesi', 'Bu dokümanın sorumlusu oldunuz'), self.zil('ipk')); d = lambda: self.oku('sef')['yetki']['birimler'][0]['dolaplar'][0]['surum']
        self.hata('Önce onu devredin', 'sef', 'yetki', dolap=self.dolap, surum=d(), yetkiler={self.k['sef']: 'tam', self.k['ipk']: 'oku'}); self.yap('sef', 'dok_sorumlu', no, kisi=self.k['sef']); self.is_('sef', 'yetki', dolap=self.dolap, surum=d(), yetkiler={self.k['sef']: 'tam', self.k['ipk']: 'oku'}); self.olmaz('tam yetkili', 'sef', 'dok_sorumlu', no, 400, kisi=self.k['ipk'])
        x = self.oku('dy')['yapi']['dolaplar'][0]; self.hata('tipinde doküman var', 'dy', 'dolap_degis', dolap=self.dolap, surum=x['surum'], ad=x['ad'], oda=self.oda, tipler=[self.T['Prosedür']['id']])

    def test_sorumlu_ayrilinca_yoneticisine_gecer(self):
        self.kur({'sef': 'tam', 'ipk': 'tam'}); no = self.yeni(sorumlu=self.k['ipk'])['dokuman']
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['ipk'],))
        x = self.dok('gm', no); self.assertEqual((x['ayrilan'], x['eylem'], x['calisan']), ('Aiko Kondo', ['sorumlu'], '')); self.assertEqual(self.ayrinti('gm', no)['surumler'], []); self.yap('gm', 'dok_sorumlu', no, kisi=self.k['sef']); self.assertEqual((self.dok('sef', no)['sorumlu'], self.dok('gm', no)), ('Haruto Mori', None))

    def test_taranmis_dokuman_arsiv_numarasi(self):
        self.kur(); no = self.yeni(dosya='Tarama.jpg', icerik=JPG)['dokuman']; self.assertEqual((self.dok('sef', no)['eksik'], self.dok('sef', no)['eylem'][0]), (True, 'arsivno')); self.olmaz('açık değil', 'sef', 'dok_gonder', no); self.olmaz('yazdığı gibi', 'sef', 'dok_arsivno', no, 400, arsiv_no='numara yok'); self.yap('sef', 'dok_arsivno', no, arsiv_no='2026-000415')
        self.assertIn('başka bir dokümanda', self.yeni(dosya='T.png', icerik=b'\x89PNG\r\n\x1a\n1', arsiv_no='2026-000415', kod=400)['error']); self.yap('sef', 'dok_gonder', no)

    # ---- ayrı denetimin bulduğu durumlar
    def pasif(self, kim):
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k[kim],))
    def test_kisiye_ozel_dokuman_sahipsiz_kalmaz(self):
        self.kur({'sef': 'tam', 'ipk': 'tam'}); no = self.yeni('ipk', sorumlu=self.k['ipk'], ozel=True)['dokuman']; self.pasif('ipk'); x = self.ayrinti('gm', no); self.assertEqual((x['durum'], x['yayin'], x['eylem'], [k['ad'] for k in x['tamlar']]), ('taslak', None, ['sorumlu'], ['Haruto Mori']))
        self.al(self.istemci('gm'), '/me/bildirimler'); self.al(self.istemci('gm'), '/me/bildirimler'); self.assertEqual([m for _, m in self.zil('gm')].count('Aiko Kondo artık sorumlu değil, yeni sorumluyu seçin'), 1)
        self.assertIsNone(self.dok('sef', no)); self.yap('gm', 'dok_sorumlu', no, kisi=self.k['sef']); self.assertEqual(self.dok('sef', no)['eylem'], ['gonder', 'al', 'yetki', 'sorumlu'] if self.dok('sef', no)['elimde'] else ['al', 'kilit', 'yetki', 'sorumlu'])
    def test_yetkisi_biten_sorumlunun_yerine_yoneticisi_gecer(self):
        self.kur({'sef': 'tam', 'ipk': 'tam'}); no = self.yeni('ipk', sorumlu=self.k['ipk'], ozel=True)['dokuman']
        with self.kok() as c: c.execute('DELETE FROM aidexa_people.dokumantasyon_yetki WHERE kisi=%s', (self.k['ipk'],))
        self.assertEqual([k for k in ('sef', 'gm', 'dy', 'ipk') if self.dok(k, no)], ['gm']); self.yap('gm', 'dok_sorumlu', no, kisi=self.k['sef']); self.assertIsNotNone(self.dok('sef', no))
    def test_bekleyen_taslagi_baska_yetkili_acar(self):
        self.kur({'sef': 'tam', 'ipk': 'tam', 'gm': 'oku'}); no = self.yayinda(); self.yap('ipk', 'dok_al', no); self.yap('ipk', 'dok_ver', no, aciklama='Madde 4 değişti', gecer=None); d = lambda: self.oku('sef')['yetki']['birimler'][0]; self.assertEqual(d()['kilitli'], []); self.izin('ipk', 'dis'); self.assertTrue(d()['kilitli'][0]['taslak'])
        self.olmaz('üzerinde çalışıyor', 'sef', 'dok_al', no, 409); self.olmaz('tam yetkilisi', 'gm', 'dok_kilit', no); self.yap('sef', 'dok_kilit', no); self.assertEqual((self.dok('sef', no)['durum'], d()['kilitli']), ('taslak', [])); self.assertTrue(any('düzeltmesine açtı' in m for _, m in self.zil('ipk')))
        self.yap('sef', 'dok_al', no); self.assertEqual([(s['no'], s['durum']) for s in self.ayrinti('sef', no)['surumler']], [(1, 'calisma'), (1, 'birakildi'), (0, 'yayinda')]); self.is_('sef', 'yetki', dolap=self.dolap, surum=d()['dolaplar'][0]['surum'], yetkiler={self.k['sef']: 'tam'})
    def test_taslak_aciklamasi_salt_okunura_gorunmez(self):
        self.kur({'sef': 'tam', 'ipk': 'tam', 'gm': 'oku'}); no = self.yayinda(); self.yap('sef', 'dok_al', no); self.yap('sef', 'dok_ver', no, aciklama='Gizli not; eski sürüm yayınlandı, görüntülendi', gecer=None)
        self.assertEqual([h['islem'] for h in self.ayrinti('gm', no)['hareket'] + self.oku('gm')['sonHareket']], ['R0 yayınlandı'] * 2); self.assertTrue(any('Gizli not' in h['islem'] for h in self.oku('sef')['sonHareket']))
    def test_son_onay_yeni_genel_mudurde(self):
        self.kur({'sef': 'tam'}, onay=('dy',)); no = self.yeni(tip='Prosedür')['dokuman']; self.yap('sef', 'dok_gonder', no); self.yap('dy', 'dok_onayla', no)
        with self.kok() as c: c.execute("UPDATE aidexa_people.units SET manager_subject=%s WHERE manager_subject=%s", (self.k['ipk'], self.k['gm']))
        self.assertIsNone(self.dok('gm', no)); self.assertEqual(self.dok('ipk', no)['eylem'], ['onayla', 'geri']); self.al(self.istemci('ipk'), '/me/bildirimler'); self.assertIn(('Taşıma Sözleşmesi', 'Onayınızı bekliyor'), self.zil('ipk')); self.yap('ipk', 'dok_onayla', no)
    def test_dosyayi_yukleyen_onaylayamaz(self):
        self.kur(); no = self.yeni()['dokuman']; self.yap('sef', 'dok_al', no); self.yap('ipk', 'dok_kilit', no); self.yap('ipk', 'dok_al', no); self.yap('ipk', 'dok_ver', no, aciklama='Yalnız tarih', gecer=g(60)); self.yap('ipk', 'dok_gonder', no)
        self.olmaz('açık değil', 'sef', 'dok_onayla', no); self.assertEqual(self.ayrinti('ipk', no)['onay']['adimlar'][0]['asil'], 'Kenji Sato'); self.yap('gm', 'dok_onayla', no)
    def test_hassas_dosya_adres_cubugundan_inmez_ve_arsiv_no_duzelir(self):
        self.kur(); no = self.yeni(dosya='T.jpg', icerik=JPG, hassas=True, arsiv_no='2026-000415')['dokuman']; s = self.ayrinti('sef', no)['surumler'][0]['id']; self.ac('sef', s, kod=403, **{'Sec-Fetch-Dest': 'document'}); self.ac('sef', s, **{'Sec-Fetch-Dest': 'empty'})
        self.yap('sef', 'dok_arsivno', no, arsiv_no='2026-000416'); self.assertEqual(self.ayrinti('sef', no)['arsivNo'], '2026-000416'); self.assertIn('düzeltildi: 2026-000415, yeni 2026-000416', self.ayrinti('sef', no)['hareket'][0]['islem'])
        n2 = self.yeni()['dokuman']; self.olmaz('açık değil', 'sef', 'dok_arsivno', n2, arsiv_no='2026-000417')
    def test_yarim_yukleme_siniri_ve_temizligi(self):
        self.kur()
        for _ in range(20): f, _j = self.baslat('sef', 'A.pdf', 5)
        self.baslat('sef', 'A.pdf', 5, 409); self.baslat('sef', 'A.pdf', 5, ident=f)
        with self.kok() as c: c.execute("UPDATE aidexa_people.dokumantasyon_dosya SET at=at-interval '2 days'")
        self.baslat('ipk', 'A.pdf', 5); self.assertEqual(self.sor('SELECT count(*) FROM aidexa_people.dokumantasyon_dosya'), [(18,)]); self.baslat('sef', 'A.pdf', 5)

    # ---- ayarlar, hatırlatma, tekrar
    def test_tip_tanimi(self):
        self.kur(); self.assertIn('onaylayanları tanımlı değil', self.yap('sef', 'dok_gonder', self.yeni(tip='Talimat')['dokuman'], 400)['error']); x = {'kod': 'rap', 'kalite': False, 'onay_tur': 'Sıralı', 'onaylayanlar': [self.k['sef']], 'onay_gun': 3}
        self.is_('sef', 'tip', 403, ad='Rapor', **x); self.is_('dy', 'tip', ad='Rapor', **x); self.hata('bir tip var', 'dy', 'tip', 409, ad='RAPOR', **x); self.hata('başka bir tipte', 'dy', 'tip', 409, ad='Başka', **x); self.hata('yöneticilerden', 'dy', 'tip', ad='Yeni', **{**x, 'kod': 'YNI', 'onaylayanlar': [self.k['per']]}); self.hata('En az bir', 'dy', 'tip', ad='Yeni', **{**x, 'kod': 'YNI', 'onaylayanlar': []})
        self.assertEqual(next(t for t in self.oku('dy')['yapi']['tipler'] if t['ad'] == 'Rapor')['kod'], 'RAP'); self.tanim('Sözleşme', ('sef',), kod='SZL'); self.assertEqual(self.yeni()['durum']['dokuman']['no'], 'SZL-0001')

    def test_onay_suresi_gecince_bir_kez_hatirlatir(self):
        self.kur(onay=('ipk',)); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no)
        with self.kok() as c: c.execute("UPDATE aidexa_people.dokumantasyon_surum SET adim_tarih=%s", (A.today() - timedelta(days=6),))
        for _ in range(2): self.al(self.istemci('ipk'), '/me/bildirimler')
        self.assertEqual([m for _, m in self.zil('ipk')].count('Onay süresi (5 gün) geçti, onayınızı bekliyor'), 1)

    def test_eski_kayitla_islem_ve_yinelenen_istek(self):
        self.kur(); f, i = self.yukle('sef'), str(uuid4()); a = self.yeni(ident=f, islem=i); b = self.yeni(ident=f, islem=i); self.assertEqual((a['dokuman'], self.sor('SELECT count(*) FROM aidexa_people.dokumantasyon_dokuman')), (b['dokuman'], [(1,)])); self.olmaz('sırada değişti', 'sef', 'dok_gonder', a['dokuman'], 409, surum=99)

    def test_gecerlilik_onayda_gecerse_yayinlanmaz(self):
        self.kur(); no = self.yeni(gecer=g(5))['dokuman']; self.yap('sef', 'dok_gonder', no)
        with self.kok() as c: c.execute('UPDATE aidexa_people.dokumantasyon_surum SET gecer=%s', (A.today(),))
        self.olmaz('geçerlilik tarihi geçmiş', 'gm', 'dok_onayla', no, 400); self.yap('gm', 'dok_geri', no, neden='Tarih geçmiş'); self.olmaz('geçmiş', 'sef', 'dok_gonder', no, 400)

    def test_calisan_hesap_dokuman_ve_surum_silemez(self):
        for t in ('dokuman', 'surum', 'dosya_parca'): self.assertEqual(self.sor("SELECT has_table_privilege(%s,%s,'DELETE')", os.getenv('AIDEXA_PEOPLE_RUNTIME_ROLE', 'aidexa_runtime'), 'aidexa_people.dokumantasyon_' + t), [(False,)], t)


if __name__ == '__main__': unittest.main()
