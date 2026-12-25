"""EXA-121: örnek personel yüklemesi gerçek PostgreSQL'de (CI, tek kullanımlık veritabanı)."""
import os, unittest
from PIL import Image
from aidexa_people import ornek_personel as O
from aidexa_people.db import Store
from aidexa_people.personnel import Personnel
from aidexa_people.vehicle import Vehicle


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class OrnekPersonelPostgres(unittest.TestCase):
    def test_load_is_repeatable_and_keeps_edits(self):
        s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); p = Personnel(s); liste = O.kisiler(); tablo = Image.open(O.resim_dosyasi()); self.addCleanup(tablo.close)
        self.addCleanup(self.sil, s)
        isler = O.hazirla(s, liste); self.assertEqual(len(isler), 160); self.assertEqual(len({k['sicil'] for k in isler}), 160)
        O.yukle(s, isler, tablo)
        say = lambda q: s_one(s, q)
        self.assertEqual(say("SELECT count(*) AS n FROM aidexa_people.person_detail WHERE subject LIKE 'ornek-%%'"), 160)
        self.assertEqual(say("SELECT count(*) AS n FROM aidexa_people.person_photo WHERE subject LIKE 'ornek-%%'"), 160)
        self.assertEqual(say("SELECT count(*) AS n FROM aidexa_people.src_certificate WHERE subject LIKE 'ornek-%%'"), sum(k['arac'] and not k['ayrilis'] for k in isler))
        # Bölümü olan her birimde kişi vardır; yalnız başında kişi bulunmayan üst birimler boştur.
        self.assertEqual(say("SELECT count(*) AS n FROM aidexa_people.units u WHERE u.active AND u.code IN ('IKM','IDM','MIFM','BIM','KIM','PEM','YHM','LDM','UFM','AKM','KGM','BTM','3407','3425','3435','3427','3437','3441','0006') AND NOT EXISTS(SELECT 1 FROM aidexa_people.person p WHERE p.unit_id=u.id AND p.subject LIKE 'ornek-%%')"), 0)
        amir = {x['subject']: x['manager'] for x in p.directory()['items']}; self.assertGreater(sum(bool(amir.get(k['id'])) for k in liste if not k['ayrilis']), 140)
        self.assertEqual(say("SELECT count(*) AS n FROM aidexa_people.units a JOIN aidexa_people.units b ON b.code='IKM' AND a.manager_subject=b.manager_subject WHERE a.code='IDM'"), 1)
        soforsuz = next(k for k in isler if not k['arac']); self.assertFalse(Vehicle(s).card(soforsuz['id'])['uses'])
        # Kullanıcının düzelttiği kart ikinci çalıştırmada değişmez.
        ilk = liste[0]; d = {**ilk['detay'], 'birth_place': 'Düzeltilmiş'}; p.put_detail('test-admin', ilk['id'], {'version': 1, 'detail': d})
        self.assertEqual(O.hazirla(s, liste), []); self.assertEqual(O.yukle(s, [], tablo), 0); self.assertEqual(p.card(ilk['id'])['detail']['birth_place'], 'Düzeltilmiş')

    def sil(self, s):
        """Paylaşılan test veritabanında öteki testlerin sayımlarını etkilememek için; canlı araçta silme yoktur."""
        with s.tx() as c: c.execute("UPDATE aidexa_people.units SET manager_subject=NULL WHERE manager_subject LIKE 'ornek-%%'".replace('%%', '%')); c.execute("UPDATE aidexa_people.person SET active=false WHERE subject LIKE 'ornek-%%'".replace('%%', '%'))


def s_one(s, q):
    with s.tx() as c: return c.execute(q.replace('%%', '%')).fetchone()['n']


if __name__ == '__main__': unittest.main()
