"""EXA-121 hassas veri kabul: gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, sys, tempfile, unittest
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hassas_ornek as O
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Missing, today
from aidexa_people.hassas import Hassas, Kapali, Kasa


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class HassasPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):  # kullanılmış anahtarın kimliği veritabanında kalır; bütün testler aynı dosyayı kullanır
        cls.dizin = tempfile.TemporaryDirectory(); cls.yol = O.anahtar_yaz(os.path.join(cls.dizin.name, 'anahtar'), O.anahtar()); cls.owner = os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']
    @classmethod
    def tearDownClass(cls):
        import psycopg
        with psycopg.connect(cls.owner) as c:
            for t in ('deger', 'belge', 'anahtar'): c.execute('DELETE FROM aidexa_people.hassas_' + t)
            c.execute("DELETE FROM aidexa_people.duty_assignment WHERE duty_code IN ('ik','isg')"); c.execute("DELETE FROM aidexa_people.duty WHERE code IN ('ik','isg')")
        cls.dizin.cleanup()
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.h = Hassas(self.s, Kasa(self.yol)); self.units = [u for u in self.s.list_units() if u['active']][:2]
        from aidexa_people.titles import Titles
        self.title = str(Titles(self.s).catalog()['items'][0]['id']); self.ik, self.u = self.kisi(), self.kisi()
    def kisi(self, unit=0):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=str(self.units[unit]['id']), start='2020-01-01', type='staff', active=True, version=None, titleIds=[self.title])); return sub
    def yetki(self, sub, kod='ik', birim=None, saglik=False, bas=0, son=None, aktif=True, yaz=True):
        """Görev tanımı ve atama sahip bağlantısıyla yazılır: sağlık izni panelden verilemez. Tanım her çağrıda yeniden ayarlanır."""
        import psycopg
        with psycopg.connect(self.owner) as c:
            c.execute('INSERT INTO aidexa_people.duty(code,name,health,active,can_edit,can_delete) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(code) DO UPDATE SET health=EXCLUDED.health,active=EXCLUDED.active,can_edit=EXCLUDED.can_edit,can_delete=EXCLUDED.can_delete', (kod, 'Test ' + kod, saglik, aktif, yaz, yaz))
            c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,unit_id,starts,ends,reason,assigned_by) VALUES(%s,%s,%s,%s,%s,%s,'Deneme','test')", (uuid4(), sub, kod, birim, today() + timedelta(days=bas), None if son is None else today() + timedelta(days=son)))

    def test_yaz_goster_sil(self):
        self.yetki(self.ik); t = O.tc(); self.assertEqual(self.h.yaz(self.ik, self.u, 'tc_kimlik_no', dict(version=None, deger=t))['version'], 1)
        with self.assertRaises(Conflict): self.h.yaz(self.ik, self.u, 'tc_kimlik_no', dict(version=None, deger=t))
        self.assertEqual(self.h.yaz(self.ik, self.u, 'tc_kimlik_no', dict(version=1, deger=t))['version'], 2); self.assertEqual(self.h.goster(self.ik, self.u, 'tc_kimlik_no')['deger'], t)
        with self.s.tx() as c:
            r = c.execute('SELECT veri,anahtar_no FROM aidexa_people.hassas_deger WHERE subject=%s', (self.u,)).fetchone(); self.assertNotIn(t.encode(), bytes(r['veri']))
        import psycopg
        with psycopg.connect(self.owner) as c:  # uygulama rolü denetim kaydını okuyamaz, yalnız ekler
            self.assertEqual([x[0] for x in c.execute("SELECT action FROM aidexa_people.audit WHERE target=%s AND action LIKE 'hassas%%'", (self.u,)).fetchall()], ['hassas.yaz:tc_kimlik_no'] * 2)
        k = self.h.goruntulemeler(self.u)['items']; self.assertEqual([(x['actor'], x['alan'], x['actor_ad']) for x in k], [(self.ik, 'tc_kimlik_no', 'T P')]); self.assertEqual(self.h.goruntulemeler(self.u, str(k[0]['id']))['items'], [])
        self.h.yaz(self.ik, self.u, 'tc_kimlik_no', dict(version=2, deger=None))
        with self.assertRaises(Missing): self.h.goster(self.ik, self.u, 'tc_kimlik_no')

    def test_yetki_suresi_kapsami_ve_durumu(self):
        gor = lambda s: self.h.ozet(s, self.u)
        with self.assertRaises(Forbidden): gor(self.ik)
        for kw in (dict(bas=1), dict(bas=-5, son=-1), dict(kod='test_' + uuid4().hex[:8]), dict(birim=self.units[1]['id'])):
            s = self.kisi(); self.yetki(s, **kw)
            with self.subTest(kw), self.assertRaises(Forbidden): gor(s)
        s = self.kisi(); self.yetki(s, birim=self.units[0]['id'], son=0); y = gor(s)['yetki']; self.assertTrue(y['gor'] and y['yaz'] and not y['saglik'])
        self.yetki(self.kisi(), aktif=False)
        with self.assertRaises(Forbidden): gor(s)
        self.yetki(self.kisi(), yaz=False); self.assertFalse(gor(s)['yetki']['yaz'])
        with self.assertRaises(Forbidden): self.h.yaz(s, self.u, 'iban', dict(version=None, deger=O.iban()))

    def test_yeni_kayit_formu_yetkisi(self):
        with self.assertRaises(Forbidden): self.h.yeni(self.ik)
        s = self.kisi(); self.yetki(s, birim=self.units[0]['id']); self.assertTrue(self.h.yeni(s)['yetki']['yaz'])

    def test_ayrilan_kisinin_yetkisi_gecersiz(self):
        self.yetki(self.ik); self.h.ozet(self.ik, self.u)
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.person_detail(subject,leave_date,updated_by) VALUES(%s,%s,'test')", (self.ik, today() - timedelta(days=1)))
        with self.assertRaises(Forbidden): self.h.ozet(self.ik, self.u)

    def test_saglik_izni(self):
        self.yetki(self.ik); d = dict(version=None, deger='yok')
        with self.assertRaises(Forbidden): self.h.yaz(self.ik, self.u, 'engellilik', d)
        isg = self.kisi(); self.yetki(isg, 'isg', saglik=True); self.h.yaz(isg, self.u, 'engellilik', d); self.assertEqual(list(self.h.ozet(isg, self.u)['alanlar']), ['engellilik'])
        with self.assertRaises(Forbidden): self.h.goster(self.ik, self.u, 'engellilik')
        with self.assertRaises(Forbidden): self.h.yaz(isg, self.u, 'iban', dict(version=None, deger=O.iban()))

    def test_kendi_kaydi(self):
        self.yetki(self.ik)
        with self.assertRaises(Forbidden): self.h.yaz(self.ik, self.ik, 'ucret_brut', dict(version=None, deger='5'))

    def test_belge(self):
        self.yetki(self.ik); i = str(uuid4()); self.h.belge_ekle(self.ik, self.u, i, dict(tur='diploma', ad='Diplomam.png', icerik=O.b64(O.png())))
        self.assertEqual(self.h.belge_indir(self.ik, self.u, i), ('Diplomam.png', 'image/png', O.png())); self.assertEqual(str(self.h.goruntulemeler(self.u)['items'][0]['kayit']), i); self.assertEqual(self.h.ozet(self.ik, self.u)['belgeler'][0]['ad'], 'Diplomam.png')
        with self.assertRaises(Missing): self.h.belge_indir(self.ik, self.kisi(), i)
        self.h.belge_sil(self.ik, self.u, i)
        with self.assertRaises(Missing): self.h.belge_indir(self.ik, self.u, i)

    def test_goruntuleme_kaydi_degismez(self):
        import psycopg
        self.yetki(self.ik); self.h.yaz(self.ik, self.u, 'iban', dict(version=None, deger=O.iban())); self.h.goster(self.ik, self.u, 'iban')
        for q in ("UPDATE aidexa_people.hassas_goruntuleme SET actor='x'", 'DELETE FROM aidexa_people.hassas_goruntuleme', 'TRUNCATE aidexa_people.hassas_goruntuleme', "UPDATE aidexa_people.hassas_belge SET tur='x'", 'DELETE FROM aidexa_people.hassas_anahtar'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with self.s.tx() as c: c.execute(q)
        self.assertEqual(len(self.h.goruntulemeler(self.u)['items']), 1)

    def test_yanlis_anahtar_yazmaz(self):
        self.yetki(self.ik); self.h.yaz(self.ik, self.u, 'iban', dict(version=None, deger=O.iban())); baska = Hassas(self.s, Kasa(O.anahtar_yaz(self.yol + '2', O.anahtar())))
        with self.assertRaises(Kapali): baska.yaz(self.ik, self.u, 'ucret_brut', dict(version=None, deger='5'))
        with self.assertRaises(Kapali): baska.goster(self.ik, self.u, 'iban')
        self.assertEqual(self.h.goruntulemeler(self.u)['items'], [])


if __name__ == '__main__': unittest.main()
