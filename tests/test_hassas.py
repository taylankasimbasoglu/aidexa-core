"""EXA-121 hassas veri: şifreleme, doğrulama, erişim ve görüntüleme kaydı (veritabanı yerine küçük taklit; gerçek SQL test_hassas_postgres.py'de)."""
import copy, importlib.util, os, sys, tempfile, time, unittest
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from unittest import mock
from urllib.parse import unquote
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hassas_ornek as O
from aidexa_people import hassas as H
from aidexa_people.domain import Invalid, today

MISSING = [m for m in ('flask', 'psycopg', 'cryptography', 'PIL') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; ACR = 'aidexa-mfa'; SUB = 'ik-kisi'; P = '/panel/people-v1/admin/hr'
YAZ = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}


class Taklit:
    """hassas.py'nin kullandığı sorguları karşılayan bellek deposu; işlem hata verirse değişiklik geri alınır."""
    def __init__(self, yetki=None): self.yetki = yetki or {}; self.t = {'deger': {}, 'belge': {}, 'log': [], 'anahtar': set(), 'audit': []}; self.kayit_bozuk = False
    @contextmanager
    def tx(self):
        yedek = copy.deepcopy(self.t)
        try: yield self
        except BaseException: self.t = yedek; raise
    def audit(self, c, actor, target, action): self.t['audit'].append((actor, target, action))
    def execute(self, q, a=()):
        t = self.t; self.sonuc = []
        if 'yetki_duzeni' in q: self.sonuc = [{'durum': 'hazirlik'}]  # etkin düzen: tests/test_yetki_kapi.py
        elif 'staff_delegation' in q: pass  # devralınan yetki yok; gerçek kural tests/test_ik_ayar_postgres.py içindedir
        elif 'duty_assignment' in q:
            y = self.yetki.get(a[0], {}); ik, sag = y.get('ik'), y.get('saglik')
            self.sonuc = [dict(gor=int(ik is not None), yaz=ik and 'yaz' in ik, sil=ik and 'sil' in ik, saglik=int(sag is not None), saglik_yaz=sag and 'yaz' in sag, saglik_sil=sag and 'sil' in sag)]
        elif 'INSERT INTO aidexa_people.hassas_goruntuleme' in q:
            if self.kayit_bozuk:
                import psycopg
                raise psycopg.OperationalError('kayit yazilamadi')
            t['log'].append(a)
        elif 'FROM aidexa_people.hassas_goruntuleme' in q: self.sonuc = [dict(id=i, actor=x[0], subject=x[1], alan=x[2], kayit=x[3], at='', actor_ad='', subject_ad='') for i, x in enumerate(t['log'], 1)][::-1]
        elif 'FROM aidexa_people.hassas_anahtar' in q: self.sonuc = [{'x': 1}] * len(t['anahtar'] - set(a[0]))
        elif 'INTO aidexa_people.hassas_anahtar' in q: t['anahtar'].add(a[0])
        elif 'SELECT account_type' in q: self.sonuc = [{'account_type': 'staff'}] if a[0] != 'yok' else []
        elif 'INTO aidexa_people.hassas_deger' in q:
            e = t['deger'].get(a[:2]); r = dict(alan=a[1], anahtar_no=a[2], veri=a[3], version=e['version'] + 1 if e else 1, updated_at=''); t['deger'][a[:2]] = r; self.sonuc = [r]
        elif 'DELETE FROM aidexa_people.hassas_deger' in q: t['deger'].pop(a)
        elif 'FROM aidexa_people.hassas_deger' in q: self.sonuc = [r for k, r in t['deger'].items() if k == a or (len(a) == 1 and k[0] == a[0])]
        elif 'INTO aidexa_people.hassas_belge' in q: t['belge'][str(a[0])] = dict(zip(('id', 'subject', 'tur', 'bicim', 'boyut', 'anahtar_no', 'ad', 'veri'), a), created_at='')
        elif 'DELETE FROM aidexa_people.hassas_belge' in q: t['belge'].pop(str(a[0]))
        elif 'count(*) AS n FROM aidexa_people.hassas_belge' in q: self.sonuc = [{'n': len(t['belge'])}]
        elif 'aidexa_people.hassas_belge WHERE id' in q: self.sonuc = [r for r in t['belge'].values() if str(r['id']) == str(a[0]) and r['subject'] == a[1]]
        elif 'FROM aidexa_people.hassas_belge' in q: self.sonuc = [r for r in t['belge'].values() if r['subject'] == a[0]]
        elif "kind='kbelge'" in q: pass  # tanım yok: sabit on belge türü
        else: raise AssertionError(q)
        return self
    def fetchone(self): return self.sonuc[0] if self.sonuc else None
    def fetchall(self): return self.sonuc


