"""A-263 / A-264 / A-265: yetki düzeninin uygulanması. Düzen etkin değilken eski kurallar; etkinken rol, kapsam ve hassas bilgi."""
import importlib.util, json, os, re, sys, unittest
from pathlib import Path
from unittest import mock
from uuid import uuid4

if importlib.util.find_spec('psycopg'):
    import psycopg
    from aidexa_people import ik_erisim, yetki_kapi as kapi, yetki_oneri as oneri
    from aidexa_people.db import Store
    from aidexa_people.domain import Forbidden, today
    from aidexa_people.hassas import Hassas
    from aidexa_people.yetki import SINIRLI_EKRAN, Yetki, ekran_listesi

ROOT = Path(__file__).resolve().parents[1]
KATALOG = json.loads((ROOT / 'portal/catalog.json').read_text(encoding='utf-8'))
STUDYO = 'app/project-proposal-studio/'


def karar(ekran=None, kapsam=None, tur='tam', *ek): return kapi.Karar('ben', [(ekran or {}, kapsam, tur), *ek])


def ekran_kaynaklari():
    portal = str(ROOT / 'portal'); sys.path.insert(0, portal)
    try: import insan_kaynaklari as ik
    finally: sys.path.remove(portal)
    js = (ROOT / 'portal/insan_kaynaklari/gercek.js').read_text(encoding='utf-8')
    uc = dict(re.findall(r"(\w+): \['(/admin/[^'?]+)", js))
    return ik, uc, {ik.DOSYA_ADRES[d]: [k for k in ik.kaynaklar(d)[0].split() if k not in ('oturum',)] for d in ik.BAGLI if d in ik.DOSYA_ADRES}


