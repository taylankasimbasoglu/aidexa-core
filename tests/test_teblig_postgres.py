"""EXA-132 Tebliğ kabul: gerçek PostgreSQL ve gerçek uçlar. Kişiler, birimler ve metinler uydurmadır."""
import importlib.util, os, threading, unittest
from datetime import timedelta
from unittest import mock
from uuid import uuid4

if importlib.util.find_spec('psycopg'):
    import psycopg
    from aidexa_people import teblig as modul, yetki_kapi as kapi
    from aidexa_people.db import Store
    from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
    from aidexa_people.teblig import EKRAN, Teblig
    from aidexa_people.yetki import Yetki

BOS = dict(tum=False, birimler=[], unvanlar=[], loks=[], gruplar=[], kisiler=[], haric=[])


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TebligPostgres(unittest.TestCase):
    """Birimler: depo (altında raf) ve şube (altında saha). Roller: haz işlem yapar, yet onaylar, amir ve md yalnız kendi birimini görür."""
    def setUp(self):
        import test_ik_erisim as e
        self.e = e; self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.t = Teblig(self.s); self.y = Yetki(self.s); self.x = uuid4().hex[:8]; self.k = {}; self.g = str(uuid4())
        with self.kok() as c:
            tip = dict(c.execute('SELECT code,id FROM aidexa_people.unit_types').fetchall()); self.b = {a: str(uuid4()) for a in ('depo', 'raf', 'sube', 'saha')}
            for a, ust, kod in (('depo', None, 'BIRIM'), ('raf', 'depo', 'BIRIM'), ('sube', None, 'SUBE'), ('saha', 'sube', 'BIRIM')):
                c.execute('INSERT INTO aidexa_people.units(id,parent_id,code,name,unit_type_id) VALUES(%s,%s,%s,%s,%s)', (self.b[a], self.b.get(ust), 'TB' + a + self.x, 'Tebliğ ' + a + self.x, tip.get(kod) or next(iter(tip.values()))))
            for ad, birim in (('haz', 'depo'), ('yet', 'depo'), ('amir', 'depo'), ('md', 'sube'), ('d1', 'depo'), ('r1', 'raf'), ('s1', 'saha'), ('s2', 'saha')):
                self.k[ad] = 'tb-' + ad + self.x
                c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,title,account_type,active,unit_id) VALUES(%s,%s,'Deneme','Görevli','staff',true,%s)", (self.k[ad], ad, self.b[birim]))
            for b, ad in (('depo', 'amir'), ('sube', 'md')): c.execute('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', (self.k[ad], self.b[b]))
            c.execute("INSERT INTO aidexa_people.hr_record(id,kind,data,updated_by) VALUES(%s,'dgrup',%s,'test')", (self.g, psycopg.types.json.Jsonb(dict(ad='Grup ' + self.x, tur='Seçili kişiler', uye=[self.k['d1'], self.k['s1']], on=True))))
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")
        for ad, n, kapsam in (('haz', 2, 'kurum'), ('yet', 3, 'kurum'), ('amir', 1, 'kendi_birim'), ('md', 2, 'kendi_birim')): self.rol(ad, n, kapsam)

    def kok(self): return psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN'])

    def tearDown(self):
        L = list(self.k.values())
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'"); c.execute('SET LOCAL session_replication_role=replica')  # kayıt silmeyi engelleyen tetikleyiciler yalnız temizlikte kapalı
            for q in ('teblig_erisim', 'teblig_uyari', 'teblig_soru', 'teblig_imza', 'teblig_onay', 'teblig_okuma', 'teblig_ek_kisi', 'teblig_ek', 'teblig_olay', 'teblig_muhatap'): c.execute('DELETE FROM aidexa_people.' + q + ' WHERE teblig IN (SELECT id FROM aidexa_people.teblig WHERE hazirlayan=ANY(%s))', (L,))
            c.execute('DELETE FROM aidexa_people.teblig WHERE hazirlayan=ANY(%s)', (L,)); c.execute('DELETE FROM aidexa_people.teblig_hazir WHERE created_by=ANY(%s)', (L,)); c.execute('DELETE FROM aidexa_people.hr_record WHERE id=%s', (self.g,)); c.execute('DELETE FROM aidexa_people.teblig_dosya_parca WHERE dosya IN (SELECT id FROM aidexa_people.teblig_dosya WHERE created_by=ANY(%s))', (L,)); c.execute('DELETE FROM aidexa_people.teblig_dosya WHERE created_by=ANY(%s)', (L,)); c.execute('DELETE FROM aidexa_people.leave_request WHERE subject=ANY(%s)', (L,))
            c.execute('SET LOCAL session_replication_role=origin')
            c.execute('UPDATE aidexa_people.units SET manager_subject=NULL WHERE id=ANY(%s)', (list(self.b.values()),))
            for q in ('calendar_notification', 'duty_assignment', 'person'): c.execute('DELETE FROM aidexa_people.' + q + ' WHERE subject=ANY(%s)', (L,))
            c.execute('DELETE FROM aidexa_people.duty WHERE code LIKE %s', ('tb_%' + self.x,)); c.execute('DELETE FROM aidexa_people.units WHERE id=ANY(%s)', ([self.b['raf'], self.b['saha']],)); c.execute('DELETE FROM aidexa_people.units WHERE id=ANY(%s)', (list(self.b.values()),))

    def rol(self, kim, duzey, kapsam='kurum', **k):
        kod = 'tb_%s%d%s' % (kim, duzey, self.x); self.y.rol('test-admin', kod, dict(dict(name='Rol ' + kod, description='', scope=kapsam, screens={EKRAN: duzey} if duzey else {}, sensitive=[], all=False, tour=False, active=True, version=None), **k))
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by) VALUES(%s,%s,%s,%s,'Deneme','test-admin')", (uuid4(), self.k[kim], kod, today()))

    def h(self, **k): return dict(BOS, **{a: [self.k.get(x, self.b.get(x, x)) for x in v] if isinstance(v, list) else v for a, v in k.items()})

    def veri(self, hedef, **k):
        g = lambda n: (today() + timedelta(days=n)).isoformat()  # noqa: E731
        return dict(dict(konu='Depo giriş saatleri ' + self.x, tur='Tebliğ', oncelik='Normal', metin='Birinci satır.\n\nİkinci satır.', imza=True, yururluk=g(3), son=g(5), yayinGunu=None, hedef=hedef, sinav=[], ekler=[], belge=None, degisiklik=''), **k)

    def taslak(self, kim='haz', hedef=None, **k): i = str(uuid4()); self.t.kaydet(self.k[kim], i, dict(version=None, veri=self.veri(hedef or self.h(kisiler=['d1', 's1']), **k))); return i
    def al(self, i, kim='yet'): return self.t.detay(self.k[kim], i)
    def yap(self, kim, i, islem, gerekce=''): return self.t.islem(self.k[kim], i, dict(version=self.s_no(i), islem=islem, gerekce=gerekce))
    def karar(self, kim, i, karar='onayla', gerekce=''): return self.t.karar(self.k[kim], i, dict(version=self.s_no(i), karar=karar, gerekce=gerekce))
    def onayda(self, *a, kim='haz', **k): i = self.taslak(kim, *a, **k); self.yap(kim, i, 'gonder'); return i
    def yayinda(self, *a, **k): i = self.onayda(*a, **k); self.karar('yet', i); return i
    def s_no(self, i): return self.sql('SELECT version FROM aidexa_people.teblig WHERE id=%s', i)[0][0]
    def liste(self, i): return {r[0] for r in self.sql('SELECT subject FROM aidexa_people.teblig_muhatap WHERE teblig=%s', i)}
    def adlar(self, *a): return {self.k[x] for x in a}

    def sql(self, q, *a):
        with self.kok() as c: return c.execute(q, a).fetchall()

    def test_baslangic_kutuphanesi(self):
        self.assertEqual(self.sql("SELECT cesit,count(*) FROM aidexa_people.teblig_hazir WHERE created_by IS NULL GROUP BY cesit ORDER BY cesit"), [('konu', 141), ('sablon', 2)]); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.teblig_tur'), [(17,)])

    def test_onay_yolu_ve_numara(self):
        i = self.onayda(); a = self.al(i); self.assertEqual((a['durum'], a['no'], a['engel'], a['kisi']), ('onayda', None, '', 2)); self.assertEqual(self.al(i, 'haz')['eylem'], ['geri_al', 'iptal'])
        with self.assertRaisesRegex(Forbidden, 'Kendi tebliğinizi'): self.karar('haz', i)
        r = self.karar('yet', i); self.assertRegex(r['no'], r'^DFD-TBL-%d-\d{4}$' % today().year); self.assertEqual((r['durum'], r['version']), ('yayinda', self.s_no(i))); self.assertEqual(self.liste(i), self.adlar('d1', 's1'))
        j = self.yayinda(); self.assertEqual(int(self.al(j)['no'][-4:]), int(r['no'][-4:]) + 1)
        with self.assertRaises(Conflict): self.karar('yet', i)
        self.assertEqual([o['olay'] for o in self.al(i)['olaylar']], ['yayimlandi', 'onayla', 'gonder', 'olusturuldu'])
        N = {s for s, in self.sql("SELECT subject FROM aidexa_people.calendar_notification WHERE title LIKE %s", 'Tebliğ onayınızı bekliyor%' + self.x + '%')}; self.assertEqual(N & set(self.k.values()), self.adlar('yet'))
        self.assertTrue(self.sql("SELECT 1 FROM aidexa_people.calendar_notification WHERE subject=%s AND title LIKE %s", self.k['haz'], 'Tebliğ · %onaylandı, yayında'))

    def test_onay_yetkilisi_kendi_hazirladigini_onaylayamaz(self):
        i = self.onayda(kim='yet')
        with self.assertRaisesRegex(Forbidden, 'Kendi tebliğinizi'): self.karar('yet', i)
        with self.assertRaisesRegex(Forbidden, 'Kendi tebliğinizi'): self.t.karar(self.k['yet'], i, dict(version=2, karar='onayla', gerekce=''), yonetici=True)

    def test_veritabani_onaysiz_yayini_ve_degisikligi_reddeder(self):
        i = self.onayda()
        for q in ("durum='yayinda',yayin_at=now()", "onaylayan=hazirlayan,onay_at=now(),no='DFD-TBL-2020-0001',durum='planli'"):
            with self.subTest(q), self.assertRaises(psycopg.errors.CheckViolation), self.s.tx() as c: c.execute('UPDATE aidexa_people.teblig SET ' + q + ' WHERE id=%s', (i,))
        self.karar('yet', i)
        for q in ("UPDATE aidexa_people.teblig SET metin='x' WHERE id=%s", "UPDATE aidexa_people.teblig SET hedef='{}' WHERE id=%s", "INSERT INTO aidexa_people.teblig_muhatap(teblig,subject,ad) VALUES(%s,'x','x')"):
            with self.subTest(q), self.assertRaises(psycopg.errors.RaiseException), self.s.tx() as c: c.execute(q, (i,))
        for q in ('DELETE FROM aidexa_people.teblig_muhatap WHERE teblig=%s', 'DELETE FROM aidexa_people.teblig WHERE id=%s'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q, (i,))
            with self.subTest('sahip ' + q), self.assertRaises(psycopg.errors.RaiseException), self.kok() as c: c.execute(q, (i,))

    def test_ayni_numara_iki_kez_verilmez(self):
        L = [self.onayda() for _ in range(4)]; o = []; [x.start() or o.append(x) for x in [threading.Thread(target=self.karar, args=('yet', i)) for i in L]]; [x.join() for x in o]
        N = [r[0] for r in self.sql('SELECT no FROM aidexa_people.teblig WHERE id=ANY(%s::uuid[])', L)]; self.assertEqual(len(set(N)), 4); self.assertNotIn(None, N)

    def test_birim_amiri_yalniz_kendi_birimini_onaylar(self):
        i = self.onayda(self.h(birimler=['depo'])); a = self.al(i, 'amir'); self.assertEqual((a['engel'], a['eylem']), ('', ['karar'])); self.assertEqual(self.karar('amir', i)['durum'], 'yayinda'); self.assertEqual(self.liste(i), self.adlar('haz', 'yet', 'amir', 'd1', 'r1'))
        j = self.onayda(self.h(kisiler=['d1', 's1'])); a = self.al(j, 'amir'); self.assertIn('dışına da', a['engel']); self.assertEqual({k['subject'] for k in a['kisiler']}, self.adlar('d1'))
        with self.assertRaises(Forbidden): self.karar('amir', j)
        k = self.onayda(self.h(kisiler=['s1']))
        with self.assertRaises(Missing): self.al(k, 'amir')
        with self.assertRaises(Missing): self.karar('amir', k)
        with self.assertRaises(Forbidden): self.taslak('amir')
        self.assertIn('amir Deneme', self.t.onizle(self.k['haz'], dict(hedef=self.h(kisiler=['r1'])))['yol']); self.assertIn('tek onayı', self.t.onizle(self.k['haz'], dict(hedef=self.h(kisiler=['d1', 's1'])))['yol'])

    def test_sube_muduru_siniri_ve_onayi(self):
        i = self.onayda(self.h(tum=True), kim='md'); self.assertEqual({k['subject'] for k in self.al(i)['kisiler']}, self.adlar('md', 's1', 's2'))
        for h in (self.h(kisiler=['d1']), self.h(birimler=['depo'])):
            with self.subTest(h), self.assertRaisesRegex(Forbidden, 'kendi personelinize'): self.taslak('md', h)
        g = self.t.onizle(self.k['md'], dict(hedef=dict(BOS, gruplar=[self.g]))); self.assertEqual(({k['subject'] for k in g['kisiler']}, g['yol']), (self.adlar('s1'), 'Kendi personelinize gidiyor. Onay yetkilisi onaylar.'))
        with self.kok() as c: c.execute('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', (self.k['s2'], self.b['saha']))
        self.rol('s2', 1, 'kendi_birim'); j = self.onayda(self.h(birimler=['saha']), kim='md')
        with self.assertRaisesRegex(Forbidden, 'onay yetkilisi onaylar'): self.karar('s2', j)
        self.assertEqual(self.karar('yet', i)['durum'], 'yayinda'); self.assertEqual(self.liste(i), self.adlar('md', 's1', 's2')); self.assertEqual({x['id'] for x in self.t.listele(self.k['md'])['items']}, {i, j})
        self.assertEqual(self.t.listele(self.k['md'])['yerler'], [y for y in self.t.listele(self.k['haz'])['yerler'] if y['id'] == self.b['sube']])

    def test_muhatap_birlesimi_ve_cikarma(self):
        i = self.yayinda(self.h(gruplar=[self.g], birimler=['raf'], loks=['sube'], haric=['s2'])); self.assertEqual(self.liste(i), self.adlar('d1', 's1', 'r1', 'md'))
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET unit_id=%s,first_name=%s WHERE subject=%s', (self.b['depo'], 'yeni', self.k['r1']))
        self.assertEqual({(k['ad'], k['birim']) for k in self.al(i)['kisiler'] if k['subject'] == self.k['r1']}, {('r1 Deneme', 'Tebliğ raf' + self.x)})  # o günkü ad ve birim
        with self.assertRaises(Invalid): self.taslak(hedef=self.h(birimler=[str(uuid4())]))

    def test_gonderme_sartlari(self):
        for k in (dict(metin=''), dict(metin='[tarih] günü başlar'), dict(hedef=dict(BOS)), dict(son=None), dict(yururluk=None), dict(son=(today() - timedelta(days=1)).isoformat()), dict(yayinGunu=(today() - timedelta(days=1)).isoformat()), dict(yayinGunu=(today() + timedelta(days=9)).isoformat())):
            i = str(uuid4()); self.t.kaydet(self.k['haz'], i, dict(version=None, veri=dict(self.veri(self.h(kisiler=['d1'])), **k)))
            with self.subTest(k), self.assertRaises(Invalid): self.yap('haz', i, 'gonder')
        for k in (dict(konu=' '), dict(tur='Yok'), dict(oncelik='x'), dict(metin='a\x07'), dict(imza=1)):
            with self.subTest(k), self.assertRaises(Invalid): self.taslak(**k)

    def test_duzeltme_geri_alma_iptal(self):
        i = self.onayda()
        with self.assertRaises(Invalid): self.karar('yet', i, 'duzelt', ' ')
        self.karar('yet', i, 'duzelt', 'Saat bilgisi eksik'); self.assertEqual((self.al(i)['durum'], self.al(i)['gerekce']), ('duzeltme', 'Saat bilgisi eksik'))
        with self.assertRaises(Forbidden): self.t.kaydet(self.k['yet'], i, dict(version=self.s_no(i), veri=self.veri(self.h(kisiler=['d1']))))
        self.t.kaydet(self.k['haz'], i, dict(version=self.s_no(i), veri=self.veri(self.h(kisiler=['d1'])))); self.yap('haz', i, 'gonder')
        with self.assertRaises(Conflict): self.t.kaydet(self.k['haz'], i, dict(version=self.s_no(i), veri=self.veri(self.h(kisiler=['d1']))))
        with self.assertRaises(Conflict): self.t.karar(self.k['yet'], i, dict(version=1, karar='onayla', gerekce=''))  # eski sürümle karar verilmez
        self.yap('haz', i, 'geri_al'); self.yap('haz', i, 'iptal'); self.assertEqual(self.al(i)['durum'], 'iptal')
        for x in ('gonder', 'cek', 'geri_al'):
            with self.subTest(x), self.assertRaises(Conflict): self.yap('haz', i, x, 'Gerekçe metni')

    def test_yeni_surum_ve_geri_cekme(self):
        i = self.yayinda(); no = self.al(i)['no']; j = str(uuid4()); self.t.yeni_surum(self.k['haz'], j, dict(kaynak=i, version=self.s_no(i)))
        with self.assertRaises(Conflict): self.t.yeni_surum(self.k['haz'], str(uuid4()), dict(kaynak=i, version=self.s_no(i)))
        self.t.kaydet(self.k['haz'], j, dict(version=1, veri=self.veri(self.h(kisiler=['d1']), metin='Yeni metin', degisiklik='Saat değişti'))); self.yap('haz', j, 'gonder'); self.assertEqual(self.al(i)['durum'], 'yayinda')
        self.karar('yet', j); a, b = self.al(i), self.al(j); self.assertEqual((a['durum'], b['durum'], b['no'], b['revizyon']), ('yenilendi', 'yayinda', no, 1)); self.assertEqual((self.liste(i), a['metin'][:7]), (self.adlar('d1', 's1'), 'Birinci'))
        with self.assertRaises(Invalid): self.yap('haz', j, 'cek')
        self.yap('yet', j, 'cek', 'Yanlış metin yayımlandı'); self.assertEqual((self.al(j)['durum'], self.liste(j)), ('geri_cekildi', self.adlar('d1')))

    def test_ileri_tarihli_yayin(self):
        g = today() + timedelta(days=2); i = self.onayda(self.h(birimler=['saha']), yayinGunu=g.isoformat()); r = self.karar('yet', i); self.assertEqual((r['durum'], r['version'], self.liste(i)), ('planli', self.s_no(i), set())); self.assertTrue(r['no'])
        self.t.gunu_gelen(); self.assertEqual(self.al(i)['durum'], 'planli')
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET unit_id=%s WHERE subject=%s', (self.b['saha'], self.k['r1']))
        with mock.patch.object(modul, 'today', lambda: g): self.assertEqual(self.t.gunu_gelen(), {'published': 1, 'noticeFailed': 0}); self.assertEqual(self.t.gunu_gelen()['published'], 0)
        self.assertEqual((self.al(i)['durum'], self.liste(i)), ('yayinda', self.adlar('s1', 's2', 'r1')))
        j = self.onayda(self.h(kisiler=['d1']), yayinGunu=g.isoformat()); self.karar('yet', j)
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['d1'],))
        with mock.patch.object(modul, 'today', lambda: g): self.t.gunu_gelen(); self.t.gunu_gelen()
        self.assertEqual((self.al(j)['durum'], [o['olay'] for o in self.al(j)['olaylar']].count('muhatap_yok')), ('planli', 1)); self.yap('haz', j, 'cek', 'Kişi ayrıldı')

    def test_ileri_tarihli_yayin_onaylayanin_birimini_asmaz(self):
        g = today() + timedelta(days=2); k = dict(yayinGunu=g.isoformat()); i, j = (self.onayda(dict(BOS, gruplar=[self.g], haric=[self.k['s1']]), **k) for _ in range(2))
        self.assertEqual(self.karar('amir', i)['durum'], 'planli'); self.assertEqual(self.karar('yet', j)['durum'], 'planli')
        with self.kok() as c: c.execute("UPDATE aidexa_people.hr_record SET data=jsonb_set(data,'{uye}',%s) WHERE id=%s", (psycopg.types.json.Jsonb([self.k[x] for x in ('d1', 'r1', 's1', 's2')]), self.g))
        self.assertEqual({x['subject'] for x in self.al(i)['kisiler']}, self.adlar('d1', 'r1'))
        with mock.patch.object(modul, 'today', lambda: g): self.assertEqual(self.t.gunu_gelen(), {'published': 2, 'noticeFailed': 0})
        self.assertEqual((self.liste(i), self.liste(j)), (self.adlar('d1', 'r1'), self.adlar('d1', 'r1', 's2')))  # onay yetkilisinin onayı sınırlanmaz
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET unit_id=%s WHERE subject=%s', (self.b['saha'], self.k['amir']))
        m = self.onayda(self.h(kisiler=['d1', 'amir']), **k)
        with self.assertRaisesRegex(Conflict, 'birimin dışındasınız'): self.karar('amir', m)

    def test_vekil_hazirlayanin_yetkisiyle_onaylayamaz(self):
        i = self.onayda(kim='yet')
        with mock.patch.object(Yetki, 'etkin', lambda s, c, sub, hazir=None: [({'kind': 'vekalet', '_kisi': self.k['yet'], '_birim': None}, {'all': False, 'scope': 'kurum', 'screens': {EKRAN: 3}})]):
            with self.assertRaises(Forbidden): self.karar('d1', i)
            j = self.onayda(); self.assertEqual(self.karar('d1', j)['durum'], 'yayinda')

    def test_ayarlar(self):
        t = next(x for x in self.t.listele(self.k['haz'])['turler'] if x['ad'] == 'Duyuru'); self.assertFalse(t['imza']); d = dict(ad='Duyuru', imza=True, seri=t['seri'], version=t['version'])
        with self.assertRaises(Forbidden): self.t.tur(self.k['md'], d)
        n = self.t.tur(self.k['haz'], d)['version']
        with self.assertRaises(Conflict): self.t.tur(self.k['haz'], d)
        self.t.tur(self.k['haz'], dict(d, imza=False, version=n)); i = str(uuid4()); s = dict(cesit='sablon', ad='Şablon ' + self.x, tur='Tebliğ', metin='[tarih]\nmetin', aktif=True, version=None)
        self.t.hazir(self.k['md'], i, s); self.assertTrue(next(h for h in self.t.listele(self.k['md'])['hazir'] if h['id'] == i)['yaz'])
        with self.assertRaises(Forbidden): self.t.hazir(self.k['md'], str(uuid4()), dict(s, cesit='konu'))
        with self.assertRaises(Conflict): self.t.hazir(self.k['haz'], str(uuid4()), s)
        self.t.hazir(self.k['haz'], i, dict(s, aktif=False, version=1)); self.assertFalse([h for h in self.t.listele(self.k['amir'])['hazir'] if h['id'] == i])

    # ---- uçlar
    def istemci(self, kim, roller=('portal-access',), **k):
        z = kapi.Kapi(self.s).karar(self.k[kim]) if 'portal-admin' not in roller else None; roller = z.roller(set(roller)) if z else roller
        with mock.patch.object(self.e, 'SUB', self.k[kim]): return self.e.make(set(roller), store=self.s, sub=self.k[kim], **k)

    def cag(self, kim, yontem, yol, govde=None, **k):
        r = self.istemci(kim, **k).open(self.e.P + yol, method=yontem, **({} if yontem == 'GET' else dict(json=govde, headers=self.e.H))); return r.status_code, r.get_json(silent=True) or {}

    def test_uclarin_yetkisi(self):
        i = str(uuid4()); u = '/admin/hr/notices/' + i; v = dict(version=None, veri=self.veri(self.h(birimler=['depo'])))
        for kim in ('d1', 'amir'): self.assertEqual(self.cag(kim, 'PUT', u, v)[0], 403)
        self.assertEqual(self.cag('d1', 'GET', '/admin/hr/notices')[0], 403); self.assertEqual(self.cag('haz', 'PUT', u, v)[0], 200); self.assertEqual(self.cag('haz', 'PATCH', u, dict(version=1, islem='gonder', gerekce=''))[0], 200)
        self.assertEqual(self.cag('haz', 'PATCH', u + '/decision', dict(version=2, karar='onayla', gerekce=''))[0], 403); self.assertEqual(self.cag('amir', 'GET', '/admin/hr/notices')[1]['items'][0]['engel'], '')
        self.rol('d1', 0, all=True); s, j = self.cag('d1', 'PATCH', u + '/decision', dict(version=2, karar='onayla', gerekce='')); self.assertEqual((s, j['error']), (403, kapi.SALT)); self.assertEqual(self.cag('d1', 'GET', u)[1]['eylem'], [])
        self.assertEqual(self.cag('amir', 'PATCH', u + '/decision', dict(version=2, karar='onayla', gerekce=''))[1]['durum'], 'yayinda')
        self.assertEqual(self.cag('md', 'PUT', '/admin/hr/notice-types', dict(ad='Duyuru', imza=True, version=1))[0], 403); self.assertEqual(self.cag('md', 'PUT', '/admin/hr/notice-audience', dict(hedef=self.h(tum=True)))[1]['sayi'], 3)
        self.assertEqual(self.cag('md', 'PUT', '/admin/hr/notices/' + str(uuid4()), v)[0], 403)

    def test_kapsami_sinirli_hazirlayan_kutuphaneden_secer(self):
        u = '/admin/hr/notice-sources'; self.assertEqual(self.cag('md', 'GET', u)[0], 200); self.assertEqual(self.cag('md', 'PUT', u + '/' + str(uuid4()), dict(kaynak=str(uuid4())))[0], 400); self.assertEqual(self.cag('md', 'GET', u + '/' + str(uuid4()))[0], 404)
        for m, y in (('GET', u), ('PUT', u + '/' + str(uuid4()))): self.assertEqual(self.cag('d1', m, y, dict(kaynak=str(uuid4())) if m == 'PUT' else None)[0], 403)

    def test_duzen_hazirliktayken(self):
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")
        R = ('portal-access', 'access-human-resources'); i = str(uuid4()); u = '/admin/hr/notices/' + i; self.assertEqual(self.cag('haz', 'GET', '/admin/hr/notices')[0], 403)
        self.assertEqual(self.cag('haz', 'PUT', u, dict(version=None, veri=self.veri(self.h(kisiler=['d1']))), roller=R)[0], 200); self.cag('haz', 'PATCH', u, dict(version=1, islem='gonder', gerekce=''), roller=R); d = dict(version=2, karar='onayla', gerekce='')
        self.assertEqual(self.cag('haz', 'PATCH', u + '/decision', d, roller=R)[0], 403); self.assertEqual(self.cag('haz', 'PATCH', u + '/decision', d, roller=('portal-access', 'portal-admin'))[0], 403); self.assertEqual(self.cag('yet', 'PATCH', u + '/decision', d, roller=('portal-access', 'portal-admin'))[0], 200)


if __name__ == '__main__': unittest.main()
