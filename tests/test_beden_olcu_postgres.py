"""EXA-118: Beden Ölçü Talep Yönetimi; gerçek PostgreSQL (CI, tek kullanımlık veritabanı). Bütün aileler uydurmadır."""
import io, json, os, shutil, tempfile, time, unittest, zipfile
from datetime import timedelta
from unittest import mock
from uuid import uuid4
import psycopg
import hassas_ornek as O
from flask import Flask
from aidexa_people.api import register
from aidexa_people.beden_olcu import aidexa, kuyruk as Q
from aidexa_people.beden_olcu.rapor import aciklama
from aidexa_people.db import Store
from aidexa_people.domain import today

DSN = os.getenv('AIDEXA_PEOPLE_TEST_DSN'); ORIGIN = 'https://portal.test'; P = '/panel/people-v1/beden-olcu'; F = '/giyim-yardimi/beden-olcu/form'


def fert(ad='Aoi Sato', yil=1985, **k):
    cocuk = today().year - yil <= 17
    return {'ad': ad, 'cins': 'FEMALE', 'yil': str(yil), 'ust': 'AGE_5' if cocuk else 'M', 'alt': 'AGE_5' if cocuk else 'SIZE_38', 'ayak': 'SHOE_28' if cocuk else 'SHOE_38', 'ic': '', 'montFarkli': False, 'mont': '', 'bakim': 'SPECIAL_CARE_NONE',
            'bezKul': '', 'hBez': '', 'bBez': '', 'ozel': [], 'not': '', **k}


def form(*f, **k): return {'f': list(f) or [fert()], 'nokta': '', 'adres': None, 'dil': 'tr', 'uyruk': '', 'diger': '', 'altTel': '', **k}


