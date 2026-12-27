"""A-272 kabul: gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import base64, os, sys, tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hassas_ornek as O
from aidexa_people import anahtar_yedek as Y
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, today
from aidexa_people.hassas import Hassas, Kapali, Kasa
PAROLA = 'deneme parolası 42'; YON = 'test-yonetici'


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class AnahtarYedekPostgres(unittest.TestCase):
    def sahip(self, q, *a):
        import psycopg
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            r = c.execute(q, a or None); return r.fetchall() if r.description else None
    def temizle(self):
        for q in ('DELETE FROM aidexa_people.hassas_yedek', "DELETE FROM aidexa_people.theme_notification_read WHERE notification_id IN (SELECT id FROM aidexa_people.theme_notification WHERE kind LIKE 'hassas.%')", "DELETE FROM aidexa_people.theme_notification WHERE kind LIKE 'hassas.%'",
                  'DELETE FROM aidexa_people.hassas_deger', 'DELETE FROM aidexa_people.hassas_belge', 'DELETE FROM aidexa_people.hassas_anahtar', "DELETE FROM aidexa_people.duty_assignment WHERE duty_code='ik'", "DELETE FROM aidexa_people.duty WHERE code='ik'"): self.sahip(q)
    def setUp(self):
        self.temizle(); self.addCleanup(self.temizle); d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.yol = os.path.join(d.name, 'anahtar'); self.k1 = O.anahtar(); O.anahtar_yaz(self.yol, self.k1)
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.h = Hassas(self.s, Kasa(self.yol)); self.y = Y.AnahtarYedek(self.s, self.h)
        from aidexa_people.titles import Titles
        self.title = str(Titles(self.s).catalog()['items'][0]['id']); self.unit = str([u for u in self.s.list_units() if u['active']][0]['id'])
    def kisi(self, ad='Ren'):
        sub = 'test-' + uuid4().hex; self.s.put_person('test-admin', sub, dict(first=ad, last='Kobayashi', title='', unitId=self.unit, start='2020-01-01', type='staff', active=True, version=None, titleIds=[self.title])); return sub
    def degistir(self, *k):
        os.unlink(self.yol); O.anahtar_yaz(self.yol, *k)
    def bild(self): return [r[0] for r in self.sahip("SELECT kind FROM aidexa_people.theme_notification WHERE kind LIKE 'hassas.%' ORDER BY id")]
    def gor(self, sub=YON):
        with self.s.tx() as c: return [r['kind'] for r in self.y.bildirimler(c, sub)]
    def durum(self): return self.y.listele(YON)['durum']
    def ekle(self, sub, saglik=False, bas=None): return self.y.kisi_ekle(YON, str(uuid4()), dict(subject=sub, saglik=saglik, baslangic=(bas or today()).isoformat()))

    def test_yedek_denetim_ve_anahtar_degisimi(self):
        d = self.durum(); self.assertEqual((d['calisiyor'], d['yedek'], d['denetim']), (True, None, None))
        ad, f = self.y.yedekle(YON, {'parola': PAROLA}); self.assertRegex(ad, r'^aidexa-anahtar-yedegi-\d{4}-\d\d-\d\d\.yedek$'); self.assertEqual(Y.coz(f, PAROLA), [k for _, k in self.h.kasa.anahtarlar()])
        d = self.durum(); self.assertIsNotNone(d['yedek']); self.assertIsNone(d['denetim']); self.assertEqual(self.gor(), ['hassas.yedek'])
        g = lambda dosya, p=PAROLA: self.y.denetle(YON, {'dosya': base64.b64encode(dosya).decode(), 'parola': p})
        r = g(f, 'baska parola 77'); self.assertFalse(r['dogru']); self.assertIsNone(self.durum()['denetim'])  # yazım hatası durumu bozmaz
        self.assertEqual(g(f), {'dogru': True, 'ileti': 'Yedek doğru. Sunucudaki anahtarla aynı.'}); self.assertTrue(self.durum()['denetim']['dogru'])
        self.degistir(O.anahtar(), self.k1); d = self.durum(); self.assertEqual((d['yedek'], d['eskiYedek']), (None, True)); self.assertFalse(g(f)['dogru'])
        kayit = str(self.sahip('SELECT * FROM aidexa_people.hassas_yedek')) + str(self.sahip("SELECT * FROM aidexa_people.audit WHERE target='anahtar'")) + str(self.sahip("SELECT * FROM aidexa_people.theme_notification WHERE kind LIKE 'hassas.%'"))
        for gizli in (PAROLA, 'baska parola 77', self.k1 if isinstance(self.k1, str) else base64.b64encode(self.k1).decode()): self.assertNotIn(gizli, kayit)
        self.assertEqual([x[0] for x in self.sahip('SELECT sonuc FROM aidexa_people.hassas_yedek ORDER BY id')], ['tamam', 'acilamadi', 'tamam', 'farkli'])

    def test_kayit_yazilamazsa_dosya_verilmez(self):
        from unittest import mock
        with mock.patch('aidexa_people.anahtar_yedek.bildir', side_effect=RuntimeError), self.assertRaises(RuntimeError): self.y.yedekle(YON, {'parola': PAROLA})
        self.assertIsNone(self.durum()['yedek'])

    def test_eksik_anahtarin_yedegi_alinmaz(self):
        with self.s.tx() as c: self.h.sifrele(c, 'hassas_deger', 'iban', 'x', b'1')
        self.degistir(O.anahtar()); self.assertFalse(self.durum()['calisiyor'])
        with self.assertRaises(Kapali): self.y.yedekle(YON, {'parola': PAROLA})
        self.assertEqual(self.y.hatirlat(), {'keyReminders': 0}); self.assertEqual(Y.AnahtarYedek(self.s, Hassas(self.s, Kasa(''))).hatirlat(), {'keyReminders': 0})

    def test_uygulama_hesabi_kaydi_degistiremez(self):
        import psycopg
        self.y.yedekle(YON, {'parola': PAROLA})
        for q in ('DELETE FROM aidexa_people.hassas_yedek', "UPDATE aidexa_people.hassas_yedek SET actor='x'"):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q)

    def test_kisi_ekle_kaldir_ve_saglik(self):
        a, b, u = self.kisi(), self.kisi('Yui'), self.kisi('Haruto')
        with self.assertRaises(Forbidden): self.h.ozet(a, u)
        self.ekle(a); self.ekle(b, True); y = self.h.ozet(a, u)['yetki']; self.assertTrue(y['gor'] and y['yaz'] and y['sil']); self.assertFalse(y['saglik'] or y['saglik_yaz'])
        y = self.h.ozet(b, u)['yetki']; self.assertTrue(y['saglik'] and y['saglik_yaz'] and y['saglik_sil'])
        self.h.yaz(b, u, 'engellilik', dict(version=None, deger='yok'))
        with self.assertRaises(Forbidden): self.h.goster(a, u, 'engellilik')
        with self.assertRaises(Conflict): self.ekle(a, True)
        with self.assertRaises(Invalid): self.ekle('yok-boyle-biri')
        L = {x['subject']: x for x in self.y.listele(YON)['kisiler']}; self.assertEqual((L[a]['health'], L[b]['health'], L[a]['name']), (False, True, 'Ren Kobayashi'))
        from aidexa_people.duties import Duties
        D = Duties(self.s); D.end(YON, str(L[b]['id']), {'version': L[b]['version']})
        with self.assertRaises(Forbidden): self.h.ozet(b, u)
        self.assertEqual([x['subject'] for x in self.y.listele(YON)['kisiler']], [a]); self.assertIn(a, [str(x['subject']) for x in D.listing()['assignments']])  # Görev Yetkileri ile aynı kayıt
        s = self.kisi(); self.ekle(s, bas=today() + timedelta(days=2))
        with self.assertRaises(Forbidden): self.h.ozet(s, u)

    def test_saglik_secimi_yalniz_ik_gorevinde_ve_vekile_gecmez(self):
        import psycopg
        from aidexa_people.yetki import GOREV_IK
        a, v, u = self.kisi(), self.kisi('Yui'), self.kisi('Haruto'); self.ekle(a, True); i = uuid4(); t = today()
        self.sahip("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends,status,created_by) VALUES(%s,%s,%s,'other',%s,%s,'active',%s)", i, a, v, t, t, a)
        self.addCleanup(self.sahip, 'DELETE FROM aidexa_people.staff_delegation WHERE id=%s', i)
        self.sahip("INSERT INTO aidexa_people.vekalet_yetki(source,ref,principal,deputy,items,updated_by) VALUES('manual',%s,%s,%s,%s,'test')", i, a, v, [GOREV_IK]); self.addCleanup(self.sahip, 'DELETE FROM aidexa_people.vekalet_yetki WHERE ref=%s', i)
        y = self.h.ozet(v, u)['yetki']; self.assertTrue(y['gor']); self.assertFalse(y['saglik'] or y['saglik_yaz'] or y['sil'])
        with self.assertRaises(Forbidden): self.h.yaz(v, u, 'engellilik', dict(version=None, deger='yok'))
        self.assertEqual([(x['deputy'], x['principal_name']) for x in self.y.listele(YON)['vekiller']], [(v, 'Ren Kobayashi')])
        kod = 'test_' + uuid4().hex[:8]; self.sahip("INSERT INTO aidexa_people.duty(code,name) VALUES(%s,'Deneme')", kod); self.addCleanup(self.sahip, 'DELETE FROM aidexa_people.duty WHERE code=%s', kod)
        with self.assertRaises(psycopg.errors.CheckViolation): self.sahip("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by,health) VALUES(%s,%s,%s,%s,'x','x',true)", uuid4(), a, kod, t)

    def test_pasif_ve_birimli_tanim(self):
        a = self.kisi(); self.ekle(a); self.sahip("UPDATE aidexa_people.duty SET active=false WHERE code='ik'")
        with self.assertRaises(Conflict): self.ekle(self.kisi())
        self.assertFalse(self.y.listele(YON)['gorev']['etkin']); self.sahip("UPDATE aidexa_people.duty SET active=true,scope='birim' WHERE code='ik'")
        with self.assertRaises(Conflict): self.ekle(self.kisi())

    def test_hatirlatmalar(self):
        an = datetime.now(timezone.utc); gun = lambda n: an + timedelta(days=n)
        self.assertEqual([self.y.hatirlat(an)['keyReminders'], self.y.hatirlat(an)['keyReminders'], self.y.hatirlat(gun(8))['keyReminders']], [1, 0, 1]); self.assertEqual(self.bild(), ['hassas.yedek_yok'] * 2)
        self.assertEqual(self.gor(), ['hassas.yedek_yok'])  # aynısından bir tane görünür
        self.y.yedekle(YON, {'parola': PAROLA}); self.assertEqual(self.gor(), ['hassas.yedek'])  # karşılanan hatırlatma görünmez
        self.assertEqual(self.y.hatirlat(gun(89))['keyReminders'], 0); self.assertEqual(self.y.hatirlat(gun(91))['keyReminders'], 1); self.assertEqual(self.bild()[-1], 'hassas.denetim_zamani')
        self.sahip("UPDATE aidexa_people.hassas_yedek SET at=at-interval '91 days'"); self.assertIn('hassas.denetim_zamani', self.gor())
        self.sahip("UPDATE aidexa_people.hassas_yedek SET at=at-interval '300 days'"); self.y.hatirlat(an); self.assertEqual(self.bild()[-1], 'hassas.yenileme_zamani')
        n = self.bild().count('hassas.yenileme_zamani'); self.y.hatirlat(an); self.assertEqual(self.bild().count('hassas.yenileme_zamani'), n)
        from aidexa_people.theme_logo import ThemeLogo
        i = self.sahip("SELECT max(id) FROM aidexa_people.theme_notification WHERE kind='hassas.yedek'")[0][0]; ThemeLogo(self.s).mark_read(YON, i)
        self.assertNotIn('hassas.yedek', self.gor()); self.assertIn('hassas.yedek', self.gor('baska-yonetici'))  # okundu işareti kişi başına


if __name__ == '__main__': unittest.main()