class Tablo(unittest.TestCase):
    def test_ik_rolunun_her_ucu_bilincli_olarak_yazili(self):
        self.assertEqual(set(ik_erisim.IZINLI) - set(kapi.UCLAR), {('GET', '/admin/people')})  # eski ekranların listesi; yeni ekranlar kullanmaz
        self.assertFalse(set(kapi.UCLAR) - set(ik_erisim.IZINLI))

    def test_ekran_adlari_gercek(self):
        E = {e['key'][3:] for e in ekran_listesi([])}
        for k, (_, v) in kapi.UCLAR.items():
            if v not in ('*', '-', 'TANIM'): self.assertFalse(set(v.split()) - E, k)
        self.assertFalse(set(kapi.TANIM.values()) - E)

    def test_tek_ekran_acan_rol_o_ekranin_butun_kaynaklarini_okur(self):
        _, uc, K = ekran_kaynaklari(); self.assertGreater(len(uc), 30)
        for adres, L in K.items():
            if adres in ('benim-sayfam', 'gorevler'): continue
            ekran = {'ik/' + ('ik-paneli' if adres == 'bildirimler' else adres): 1}
            for k in L:
                with self.subTest(adres + ' ' + k): self.assertEqual(karar(ekran).uc('GET', uc[k].replace('/admin/org/history/', '/admin/org/history')).red, '')
                if set(ekran) <= SINIRLI_EKRAN:
                    with self.subTest('sınırlı ' + adres + ' ' + k): self.assertEqual(karar(ekran, frozenset({'x'})).uc('GET', uc[k]).red, '')

    def test_duzey_ve_salt_okunur_mesajlari(self):
        p = '/admin/leave-requests/<sub>/<ident>'
        self.assertEqual(karar({'ik/izin-takvimi': 3}).uc('PATCH', p).red, '')
        self.assertEqual(karar({'ik/izin-takvimi': 2}).uc('PATCH', p).red, kapi.YOK); self.assertEqual(karar({'ik/izin-takvimi': 2}).uc('PUT', p).red, '')
        self.assertEqual(karar({'ik/izin-takvimi': 1}, None, 'salt').uc('PUT', p).red, kapi.SALT); self.assertEqual(karar({'ik/izin-takvimi': 1}, None, 'tanitim').uc('PUT', p).red, kapi.TANITIM)
        self.assertEqual(karar({'ik/izin-takvimi': 1}, None, 'tanitim', ({'ik/izin-takvimi': 2}, None, 'tam')).uc('PUT', p).red, '')  # başka rolü olan etkilenmez
        self.assertEqual(karar().uc('GET', '/admin/context').red, kapi.YOK); self.assertEqual(karar({'ik/raporlar': 3}).uc('GET', '/admin/hr/audit').red, kapi.YOK)

    def test_salt_okunur_rol_hicbir_yonetim_ucuna_yazamaz(self):
        for tur, metin in (('salt', kapi.SALT), ('tanitim', kapi.TANITIM)):
            k = karar({e['key']: 1 for e in ekran_listesi(KATALOG)}, None, tur)
            for (m, u), (_, v) in kapi.UCLAR.items():
                with self.subTest(m + ' ' + u): self.assertEqual(k.uc(m, u, 'worktime').red, '' if m == 'GET' or v == '-' else metin)

    def test_tanim_turu_kendi_ekranina_bagli(self):
        u = '/admin/hr/definitions/<kind>/<ident>'
        self.assertEqual(karar({'ik/vekalet': 2}).uc('PUT', u, 'delegation_rule').red, ''); self.assertEqual(karar({'ik/vekalet': 2}).uc('PUT', u, 'org_setting').red, kapi.YOK); self.assertEqual(karar({'ik/vekalet': 3}).uc('PUT', u, 'yeni').red, kapi.YOK)

    def test_sinirli_rol_kurum_isteyen_ucu_acamaz(self):
        k = karar({e: 3 for e in SINIRLI_EKRAN}, frozenset({'a'}))
        for m, u in (('PUT', '/admin/people/<sub>'), ('PUT', '/admin/org/hidden'), ('PUT', '/admin/leave-types/<code>'), ('PATCH', '/admin/leave-type-order'), ('PUT', '/admin/hr/people/<sub>/manager')): self.assertEqual(k.uc(m, u).red, kapi.KURUM, u)
        self.assertEqual(k.uc('PUT', '/admin/leave/<sub>').sinir, {'a'})
        for (m, u), _ in kapi.UCLAR.items():  # süzgeci ya da kendi denetimi olmayan okuma sınırlı role açılmaz
            z = k.uc(m, u, 'worktime')
            if m == 'GET' and not z.red and not z.kendi: self.assertTrue(z.suz or '<sub>' in u or u in kapi.KISISIZ or u in kapi.MODUL_SUZER, u)

    def test_portal_rolleri_ve_studyo(self):
        k = karar({'app/fleet-management/bakim': 1, STUDYO + 'x': 1}); self.assertEqual(k.roller({'portal-access', 'access-human-resources', 'access-arsiv'}), {'portal-access', 'access-fleet-management'})
        self.assertIn('access-project-proposal-studio', karar({STUDYO + 'x': 2}).roller({'portal-access'})); self.assertIn('access-human-resources', karar({'ik/raporlar': 1}).roller(set()))
        self.assertEqual(karar({'ik/raporlar': 1}).adresler(), {'raporlar', 'benim-sayfam', 'gorevler'}); self.assertIn('bildirimler', karar({'ik/ik-paneli': 1}).adresler())

    def test_veritabani_kapaliyken(self):
        s = mock.MagicMock(); s.tx.side_effect = psycopg.OperationalError('x'); k = kapi.Kapi(s)
        with self.assertRaises(psycopg.Error): k.karar('ben')
        k._son = True
        with self.assertRaises(psycopg.Error): k.karar('ben')
        k._son = False; self.assertIsNone(k.karar('ben'))