class Dogrulama(unittest.TestCase):
    def test_tc(self):
        for _ in range(200):
            t = O.tc(); self.assertEqual(H.tc_kimlik(' ' + t[:3] + ' ' + t[3:]), t)
            for i in (9, 10):
                with self.assertRaises(Invalid): H.tc_kimlik(t[:i] + str((int(t[i]) + 1) % 10) + t[i + 1:])
        for bad in ('', None, 5, '0' * 11, O.tc()[:10], O.tc() + '1', 'a' * 11):
            with self.subTest(repr(bad)), self.assertRaises(Invalid): H.tc_kimlik(bad)
    def test_iban(self):
        for _ in range(100):
            v = O.iban(); self.assertEqual(H.iban(' '.join(v[i:i + 4] for i in range(0, 26, 4)).lower()), v)
            with self.assertRaises(Invalid): H.iban(v[:-1] + str((int(v[-1]) + 1) % 10))
        for bad in ('', None, 'TR' + '0' * 24, 'DE' + O.iban()[2:], O.iban()[:-1]):
            with self.subTest(repr(bad)), self.assertRaises(Invalid): H.iban(bad)
    def test_ucret_ondalik_kesin(self):
        self.assertEqual([H.ucret(x) for x in ('45000', '45000,5', ' 0.10 ', '999999999.99')], ['45000.00', '45000.50', '0.10', '999999999.99'])
        for bad in (45000, 45000.5, None, '', '0', '-5', '1e5', '1.234.567', '45000.555', 'NaN', '1' * 10):
            with self.subTest(repr(bad)), self.assertRaises(Invalid): H.ucret(bad)
    def test_saglik_alanlari(self):
        b = today().isoformat(); y = (today() + timedelta(days=1)).isoformat(); D = lambda k: H.ALANLAR[k][1]
        self.assertEqual(D('kan_grubu')({'grup': 'A Rh+', 'riza': True})['grup'], 'A Rh+'); D('saglik_muayenesi')({'son': b, 'gecerlilik': y}); D('pasaport')({'no': 'x00000', 'gecerlilik': y})
        self.assertIsNone(D('isg_egitimleri')([dict(ad='Temel İSG', sure='', alinis=b, tekrar=None)])[0]['tekrar'])
        for k, bad in (('kan_grubu', {'grup': 'A Rh+', 'riza': False}), ('kan_grubu', {'grup': 'C', 'riza': True}), ('saglik_muayenesi', {'son': y, 'gecerlilik': y}), ('saglik_muayenesi', {'son': b, 'gecerlilik': b}), ('renk_testi', y), ('engellilik', 'x'), ('engellilik', ['yok']), ('isg_egitimleri', []), ('isg_egitimleri', [{'ad': 'x'}])):
            with self.subTest(k), self.assertRaises(Invalid): D(k)(bad)
    @unittest.skipIf('PIL' in MISSING, 'Pillow yok')
    def test_belge(self):
        self.assertEqual([H.belge_coz(O.b64(x))[0] for x in (O.pdf(), O.png())], ['application/pdf', 'image/png'])
        for bad in (b'', b'<html></html>', b'MZ' + b'\0' * 50, O.png()[:40], b'\xff\xd8\xff\xe0bozuk', b'%PDF-1.4 yarim', b'%PDF-' + b'0' * H.BELGE_BAYT + b'%%EOF'):
            with self.subTest(bad[:8]), self.assertRaises(Invalid): H.belge_coz(O.b64(bad))
        with self.assertRaises(Invalid): H.belge_coz('%%%')
        for ad, bek in (('../../etc/passwd', 'passwd.pdf'), ('C:\\x\\Özgeçmiş (1).DOCX', 'Özgeçmiş (1).pdf'), ('a"\r\nX: y.pdf', 'a___X_ y.pdf'), ('...', 'belge.pdf'), ('a' * 300, 'a' * 100 + '.pdf')):
            with self.subTest(ad): self.assertEqual(H.belge_adi(ad, 'application/pdf'), bek)
    def test_sinir_nginx_varsayilanina_sigar(self): self.assertLess(H.BELGE_GOVDE, 1024 * 1024)


