"""A-73..A-82 opt-in kabul (036, 037, 038): gercek PostgreSQL, yalniz tek kullanimlik test veritabani; tum migration'lar gerekir.
Organizasyon yapisi onaylanan prototiple ayni: birimler, ust birimler, yonetici unvanlari, kadro unvanlari ve kardes sirasi."""
import os, unittest
from aidexa_people.db import Store

TREE = {  # kod: (ad, ust kod, yonetici unvani)
    'YK': ('Yönetim Kurulu', None, 'Genel Başkan'),
    'SBK': ('Ankara Şube Yönetim Kurulu', 'YK', 'Şube Başkanı'),
    '0006': ('Ankara Şube', 'SBK', 'Şube Müdürü'),
    'RDK': ('Rehberlik ve Denetim Koordinatörlüğü', 'YK', 'Rehberlik ve Denetim Koordinatörü'),
    '0034': ('Genel Müdürlük', 'YK', 'Genel Müdür'),
    'YHD': ('Yönetim Hizmetleri Direktörlüğü', '0034', None),
    'IKM': ('İnsan Kaynakları Müdürlüğü', 'YHD', 'İnsan Kaynakları ve İdari İşler Müdürü'),
    'IDM': ('İdari İşler Müdürlüğü', 'YHD', 'İnsan Kaynakları ve İdari İşler Müdürü'),
    'MIFM': ('Mali İşler ve Finans Müdürlüğü', 'YHD', 'Mali İşler ve Finans Müdürü'),
    'KGID': ('Kaynak Geliştirme ve İletişim Direktörlüğü', '0034', 'Kaynak Geliştirme Kıdemli Uzmanı'),
    'BIM': ('Bağışçı İlişkileri Müdürlüğü', 'KGID', 'Bağışçı İlişkileri Müdürü'),
    'YETIM': ('Yetim Birimi', 'BIM', 'Yetim Birimi Yöneticisi'),
    'PEM': ('Proje ve Etkinlikler Müdürlüğü', 'KGID', 'Proje ve Etkinlikler Müdürü'),
    'KBIM': ('Kurumsal Bağışçı İletişim Müdürlüğü', 'KGID', 'Kurumsal Bağışçı İletişim Müdürü'),
    'YAD': ('Yardım ve Afet Direktörlüğü', '0034', None),
    'YHM': ('Yardım Hizmetleri Müdürlüğü', 'YAD', 'Yardım Hizmetleri Müdürü'),
    'LDM': ('Lojistik ve Dağıtım Müdürlüğü', 'YAD', 'Lojistik ve Dağıtım Müdürü'),
    'AKM': ('Arama Kurtarma Müdürlüğü', 'YAD', 'Arama Kurtarma Müdürü'),  # 038 (A-82 guncel): geri eklendi
    'KGM': ('Kurumsal Gelişim Müdürlüğü', 'YHD', 'Kurumsal Gelişim Müdürü'),
    'BTM': ('Bilgi Teknolojileri Müdürlüğü', 'YHD', 'Bilgi Teknolojileri Müdürü'),
    'GIYIM': ('Esenler Giyim Mağazası', 'YAD', 'Mağaza Sorumlusu'),
    'UID': ('Uluslararası İlişkiler Direktörlüğü', '0034', 'Uluslararası İlişkiler Direktörü'),
    'UFM': ('Uluslararası Faaliyetler / İlişkiler Müdürlüğü', 'UID', 'Uluslararası Faaliyetler / İlişkiler Müdürü'),
    'STB': ('Temsilcilikler', '0034', 'Şube Sorumlusu'),
    '3407': ('Akdeniz Temsilciliği', 'STB', 'Temsilci'),
    '3441': ('Kocaeli Temsilciliği', 'STB', 'Temsilci'),
}


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class OrgYapisiPostgres(unittest.TestCase):
    def setUp(self):
        self.units = {u['code']: u for u in Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']).list_units()}
        self.by_id = {u['id']: u for u in self.units.values()}

    def parent(self, code):
        p = self.units[code]['parent_id']
        return self.by_id[p]['code'] if p else None

    def test_tree_matches_prototype(self):
        for code, (name, parent, head) in TREE.items():
            u = self.units[code]
            self.assertEqual((u['name'], self.parent(code), u['manager_title_raw']), (name, parent, head), code)
        for code in 'OKM DAN IIM UPFM AKEM IKY'.split():
            self.assertNotIn(code, self.units, code)
        self.assertEqual(sorted(c for c in self.units if self.parent(c) == '0006'),
                         ['0006-BI', '0006-IK', '0006-LD', '0006-MF', '0006-UI', '0006-UL', '0006-YH', '0006-YT'])
        self.assertEqual(sorted(c for c in self.units if self.parent(c) == 'STB'), ['3407', '3425', '3427', '3435', '3437', '3441'])

    def test_sibling_order_follows_prototype(self):
        def kids(code):
            k = [u for u in self.units.values() if u['parent_id'] == self.units[code]['id'] and u['code'] in TREE]
            return [u['code'] for u in sorted(k, key=lambda u: u['sort_order'])]
        self.assertEqual(kids('YK'), ['SBK', '0034', 'RDK'])
        self.assertEqual(kids('0034'), ['YHD', 'KGID', 'YAD', 'UID', 'STB'])
        self.assertEqual(kids('YHD'), ['IKM', 'IDM', 'MIFM', 'KGM', 'BTM'])
        self.assertEqual(kids('YAD'), ['YHM', 'LDM', 'GIYIM', 'AKM'])

    def test_staff_titles(self):
        names = lambda code: [t['name'] for t in self.units[code]['titles']]
        self.assertEqual(names('RDK'), ['İç Denetçi'])
        self.assertEqual(names('IKM'), ['İnsan Kaynakları Yöneticisi', 'İnsan Kaynakları Uzmanı', 'İnsan Kaynakları Uzman Yardımcısı', 'İnsan Kaynakları Personeli'])  # 058: her alanda Uzman, Uzman Yardımcısı, Personel
        self.assertEqual(names('IDM')[0], 'İdari İşler Yöneticisi'); self.assertEqual(len(names('IDM')), 13)
        self.assertEqual(names('YETIM'), ['Yetim İlişkileri Uzmanı', 'Yetim İlişkileri Uzman Yardımcısı', 'Yetim İlişkileri Personeli'])
        self.assertEqual(len(names('KIM')), 11); self.assertEqual(len(names('UFM')), 9)
        self.assertEqual(names('KBIM'), ['Kurumsal Bağışçı İletişim Uzmanı', 'Kurumsal Bağışçı İletişim Uzman Yardımcısı', 'Kurumsal Bağışçı İletişim Personeli'])  # A-273: kadro acildi (079)
        every = {t for u in self.units.values() for t in (x['name'] for x in u['titles'])}
        for t in every:  # A-74: her Uzman Yardimcisi unvaninin Uzman karsiligi katalogda da kadroda da var
            if t.endswith(' Uzman Yardımcısı'):
                base = t[:-len(' Uzman Yardımcısı')]
                self.assertIn('Grafik Tasarım Uzmanı' if base == 'Grafik' else base + ' Uzmanı', every, t)

    def test_a75_giyim_magazasi_and_037_idempotent(self):
        self.assertNotIn('ASEVI', self.units)
        self.assertEqual(self.units['GIYIM']['titles'], [])  # unvan birim basi (manager_title); kadro unvani yok
        import psycopg
        sql = open(os.path.join(os.path.dirname(__file__), '..', 'migrations', '037_esenler_giyim_magazasi.sql'), encoding='utf-8').read()
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_TEST_DSN']) as c:
            before = c.execute("SELECT id,version FROM aidexa_people.units WHERE code='GIYIM'").fetchall()
            c.execute(sql)  # ikinci uygulama: hata yok, cift kayit yok, satir degismez
            after = c.execute("SELECT id,version FROM aidexa_people.units WHERE code='GIYIM'").fetchall()
            n = c.execute("SELECT count(*) FROM aidexa_people.units WHERE code IN ('ASEVI','GIYIM')").fetchone()[0]
            c.rollback()
        self.assertEqual(before, after); self.assertEqual(len(after), 1); self.assertEqual(n, 1)

    def test_a82_038_uc_mudurluk_kadro_ve_idempotent(self):
        import psycopg
        for code, titles in {'AKM': ['Arama Kurtarma Müdürü', 'Arama Kurtarma Uzmanı', 'Arama Kurtarma Uzman Yardımcısı', 'Arama Kurtarma Personeli'],
                             'KGM': ['Kurumsal Gelişim Müdürü', 'Kurumsal Gelişim Uzmanı', 'Kurumsal Gelişim Uzman Yardımcısı', 'Kurumsal Gelişim Personeli'],
                             'BTM': ['Bilgi Teknolojileri Müdürü', 'Bilgi Teknolojileri Uzmanı', 'Bilgi Teknolojileri Uzman Yardımcısı', 'Bilgi Teknolojileri Personeli']}.items():
            self.assertEqual([t['name'] for t in self.units[code]['titles']], titles, code)
            self.assertEqual(self.units[code]['manager_title_raw'], titles[0], code)
            self.assertEqual(self.units[code]['city_code'], 'istanbul', code)
        sql = open(os.path.join(os.path.dirname(__file__), '..', 'migrations', '038_a82_uc_mudurluk.sql'), encoding='utf-8').read()
        q = "SELECT code,id,version,sort_order FROM aidexa_people.units WHERE code IN ('AKM','KGM','BTM') ORDER BY code"
        # 038 unit_titles'a yazar; calisma rolunun bu tabloda yalniz SELECT yetkisi var -> migration (owner) DSN'i kullanilir.
        with psycopg.connect(os.environ.get('AIDEXA_PEOPLE_MIGRATION_DSN') or os.environ['AIDEXA_PEOPLE_TEST_DSN']) as c:
            before = c.execute(q).fetchall(); rev = c.execute('SELECT revision FROM aidexa_people.org_revision WHERE id=1').fetchone()
            nt = c.execute("SELECT count(*) FROM aidexa_people.unit_titles ut JOIN aidexa_people.units u ON u.id=ut.unit_id WHERE u.code IN ('AKM','KGM','BTM')").fetchone()
            c.execute(sql)  # ikinci uygulama: hata yok, cift kayit yok, satir/surum/revizyon degismez
            after = c.execute(q).fetchall(); rev2 = c.execute('SELECT revision FROM aidexa_people.org_revision WHERE id=1').fetchone()
            nt2 = c.execute("SELECT count(*) FROM aidexa_people.unit_titles ut JOIN aidexa_people.units u ON u.id=ut.unit_id WHERE u.code IN ('AKM','KGM','BTM')").fetchone()
            c.rollback()
        self.assertEqual(before, after); self.assertEqual(len(after), 3); self.assertEqual(rev, rev2)
        self.assertEqual(nt, nt2); self.assertEqual(nt[0], 12)  # 038: 6 satır, 058: +6


if __name__ == '__main__':
    unittest.main()
