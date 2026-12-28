"""A-273: organizasyon şemasında yeri olmayan unvanlar katalogdan silinir; kullanılan unvan silinmez (CI PostgreSQL)."""
import os, unittest, psycopg
from pathlib import Path
from uuid import uuid4

SQL = Path(__file__).resolve().parents[1] / 'migrations/079_sema_disi_unvanlar.sql'
SILINEN = ('Danışman', 'Direktör', 'Müdür', 'Uzman', 'Uzman Yardımcısı', 'Memur', 'Stajyer', 'Şoför', 'Proje Uzmanı', 'Proje Yöneticisi', 'İletişim ve Kayıt Uzmanı', 'İşletme Müdürü')


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_MIGRATION_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class SemaDisiUnvanlar(unittest.TestCase):
    def setUp(self):
        self.c = psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']); self.addCleanup(self.c.close); self.addCleanup(self.c.rollback)  # hiçbir şey kalıcı olmaz

    def q(self, s, *a): return self.c.execute(s, a or None).fetchall()

    def ekle(self, ad):
        i = uuid4(); self.c.execute("INSERT INTO aidexa_people.titles(id,name,name_key,group_id) SELECT %s,%s,translate(%s,'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),id FROM aidexa_people.title_groups ORDER BY sort_order LIMIT 1", (i, ad, ad)); return i

    def test_removed_and_chart_titles_stay(self):
        ad = {r[0] for r in self.q("SELECT name FROM aidexa_people.titles WHERE created_by='sistem'")}; self.assertEqual([x for x in SILINEN if x in ad], [])
        for (x,) in self.q('SELECT DISTINCT manager_title FROM aidexa_people.units WHERE active AND manager_title IS NOT NULL AND code IN (\'YK\',\'SBK\',\'0034\',\'RDK\',\'KBIM\',\'3407\',\'GIYIM\')'): self.assertIn(x, ad)
        self.assertEqual([r[0] for r in self.q("SELECT t.name FROM aidexa_people.unit_titles m JOIN aidexa_people.units u ON u.id=m.unit_id JOIN aidexa_people.titles t ON t.id=m.title_id WHERE u.code='KBIM' ORDER BY m.sort_order")],
                         ['Kurumsal Bağışçı İletişim ' + x for x in ('Uzmanı', 'Uzman Yardımcısı', 'Personeli')])

    def test_used_titles_are_kept_and_rerun_is_safe(self):
        bos, kisi, kadro, rol, hareket, amir = (self.ekle(x) for x in ('Memur', 'Sekreter', 'Teknisyen', 'Mühendis', 'Tercüman', 'Ekip Lideri')); sub = 'test-' + uuid4().hex
        self.c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,account_type) VALUES(%s,'Şema','Test','staff')", (sub,)); self.c.execute('INSERT INTO aidexa_people.person_titles(person_subject,title_id) VALUES(%s,%s)', (sub, kisi))
        self.c.execute("INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order) SELECT id,%s,999 FROM aidexa_people.units WHERE code='YK'", (kadro,))
        self.c.execute("INSERT INTO aidexa_people.duty(code,name) VALUES('unvan-testi','Unvan testi') ON CONFLICT(code) DO NOTHING")
        self.c.execute('INSERT INTO aidexa_people.title_duty(title_id,duty_code,updated_by) SELECT %s,code,%s FROM aidexa_people.duty ORDER BY code LIMIT 1', (rol, 'test'))
        self.c.execute("UPDATE aidexa_people.units SET manager_title='Ekip Lideri' WHERE code='RDK'")
        n = self.q('SELECT count(*) FROM aidexa_people.titles')[0][0]; k = self.q('SELECT count(*) FROM aidexa_people.unit_titles')[0][0]; s = []; self.c.add_notice_handler(lambda d: s.append(d.message_primary))
        self.c.execute(SQL.read_text(encoding='utf-8')); kalan = {r[0] for r in self.q('SELECT id FROM aidexa_people.titles')}
        self.assertNotIn(bos, kalan); self.assertNotIn(hareket, kalan); self.assertEqual({kisi, kadro, rol, amir} - kalan, set())
        self.assertEqual(self.q('SELECT count(*) FROM aidexa_people.titles')[0][0], n - 2); self.assertEqual(self.q('SELECT count(*) FROM aidexa_people.unit_titles')[0][0], k)
        self.assertIn('silinen unvan: 2, kullanildigi icin kalan: 4', s); self.assertIn('kullaniliyor, silinmedi: Sekreter', s)


if __name__ == '__main__': unittest.main()