@unittest.skipUnless(DSN and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class Ortak(unittest.TestCase):
    """Kurulum ve kısayollar; tarayıcı testi de bunu kullanır."""
    @classmethod
    def setUpClass(cls):
        cls.dizin = tempfile.mkdtemp(); cls.addClassCleanup(shutil.rmtree, cls.dizin)
        cls.yol = O.anahtar_yaz(os.path.join(cls.dizin, 'anahtar'), O.anahtar())
        for f in (cls.sql, lambda q: cls.addClassCleanup(cls.sql, q)): f('DELETE FROM aidexa_people.hassas_anahtar')  # başka testlerin anahtarı bu dosyada yok, bununki de onlarda
        cls.s = Store(DSN); cls.roller = {}
        cls.t1, cls.t2 = cls.birim('Akdeniz Bölge Temsilciliği', 'TEMSILCILIK'), cls.birim('Ege Bölge Temsilciliği', 'TEMSILCILIK'); cls.alt = cls.birim('Isparta Mağazası', 'BIRIM', cls.t1)
        cls.per, cls.per2, cls.yon = cls.kisi(cls.alt), cls.kisi(cls.t2, 'Ren'), cls.kisi(cls.t2, 'Mei')
        cls.roller.update({cls.per: {'portal-access', aidexa.ROL}, cls.per2: {'portal-access', aidexa.ROL}, cls.yon: {'portal-access', 'portal-admin', aidexa.ROL}})
        with mock.patch.dict(os.environ, {'AIDEXA_BEDEN_OLCU_ACIK': '1', 'AIDEXA_HASSAS_ANAHTAR_DOSYASI': cls.yol}), mock.patch.object(Q.Kuyruk, 'uyan'):
            from flask import session
            cls.app = Flask('t'); cls.app.secret_key = 'x' * 32
            register(cls.app, cls.s, lambda: cls.roller.get(session.get('sub')), lambda: dict(active=True, sub=session.get('sub'), acr='2', auth_time=time.time()), lambda s: True, '2', public_origin=ORIGIN, catalog=[])
        cls.kuyruk = cls.app.extensions['aidexa_beden_olcu']; cls.kuyruk.uyan = lambda: None
    @staticmethod
    def sql(q, p=()):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            r = c.execute(q, p); return r.fetchall() if r.description else None
    @classmethod
    def birim(cls, ad, tur, ust=None):
        i = str(uuid4()); cls.sql('INSERT INTO aidexa_people.units(id,code,name,parent_id,unit_type_id) VALUES(%s,%s,%s,%s,(SELECT id FROM aidexa_people.unit_types WHERE code=%s))', (i, 'T' + i[:8].upper(), ad, ust, tur)); return i
    @classmethod
    def kisi(cls, birim, ad='Aoi'):
        sub = 'test-' + uuid4().hex; cls.s.put_person('test-admin', sub, dict(first=ad, last='Sato', title='', unitId=birim, start='2020-01-01', type='staff', active=True, version=None)); return sub

    def istemci(self, kim):
        c = self.app.test_client()
        with c.session_transaction() as s: s.update(sub=kim, access_token='t', csrf='c' * 32)
        return c
    def yap(self, islem, kim=None, beklenen=200, **veri):
        r = self.istemci(kim or self.per).post(P, json={'islem': islem, 'veri': veri, 'dag': veri.get('dag')}, headers={'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32})
        self.assertEqual(r.status_code, beklenen, r.get_data(as_text=True)); return r.get_json()
    def oku(self, dag=None, kim=None, beklenen=200, **q):
        r = self.istemci(kim or self.per).get(P, query_string={k: v for k, v in dict(q, dag=dag).items() if v is not None}); self.assertEqual(r.status_code, beklenen, r.get_data(as_text=True)); return r.get_json()
    def aile_form(self, uc, beklenen=200, **d):
        r = self.app.test_client().post(F + '/' + uc, json=d, headers={'Origin': ORIGIN}); self.assertEqual(r.status_code, beklenen, r.get_data(as_text=True)); return r.get_json()
    def isle(self):
        """Kuyruktaki işleri sırayla bitirir."""
        while not self.kuyruk.sira.empty(): self.kuyruk.calis(self.kuyruk.sira.get())
    def nokta(self, ad='Lale Kapalı Pazarı', birim=None, kim=None, **k):
        r = self.yap('nokta_yaz', kim, id=None, birim=birim or self.t1, nokta={'tr': ad, 'ar': '', 'fa': '', 'so': '', 'il': 'Isparta', 'ilce': 'Merkez', 'adres': 'Lale Cad. No: 1', 'harita': '', 'sira': '1', **k}); return r['sonuc']['nokta']
    def dagitim(self, nokta='aile', ic=False, birim=None, kim=None, nk=None):
        r = self.yap('dagitim_ekle', kim, ad='Isparta kış dağıtımı', birim=birim or self.t1, nokta=nokta, nk=nk, ic=ic, sure='7'); self.assertEqual(r['dag'], r['sonuc']['dag']); return r['dag']
    def aile(self, dag, no=None, ad='Aoi Sato', tel='0555 000 00 42', kim=None):
        no = no or 'ÖRN-' + uuid4().hex[:6]; r = self.yap('aile_ekle', kim, dag=dag, no=no, ad=ad, tel=tel, il='Isparta', ilce='Merkez', mah='Örnek Mah.'); return next(a for a in r['A'] if a['no'] == no)
    def tek(self, dag, i, kim=None): return next(a for a in self.oku(dag, kim)['A'] if a['id'] == i)
    def gonder(self, a, *f, **k): self.aile_form('ac', t=a['tk']); return self.aile_form('gonder', t=a['tk'], **form(*f, **k))


class BedenOlcuPostgres(Ortak):
    def test_bastan_sona(self):
        n = self.nokta(harita='https://maps.app.goo.gl/ornek'); d = self.dagitim(); a = self.aile(d); self.assertRegex(a['tk'], r'^[\w-]{32}$'); self.assertEqual((a['durum'], a['gecmis'][0]['m'], a['gecmis'][0]['kim']), ('Beklemede', 'Aile elle eklendi', 'Aoi Sato'))
        self.assertEqual(self.yap('mesaj_hazirla', dag=d, ids=[a['id']])['sonuc'], {'n': 1}); self.assertEqual(self.tek(d, a['id'])['durum'], 'Mesaj Hazırlandı')
        self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='', tip=''); x = self.tek(d, a['id']); self.assertEqual(x['durum'], 'Mesaj Gönderildi'); self.assertAlmostEqual(x['bitis'] / 1000, time.time() + 7 * 86400, delta=60)
        o = self.aile_form('ac', t=a['tk']); self.assertEqual((o['durum'], o['aile']['tel'], o['aile']['ad'], [x['id'] for x in o['noktalar']][-1:], o['icGiyim']), ('acik', '0555 ••• •• 42', 'Aoi Sato', [n], False)); self.assertEqual(self.tek(d, a['id'])['durum'], 'Form Açıldı')
        self.aile_form('gonder', 400, t=a['tk'], **form())  # nokta seçilmedi
        self.aile_form('gonder', t=a['tk'], **form(fert('Başka Ad', 1985, **{'not': 'Koyu renk'}), fert('Ren Sato', today().year - 5), nokta=n, dil='ar', uyruk='OTHER', diger='Japonya', altTel='0555 000 00 43'))
        x = self.tek(d, a['id']); self.assertEqual((x['durum'], x['nokta'], [u['ad'] for u in x['uyeler']], x['dil'], x['ek']['diger']), ('Form Alındı', n, ['Aoi Sato', 'Ren Sato'], 'ar', 'Japonya'))  # ilk kişi kayıttaki addır
        self.isle(); self.assertEqual(self.tek(d, a['id'])['durum'], 'Form Dolduruldu'); self.assertEqual(self.aile_form('ac', t=a['tk'])['durum'], 'gonderilmis'); self.aile_form('gonder', 409, t=a['tk'], **form(nokta=n))
        self.yap('ceviri', dag=d, id=a['id'], sira=0, metin='Koyu renk istiyor')
        ham = self.sql('SELECT form FROM aidexa_people.beden_aile WHERE id=%s', (a['id'],))[0][0]; self.assertNotIn(b'Sato', bytes(ham))  # ölçüler şifreli durur
        r = self.yap('pdf_yap', dag=d, nokta=n); self.assertEqual(r['sonuc']['n'], 1); self.isle(); x = self.tek(d, a['id']); self.assertEqual((x['durum'], x['pdf']), ('Personele Aktarıldı', True)); self.yap('pdf_yap', beklenen=409, dag=d, nokta=n)
        o = self.oku(d); rid = o['R'][0]['id']; self.assertEqual((o['R'][0]['kisi'], o['R'][0]['veri'][0]['uyeler'][0]['cev']), (2, 'Koyu renk istiyor')); r = self.istemci(self.per).get(f'{P}/rapor/{rid}'); self.assertEqual(r.data[:5], b'%PDF-'); self.assertIn('GiyimRaporu', r.headers['Content-Disposition'])
        self.istemci(self.per2).get(f'{P}/rapor/{rid}').status_code == 404 or self.fail('başka temsilcilik raporu açtı')
        for i in ('excel', 'toplam'): self.yap(i, dag=d, **({'cins': '', 'durum': ''} if i == 'toplam' else {}))
        self.isle(); J = self.oku(d)['J']; self.assertEqual({j['durum'] for j in J if j['tur'] in ('Excel raporu', 'Beden toplam listesi', 'Dağıtım PDF')}, {'Tamamlandı'})
        for j in [j for j in J if j['tur'] == 'Excel raporu' or j['tur'] == 'Beden toplam listesi'][:2]:
            r = self.istemci(self.per).get(f"{P}/is/{j['id']}"); self.assertEqual(r.status_code, 200); m = zipfile.ZipFile(io.BytesIO(r.data)); self.assertIsNone(m.testzip()); self.assertEqual(self.istemci(self.per2).get(f"{P}/is/{j['id']}").status_code, 404)
        self.yap('durum', dag=d, ids=[a['id']], yeni='Hazırlandı'); g = (today() + timedelta(days=3)).isoformat()
        self.assertEqual(self.yap('teslim_hazirla', dag=d, nokta=n, gun=g, bas='10:00', bit='16:00')['sonuc'], {'n': 1}); x = self.tek(d, a['id']); self.assertIn('https://maps.app.goo.gl/ornek', x['tesH'])
        self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='SMS', tip='tes'); self.assertEqual(self.tek(d, a['id'])['tesG'], x['tesH'])
        self.yap('durum', dag=d, ids=[a['id']], yeni='Teslim Edildi'); self.yap('form', beklenen=409, dag=d, id=a['id'], duzelt=True, neden='telefonla teyit', form=form())
        self.assertEqual({'dagitim_ekle', 'aile_ekle', 'pdf_yap'} - {x[0].split('.')[1] for x in self.sql("SELECT action FROM aidexa_people.audit WHERE actor=%s AND action LIKE 'beden.%%'", (self.per,))}, set())

    def test_yalniz_kendi_temsilciligi(self):
        d1, d2 = self.dagitim(), self.dagitim(birim=self.t2, kim=self.per2); a = self.aile(d2, kim=self.per2)
        o = self.oku(); self.assertEqual(([b['id'] for b in o['birimler']], o['ben']['yonetici']), ([self.t1], False)); self.assertNotIn(d2, [x['id'] for x in o['D']]); self.oku(d2, beklenen=404)
        self.yap('mesaj_hazirla', beklenen=404, dag=d2, ids=[a['id']]); self.yap('mesaj_hazirla', beklenen=404, dag=d1, ids=[a['id']]); self.yap('dagitim_ekle', beklenen=403, ad='x', birim=self.t2, nokta='aile', nk=None, ic=False, sure='7')
        o = self.oku(kim=self.yon); self.assertTrue({d1, d2} <= {x['id'] for x in o['D']} and o['ben']['yonetici']); self.assertEqual(self.tek(d2, a['id'], self.yon)['no'], a['no'])
        n2 = self.nokta(birim=self.t2, kim=self.per2); self.yap('nokta_aktif', beklenen=404, id=n2, aktif=False); self.assertEqual(next(n['no'] for n in self.oku(kim=self.per2)['N'] if n['id'] == n2), 1)
        yetkisiz = self.kisi(self.t1); self.roller[yetkisiz] = {'portal-access'}; self.oku(kim=yetkisiz, beklenen=403)
        bos = self.kisi(self.birim('Bağımsız', 'BIRIM')); self.roller[bos] = {'portal-access', aidexa.ROL}; self.oku(kim=bos, beklenen=403)

    def test_salt_okunur_rol(self):
        for duzey, kod in ((1, 403), (2, 200)):
            with mock.patch.dict(self.app.extensions, {'aidexa_yetki_v1': lambda s: mock.Mock(uygulamalar=lambda: {aidexa.SLUG: {'beden-olculeri': duzey}})}):
                self.assertEqual(self.oku()['ben']['salt'], duzey == 1); self.yap('dagitim_ekle', beklenen=kod, ad='Deneme', birim=self.t1, nokta='aile', nk=None, ic=False, sure='7')

    def test_baglanti_iptal_sure_ve_yeniden_acma(self):
        n = self.nokta(); d = self.dagitim(); a = self.aile(d); self.yap('mesaj_hazirla', dag=d, ids=[a['id']]); self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='', tip='')
        self.yap('toplu', beklenen=400, dag=d, **{'is': 'kapa'}, ids=[a['id']], neden='kısa'); self.yap('toplu', dag=d, **{'is': 'kapa'}, ids=[a['id']], neden='yanlış numara')
        o = self.aile_form('ac', t=a['tk']); self.assertEqual((o['durum'], o['aile']), ('baglanti', {'no': '', 'ad': ''})); self.aile_form('gonder', 409, t=a['tk'], **form(nokta=n))
        self.yap('toplu', dag=d, **{'is': 'ac'}, ids=[a['id']], neden='numara düzeldi', gun='3'); y = self.tek(d, a['id']); self.assertNotEqual(y['tk'], a['tk']); self.assertEqual((y['durum'], y['mesaj'], y['bitis']), ('Mesaj Hazırlandı', False, 0)); self.aile_form('ac', 404, t=a['tk'])
        self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='SMS', tip=''); self.sql("UPDATE aidexa_people.beden_aile SET bitis=now()-interval '1 minute' WHERE id=%s", (a['id'],)); self.assertEqual(self.aile_form('ac', t=y['tk'])['durum'], 'sure')
        self.yap('toplu', dag=d, **{'is': 'ac'}, ids=[a['id']], neden='süre uzatıldı', gun='3'); self.assertEqual(self.tek(d, a['id'])['tk'], y['tk']); self.gonder(y, nokta=n)
        self.yap('yeniden_ac', dag=d, id=a['id'], gun='1', neden='ek'); o = self.aile_form('ac', t=y['tk']); self.assertEqual((o['durum'], o['yenidenAcik'], o['baslangic'][0]['ust']), ('acik', True, 'M')); self.yap('izin_kapat', dag=d, id=a['id']); self.assertEqual(self.aile_form('ac', t=y['tk'])['durum'], 'gonderilmis')
        self.yap('toplu', dag=d, **{'is': 'iptal'}, ids=[a['id']], neden='taşındı artık'); self.assertEqual(self.aile_form('ac', t=y['tk'])['durum'], 'kapali'); self.yap('toplu', dag=d, **{'is': 'geri'}, ids=[a['id']], neden='geri geldi'); self.assertEqual(self.tek(d, a['id'])['durum'], 'Form Alındı')
        b = self.aile(d); self.yap('mesaj_hazirla', dag=d, ids=[b['id']]); self.yap('dagitim_kapat', dag=d); self.assertEqual(self.aile_form('ac', t=b['tk'])['durum'], 'kapali'); self.yap('mesaj_hazirla', beklenen=409, dag=d, ids=[b['id']]); self.yap('excel', dag=d); self.yap('dagitim_geri', dag=d); self.assertEqual(self.aile_form('ac', t=b['tk'])['durum'], 'acik')

    def test_kontrol_gerekli_ve_duzeltme(self):
        n = self.nokta(); d = self.dagitim('personel', ic=True); a = self.aile(d); self.yap('nokta_ata', dag=d, ids=[a['id']], nokta=n)
        f = fert(ic='M', ayak='UNKNOWN'); self.yap('form', dag=d, id=a['id'], duzelt=False, neden='', form=form(f, adres={'il': 'Isparta', 'ilce': 'Merkez', 'mah': 'Yeni Mah.'}))
        x = self.tek(d, a['id']); self.assertEqual((x['durum'], x['elle'], x['yeniAdres']), ('Kontrol Gerekli', True, 'Isparta / Merkez / Yeni Mah.')); self.assertIn('bilinmeyen beden', x['kontrol']); self.isle(); self.assertEqual(self.tek(d, a['id'])['durum'], 'Kontrol Gerekli'); self.yap('pdf_yap', beklenen=409, dag=d, nokta=n)
        self.yap('kontrol_tamam', dag=d, id=a['id']); self.yap('pdf_yap', dag=d, nokta=n); self.yap('form', beklenen=400, dag=d, id=a['id'], duzelt=True, neden=' ', form=form(f)); self.yap('form', dag=d, id=a['id'], duzelt=True, neden='telefonla teyit edildi', form=form({**f, 'ayak': 'SHOE_38'}))
        o = self.oku(d); x = o['A'][0]; self.assertEqual((x['durum'], x['pdf'], o['R'][0]['bozuk'], x['yeniAdres'], x['elle']), ('Form Alındı', False, [a['id']], 'Isparta / Merkez / Yeni Mah.', True)); self.yap('elle_kaldir', dag=d, id=a['id'])
        self.yap('pdf_yap', dag=d, nokta=n); self.yap('pdf_geri', dag=d, id=a['id'], neden='yanlış nokta'); self.assertEqual(self.tek(d, a['id'])['durum'], 'Form Alındı'); self.yap('sifirla', dag=d, kapsam='hepsi'); self.isle(); self.assertEqual(self.tek(d, a['id'])['durum'], 'Form Dolduruldu')

    def test_excel_ile_yukleme(self):
        d = self.dagitim('personel'); n = self.nokta(); a = self.aile(d, 'ÖRN-1'); s = lambda no, **k: {'no': no, 'ad': 'Ren Sato', 'tel': '5550000043', 'il': '', 'ilce': '', 'mah': '', **k}
        r = self.yap('aile_yukle', dag=d, yeni=[s('ÖRN-2', nokta=n), s('örn-1'), s('ÖRN-3', tel='123')], guncelle=[{'id': a['id'], **s('ÖRN-1', il='Burdur')}]); self.assertEqual(r['sonuc'], {'eklenen': 1, 'guncellenen': 1, 'atlanan': 2})
        A = {x['no']: x for x in r['A']}; self.assertEqual((A['ÖRN-1']['ad'], A['ÖRN-1']['il'], A['ÖRN-1']['ilce'], A['ÖRN-2']['tel'], A['ÖRN-2']['nokta']), ('Ren Sato', 'Burdur', 'Merkez', '0555 000 00 43', n)); self.assertIn('Isparta → Burdur', A['ÖRN-1']['gecmis'][0]['m']); self.yap('aile_ekle', beklenen=409, dag=d, no='örn-2', ad='Ren Sato', tel='0555 000 00 44', il='', ilce='', mah='')

    def test_tanimlar_ve_yalniz_degisenler(self):
        d = self.dagitim(); a, b = self.aile(d), self.aile(d); o = self.oku(d); time.sleep(.01); self.sql("UPDATE aidexa_people.beden_aile SET updated_at=now()-interval '1 hour' WHERE dagitim=%s", (d,))
        self.yap('mesaj_hazirla', dag=d, ids=[b['id']]); y = self.oku(d, sonra=o['an']); self.assertEqual(([x['id'] for x in y['A']], y['tam']), ([b['id']], False)); self.oku(d, sonra='dün', beklenen=400)
        g = {k: str(v) if isinstance(v, int) else v for k, v in o['G'][self.t1].items()}; g.update(iletisim='', pdf='1'); self.yap('genel_yaz', birim=self.t1, veri=g); self.assertEqual(self.oku()['G'][self.t1]['pdf'], 1); self.assertEqual(self.oku(kim=self.per2)['G'][self.t2]['pdf'], 25)
        self.yap('genel_yaz', beklenen=400, birim=self.t1, veri={**g, 'sms': 'bağlantısız'}); self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim')
        B = self.oku()['B']['shoe']; self.yap('beden_yaz', liste='shoe', l=[{**x, 'aktif': x['k'] != 'SHOE_38'} for x in B]); self.yap('beden_yaz', beklenen=400, liste='shoe', l=B[1:]); self.aile_form('gonder', 400, t=a['tk'], **form(nokta=self.nokta()))
        self.yap('sozluk_yaz', anahtar='T:submit', tr='Gönder', ar='إرسال', fa='ارسال', so='Dir'); self.assertEqual(self.aile_form('ac', t=a['tk'])['sozlukEk']['T:submit']['so'], 'Dir'); self.yap('kilavuz_yaz', id=None, b='Yeni', m='Metin'); self.assertEqual(self.oku()['K'][-1]['b'], 'Yeni')
        self.yap('beklenmeyen', beklenen=400); r = self.istemci(self.per).post(P, json={'islem': 'excel', 'veri': {'dag': d}}, headers={'Origin': ORIGIN}); self.assertEqual(r.status_code, 403)  # CSRF yok

    def test_hatali_is_yeniden_denenir(self):
        d = self.dagitim(); r = self.yap('excel', dag=d); i = r['J'][0]['id']
        with mock.patch.object(Q, 'xlsx', side_effect=RuntimeError('Aoi Sato')): self.isle()
        j = next(j for j in self.oku()['J'] if j['id'] == i); self.assertEqual((j['durum'], j['deneme']), ('Hata', 1)); self.assertNotIn('Sato', j['sonuc']); self.kuyruk.kontrol(); self.assertEqual(next(j for j in self.oku()['J'] if j['id'] == i)['durum'], 'Tamamlandı')
        self.sql("UPDATE aidexa_people.beden_is SET updated_at=now()-interval '8 days' WHERE id=%s", (i,)); self.kuyruk.kontrol(); self.assertEqual(self.istemci(self.per).get(f'{P}/is/{i}').status_code, 404)
        k = Q.Kuyruk(self.kuyruk.kapi, self.kuyruk.rapor_verisi, .2); self.yap('excel', dag=d); self.kuyruk.sira.get(); k.uyan()  # gerçek iş parçacığı: dakikalık kontrol bekleyen işi kendisi bulur
        for _ in range(50):
            if self.oku()['J'][0]['durum'] == 'Tamamlandı': break
            time.sleep(.1)
        else: self.fail('kuyruk çalışmadı')
        k.aralik = 1e9

    def test_anahtar_yoksa_ve_form_guvenligi(self):
        d = self.dagitim(); a = self.aile(d); self.assertEqual(self.app.test_client().post(F + '/ac', json={'t': a['tk']}).status_code, 403); self.assertEqual(self.app.test_client().post(F + '/ac', json={'t': a['tk']}, headers={'Origin': 'https://baska.test'}).status_code, 403)
        for t in ('', 'x' * 32, 5, None, a['tk'] + 'a'): self.assertEqual(self.aile_form('ac', 404, t=t), {'kod': 'gecersiz'})
        with mock.patch.object(self.kuyruk.kapi.hassas.kasa, 'yol', ''):
            self.oku(d, beklenen=503); self.assertEqual(self.aile_form('ac', 503, t=a['tk']), {'kod': 'hata'})
        self.assertEqual(self.tek(d, a['id'])['durum'], 'Beklemede')

    def test_denetim_kilitli_dosya_ve_adres(self):
        n = self.nokta(); d = self.dagitim()
        for son in ('Dağıtımda', 'Teslim Edildi'):  # yeniden açılmış form, dosya dağıtıma çıkınca kapanır
            a = self.aile(d); self.gonder(a, nokta=n); self.yap('yeniden_ac', dag=d, id=a['id'], gun='3', neden='ek'); self.yap('durum', dag=d, ids=[a['id']], yeni=son); self.assertEqual(self.tek(d, a['id'])['acik'], '')
            self.sql('UPDATE aidexa_people.beden_aile SET acik_gun=3 WHERE id=%s', (a['id'],)); self.assertEqual(self.aile_form('ac', t=a['tk'])['durum'], 'gonderilmis'); self.aile_form('gonder', 409, t=a['tk'], **form(nokta=n)); self.assertEqual(self.tek(d, a['id'])['durum'], son)
        a = self.aile(d); yeni = {'il': 'Isparta', 'ilce': 'Merkez', 'mah': 'Yeni Mah.'}; self.gonder(a, nokta=n, adres=yeni); self.yap('yeniden_ac', dag=d, id=a['id'], gun='3', neden='ek'); self.assertEqual(self.aile_form('ac', t=a['tk'])['aile']['mah'], 'Yeni Mah.')
        self.aile_form('gonder', t=a['tk'], **form(nokta=n)); x = self.tek(d, a['id']); self.assertEqual((x['yeniAdres'], x['durum']), ('Isparta / Merkez / Yeni Mah.', 'Kontrol Gerekli'))  # personel henüz bakmamıştı
        self.yap('form', dag=d, id=a['id'], duzelt=True, neden='ayak', form=form(fert(ayak='SHOE_39'))); self.assertEqual(self.tek(d, a['id'])['durum'], 'Kontrol Gerekli')  # yalnız ölçü düzeltmek adresi kontrolden düşürmez
        self.yap('kontrol_tamam', dag=d, id=a['id']); self.yap('yeniden_ac', dag=d, id=a['id'], gun='3', neden='ek'); self.aile_form('gonder', t=a['tk'], **form(nokta=n)); x = self.tek(d, a['id']); self.assertEqual((x['yeniAdres'], x['durum']), ('Isparta / Merkez / Yeni Mah.', 'Form Alındı'))

    def test_denetim_excel_sonrasi_pdf_ve_ad(self):
        n, n2 = self.nokta(), self.nokta('İkinci Nokta'); d = self.dagitim('personel'); a = self.aile(d); self.yap('nokta_ata', dag=d, ids=[a['id']], nokta=n); self.gonder(a); g = lambda **k: self.yap('aile_yukle', dag=d, yeni=[], guncelle=[{'id': a['id'], 'no': a['no'], 'ad': 'Mei Sato', 'tel': a['tel'], **k}])
        self.yap('pdf_yap', dag=d, nokta=n); g(nokta=n2); o = self.oku(d); x = o['A'][0]; self.assertEqual((x['nokta'], x['pdf'], o['R'][0]['bozuk'], x['uyeler'][0]['ad'], x['uyeler'][0]['ust']), (n2, False, [a['id']], 'Mei Sato', 'M'))
        self.assertEqual(self.yap('pdf_yap', dag=d, nokta=n2)['sonuc']['n'], 1); g(tel='0555 000 00 49', mah='Başka Mah.'); self.assertTrue(self.tek(d, a['id'])['pdf']); self.yap('durum', dag=d, ids=[a['id']], yeni='Teslim Edildi'); g(il='Burdur'); o = self.oku(d); self.assertEqual((o['A'][0]['pdf'], o['R'][0]['bozuk']), (True, [a['id']]))

    def test_denetim_duzeltme_ailenin_dilini_degistirmez(self):
        d = self.dagitim('personel'); a = self.aile(d); ar = {'not': 'لون غامق'}; self.gonder(a, fert(**ar), dil='ar'); self.yap('form', dag=d, id=a['id'], duzelt=True, neden='ayak', form=form(fert(ayak='SHOE_39', **ar), fert('Ren Sato', **{'not': 'Geniş kalıp'})))
        x = self.tek(d, a['id']); self.assertEqual((x['dil'], x['uyeler'][0]['cev'], aciklama(x['uyeler'][0], x['dil'], True), aciklama(x['uyeler'][1], x['dil'], True)), ('ar', '', 'Çeviri bekleniyor', 'Geniş kalıp'))

    def test_denetim_salt_okunur_baglanti_almaz(self):
        d = self.dagitim(); a = self.aile(d)
        with mock.patch.dict(self.app.extensions, {'aidexa_yetki_v1': lambda s: mock.Mock(uygulamalar=lambda: {aidexa.SLUG: {'beden-olculeri': 1}})}): r = self.istemci(self.per).get(P, query_string={'dag': d}).get_data(as_text=True)
        self.assertEqual([x['no'] for x in json.loads(r)['A']], [a['no']]); self.assertNotIn(a['tk'], r)

    def test_denetim_sure_pasif_beden_ve_pasif_temsilcilik(self):
        n = self.nokta(); d = self.dagitim(); a = self.aile(d); self.yap('mesaj_hazirla', dag=d, ids=[a['id']]); self.assertEqual(self.tek(d, a['id'])['bitis'], 0); self.aile_form('ac', t=a['tk']); b = self.tek(d, a['id'])['bitis']; self.assertAlmostEqual(b / 1000, time.time() + 7 * 86400, delta=60)
        for gun in (6, 8):  # form açıldıktan sonra işaretlenen ilk mesaj süreyi baştan başlatır, süre dolmuş olsa da
            self.sql("UPDATE aidexa_people.beden_aile SET mesaj=false,bitis=now()+make_interval(days=>7-%s) WHERE id=%s", (gun, a['id'])); self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='', tip=''); self.assertAlmostEqual(self.tek(d, a['id'])['bitis'] / 1000, time.time() + 7 * 86400, delta=60)
        b = self.tek(d, a['id'])['bitis']; self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='SMS', tip=''); self.assertEqual(self.tek(d, a['id'])['bitis'], b)  # ikinci mesaj süreyi uzatmaz
        self.sql("UPDATE aidexa_people.beden_aile SET bitis=now()-interval '1 day' WHERE id=%s", (a['id'],)); self.yap('mesaj_gonderildi', beklenen=409, dag=d, id=a['id'], kanal='', tip=''); self.sql("UPDATE aidexa_people.beden_aile SET mesaj=false,bag_kapali=true WHERE id=%s", (a['id'],)); self.yap('mesaj_gonderildi', beklenen=409, dag=d, id=a['id'], kanal='', tip='')
        self.sql("UPDATE aidexa_people.beden_aile SET mesaj=true,bag_kapali=false,bitis=now()+interval '1 day' WHERE id=%s", (a['id'],)); self.gonder(a, nokta=n); self.yap('yeniden_ac', dag=d, id=a['id'], gun='3', neden='ek')
        self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim'); B = self.oku()['B']['shoe']; self.yap('beden_yaz', liste='shoe', l=[{**x, 'aktif': x['k'] not in ('SHOE_38', 'SHOE_39')} for x in B]); self.aile_form('gonder', 400, t=a['tk'], **form(fert(ayak='SHOE_39'), nokta=n)); self.aile_form('gonder', t=a['tk'], **form(nokta=n))
        u = self.birim('Kapanan Temsilcilik', 'TEMSILCILIK'); bos = self.birim('Boş Temsilcilik', 'TEMSILCILIK'); p = self.kisi(u); self.roller[p] = {'portal-access', aidexa.ROL}; k = self.dagitim(birim=u, kim=p); self.sql('UPDATE aidexa_people.units SET active=false WHERE id=ANY(%s::uuid[])', ([u, bos],))
        o = self.oku(kim=self.yon); self.assertIn(k, [x['id'] for x in o['D']]); self.assertNotIn(bos, [x['id'] for x in o['birimler']])

    def test_denetim_tukenen_isler_yenileri_kapatmaz(self):
        d = self.dagitim(); self.addCleanup(self.sql, "DELETE FROM aidexa_people.beden_is WHERE ilgili='tükendi'")
        self.sql("INSERT INTO aidexa_people.beden_is(birim,dagitim,tur,ilgili,durum,deneme,updated_at) SELECT %s,%s,'excel','tükendi','Hata',5,now()-interval '1 day' FROM generate_series(1,201)", (self.t1, d)); self.yap('excel', dag=d); self.kuyruk.sira.get(); self.kuyruk.kontrol()
        self.assertEqual(self.oku()['J'][0]['durum'], 'Tamamlandı'); self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.beden_is WHERE ilgili='tükendi' AND deneme=5")[0][0], 201)


if __name__ == '__main__': unittest.main()