class Portal(unittest.TestCase):
    """Sayfa ve menü: gerçek portal_backend, sahte yetki kaydı."""
    def istemci(self, k, roller=frozenset({'portal-access'})):
        from flask import Flask
        portal = str(ROOT / 'portal'); sys.path.insert(0, portal)
        try: import portal_backend as pb
        finally: sys.path.remove(portal)
        app = Flask('t', template_folder=portal); app.secret_key = 'x'; app.add_url_rule('/panel', 'panel', lambda: '')
        app.extensions['aidexa_yetki_v1'] = lambda sub: k
        with mock.patch.dict(os.environ, {'AIDEXA_IK_ACIK': '1'}): pb.register(app, lambda: k.roller(set(roller)) if k and 'portal-admin' not in roller else set(roller))
        c = app.test_client()
        with c.session_transaction() as s: s.update(sub='ben', access_token='t', csrf='c' * 32, name='Deneme')
        return c

    def test_ekran_ve_menu(self):
        c = self.istemci(karar({'ik/vekalet': 1, 'ik/raporlar': 2})); r = c.get('/insan-kaynaklari/vekalet'); self.assertEqual(r.status_code, 200)
        self.assertIn('data-izin="BenimSayfam Gorevler Raporlar Vekalet"', r.get_data(as_text=True))
        for a in ('ik-paneli', 'personel-listesi', 'bildirimler', 'sistem-ayarlari'): self.assertEqual(c.get('/insan-kaynaklari/' + a).status_code, 403, a)
        self.assertEqual(c.get('/insan-kaynaklari').headers['Location'].rsplit('/', 1)[-1], 'raporlar')
        self.assertEqual(self.istemci(karar()).get('/insan-kaynaklari/vekalet').status_code, 403)

    def test_duzen_yokken_eskisi_gibi(self):
        c = self.istemci(None, {'portal-access', 'access-human-resources'}); r = c.get('/insan-kaynaklari/sistem-ayarlari'); self.assertEqual(r.status_code, 200); self.assertNotIn('data-izin', r.get_data(as_text=True))
        c = self.istemci(karar(), {'portal-access', 'portal-admin'}); r = c.get('/insan-kaynaklari/sistem-ayarlari'); self.assertEqual(r.status_code, 200); self.assertNotIn('data-izin', r.get_data(as_text=True))  # portal yöneticisi kapıdan geçmez

    def test_modul_bolumleri_ve_studyo(self):
        c = self.istemci(karar({'app/fleet-management/bakim': 1})); a = next(x for g in KATALOG for x in g['apps'] if x['slug'] == 'fleet-management')
        L = [x for g in c.get('/portal-v127/context').get_json()['catalog'] for x in g['apps']]; self.assertEqual([x['slug'] for x in L if x['access_granted']], ['fleet-management'])
        self.assertEqual([s['path'] for s in next(x for x in L if x['slug'] == a['slug'])['workspace']['sections']], ['bakim'])
        diger = next(s['path'] for s in a['workspace']['sections'] if s['path'] != 'bakim'); self.assertEqual((c.get('/%s/bakim' % a['id']).status_code, c.get('/%s/%s' % (a['id'], diger)).status_code), (200, 403))
        st = next(x for g in KATALOG for x in g['apps'] if x['slug'] == 'project-proposal-studio')
        k = karar({e['key']: 1 for e in ekran_listesi(KATALOG)}, None, 'salt'); r = self.istemci(k).get('/' + st['id']); self.assertEqual(r.status_code, 403); self.assertIn('Denetçi ve Tanıtım rollerine şimdilik kapalıdır', r.get_data(as_text=True))


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class Uygulama(unittest.TestCase):
    """Sentetik üç birim: üst, alt ve yan. Gerçek uçlar, gerçek veritabanı."""
    def setUp(self):
        import test_ik_erisim as e
        self.e = e; self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.y = Yetki(self.s, KATALOG); self.x = uuid4().hex[:8]; self.k = {}
        with self.kok() as c:
            tip = c.execute('SELECT id FROM aidexa_people.unit_types LIMIT 1').fetchone()[0]
            self.b = {a: str(uuid4()) for a in ('ust', 'alt', 'yan')}
            for a, i in self.b.items(): c.execute('INSERT INTO aidexa_people.units(id,parent_id,code,name,unit_type_id) VALUES(%s,%s,%s,%s,%s)', (i, self.b['ust'] if a == 'alt' else None, 'YK' + a + self.x, 'Kapı ' + a + self.x, tip))
            for ad, birim in (('ben', 'ust'), ('ast', 'alt'), ('yan', 'yan'), ('vekil', 'yan')):
                self.k[ad] = 'kapi-' + ad + self.x
                c.execute("INSERT INTO aidexa_people.person(subject,first_name,last_name,account_type,active,unit_id) VALUES(%s,%s,'Deneme','staff',true,%s)", (self.k[ad], ad, self.b[birim]))
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='etkin'")

    def kok(self): return psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN'])

    def tearDown(self):
        with self.kok() as c:
            c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'"); L = list(self.k.values())
            for q in ('staff_delegation WHERE principal', 'duty_assignment WHERE subject', 'family_request WHERE subject', 'person WHERE subject'): c.execute('DELETE FROM aidexa_people.' + q + '=ANY(%s)', (L,))
            c.execute('DELETE FROM aidexa_people.duty WHERE code LIKE %s', ('kp_%' + self.x,)); c.execute('DELETE FROM aidexa_people.units WHERE id=%s', (self.b['alt'],)); c.execute('DELETE FROM aidexa_people.units WHERE id=ANY(%s)', (list(self.b.values()),))

    def rol(self, kim, ad='r', birim=None, **k):
        kod = 'kp_' + ad + self.x; self.y.rol('test-admin', kod, dict(dict(name='Kapı ' + kod, description='', scope='kurum', screens={}, sensitive=[], all=False, tour=False, active=True, version=None), **k))
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,unit_id,starts,reason,assigned_by) VALUES(%s,%s,%s,%s,%s,'Deneme','test-admin')", (uuid4(), self.k[kim], kod, birim, today()))
        return kod

    def istemci(self, kim, roller=('portal-access',), **k):
        # portal/security.py gibi: düzen etkinse roller kişinin rol kaydından türetilir
        z = kapi.Kapi(self.s, KATALOG).karar(self.k[kim]) if 'portal-admin' not in roller else None; roller = z.roller(set(roller)) if z else roller
        with mock.patch.object(self.e, 'SUB', self.k[kim]): c = self.e.make(set(roller), store=self.s, sub=self.k[kim], **k)
        return c

    def al(self, c, yol, kod=200):
        r = c.get(self.e.P + yol); self.assertEqual(r.status_code, kod, (yol, r.get_data(as_text=True)[:300])); return r.get_json()

    def yaz(self, c, yontem, yol, govde=None):
        r = c.open(self.e.P + yol, method=yontem, json=govde or {}, headers=self.e.H); return r.status_code, (r.get_json(silent=True) or {}).get('error')

    def test_hazirlikta_eski_kurallar(self):
        self.rol('ben', all=True)
        with self.kok() as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")
        self.assertIsNone(kapi.Kapi(self.s, KATALOG).karar(self.k['ben']))
        self.al(self.istemci('ben'), '/admin/hr/people', 403); self.al(self.istemci('ben', ('portal-access', 'access-human-resources')), '/admin/hr/people')

    def test_rolsuz_kisi_ve_eski_rol(self):
        self.al(self.istemci('ben', ('portal-access', 'access-human-resources')), '/admin/hr/people', 403)  # düzen etkinken Keycloak İK rolü yetmez
        self.al(self.istemci('ben', ('portal-access', 'portal-admin')), '/admin/hr/people'); self.assertEqual(Yetki(self.s).kisi(self.k['ben'])['roles'], [])

    def test_mfa_tazeligi_aranir(self):
        self.rol('ben', all=True); c = self.istemci('ben', auth_age=999999); self.assertEqual(c.get(self.e.P + '/admin/hr/people').status_code, 403)

    def test_denetci_ve_tanitim_okur_yazamaz(self):
        self.rol('ben', 'd', all=True); self.rol('yan', 't', all=True, tour=True)
        for kim, metin in (('ben', kapi.SALT), ('yan', kapi.TANITIM)):
            c = self.istemci(kim)
            self.assertGreaterEqual({r['subject'] for r in self.al(c, '/admin/hr/people')['items']}, set(self.k.values()))
            for y in ('/admin/hr/summary', '/admin/leave-requests', '/admin/hr/records/performans', '/admin/attendance', '/admin/hr/changes', '/admin/hr/definitions', '/admin/hr/people/' + self.k['ast']): self.al(c, y)
            for m, y in (('PUT', '/admin/hr/people/%s/detail' % self.k['ast']), ('PUT', '/admin/hr/records/performans'), ('PATCH', '/admin/leave-requests/%s/%s' % (self.k['ast'], uuid4())), ('PUT', '/admin/hr/definitions/worktime/' + str(uuid4()))): self.assertEqual(self.yaz(c, m, y), (403, metin))
            self.assertTrue(self.al(c, '/admin/context')['yetki']['salt']); self.al(c, '/admin/hr/audit', 403)
            h = Hassas(self.s)
            with self.s.tx() as t: self.assertEqual(h.turleri(t, self.k[kim], self.k['ast']), frozenset())

    def test_kendi_birimi_ve_altini_gorur(self):
        self.rol('ben', scope='kendi_birim', screens={e: 3 for e in SINIRLI_EKRAN}); c = self.istemci('ben'); ic, dis = {self.k['ben'], self.k['ast']}, self.k['yan']
        self.assertEqual({r['subject'] for r in self.al(c, '/admin/hr/people')['items']}, ic)
        for y in kapi.OKU:
            if '<' in y[1] or self_red(y): continue
            r = c.get(self.e.P + y[1]); self.assertIn(r.status_code, (200, 503), y); self.assertNotIn(dis, r.get_data(as_text=True), y)
        self.al(c, '/admin/hr/people/' + self.k['ast']); self.al(c, '/admin/hr/people/' + dis, 403); self.al(c, '/admin/leave/' + dis, 403)
        self.assertEqual(self.yaz(c, 'PUT', '/admin/leave/' + dis), (403, kapi.DISI)); self.assertEqual(self.yaz(c, 'PUT', '/admin/people/' + self.k['ast']), (403, kapi.KURUM))
        self.assertEqual(self.yaz(c, 'PUT', '/admin/attendance/entries/' + str(uuid4()), {'subject': dis}), (403, kapi.DISI)); self.assertEqual(self.yaz(c, 'PATCH', '/admin/attendance/overtime/' + str(uuid4())), (403, kapi.DISI))
        self.assertEqual(self.yaz(c, 'PUT', '/admin/hr/people/%s/detail' % self.k['ben'])[1], ik_erisim.KENDI_KAYDI)
        self.assertNotIn(self.yaz(c, 'PUT', '/admin/leave/' + self.k['ast'])[0], (401, 403))

    def test_kapsam_turleri(self):
        with self.s.tx() as c:
            f = lambda kapsam, birim=None, tur='ek', kim='ben': Yetki.kisiler(c, {'kind': tur, '_kisi': self.k[kim], '_birim': birim}, {'scope': kapsam})
            self.assertIsNone(f('kurum')); self.assertIsNone(f('birim')); self.assertEqual(f('kendi'), {self.k['ben']})
            self.assertEqual(f('kendi_birim'), {self.k['ben'], self.k['ast']}); self.assertEqual(f('birim', self.b['yan']), {self.k['ben'], self.k['yan'], self.k['vekil']})
            self.assertEqual(f('kendi_lokasyon'), {self.k['ben']}); self.assertEqual(f('kendi_birim', tur='vekalet'), {self.k['ast']})  # vekil, vekil edenin kendi kaydına işlem yapamaz

    def test_hassas_bilgi_rolden_yalniz_gorur(self):
        self.rol('ben', scope='kendi_birim', screens={'ik/personel-karti': 1}, sensitive=['ucret']); h = Hassas(self.s); b, a, y = self.k['ben'], self.k['ast'], self.k['yan']
        with self.s.tx() as c:
            self.assertEqual(h.turleri(c, b, a), {'ucret'}); self.assertEqual(h.turleri(c, b, y), frozenset()); h.erisim(c, b, a, tur='ucret')
            for k in (dict(tur='iban'), dict(tur='kimlik'), dict(), dict(saglik=True), dict(tur='ucret', islem='yaz')):
                with self.assertRaises(Forbidden, msg=k): h.erisim(c, b, a, **k)
            with self.assertRaises(Forbidden): h.erisim(c, b, y, tur='ucret')
            z = h.kapsam(c, b); self.assertEqual({str(u) for u in z['gor']}, {self.b['ust'], self.b['alt']}); self.assertEqual(z['yaz'], set())

    def test_saglik_ve_belge_ayri(self):
        self.rol('ben', screens={'ik/personel-karti': 1}, sensitive=['saglik']); self.rol('yan', 'b', screens={'ik/personel-karti': 1}, sensitive=['belge']); h = Hassas(self.s)
        with self.s.tx() as c:
            h.erisim(c, self.k['ben'], self.k['ast'], saglik=True); self.assertTrue(h.gorur(c, self.k['yan'], None, kurum=True)); self.assertFalse(h.gorur(c, self.k['ben'], None, kurum=True))
        with self.s.tx() as c:
            with self.assertRaises(Forbidden): h.erisim(c, self.k['yan'], self.k['ast'], saglik=True)

    def test_vekalet_rolu_getirir_suresi_bitince_biter(self):
        kod = self.rol('ben', scope='kendi_birim', screens={'ik/izin-takvimi': 3}, sensitive=['saglik', 'ucret']); K = kapi.Kapi(self.s, KATALOG); i = uuid4()
        with self.kok() as c:
            c.execute("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends,created_by) VALUES(%s,%s,%s,'assignment',%s,%s,%s)", (i, self.k['ben'], self.k['vekil'], today(), today(), self.k['yan']))
        self.assertEqual(K.karar(self.k['vekil']).ik_ekranlari(), set()); self.y.vekalet_ver('test-admin', 'manual', str(i), {'items': ['ik/izin-takvimi', 'hassas/ucret'], 'version': None}); K = kapi.Kapi(self.s, KATALOG)
        z = K.karar(self.k['vekil']).uc('PATCH', '/admin/leave-requests/<sub>/<ident>'); self.assertEqual((z.red, z.sinir), ('', {self.k['ast']}))
        h = Hassas(self.s)
        with self.s.tx() as c: self.assertEqual(h.turleri(c, self.k['vekil'], self.k['ast']), {'ucret'}); self.assertEqual(h.turleri(c, self.k['vekil'], self.k['ben']), frozenset())
        with self.kok() as c: c.execute("UPDATE aidexa_people.staff_delegation SET starts=current_date-9,ends=current_date-2 WHERE id=%s", (i,))
        self.assertEqual(K.karar(self.k['vekil']).ik_ekranlari(), set())


    def test_vekilin_islemi_vekaleten_isaretlenir(self):
        i = uuid4(); self.rol('ben', screens={'ik/calisan-karnesi': 3, 'ik/personel-karti': 3}); hedef = self.k['yan']; F = str(uuid4()); D = str(uuid4())
        with self.kok() as c: c.execute("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends) VALUES(%s,%s,%s,'assignment',%s,%s)", (i, self.k['ben'], self.k['vekil'], today(), today()))
        yol = '/admin/people/%s/family/' % hedef
        self.assertEqual(kapi.Kapi(self.s, KATALOG).karar(self.k['vekil']).ik_ekranlari(), set())  # Admin seçmeden geçmez
        self.y.vekalet_ver('test-admin', 'manual', str(i), {'items': ['ik/personel-karti'], 'version': None}); z = kapi.Kapi(self.s, KATALOG).karar(self.k['vekil']); self.assertEqual(z.ik_ekranlari(), {'personel-karti'})
        u = ('PUT', '/admin/people/<sub>/family/<ident>'); self.assertEqual(z.uc(*u).vekaleten(hedef), (self.k['ben'],)); self.assertEqual(kapi.Kapi(self.s, KATALOG).karar(self.k['ben']).uc(*u).vekaleten(hedef), ())
        def govde():
            with self.kok() as c: v = c.execute('SELECT version FROM aidexa_people.person WHERE subject=%s', (hedef,)).fetchone()[0]
            return {'version': v, 'record': {'name': 'Deneme', 'kind': 'child', 'event': 'birth', 'date': '2015-05-05'}}
        def kayit(kim):
            with self.kok() as c: return [r[0] for r in c.execute("SELECT action FROM aidexa_people.audit WHERE actor=%s AND target=%s", (self.k[kim], self.k['ben'])).fetchall()]
        kod, h = self.yaz(self.istemci('vekil'), 'PUT', yol + F, govde()); self.assertEqual((kod, h), (200, None)); self.assertTrue(kayit('vekil') and all(x.startswith('vekaleten.') for x in kayit('vekil')), kayit('vekil'))
        kod, h = self.yaz(self.istemci('ben'), 'PUT', yol + D, govde()); self.assertEqual((kod, h), (200, None)); self.assertEqual(kayit('ben'), [])
        self.rol('vekil', 'kendi', screens={'ik/personel-karti': 2}); n = len(kayit('vekil')); self.assertEqual(self.yaz(self.istemci('vekil'), 'PUT', yol + str(uuid4()), govde())[0], 200); self.assertEqual(len(kayit('vekil')), n)  # kendi rolü yetiyorsa vekaleten sayılmaz


def self_red(y): return bool(karar({e: 3 for e in SINIRLI_EKRAN}, frozenset({'x'})).uc(*y).red)


if __name__ == '__main__': unittest.main()
