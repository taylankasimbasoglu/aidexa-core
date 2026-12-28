"""EXA-121 personel kayıtları (067, 068) kabul: gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import base64, os, sys, tempfile, unittest
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hassas_ornek as O
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.hassas import Hassas, Kapali, Kasa
from aidexa_people.personel_ek import PersonelEk, islem_adi, silinen_satirlar
from aidexa_people.personnel import FIELDS, Personnel

PDF = base64.b64encode(b'%PDF-1.4 deneme %%EOF').decode()


class Birim(unittest.TestCase):
    def test_islem_adi_deger_gostermez(self):
        self.assertEqual(islem_adi('person.registry_no:DF001>DF002'), 'Sicil numarası değişti')
        self.assertEqual(islem_adi('hassas.yaz:ucret_brut'), 'Aylık brüt ücret kaydedildi')
        self.assertEqual(islem_adi('hr.kkart.update'), 'Metin imzaları ve kart seçimleri güncellendi')
        self.assertEqual(islem_adi('bilinmeyen.x'), 'Kayıt güncellendi')

    def test_duzenlenen_satir_silinmis_sayilmaz(self):
        a, b = {'name': 'A', 'level': '1'}, {'name': 'B', 'level': '1'}
        self.assertEqual(silinen_satirlar([a, b], [{'name': 'a', 'level': '2'}]), [b])


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class PersonelEkPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dizin = tempfile.TemporaryDirectory(); cls.yol = O.anahtar_yaz(os.path.join(cls.dizin.name, 'anahtar'), O.anahtar()); cls.owner = os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']
    @classmethod
    def tearDownClass(cls):
        import psycopg
        with psycopg.connect(cls.owner) as c:
            for t in ('disiplin_kayit', 'candidate_cv', 'hassas_deger', 'hassas_belge', 'hassas_anahtar'): c.execute('DELETE FROM aidexa_people.' + t)
            c.execute("DELETE FROM aidexa_people.duty_assignment WHERE duty_code='ik'"); c.execute("DELETE FROM aidexa_people.duty WHERE code='ik'")
            c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('kkart','kayrilis') OR kind IN ('kturu','kbelge') AND updated_by<>'system'")
        cls.dizin.cleanup()
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.p = Personnel(self.s); self.h = Hassas(self.s, Kasa(self.yol)); self.e = PersonelEk(self.s, self.p, self.h); self.a = 'test-admin'
        self.units = [str(u['id']) for u in self.s.list_units() if u['active']][:2]
        from aidexa_people.titles import Titles
        self.titles = [str(t['id']) for t in Titles(self.s).catalog()['items'][:2]]; self.u = self.kisi()
    def kisi(self):
        sub = 'test-' + uuid4().hex
        self.s.put_person(self.a, sub, dict(first='T', last='P', title='', unitId=self.units[0], start='2020-01-01', type='staff', active=True, version=None, titleIds=[self.titles[0]])); return sub
    def yetki(self, sub):
        import psycopg
        with psycopg.connect(self.owner) as c:
            c.execute("INSERT INTO aidexa_people.duty(code,name,active,can_edit,can_delete) VALUES('ik','ik',true,true,true) ON CONFLICT DO NOTHING")
            c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by) VALUES(%s,%s,'ik',%s,'Deneme','test')", (uuid4(), sub, today()))
        return sub
    def hareket(self, gun=0, **kw):
        return {'version': self.p.card(self.u)['version'], 'kind': 'unvan', 'effective': (today() + timedelta(days=gun)).isoformat(), 'titleIds': [self.titles[1]], 'unitId': self.units[0], 'reason': 'Görev değişikliği', 'documentNo': '', **kw}
    def sahip(self, q, *a):
        import psycopg
        with psycopg.connect(self.owner) as c:
            r = c.execute(q, a); return r.fetchall() if r.description else None
    def kart(self, tur, veri, sub=None, ident=None, v=None, ik=False):
        ident = ident or str(uuid4()); self.e.kart_yaz(self.a, {'changes': [dict(kind=tur, id=ident, version=v, subject=sub, sort=0, data=veri)], 'topic': '', 'summary': ''}, ik); return ident
    def kayitlar(self, tur): return [r for r in self.e.kayit.listing('kart')['items'] if r['kind'] == tur]

    def test_ileri_tarihli_hareket_tarihi_gelince_islenir(self):
        ident = str(uuid4()); r = self.e.hareket_ac(self.a, self.u, ident, {**self.hareket(5), 'mode': 'isle'}); self.assertEqual(r['status'], 'planned')
        self.assertEqual([str(t['id']) for t in self.p.card(self.u)['titles']], [self.titles[0]])
        with self.assertRaises(Conflict): self.p.move(self.a, self.u, str(uuid4()), self.hareket())
        with self.assertRaises(Conflict): self.e.hareket_ac(self.a, self.u, str(uuid4()), {**self.hareket(6), 'mode': 'isle'})
        self.sahip('UPDATE aidexa_people.movement_request SET effective=%s WHERE id=%s', today(), ident); self.e._gun = None
        o = self.e.hareketler(self.u); self.assertEqual(o['items'][0]['status'], 'applied'); k = self.p.card(self.u)
        self.assertEqual((str(k['titles'][0]['id']), len(k['movements']), k['movements'][0]['reason']), (self.titles[1], 1, 'Görev değişikliği')); self.assertIn('Kariyer hareketi işlendi', [x['islem'] for x in o['changes']])

    def test_vadesi_gelen_ama_kurali_tutmayan_hareket_planli_kalir(self):
        ident = str(uuid4()); self.e.hareket_ac(self.a, self.u, ident, {**self.hareket(5), 'mode': 'isle'})
        self.sahip('UPDATE aidexa_people.movement_request SET effective=%s WHERE id=%s', today(), ident); self.sahip('UPDATE aidexa_people.person SET active=false WHERE subject=%s', self.u); self.e._gun = None
        o = self.e.hareketler(self.u)['items'][0]; self.assertEqual(o['status'], 'planned'); self.assertIn('Pasif', o['note'])
        self.assertEqual(self.e.hareket_karar(self.a, self.u, ident, {'version': o['version'], 'action': 'cancel', 'note': ''})['status'], 'cancelled')

    def test_deneme_bitisi_hatirlatilir(self):
        amir = self.kisi(); bitis = today() + timedelta(days=20)
        eski = self.sahip("SELECT manager_subject FROM aidexa_people.units WHERE id=%s", self.units[0])[0][0]
        self.sahip('INSERT INTO aidexa_people.person_detail(subject,probation_end,updated_by) VALUES(%s,%s,%s)', self.u, bitis, 'test')
        self.sahip('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', amir, self.units[0])
        try:
            for _ in range(2): self.e._gun = None; self.e.vadesi_gelen()
            self.assertEqual(self.sahip('SELECT kind,starts,title FROM aidexa_people.calendar_notification WHERE subject=%s', amir), [('trial_end', bitis, 'Deneme süresi bitiyor · T P · ' + bitis.strftime('%d.%m.%Y'))])
            self.assertEqual(self.sahip("SELECT count(*) FROM aidexa_people.calendar_notification WHERE subject=%s", self.u)[0][0], 0)
        finally: self.sahip('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', eski, self.units[0])

    def test_deneme_hatirlatmasi_ik_biriminin_adina_bagli_degil(self):
        bas = self.kisi(); bitis = today() + timedelta(days=23)  # öbür testin kişisiyle aynı gün olmasın
        uid, ad, eski = self.sahip("SELECT id,name,manager_subject FROM aidexa_people.units WHERE code='IKM'")[0]
        self.sahip('INSERT INTO aidexa_people.person_detail(subject,probation_end,updated_by) VALUES(%s,%s,%s)', self.u, bitis, 'test')
        self.sahip("UPDATE aidexa_people.units SET manager_subject=%s,name='Çalışan Deneyimi Müdürlüğü' WHERE id=%s", bas, uid)
        try:
            for _ in range(2): self.e._gun = None; self.e.vadesi_gelen()
            self.assertEqual(self.sahip('SELECT kind,starts FROM aidexa_people.calendar_notification WHERE subject=%s AND title LIKE %s', bas, '% · T P · ' + bitis.strftime('%d.%m.%Y')), [('trial_end', bitis)])
        finally: self.sahip('UPDATE aidexa_people.units SET manager_subject=%s,name=%s WHERE id=%s', eski, ad, uid); self.sahip('DELETE FROM aidexa_people.person_detail WHERE subject=%s', self.u)

    def test_onay_akisi(self):
        ident = str(uuid4()); self.assertEqual(self.e.hareket_ac(self.a, self.u, ident, {**self.hareket(), 'mode': 'akis'})['status'], 'pending')
        with self.assertRaises(Invalid): self.e.hareket_karar(self.a, self.u, ident, {'version': 1, 'action': 'reject', 'note': 'yok'})
        n = len(self.e.hareketler(self.u)['items'][0]['steps'])
        for i in range(n): r = self.e.hareket_karar(self.a, self.u, ident, {'version': i + 1, 'action': 'approve', 'note': ''}); self.assertEqual(r['status'], 'applied' if i == n - 1 else 'pending')
        self.assertEqual(str(self.p.card(self.u)['titles'][0]['id']), self.titles[1])
        with self.assertRaises(Conflict): self.e.hareket_karar(self.a, self.u, ident, {'version': n + 1, 'action': 'cancel', 'note': ''})
        with self.assertRaises(Invalid): self.e.hareket_ac(self.a, self.u, str(uuid4()), {**self.hareket(titleIds=[self.titles[0]]), 'mode': 'isle'})

    def test_silinen_satir_saklanir(self):
        d = {k: None for k in FIELDS}; self.p.put_detail(self.a, self.u, {'version': None, 'detail': {**d, 'languages': [{'name': 'Arapça', 'level': 'A1', 'document': ''}]}}); self.p.put_detail(self.a, self.u, {'version': 1, 'detail': d})
        x, f = str(uuid4()), str(uuid4()); self.p.put_experience(self.a, self.u, x, {'version': None, 'title': 'Uzman', 'company': 'A', 'sector': '', 'starts': '2010-01-01', 'ends': '2012-01-01'}); self.p.delete_experience(self.a, self.u, x, {'version': 1})
        self.sahip("INSERT INTO aidexa_people.family_day(id,subject,name,kind,month,day,source) VALUES(%s,%s,'Rin','spouse',2,3,'hr')", f, self.u)
        self.e.aile_sil(self.a, self.u, f, {})
        with self.assertRaises(Missing): self.e.aile_sil(self.a, self.u, f, {})
        self.assertEqual([r[0] for r in self.sahip('SELECT source FROM aidexa_people.deleted_row WHERE subject=%s ORDER BY id', self.u)], ['languages', 'external_experience', 'family_day'])
        self.assertEqual(self.sahip("SELECT data->>'title' FROM aidexa_people.deleted_row WHERE row_id=%s", x)[0][0], 'Uzman')
        import psycopg
        for q in ('SELECT 1 FROM aidexa_people.deleted_row', 'DELETE FROM aidexa_people.movement_request', 'UPDATE aidexa_people.disiplin_kayit SET created_by=created_by'):
            with self.subTest(q), self.assertRaises(psycopg.errors.InsufficientPrivilege), self.s.tx() as c: c.execute(q)

    def test_tanimlar(self):
        self.assertEqual([r['data']['ad'] for r in self.kayitlar('kturu')][:3], ['Kadrolu', 'Deneme süreli', 'Sözleşmeli']); T = {'kod': None, 'ad': 'Yarı zamanlı', 'ack': '', 'deneme': False, 'belirli': False, 'aktif': True}
        i = self.kart('kturu', T)
        with self.assertRaises(Conflict): self.kart('kturu', {**T, 'ad': 'KADROLU'})
        with self.assertRaises(Conflict): self.kart('kturu', None, ident=self.kayitlar('kturu')[0]['id'], v=1)
        k = self.kart('kkart', {'yaka': 'mavi', 'yemek': '', 'yol': '', 'tur': i, 'metin': [{'id': 'm1', 'd': 'imza', 't': today().isoformat()}, {'id': 'm3', 'd': 'red', 't': None}]}, self.u)
        with self.assertRaises(Conflict): self.kart('kturu', None, ident=i, v=1)
        with self.assertRaises(Invalid): self.kart('kkart', {'yaka': '', 'yemek': '', 'yol': '', 'tur': None, 'metin': [{'id': 'm1', 'd': 'red', 't': None}]}, self.u, k, 1)
        with self.assertRaises(Forbidden): self.e.kart_yaz(self.u, {'changes': [dict(kind='kkart', id=k, version=1, subject=self.u, sort=0, data=None)], 'topic': '', 'summary': ''}, True)
        with self.assertRaises(Invalid): self.kart('kbelge', {'kod': 'ek_x', 'ad': 'Sağlık raporu ek', 'zorunlu': True, 'kosul': 'tum', 'saglik': False, 'aktif': True})
        b = self.kart('kbelge', {'kod': 'ek_calisma_izni', 'ad': 'Çalışma izni', 'zorunlu': True, 'kosul': 'yabanci', 'saglik': False, 'aktif': True}); self.yetki(self.a2()); y = str(uuid4())
        self.h.belge_ekle(self.ik, self.u, y, {'tur': 'ek_calisma_izni', 'ad': 'izin.pdf', 'icerik': PDF})
        with self.assertRaises(Conflict): self.kart('kbelge', None, ident=b, v=1)
        self.assertIn(('ek_calisma_izni', 'Çalışma izni'), [(x['tur'], x['turAd']) for x in self.h.ozet(self.ik, self.u)['belgeler']]); self.h.belge_sil(self.ik, self.u, y)
        d = self.kayitlar('kdeneme')[0]
        with self.assertRaises(Invalid): self.kart('kdeneme', {**d['data'], 'varsayilan': 3}, ident=d['id'], v=d['version'])
        with self.assertRaises(Conflict): self.kart('kdeneme', d['data'])
    def a2(self): self.ik = self.kisi(); return self.ik

    def test_ayrilis(self):
        A = {'tarih': (today() + timedelta(days=3)).isoformat(), 'neden': 'istifa', 'ac': '', 'durum': 'surec', 'borcOk': False, 'yontem': 'maas', 'kidemOk': False, 'hesap': [False] * 4}
        with self.assertRaises(Invalid): self.kart('kayrilis', {**A, 'neden': 'fesih'}, self.u)
        i = self.kart('kayrilis', A, self.u)
        with self.assertRaises(Conflict): self.p.move(self.a, self.u, str(uuid4()), self.hareket())
        with self.assertRaises(Conflict): self.kart('kayrilis', {**A, 'durum': 'bitti'}, self.u, i, 1)
        with self.assertRaises(Conflict): self.kart('kayrilis', {**A, 'neden': 'devir'}, self.u, i, 1)
        z, k = str(uuid4()), str(uuid4()); tam = {**A, 'durum': 'bitti', 'borcOk': True, 'kidemOk': True, 'hesap': [True] * 4}
        self.sahip("INSERT INTO aidexa_people.hr_record(id,kind,subject,data,updated_by) VALUES(%s,'zdemirbas',%s,'{}','test')", z, self.u)
        with self.assertRaises(Conflict): self.kart('kayrilis', tam, self.u, i, 1)
        self.sahip('DELETE FROM aidexa_people.hr_record WHERE id=%s', z); self.kart('kayrilis', tam, self.u, i, 1)
        d = self.p.card(self.u)['detail']; self.assertEqual((d['leave_date'].isoformat(), d['leave_reason']), (A['tarih'], 'İstifa'))
        with self.assertRaises(Conflict): self.kart('kayrilis', A, self.u, i, 2)

    def test_disiplin_sifreli_ve_gorev_yetkisiyle(self):
        D = {'tur': 'Yazılı uyarı', 'tarih': '2024-02-01', 'konu': 'Mesaiye geç gelme', 'yon': 'Disiplin Yönetmeliği', 'madde': '4', 'sav': 'Savunma alındı', 'savTarih': '2024-02-03', 'savMetin': 'Trafik nedeniyle geciktim.', 'karar': 'Yazılı uyarı verildi.', 'kararTarih': '2024-02-05', 'ek': {'ad': 'tutanak.pdf', 'icerik': PDF}}
        ik = self.kisi(); i = str(uuid4())
        with self.assertRaises(Forbidden): self.e.disiplin_listesi(ik, self.u)
        self.yetki(ik); self.e.disiplin_ekle(ik, self.u, i, D)
        for k in (dict(sav='Savunma istenmedi'), dict(savTarih='2024-01-01'), dict(kararTarih='2024-02-02'), dict(tarih='2019-01-01'), dict(karar='kısa')):
            with self.subTest(k), self.assertRaises(Invalid): self.e.disiplin_ekle(ik, self.u, str(uuid4()), {**D, **k})
        self.assertEqual(self.e.disiplin_listesi(ik, self.u)['items'], [{'id': i, 'tur': 'Yazılı uyarı', 'tarih': '2024-02-01', 'konu': 'Mesaiye geç gelme'}])
        o = self.e.disiplin_ac(ik, self.u, i); self.assertEqual((o['karar'], o['ekVar'], o['kim']), ('Yazılı uyarı verildi.', True, 'T P')); self.assertEqual(self.e.disiplin_eki(ik, self.u, i)[:2], ('tutanak.pdf', 'application/pdf'))
        self.assertNotIn('Mesaiye'.encode(), bytes(self.sahip('SELECT veri FROM aidexa_people.disiplin_kayit WHERE id=%s', i)[0][0]))
        self.assertEqual({x['alan_ad'] for x in self.h.goruntulemeler(self.u)['items']}, {'Disiplin kaydı'}); self.yetki(self.u); self.assertEqual(len(self.e.disiplin_listesi(self.u, self.u)['items']), 1)
        with self.assertRaises(Forbidden): self.e.disiplin_ekle(self.u, self.u, str(uuid4()), D)
        with self.assertRaises(Kapali): PersonelEk(self.s, self.p, Hassas(self.s, Kasa('/yok'))).disiplin_listesi(ik, self.u)

    def test_aday_cv_adayla_silinir(self):
        from aidexa_people.recruitment import Recruitment
        r = Recruitment(self.s); D = r.snapshot()['definitions']; ik = self.yetki(self.kisi()); p, a = str(uuid4()), str(uuid4()); ilk = lambda k: next(x['id'] for x in D if x['kind'] == k)
        pid = self.pozisyon(p); self.sahip("INSERT INTO aidexa_people.candidate(id,position_id,full_name,email,phone,source_id,stage_id) VALUES(%s,%s,'Aday Deneme','aday@ornek.test','0500 000 00 00',%s,%s)", a, pid, ilk('source'), ilk('stage'))
        with self.assertRaises(Forbidden): self.e.cv_yaz(self.kisi(), a, {'ad': 'cv.pdf', 'icerik': PDF})
        with self.assertRaises(Invalid): self.e.cv_yaz(ik, a, {'ad': 'cv.pdf', 'icerik': base64.b64encode(b'MZ').decode()})
        self.e.cv_yaz(ik, a, {'ad': 'cv.pdf', 'icerik': PDF}); self.assertEqual(self.e.cv(ik, a)[:2], ('cv.pdf', 'application/pdf')); self.assertEqual(next(x for x in r.snapshot()['candidates'] if str(x['id']) == a)['cv']['bicim'], 'application/pdf')
        self.e.cv_yaz(ik, a, {'ad': None, 'icerik': None})
        with self.assertRaises(Missing): self.e.cv(ik, a)
        self.e.cv_yaz(ik, a, {'ad': 'cv.pdf', 'icerik': PDF}); r.delete_candidate(self.a, a, {'version': 1}); self.assertEqual(self.sahip('SELECT 1 FROM aidexa_people.candidate_cv WHERE candidate_id=%s', a), [])
    def pozisyon(self, p):
        self.sahip("INSERT INTO aidexa_people.position_request(id,year,serial,unit_id,title_id,title_name,quantity,owner,reason,status,step,created_by,opened_on) VALUES(%s,2020,%s,%s,%s,'Deneme',1,%s,'Deneme','open',3,'test',%s)", p, uuid4().int % 90000 + 1, self.units[0], self.titles[0], self.u, today()); return p


if __name__ == '__main__': unittest.main()
