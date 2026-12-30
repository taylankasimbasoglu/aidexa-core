"""EXA-121: okundu onayı, performans ve İSG bildirimi, sağlık gözetimi, birim yöneticisinin vardiya ataması (073); gerçek PostgreSQL."""
import json
import os
import unittest
from datetime import timedelta
from uuid import uuid4
import psycopg
import hassas_ornek as O
import test_dokuman_postgres as D
import test_hassas_postgres as T
from aidexa_people import ik_bildirim
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.hassas import Hassas, Kapali, Kasa
from aidexa_people.hr_definitions import HrDefinitions
from aidexa_people.isg_saglik import IsgSaglik
from aidexa_people.okundu import Okundu
from aidexa_people.vardiya import BirimVardiya


def gun(n): return (today() + timedelta(days=n)).isoformat()


class IkBildirimPostgres(D.DokumanPostgres):
    @classmethod
    def tearDownClass(cls):
        cls.temizle(cls); super().tearDownClass()

    def temizle(self):
        with psycopg.connect(self.owner) as c:
            for q in ('dokuman_onay', 'isg_saglik', 'giris_cikis_belge'): c.execute('DELETE FROM aidexa_people.' + q)
            c.execute("DELETE FROM aidexa_people.calendar_notification"); c.execute("DELETE FROM aidexa_people.hr_record WHERE kind IN ('donem','degerlendirme','hatirlatma','olay','program','dtalimat') OR updated_by='test-e'")
            c.execute("DELETE FROM aidexa_people.hr_definition WHERE kind IN ('shift_unit','shift','worktime','org_setting','notice_template')"); c.execute('DELETE FROM aidexa_people.hr_definition_log')

    def setUp(self):
        super().setUp(); self.temizle(); self.addCleanup(self.temizle); self.o = Okundu(self.s, self.d); self.g = ik_bildirim.IkBildirim(self.s); self.sg = IsgSaglik(self.s, self.h)

    def kayit(self, kind, data, sub=None, ident=None):
        i = ident or uuid4()
        with psycopg.connect(self.owner) as c: c.execute("INSERT INTO aidexa_people.hr_record(id,kind,subject,sort,data,updated_by) VALUES(%s,%s,%s,0,%s,'test-e')", (i, kind, sub, json.dumps(data)))
        return str(i)

    def amir(self, sub, kim):
        with psycopg.connect(self.owner) as c: c.execute("UPDATE aidexa_people.units SET manager_subject=%s WHERE id=(SELECT unit_id FROM aidexa_people.person WHERE subject=%s)", (kim, sub))
        self.addCleanup(lambda: self.tablo2("UPDATE aidexa_people.units SET manager_subject=NULL WHERE manager_subject=%s", kim))

    def tablo2(self, q, *a):
        with psycopg.connect(self.owner) as c: c.execute(q, a)

    def kutu(self, sub): return [x[0] for x in self.tablo('SELECT title FROM aidexa_people.calendar_notification WHERE subject=%s ORDER BY created_at,title', sub)]

    def talimat(self, tid=None, v=None, surum='1.0', **k):
        i, t = str(uuid4()), tid or str(uuid4()); h = dict(D.HEDEF, tum=False, kisiler=[self.u])
        self.d.talimat(self.ik, i, dict(id=t, version=v, note='' if v is None else 'Yeni sürüm', ad='t.pdf', icerik=O.b64(O.pdf()), data=dict(dict(ad='Talimat ' + self.x, tur='genel', ozet='o', surum=surum, dosya=i, yayin=gun(0), hedef=h, onay=True, sure=5, yeniden=True, on=True), **k))); return t, i

    # ---- okundu onayı
    def test_onay_ve_hatirlatma(self):
        t, i = self.talimat(); b = self.kisi(); self.assertEqual(len(self.kutu(self.u)), 1); self.assertIn('Talimat ' + self.x, self.kutu(self.u)[0]); self.assertFalse(self.kutu(b))
        r, = [x for x in self.o.benim(self.u)['items'] if x['id'] == i]; self.assertEqual((r['onay'], r['onaylandi'], r['son']), (True, None, gun(5))); self.assertFalse([x for x in self.o.benim(b)['items'] if x['id'] == i])
        with self.assertRaises(Missing): self.o.onayla(b, i, {})
        with self.assertRaises(Missing): self.o.dosya(b, i, 'goruntule')
        self.assertEqual(self.o.dosya(self.u, i, 'goruntule')[2], O.pdf()); self.assertEqual(self.tablo('SELECT actor FROM aidexa_people.dokuman_erisim WHERE dosya=%s', i), [(self.u,)])
        self.assertEqual(self.o.hatirlat(self.ik, t, {}), {'sent': 1, 'waiting': 1}); self.assertEqual(self.o.hatirlat(self.ik, t, {})['sent'], 0)
        self.o.onayla(self.u, i, {}); self.assertEqual(list(self.d.listele(self.ik)['onaylar'][t]), [self.u]); self.assertEqual(self.o.hatirlat(self.ik, t, {}), {'sent': 0, 'waiting': 0})
        with self.assertRaisesRegex(Conflict, 'daha önce'): self.o.onayla(self.u, i, {})
        with self.assertRaises(Forbidden): self.o.hatirlat(self.kisi(), t, {})

    def test_yeni_surumde_yeniden_onay(self):
        for yeniden in (True, False):
            ad = f'Talimat {self.x} {yeniden}'; t, i = self.talimat(yeniden=yeniden, ad=ad); self.o.onayla(self.u, i, {}); _, j = self.talimat(t, 1, '2.0', yeniden=yeniden, ad=ad)
            r, = [x for x in self.o.benim(self.u)['items'] if x['id'] == j]; self.assertEqual(r['onaylandi'] is None, yeniden)
            with self.assertRaises(Missing): self.o.onayla(self.u, i, {})  # eski sürüm artık yayında değil

    def test_kurum_belgesi_orani_ve_hedef(self):
        g = str(uuid4()); self.yaz(('dgrup', g, None, dict(ad='G' + self.x, tur='Kişi grubu', uye=[self.u], on=True))); i = self.belge(kitle=[g]); self.o.onayla(self.u, i, {})
        r = self.satir(i); self.assertEqual((r['onaylayan'], r['kisi']), (1, 1)); self.assertFalse([x for x in self.o.benim(self.kisi())['items'] if x['id'] == i])
        j = self.belge(kitle=None, okundu=False)
        with self.assertRaisesRegex(Conflict, 'istenmiyor'): self.o.onayla(self.u, j, {})
        self.assertEqual(next(x['ad'] for x in self.o.benim(self.u)['items'] if x['id'] == i), 'Yönetmelik.pdf')
        k = Okundu(self.s, D.Dokumanlar(self.s, Hassas(self.s, Kasa('')))).benim(self.u); self.assertTrue(k['kapali']); self.assertFalse([x for x in k['items'] if x['id'] == i])
        with self.assertRaises(Missing): self.o.dosya(self.u, self.pb(), 'goruntule')  # personel belgesi bu uçtan açılmaz

    # ---- performans
    def donem(self, **k): return self.kayit('donem', dict(dict(ad='D', bas=gun(-30), bit=gun(30), son=gun(10), hB=gun(-30), hS=gun(-20), oB=gun(-19), oS=gun(3), yB=gun(4), yS=gun(8), tB=gun(-1), tS=gun(5), kal=gun(9), sonuc=gun(10), form=str(uuid4()), formY=str(uuid4()), durum='Açık'), **k))

    def test_performans_hatirlatmasi(self):
        with self.assertRaisesRegex(Conflict, 'dönem'): self.g.performans(self.ik, dict(groups=['oz'], subject=None))
        dn, m, b = self.donem(), self.kisi(1), self.kisi(); self.amir(self.u, m)
        for s, st in ((self.u, 'Öz değerlendirme'), (b, 'Yöneticide'), (self.ik, 'Tamamlandı')): self.kayit('degerlendirme', dict(donem=dn, hedef=0, oz=None, yon=None, not_='', durum=st), s)
        self.assertEqual(self.g.performans(self.ik, dict(groups=['oz'], subject=None)), {'sent': 1, 'managers': 0, 'waiting': 1}); self.assertIn('Öz değerlendirmeniz bekleniyor', self.kutu(self.u)[0])
        self.assertEqual(self.g.performans(self.ik, dict(groups=['oz', 'yon'], subject=None)), {'sent': 1, 'managers': 1, 'waiting': 2}); self.assertIn('1 kişinin', self.kutu(m)[0]); self.assertFalse(self.kutu(self.ik))
        with self.assertRaises(Missing): self.g.performans(self.ik, dict(groups=['oz'], subject=self.ik))
        for g in ([], ['x'], ['oz', 'oz'], 'oz'):
            with self.assertRaises(Invalid): self.g.performans(self.ik, dict(groups=g, subject=None))
        HrDefinitions(self.s).put(self.ik, 'notice_template', uuid4(), dict(version=None, active=False, data=dict(event='performance', title='Performans · {asama}', reason='Kapatma denemesi')))
        with self.assertRaisesRegex(Conflict, 'kapalı'): self.g.performans(self.ik, dict(groups=['oz'], subject=None))

    def test_performans_kurali_gununde_bir_kez(self):
        dn = self.donem(); self.kayit('degerlendirme', dict(donem=dn, hedef=0, oz=None, yon=None, not_='', durum='Öz değerlendirme'), self.u)
        k = dict(asama='Öz değerlendirme', grup='Öz değerlendirme bekleyen', zaman=-3, kanal=['Portal'], yon=False, aktif=True); self.kayit('hatirlatma', k); self.kayit('hatirlatma', dict(k, zaman=-1)); self.kayit('hatirlatma', dict(k, kanal=['E-posta']))
        for n in (1, 0):
            with self.s.tx() as c: self.assertEqual(ik_bildirim.performans_kurallari(self.s, c, today(), {}), n)
        self.assertIn('Öz değerlendirme', self.kutu(self.u)[0])

    # ---- İSG
    def test_sgk_ve_program(self):
        isg = self.kisi(); self.yetki(isg, 'isg', saglik=True); self.kayit('olay', dict(tur='İş kazası', d=gun(0), loc=str(uuid4()), yer='', t='t', sgk=None, dof='Açık', ter=None, akt=''), self.u)
        with self.s.tx() as c:
            b = ik_bildirim.is_gunu(today(), 3, set()); self.assertGreaterEqual(ik_bildirim.isg_uyarilari(self.s, c, b, {}), 1); self.assertEqual(ik_bildirim.isg_uyarilari(self.s, c, b, {}), 0); self.assertEqual(ik_bildirim.isg_uyarilari(self.s, c, b + timedelta(days=1), {}), 0)
        self.assertEqual(sum('SGK' in x for x in self.kutu(isg)), 1); y = today().year
        with self.assertRaisesRegex(Conflict, 'eğitim yok'): self.g.program(self.ik, dict(year=y))
        self.kayit('program', dict(yil=y, ay=1, egt=None, ad='p', hedef='h', kisi=1, dur='Planlandı')); self.assertGreaterEqual(self.g.program(self.ik, dict(year=y))['sent'], 3); self.assertEqual(self.g.program(self.ik, dict(year=y))['sent'], 0)

    def test_sgk_meslek_hastaligi(self):  # İSG-K11: aynı 3 iş günü; bildirimde olay türü yazar
        isg = self.kisi(); self.yetki(isg, 'isg', saglik=True); b = ik_bildirim.is_gunu(today(), 3, set())
        for tur in ('Meslek hastalığı şüphesi', 'Ramak kala'): self.kayit('olay', dict(tur=tur, d=gun(0), loc=str(uuid4()), yer='', t='t', sgk=None, dof='Yok', ter=None, akt=''))
        with self.s.tx() as c: ik_bildirim.isg_uyarilari(self.s, c, b, {})
        K = [x for x in self.kutu(isg) if 'SGK' in x]; self.assertEqual(len(K), 1); self.assertIn('Meslek hastalığı şüphesi', K[0])

    def test_egitim_bitisi_uyarisi(self):
        from aidexa_people.hr_records import IsgEgitim
        from aidexa_people.development import Development
        self.assertEqual(ik_bildirim.ay_ekle(today().replace(month=1, day=31), 1).month, 2); t = self.tablo("SELECT (data->>'kid') FROM aidexa_people.hr_record WHERE kind='egturu' ORDER BY sort LIMIT 1")[0][0]
        IsgEgitim(self.s, Development(self.s)).put(self.ik, self.u, str(uuid4()), dict(trainingId=t, completed=gun(-20), expires=gun(20)))
        with self.s.tx() as c: self.assertGreaterEqual(ik_bildirim.isg_uyarilari(self.s, c, today(), {}), 1)
        self.assertEqual(len(self.kutu(self.u)), 1)
        with self.s.tx() as c: ik_bildirim.isg_uyarilari(self.s, c, today() + timedelta(days=5), {})
        self.assertEqual(len(self.kutu(self.u)), 1)  # aynı eşik (30 gün) ikinci kez bildirilmez
        with self.s.tx() as c: ik_bildirim.isg_uyarilari(self.s, c, today() + timedelta(days=13), {})
        self.assertEqual(len(self.kutu(self.u)), 2)

    def test_temel_isg_tekrari_uc_ve_iki_yil(self):  # İSG-K05: az tehlikeli 3, tehlikeli 2 yıl; muayene süresi (A-56) ayrıdır
        from aidexa_people.hr_records import IsgEgitim
        from aidexa_people.development import Development
        t = self.tablo("SELECT data->>'kid' FROM aidexa_people.hr_record WHERE kind='egturu' AND data->>'per'='sinif' LIMIT 1")[0][0]
        IsgEgitim(self.s, Development(self.s)).put(self.ik, self.u, str(uuid4()), dict(trainingId=t, completed=gun(-20), expires=gun(20)))
        with self.s.tx() as c: c.execute('UPDATE aidexa_people.learning_record SET expires=NULL WHERE subject=%s', (self.u,))  # bitişi yazılmamış eski kayıt
        for sinif, ay in (('az_tehlikeli', 36), ('tehlikeli', 24)):
            with self.s.tx() as c:
                c.execute('UPDATE aidexa_people.person SET hazard_class=%s WHERE subject=%s', (sinif, self.u))
                self.assertEqual([x[3] for x in ik_bildirim.egitim_bitisleri(c) if x[1] == self.u], [ik_bildirim.ay_ekle(today() - timedelta(days=20), ay)])
        self.assertIn('az tehlikeli 3 yıl, tehlikeli 2 yıl', self.tablo("SELECT data->>'yasal' FROM aidexa_people.hr_record WHERE kind='uyari' AND data->>'key'='egit'")[0][0])

    def test_saglik_gozetimi(self):
        self.yetki(self.ik, 'isg', saglik=True); mt, ts = [self.tablo('SELECT id FROM aidexa_people.hr_record WHERE kind=%s AND ' + q + ' LIMIT 1', k) for k, q in (('mturu', "data->>'kay'<>'tek'"), ('testset', 'true'))]
        ts = str(ts[0][0]) if ts else self.kayit('testset', dict(ad='S', testler=['Test'], aktif=True)); mt = str(mt[0][0])
        i, v = str(uuid4()), dict(tip=mt, taken=gun(-10), renew=gun(7), sonuc='Uygun', ozel='yok'); yaz = lambda i=i, tur='muayene', n=None, sub=self.u, kim=self.ik, **k: self.sg.yaz(kim, i, dict(version=n, subject=sub, tur=tur, data=dict(v if tur == 'muayene' else dict(tsid=ts, son=gun(5), durum='Bekliyor', **{'not': ''}), **k)))
        with self.assertRaises(Forbidden): yaz(kim=self.kisi())
        with self.assertRaises(Forbidden): yaz(sub=self.ik)
        for k in (dict(taken=gun(1)), dict(renew=None), dict(sonuc='Hasta'), dict(tip=str(uuid4())), dict(renew=gun(-11))):
            with self.assertRaises(Invalid): yaz(**k)
        self.assertEqual(yaz()['version'], 1); self.assertNotIn('Uygun'.encode(), bytes(self.tablo('SELECT veri FROM aidexa_people.isg_saglik WHERE id=%s', i)[0][0]))
        with self.assertRaisesRegex(Conflict, 'zaten var'): yaz(str(uuid4()))
        with self.assertRaises(Conflict): yaz(n=5)
        self.assertEqual(yaz(n=1, sonuc='Şartlı uygun')['version'], 2); L = self.sg.listele(self.ik); self.assertEqual([(x['id'], x['data']['sonuc']) for x in L['items']], [(i, 'Şartlı uygun')])
        self.assertTrue(self.tablo("SELECT 1 FROM aidexa_people.hassas_goruntuleme WHERE actor=%s AND subject=%s AND alan='isg_saglik'", self.ik, self.u)); self.assertTrue(self.sg.listele(self.kisi())['kapali'])
        self.assertTrue(IsgSaglik(self.s, Hassas(self.s, Kasa(''))).listele(self.ik)['kapali'])
        with self.s.tx() as c: ik_bildirim.isg_uyarilari(self.s, c, today(), {}, self.sg)
        self.assertIn('Periyodik muayene', self.kutu(self.u)[0]); self.assertNotIn('Şartlı', self.kutu(self.u)[0])
        r = str(uuid4()); self.assertEqual(yaz(r, 'talep')['sent'], 1); self.assertEqual(self.sg.hatirlat(self.ik, r, {})['sent'], 1); self.assertEqual(self.sg.hatirlat(self.ik, r, {})['sent'], 0); self.assertEqual(self.sg.benim(self.u)['items'][0]['status'], 'Bekliyor'); self.assertFalse(self.sg.benim(self.ik)['items'])
        with self.assertRaisesRegex(Conflict, 'bekliyor'): yaz(str(uuid4()), 'talep')
        self.assertEqual(yaz(r, 'talep', 1, durum='Teslim alındı')['sent'], 0)
        with self.assertRaises(Conflict): yaz(r, 'talep', 2, durum='İptal')
        with self.assertRaises(Missing): self.sg.sil(self.ik, r, dict(version=2))
        self.sg.sil(self.ik, i, dict(version=2)); self.assertEqual([x['tur'] for x in self.sg.listele(self.ik)['items']], ['talep']); self.assertEqual(len(self.tablo('SELECT 1 FROM aidexa_people.isg_saglik WHERE id=%s', i)), 1)

    # ---- vardiya
    def test_birim_yoneticisi_vardiya(self):
        K = HrDefinitions(self.s); m = self.kisi(); self.amir(self.u, m); V = BirimVardiya(self.s, K); w, s, i = str(uuid4()), str(uuid4()), str(uuid4())
        K.put(self.ik, 'worktime', w, dict(version=None, active=True, data=dict(name='Şablon', start='08:30', end='17:30', rest=60, tolerance=10, days=5, default=True))); K.put(self.ik, 'shift', s, dict(version=None, active=True, data=dict(name='Vardiya', start='08:00', end='16:00', rest=60, worktimeId=w)))
        d = dict(unitId=str(self.units[0]['id']), shiftId=s, starts=gun(0)); self.assertFalse(V.listele(m)['enabled'])
        with self.assertRaisesRegex(Forbidden, 'kapalı'): V.ata(m, i, d)
        K.put(self.ik, 'org_setting', uuid4(), dict(version=None, active=True, data=dict(name='unit_manager_shift', on=True))); self.assertTrue(V.listele(m)['enabled']); self.assertFalse(V.listele(self.u)['enabled'])
        for kim, x in ((self.u, d), (m, dict(d, unitId=str(self.units[1]['id'])))):
            with self.assertRaisesRegex(Forbidden, 'yönettiğiniz'): V.ata(kim, i, x)
        V.ata(m, i, d); self.assertEqual([x['id'] for x in map(lambda x: dict(x, id=str(x['id'])), V.listele(m)['items'])], [i])
        with self.assertRaises(Forbidden): V.kaldir(self.u, i, dict(version=1))
        V.kaldir(m, i, dict(version=1)); self.assertFalse(V.listele(m)['items'])

    # ---- giriş-çıkış belgesi
    def test_giris_cikis_belgesi(self):
        from aidexa_people.giris_cikis_belge import GirisCikisBelge
        B, t, i = GirisCikisBelge(self.s, self.h), str(uuid4()), str(uuid4()); d = dict(ad='kanıt.pdf', icerik=O.b64(O.pdf())); b = self.kisi(); self.yetki(b)
        with self.assertRaises(Missing): B.ekle(self.ik, 'corrections', t, i, d)
        with psycopg.connect(self.owner) as c: c.execute("INSERT INTO aidexa_people.attendance_correction(id,subject,day,kind,time_at,reason,created_by) VALUES(%s,%s,%s,'missing_out','17:00','Çıkış unutuldu',%s)", (t, self.u, gun(-1), self.ik))
        with self.assertRaisesRegex(Forbidden, 'açan kişi'): B.ekle(b, 'corrections', t, i, d)
        for x in (dict(ad='a.exe', icerik=O.b64(b'MZ')), dict(ad='a.pdf')):
            with self.assertRaises(Invalid): B.ekle(self.ik, 'corrections', t, i, x)
        B.ekle(self.ik, 'corrections', t, i, d); self.assertEqual(B.ozet(self.ik), {'files': {t: {'id': i, 'name': 'kanıt.pdf'}}, 'filesClosed': ''}); self.assertNotIn(b'%PDF', bytes(self.tablo('SELECT veri FROM aidexa_people.giris_cikis_belge WHERE id=%s', i)[0][0]))
        with self.assertRaisesRegex(Conflict, 'zaten'): B.ekle(self.ik, 'corrections', t, str(uuid4()), d)
        self.assertEqual(B.ac(self.ik, i), ('kanıt.pdf', 'application/pdf', O.pdf())); self.assertEqual([x['alan_ad'] for x in self.h.goruntulemeler(self.u)['items']], ['Giriş-Çıkış destekleyici belgesi'])
        k = self.kisi(); self.assertTrue(B.ozet(k)['filesClosed']); self.assertFalse(B.ozet(k)['files'])
        with self.assertRaises(Forbidden): B.ac(k, i)
        self.assertTrue(GirisCikisBelge(self.s, Hassas(self.s, Kasa(''))).ozet(self.ik)['filesClosed'])


# Miras alınan Doküman testleri kendi modülünde koşar; burada yalnız yukarıdakiler.
for ad in [a for a in dir(D.DokumanPostgres) if a.startswith('test_')]: setattr(IkBildirimPostgres, ad, None)

if __name__ == '__main__':
    unittest.main()