@unittest.skipIf('cryptography' in MISSING, 'cryptography yok')
class Sifreleme(unittest.TestCase):
    def setUp(self): d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.yol = os.path.join(d.name, 'anahtar')
    def test_gidis_donus_ve_baglam(self):
        k = H.Kasa(O.anahtar_yaz(self.yol, O.anahtar())); no, p = k.sifrele('t', 'a', 'k', b'gizli'); self.assertNotIn(b'gizli', p); self.assertNotEqual(p, k.sifrele('t', 'a', 'k', b'gizli')[1])
        self.assertEqual(k.ac(no, p, 't', 'a', 'k'), b'gizli')
        for baglam in (('x', 'a', 'k'), ('t', 'x', 'k'), ('t', 'a', 'x')):  # başka tablo, alan veya kişiye taşınan değer açılmaz
            with self.assertRaises(H.Kapali): k.ac(no, p, *baglam)
        for bozuk in (p[:-1], p[:-1] + bytes([p[-1] ^ 1]), b''):
            with self.assertRaises(H.Kapali): k.ac(no, bozuk, 't', 'a', 'k')
    def test_anahtar_yok_veya_bozuk(self):
        iyi = O.anahtar()
        for yol in ('', self.yol, os.path.dirname(self.yol)):
            with self.subTest(yol), self.assertRaises(H.Kapali): H.Kasa(yol).anahtarlar()
        for satir in ('', 'x', iyi[:-4], O.b64(b'\0' * 32), O.b64(b'k' * 16), iyi + '\n' + iyi, 'ğ'):
            with self.subTest(), self.assertRaises(H.Kapali) as e: H.Kasa(O.anahtar_yaz(self.yol, satir)).anahtarlar()
            for gizli in filter(None, (satir if len(satir) > 5 else '', self.yol)): self.assertNotIn(gizli, str(e.exception))
        for izin in (0o440, 0o404, 0o644):
            with self.subTest(oct(izin)), self.assertRaises(H.Kapali): H.Kasa(O.anahtar_yaz(self.yol, iyi, izin=izin)).anahtarlar()
    def test_dondurme(self):
        a, b = O.anahtar(), O.anahtar(); k = H.Kasa(O.anahtar_yaz(self.yol, a)); no, p = k.sifrele('t', 'a', 'k', b'x')
        O.anahtar_yaz(self.yol, b, a); yeni, _ = k.sifrele('t', 'a', 'k', b'x'); self.assertNotEqual(no, yeni); self.assertEqual(k.ac(no, p, 't', 'a', 'k'), b'x')
        O.anahtar_yaz(self.yol, b)
        with self.assertRaises(H.Kapali): k.ac(no, p, 't', 'a', 'k')


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class Uclar(unittest.TestCase):
    TAM = {'ik': ('yaz', 'sil'), 'saglik': ('yaz', 'sil')}
    ROLLER = (['portal-access', 'portal-admin'], ['portal-access', 'access-human-resources'])
    def setUp(self): d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.yol = O.anahtar_yaz(os.path.join(d.name, 'anahtar'), O.anahtar())
    def istemci(self, roller, yetki=None, store=None, yas=10, yol=None):
        from flask import Flask
        from aidexa_people.api import register
        s = store or Taklit({SUB: yetki} if yetki is not None else {}); app = Flask('t'); app.secret_key = 'test'; app.logger.disabled = True; app.config['MAX_CONTENT_LENGTH'] = 16384
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1', H.ORTAM: self.yol if yol is None else yol}):
            register(app, s, lambda: set(roller), lambda: {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - yas}, lambda x: True, ACR, public_origin=ORIGIN)
        c = app.test_client(); c.depo = s
        with c.session_transaction() as o: o.update(sub=SUB, access_token='at', csrf='c' * 32)
        return c
    def yaz(self, c, alan, deger, version=None, sub='u1'): return c.put(P + '/people/%s/hassas/%s' % (sub, alan), json=dict(version=version, deger=deger), headers=YAZ)
    def yukle(self, c, tur='diploma', b=None, sub='u1', ident=None): return c.put(P + '/people/%s/hassas/belge/%s' % (sub, ident or uuid4()), json=dict(tur=tur, ad='Belge.pdf', icerik=O.b64(b or O.pdf())), headers=YAZ)
    def sil(self, c, ident, sub='u1'): return c.delete(P + '/people/%s/hassas/belge/%s' % (sub, ident), json={}, headers=YAZ)

    def test_iki_rolde_akis_ve_kayit(self):
        for roller in self.ROLLER:
            with self.subTest(roller[1]):
                c = self.istemci(roller, self.TAM); t = O.tc(); self.assertEqual(self.yaz(c, 'tc_kimlik_no', t).get_json(), {'alan': 'tc_kimlik_no', 'version': 1})
                r = c.get(P + '/people/u1/hassas'); self.assertEqual(r.get_json()['alanlar']['tc_kimlik_no']['maske'], '•••••••' + t[-4:]); self.assertNotIn(t, r.get_data(as_text=True)); self.assertEqual(c.depo.t['log'], [])
                r = c.get(P + '/people/u1/hassas/tc_kimlik_no'); self.assertEqual(r.get_json()['deger'], t); self.assertIn('no-store', r.headers['Cache-Control']); self.assertEqual(c.depo.t['log'], [(SUB, 'u1', 'tc_kimlik_no', None)])
                self.assertNotIn(t, repr(c.depo.t['audit']) + repr(c.depo.t['log'])); self.assertNotIn(t.encode(), c.depo.t['deger']['u1', 'tc_kimlik_no']['veri'])
                self.assertEqual(self.yaz(c, 'tc_kimlik_no', O.tc()).status_code, 409); self.assertEqual(self.yaz(c, 'tc_kimlik_no', None, 1).get_json()['version'], None); self.assertEqual(c.get(P + '/people/u1/hassas/tc_kimlik_no').status_code, 404)
                self.assertEqual(self.yaz(c, 'bilinmeyen', 'x').status_code, 404); self.assertEqual(self.yaz(c, 'tc_kimlik_no', '1').status_code, 400)
    def test_rol_tek_basina_yetmez(self):
        for roller in self.ROLLER:
            with self.subTest(roller[1]):
                c = self.istemci(roller)
                for r in (c.get(P + '/people/u1/hassas'), c.get(P + '/people/u1/hassas/iban'), c.get(P + '/people/u1/hassas/belge/' + str(uuid4())), self.yaz(c, 'iban', O.iban()), self.yukle(c), self.sil(c, uuid4())):
                    self.assertEqual(r.status_code, 403); self.assertIn('görev yetkisi', r.get_json()['error'])
                self.assertEqual(c.depo.t['deger'], {})
        for roller, yas in ((['portal-access'], 10), (['portal-access', 'access-fleet-management'], 10), (self.ROLLER[0], 7300), (self.ROLLER[1], 7300)):  # görev yetkisi de rolün ve taze MFA'nın yerini tutmaz
            c = self.istemci(roller, self.TAM, yas=yas); self.assertEqual(c.get(P + '/people/u1/hassas').status_code, 403)
    def test_yeni_personel_formu(self):
        for roller in self.ROLLER:
            with self.subTest(roller[1]):
                yol = P + '/hassas/yeni'; self.assertEqual(self.istemci(roller).get(yol).status_code, 403); o = self.istemci(roller, self.TAM).get(yol).get_json(); self.assertEqual((o['alanlar'], o['belgeler'], len(o['turler']), o['yetki']['saglik_yaz']), ({}, [], 10, True))
                o = self.istemci(roller, {'ik': ()}).get(yol).get_json(); self.assertEqual((o['yetki']['gor'], o['yetki']['yaz'], len(o['turler'])), (True, False, 9)); self.assertEqual(self.istemci(roller, self.TAM, yol='').get(yol).status_code, 503)
    def test_saglik_ayri_yetki(self):
        for roller in self.ROLLER:
            with self.subTest(roller[1]):
                s = Taklit({SUB: self.TAM}); c = self.istemci(roller, store=s); self.yaz(c, 'iban', O.iban()); self.yaz(c, 'engellilik', 'yok'); self.yukle(c, 'saglik_raporu'); i = next(iter(s.t['belge']))
                s.yetki[SUB] = {'ik': ('yaz', 'sil')}; o = c.get(P + '/people/u1/hassas').get_json(); self.assertEqual((list(o['alanlar']), o['belgeler']), (['iban'], [])); self.assertNotIn('saglik_raporu', [t['tur'] for t in o['turler']])
                for r in (c.get(P + '/people/u1/hassas/engellilik'), self.yaz(c, 'engellilik', 'yok', 1), self.yukle(c, 'saglik_raporu'), c.get(P + '/people/u1/hassas/belge/' + i), self.sil(c, i)): self.assertEqual(r.status_code, 403)
                s.yetki[SUB] = {'saglik': ()}; self.assertEqual(list(c.get(P + '/people/u1/hassas').get_json()['alanlar']), ['engellilik']); self.assertEqual(c.get(P + '/people/u1/hassas/iban').status_code, 403); self.assertEqual(c.get(P + '/people/u1/hassas/engellilik').status_code, 200)
    def test_yalniz_gorme_yetkisi_yazmaz(self):
        s = Taklit({SUB: self.TAM}); c = self.istemci(self.ROLLER[1], store=s); self.yukle(c); i = next(iter(s.t['belge'])); s.yetki[SUB] = {'ik': (), 'saglik': ()}
        self.assertEqual([self.yaz(c, 'iban', O.iban()).status_code, self.yukle(c).status_code, self.sil(c, i).status_code, c.get(P + '/people/u1/hassas').status_code], [403, 403, 403, 200])
    def test_kendi_kaydina_yazamaz(self):
        for roller in self.ROLLER:
            for sub in (SUB, SUB.upper()):
                with self.subTest((roller[1], sub)):
                    c = self.istemci(roller, self.TAM)
                    for r in (self.yaz(c, 'ucret_brut', '99999', sub=sub), self.yukle(c, sub=sub), self.sil(c, uuid4(), sub)): self.assertEqual(r.status_code, 403); self.assertIn('Kendi', r.get_json()['error'])
                    self.assertEqual((c.depo.t['deger'], c.depo.t['belge']), ({}, {}))
    def test_kayit_yazilamazsa_deger_verilmez(self):
        c = self.istemci(self.ROLLER[0], self.TAM); v = O.iban(); self.yaz(c, 'iban', v); self.yukle(c); c.depo.kayit_bozuk = True
        for yol in ('iban', 'belge/' + next(iter(c.depo.t['belge']))):
            r = c.get(P + '/people/u1/hassas/' + yol); self.assertEqual(r.status_code, 503); self.assertNotIn(v, r.get_data(as_text=True)); self.assertNotIn(b'%PDF', r.data)
    def test_anahtar_yoksa_kapali(self):
        for yol in ('', '/yok/anahtar'):
            c = self.istemci(self.ROLLER[0], self.TAM, yol=yol)
            for r in (c.get(P + '/people/u1/hassas'), self.yaz(c, 'iban', O.iban()), self.yukle(c)): self.assertEqual(r.status_code, 503); self.assertIn('kapalı', r.get_json()['error'])
            self.assertEqual((c.depo.t['deger'], c.depo.t['belge'], c.depo.t['audit']), ({}, {}, []))
    def test_yanlis_anahtar_dosyasi_yazmaz(self):
        c = self.istemci(self.ROLLER[0], self.TAM); self.yaz(c, 'iban', O.iban()); O.anahtar_yaz(self.yol, O.anahtar())
        self.assertEqual([self.yaz(c, 'ucret_brut', '5').status_code, c.get(P + '/people/u1/hassas/iban').status_code], [503, 503]); self.assertEqual(c.depo.t['log'], [])
    def test_belge(self):
        c = self.istemci(self.ROLLER[1], self.TAM); buyuk = O.pdf()[:-6] + b'\n' * (H.BELGE_BAYT - len(O.pdf())) + b'%%EOF\n'
        i = str(uuid4()); self.assertEqual(self.yukle(c, b=buyuk, ident=i).status_code, 200); self.assertEqual(self.yukle(c, b=buyuk + b' ').status_code, 400); self.assertNotIn(b'%PDF', c.depo.t['belge'][i]['veri'])
        r = c.get(P + '/people/u1/hassas/belge/' + i); self.assertEqual(r.data, buyuk); self.assertEqual(r.headers['Content-Disposition'], 'attachment; filename=Belge.pdf'); self.assertEqual(r.headers['X-Content-Type-Options'], 'nosniff'); self.assertIn('no-store', r.headers['Cache-Control'])
        self.assertEqual([x[:3] for x in c.depo.t['log']], [(SUB, 'u1', 'belge:diploma')]); self.assertEqual(c.get(P + '/people/u2/hassas/belge/' + i).status_code, 404)
        self.assertEqual(self.yukle(c, b=b'<svg/>').status_code, 400); self.assertEqual(self.sil(c, i).status_code, 200); self.assertEqual(c.depo.t['belge'], {})
    def test_turkce_adli_belge_iner(self):
        c = self.istemci(self.ROLLER[1], self.TAM); i = str(uuid4()); ad = 'İşe giriş tutanağı.pdf'
        self.assertEqual(c.put(P + '/people/u1/hassas/belge/' + i, json=dict(tur='diploma', ad=ad, icerik=O.b64(O.pdf())), headers=YAZ).status_code, 200)
        r = c.get(P + '/people/u1/hassas/belge/' + i); self.assertEqual((r.status_code, r.data), (200, O.pdf()))
        b = r.headers['Content-Disposition']; b.encode('latin-1'); self.assertEqual(unquote(b.split("filename*=UTF-8''")[1]), ad)
    def test_goruntuleme_kaydi_yalniz_portal_yoneticisine(self):
        s = Taklit({SUB: self.TAM}); ik = self.istemci(self.ROLLER[1], store=s); self.yaz(ik, 'iban', O.iban()); ik.get(P + '/people/u1/hassas/iban'); yol = '/panel/people-v1/admin/hassas/goruntulemeler'
        self.assertEqual(ik.get(yol).status_code, 403); r = self.istemci(self.ROLLER[0], store=s).get(yol + '?subject=u1').get_json()['items'][0]; self.assertEqual((r['actor'], r['subject'], r['alan_ad']), (SUB, 'u1', 'IBAN'))
        self.assertEqual(self.istemci(self.ROLLER[0], store=s).get(yol + '?once=x').status_code, 400)
    def test_yazma_csrf_ister(self):
        c = self.istemci(self.ROLLER[0], self.TAM)
        for h in ({}, {**YAZ, 'Origin': 'https://evil.test'}): self.assertEqual(c.put(P + '/people/u1/hassas/iban', json=dict(version=None, deger=O.iban()), headers=h).status_code, 403)


if __name__ == '__main__': unittest.main()
