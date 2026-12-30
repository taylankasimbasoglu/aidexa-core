"""EXA-117 (İSG-K11): İSG Yönetimi uçları; gerçek uç ve gerçek PostgreSQL (tek kullanımlık veritabanı)."""
import json, os, unittest
from datetime import timedelta
from uuid import uuid4
from unittest import mock
import psycopg
from aidexa_people import yetki_kapi as kapi
from aidexa_people.domain import today
from aidexa_people.hr_records import HrRecords
from test_isg_yonetim import AYAR, DOF, gun, istek, satir

HAZIR = os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES'
if HAZIR: import test_yetki_kapi as T
APP = 'app/occupational-safety/'
ISG = ('portal-access', 'access-occupational-safety')


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class IsgYonetimPostgres(unittest.TestCase):
    kok, rol, al = (T.Uygulama.kok, T.Uygulama.rol, T.Uygulama.al) if HAZIR else (None,) * 3

    def setUp(self):
        T.Uygulama.setUp(self); self.duzen(False); self.ekran = next(a for a in kapi.Kapi(self.s, T.KATALOG).yetki.anahtar if a.startswith(APP))

    def tearDown(self):
        with self.kok() as c:
            c.execute("DELETE FROM aidexa_people.hr_record WHERE kind LIKE 'iy%%' OR kind IN ('isyeri','olay','kkt') OR subject=ANY(%s)", (list(self.k.values()),)); c.execute("DELETE FROM aidexa_people.hr_record_log WHERE area='isgyon'")
        T.Uygulama.tearDown(self)

    def duzen(self, etkin):
        with self.kok() as c: c.execute('UPDATE aidexa_people.yetki_duzeni SET durum=%s', ('etkin' if etkin else 'hazirlik',))

    def istemci(self, kim='ben', roller=ISG):
        c = T.Uygulama.istemci(self, kim, roller); c.application.extensions['aidexa_yetki_v1'] = kapi.Kapi(self.s, T.KATALOG).karar; return c  # canlıdaki gibi katalogla: make() kataloğu vermez
    def oku(self, c=None): return self.al(c or self.istemci(), '/isg/kayitlar')
    def yaz(self, *l, c=None, kod=200):
        r = (c or self.istemci()).put(self.e.P + '/isg/kayitlar', json=istek(*l), headers=self.e.H); self.assertEqual(r.status_code, kod, r.get_data(as_text=True)[:300]); return (r.get_json() or {}).get('error', '')

    def test_yaz_oku_cakisma_iz(self):
        a = satir('iyayar', AYAR); d = satir('iydof', DOF, self.k['ast']); self.yaz(a, d); r = self.oku(); self.assertTrue(r['yaz']); self.assertEqual(r['bugun'], today().isoformat())
        k = next(x for x in r['items'] if x['id'] == d['id']); self.assertEqual((k['version'], k['subject'], k['data']), (1, self.k['ast'], DOF))
        self.yaz(dict(d, version=1, data=dict(DOF, kapanis=gun()))); self.assertIn('değişti', self.yaz(dict(d, version=1), kod=409))
        # Bir satırı geçersiz istekte hiçbiri yazılmaz
        self.yaz(dict(a, version=1, data=dict(AYAR, tatbikatAy=6)), satir('iydof', DOF, 'yok-' + self.x), kod=400); self.assertEqual(next(x for x in self.oku()['items'] if x['kind'] == 'iyayar')['data']['tatbikatAy'], 12)
        with self.kok() as c: self.assertEqual({x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s AND actor=%s', (self.k['ast'], self.k['ben'])).fetchall()}, {'hr.iydof.create', 'hr.iydof.update'})

    def test_kisi_ve_birim_baglari(self):
        e = dict(ad='Tahliye ' + self.x, tur='Tahliye', birim=self.b['alt'], uyeler=[self.k['yan']], baslangic=None)
        self.yaz(satir('iyekip', e, self.k['ast'])); self.assertIn('birim', self.yaz(satir('iyekip', dict(e, ad='B', birim=str(uuid4()))), kod=400)); self.assertIn('personel', self.yaz(satir('iyekip', dict(e, ad='C', uyeler=['yok'])), kod=400))
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['yan'],))
        r = self.oku(); self.assertNotIn(self.k['yan'], {p['id'] for p in r['kisi']}); self.assertIn('ayrıldı', r['eski'][self.k['yan']]); self.assertNotIn(self.k['vekil'], r['eski'])
        self.assertIn('personel', self.yaz(satir('iytemsilci', dict(baslangic=None), self.k['yan']), kod=400))  # ayrılan kişi yeni kayda bağlanmaz

    def test_bugun_izinli_ve_vekil(self):
        """A-286: yalnız bugün izinli olduğu ve vekili döner; tür, neden ve tarih dönmez."""
        def izin(k, b, s, v=None, durum='approved'):
            with self.kok() as c: c.execute("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,1,1,%s,%s)", (str(uuid4()), self.k[k], today() + timedelta(days=b), today() + timedelta(days=s), durum, v and self.k[v]))
        P = lambda: {p['id']: p for p in self.oku()['kisi']}  # noqa: E731
        try:
            izin('ast', -1, 1, 'vekil'); izin('yan', 0, 0); izin('ben', 1, 3, 'vekil'); izin('vekil', 0, 0, durum='pending'); p = P()
            self.assertEqual(p[self.k['ast']]['izinli'], {'vekil': self.k['vekil'], 'ad': p[self.k['vekil']]['ad']}); self.assertEqual(p[self.k['yan']]['izinli'], {'vekil': None, 'ad': ''})
            for k in ('ben', 'vekil'): self.assertNotIn('izinli', p[self.k[k]])
            with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['vekil'],))
            self.assertEqual(P()[self.k['ast']]['izinli'], {'vekil': None, 'ad': ''})  # ayrılan kişi vekil gösterilmez
        finally:
            with self.kok() as c: c.execute('DELETE FROM aidexa_people.leave_request WHERE subject=ANY(%s)', (list(self.k.values()),))

    def test_ad_birim_ik_kaydindan(self):
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.person SET first_name='Aiko',last_name='Tanaka',registry_no='P'||(('x'||substr(md5(subject),1,7))::bit(28)::int %% 8999999 + 1000000)::text WHERE subject=ANY(%s)", ([self.k['ast'], self.k['yan']],)); c.execute("UPDATE aidexa_people.units SET name='Saha' WHERE id=ANY(%s)", ([self.b['alt'], self.b['yan']],)); c.execute("UPDATE aidexa_people.units SET hazard_class='tehlikeli' WHERE id=%s", (self.b['alt'],))
        r = self.oku(); P = {p['id']: p for p in r['kisi']}; B = {b['id']: b for b in r['birim']}; a = P[self.k['ast']]
        self.assertTrue(a['ad'].startswith('Aiko Tanaka (P')); self.assertNotEqual(a['ad'], P[self.k['yan']]['ad']); self.assertEqual((a['birim'], a['sinif']), (self.b['alt'], 'tehlikeli'))
        self.assertNotEqual(B[self.b['alt']]['ad'], B[self.b['yan']]['ad']); self.assertIn('Kapı ust', B[self.b['alt']]['ad'])
        self.assertEqual(set(a), {'id', 'ad', 'gorev', 'birim', 'giris', 'sinif'})
        with self.kok() as c: c.execute("UPDATE aidexa_people.person SET last_name='Mori' WHERE subject=%s", (self.k['ast'],))
        self.assertEqual({p['id']: p for p in self.oku()['kisi']}[self.k['ast']]['ad'], 'Aiko Mori')

    def test_nace_iki_ekranda_tek_kayit(self):
        i = str(uuid4()); d = dict(birim=self.b['ust'], nace='88.99.08', resmi='Tehlikeli'); self.yaz(satir('isyeri', d, ident=i)); H = HrRecords(self.s)
        self.assertEqual(next(x for x in H.listing('isg')['items'] if x['id'] == i)['data'], d)
        H.save('test-admin', 'isg', istek(satir('isyeri', dict(d, resmi='Çok tehlikeli'), ident=i, surum=1))); r = next(x for x in self.oku()['isyeri'] if x['id'] == i); self.assertEqual((r['version'], r['resmi']), (2, 'Çok tehlikeli'))
        self.yaz(satir('isyeri', d), kod=409); self.yaz(satir('isyeri', dict(d, nace='1'), ident=i, surum=2), kod=400)
        for tur in ('olay', 'kkt', 'uyari'): self.yaz(satir(tur, {}), kod=400)  # İSG ve Uyum'un başka kaydı buradan yazılmaz
        self.yaz(satir('isyeri', d, ident=i, surum=2), satir('iyayar', AYAR), kod=400)

    def test_kaza_ve_kkd_ayni_kayit(self):
        o = dict(tur='İş kazası', d=gun(-1), loc=self.b['alt'], yer='Depo', t='Palet devrildi', sgk=None, dof='Açık', ter=gun(5), akt='Raf', kolluk=True); i = str(uuid4()); HrRecords(self.s).save('test-admin', 'isg', istek(satir('olay', o, self.k['ast'], i)))
        x = next(x for x in self.oku()['kaza'] if x['id'] == i); self.assertEqual((x['tur'], x['yer'], x['kolluk'], x['sgk']), ('İş kazası', 'Depo', True, None)); self.assertGreater(x['son'], gun(1)); self.assertNotIn('subject', x); self.assertNotIn(self.k['ast'], json.dumps(x))
        with self.kok() as c:
            k = c.execute("SELECT id FROM aidexa_people.hr_record WHERE kind='kk' LIMIT 1").fetchone(); kk = str(k[0]) if k else str(uuid4())
            c.execute("INSERT INTO aidexa_people.hr_record(id,kind,subject,sort,data,updated_by) VALUES(%s,'kkt',%s,0,%s,'test-e')", (uuid4(), self.k['ast'], json.dumps(dict(no=9999, k=kk, teslim=gun(-2), yen=gun(90), tut='İmzalı', tpl=None, durum='Aktif'))))
        x = next(x for x in self.oku()['kkd'] if x['subject'] == self.k['ast']); self.assertEqual((x['adet'], x['egitim'], x['tutanak'], x['verilis']), (None, None, True, gun(-2)))

    def test_eski_yetki(self):
        for r in (('portal-access',), ('portal-access', 'access-human-resources')):
            c = self.istemci(roller=r)
            for y in ('kayitlar', 'saglik'): self.al(c, '/isg/' + y, 403)
            self.yaz(satir('iyayar', AYAR), c=c, kod=403)
        c = self.istemci(); self.assertEqual(c.put(self.e.P + '/isg/kayitlar', json=istek(satir('iyayar', AYAR)), headers={'Origin': 'https://kotu.example'}).status_code, 403)
        r = self.al(c, '/isg/saglik'); self.assertTrue(r['kapali']); self.assertEqual((r['muayene'], r['test']), ([], []))

    def test_yetki_duzeni(self):
        self.duzen(True); self.al(self.istemci(roller=('portal-access',)), '/isg/kayitlar', 403)
        self.rol('ben', 's', screens={self.ekran: 1}); self.rol('ast', 'y', screens={self.ekran: 2}); self.rol('yan', 't', all=True, tour=True)
        for kim, metin in (('ben', kapi.SALT), ('yan', kapi.TANITIM)):
            c = self.istemci(kim, ('portal-access',)); r = self.oku(c); self.assertEqual((r['yaz'], r['neden']), (False, metin)); self.assertEqual(self.yaz(satir('iyayar', AYAR), c=c, kod=403), metin)
        c = self.istemci('ast', ('portal-access',)); self.assertTrue(self.oku(c)['yaz']); self.yaz(satir('iyayar', AYAR), c=c)

    def test_saglik_ayrintisi_donmez(self):
        from aidexa_people.isg_yonetim import IsgYonetim
        L = [dict(id='1', subject='a', tur='muayene', version=1, data=dict(tip='m', taken='2026-01-05', renew='2027-01-05', sonuc='Uygun değil', ozel='gizli')), dict(id='2', subject='a', tur='talep', version=1, data=dict(tsid='yok', son=gun(3), durum='Bekliyor', ist=gun(-1), hat=None)) | {}]; L[1]['data']['not'] = 'gizli'
        r = IsgYonetim(self.s, None, mock.Mock(listele=lambda a: dict(items=L, kapali=''))).saglik_oku('ben', set(ISG), None)
        self.assertEqual(r['muayene'], [dict(subject='a', tur='m', tarih='2026-01-05', yenileme='2027-01-05')]); self.assertNotIn('gizli', json.dumps(r)); self.assertNotIn('Uygun', json.dumps(r)); self.assertEqual(r['test'][0]['durum'], 'Bekliyor')


if __name__ == '__main__': unittest.main()
