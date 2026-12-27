"""A-263 / A-264 / A-265: rol ekran düzeyleri, unvan-rol bağı, öneriler ve kişinin etkin yetkisi."""
import json, os, unittest, psycopg
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from aidexa_people import yetki_oneri as oneri
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Invalid, Missing, today
from aidexa_people.duties import Duties
from aidexa_people.titles import Titles
from aidexa_people.yetki import IK_EKRAN, KILITLI, ROLE_BAGLI_DEGIL, Yetki, birlestir, ekran_listesi

ROOT = Path(__file__).resolve().parents[1]
KATALOG = json.loads((ROOT / 'portal/catalog.json').read_text(encoding='utf-8'))


class Katalog(unittest.TestCase):
    def test_ik_ekranlari_adres_dosyasiyla_ayni(self):
        A = {x['adres'].rsplit('/', 1)[-1] for x in json.loads((ROOT / 'portal/insan_kaynaklari/adresler.json').read_text(encoding='utf-8'))}
        self.assertEqual({a for a, _ in IK_EKRAN} | ROLE_BAGLI_DEGIL, A)
        self.assertFalse({a for a, _ in IK_EKRAN} & ROLE_BAGLI_DEGIL)

    def test_butun_moduller_listede_ve_yeni_modul_kendiliginden_gelir(self):
        E = ekran_listesi(KATALOG); K = [e['key'] for e in E]
        self.assertEqual(len(K), len(set(K)))
        self.assertEqual({e['app'] for e in E} - {''}, {a['slug'] for g in KATALOG for a in g['apps']})
        yeni = ekran_listesi(KATALOG + [{'title': 'Yeni', 'apps': [{'slug': 'yeni-modul', 'title': 'Yeni Modül'}]}])
        self.assertEqual([e['key'] for e in yeni if e['key'] not in K], ['app/yeni-modul/ana'])

    def test_onerilen_ekranlar_gercek_ve_yeni_ekran_yalniz_butun_ekranlar_rolunde(self):
        G = {e['key'] for e in ekran_listesi(KATALOG)}
        for kod, r in oneri.ROLLER.items():
            for k in r['screens']: self.assertTrue(any(e.startswith(k[:-1]) for e in G) if k.endswith('*') else k in G, (kod, k))
            self.assertFalse(r['all'] and r['screens'], kod)
            self.assertTrue(not r['tour'] or r['all'], kod)
        rol = lambda **k: {'all': False, 'screens': {}, 'sensitive': [], 'scope': 'kurum', **k}
        ekran, _ = birlestir([({'kind': 'ek'}, rol(screens={'ik/raporlar': 2}))], ['ik/raporlar', 'app/yeni/ana'])
        self.assertEqual(list(ekran), ['ik/raporlar'])
        ekran, _ = birlestir([({'kind': 'ek'}, rol(all=True))], ['ik/raporlar', 'app/yeni/ana'])
        self.assertEqual({k: v['level'] for k, v in ekran.items()}, {'ik/raporlar': 1, 'app/yeni/ana': 1})

    def test_unvan_onerileri(self):
        for ad, kod in {'Temsilci': 'temsilci', 'Temsilci Yardımcısı': 'temsilcilik_yonetimi', 'İç Denetçi': 'denetci', 'Rehberlik ve Denetim Koordinatörü': 'denetci', 'İnsan Kaynakları Yöneticisi': 'ik_yonetici',
                        'İnsan Kaynakları Uzmanı': 'ik_calisan', 'Muhasebe Uzman Yardımcısı': 'mali_calisan', 'Şoför': 'genel_personel', 'Uzman': None, 'Müdür': None, 'Danışman': None}.items(): self.assertEqual(oneri.unvan_rolu(ad), kod, ad)
        self.assertEqual(oneri.ROLLER['temsilci']['sensitive'], ['ucret']); self.assertEqual(oneri.ROLLER['temsilci']['scope'], 'kendi_birim')
        for k in ('denetci', 'tanitim', 'ust_yonetim'): self.assertEqual(oneri.ROLLER[k]['sensitive'], [])


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class Kayit(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.y = Yetki(self.s, KATALOG); self.d = Duties(self.s); self.t = Titles(self.s); self.a = 'test-admin'; self.x = uuid4().hex[:8]

    def tearDown(self):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            c.execute('DELETE FROM aidexa_people.title_duty'); c.execute("DELETE FROM aidexa_people.staff_delegation WHERE principal LIKE 'yet-%'")
            c.execute("DELETE FROM aidexa_people.duty_assignment WHERE subject LIKE 'yet-%'"); c.execute('DELETE FROM aidexa_people.duty WHERE NOT core AND (code=ANY(%s) OR code LIKE %s)', (list(oneri.ROLLER), 'yt_%'))
            c.execute("DELETE FROM aidexa_people.person_titles WHERE person_subject LIKE 'yet-%'"); c.execute("DELETE FROM aidexa_people.person WHERE subject LIKE 'yet-%'"); c.execute("DELETE FROM aidexa_people.titles WHERE name LIKE 'Yetki Deneme%'")

    def rol(self, kod='a', **k):
        kod = 'yt_%s_%s' % (kod, self.x)
        d = dict(name='Rol ' + kod, description='', scope='kurum', screens={'ik/raporlar': 1}, sensitive=[], all=False, tour=False, active=True, version=None); d.update(k); self.y.rol(self.a, kod, d); return kod

    def oku(self, kod): return next(r for r in self.y.listing()['roles'] if r['code'] == kod)

    def unvan(self, ad='A'):
        with self.s.tx() as c: g = c.execute('SELECT id FROM aidexa_people.title_groups ORDER BY name LIMIT 1').fetchone()['id']
        ad = 'Yetki Deneme %s %s' % (ad, self.x); return str(self.t.add(self.a, dict(name=ad, groupId=str(g)))['id']), ad

    def kisi(self, unvan=None):
        ids = [str(t['id']) for t in self.y.listing()['titles'] if t['name'] == unvan]
        sub = 'yet-' + uuid4().hex; self.s.put_person(self.a, sub, dict(first='Yetki', last='Deneme', title='', titleIds=ids, unitId=None, start=None, type='staff', active=True, version=None)); return sub

    def bagla(self, tid, kod, eski=None): return self.y.unvanlar(self.a, {'items': [{'titleId': tid, 'role': kod, 'from': eski}]})

    def ek(self, sub, kod, ends=None, starts=None): i = str(uuid4()); self.d.assign(self.a, i, dict(subject=sub, dutyCode=kod, unitId=None, starts=(starts or today()).isoformat(), ends=ends and ends.isoformat(), reason='Deneme')); return i

    def test_rol_kaydi_ve_cakisma(self):
        k = self.rol(screens={'ik/performans': 1, 'ik/izin-takvimi': 3}, sensitive=['ucret'], scope='kendi_birim'); r = self.oku(k)
        self.assertEqual((r['screens'], r['sensitive'], r['scope'], r['version']), ({'ik/performans': 1, 'ik/izin-takvimi': 3}, ['ucret'], 'kendi_birim', 1))
        d = dict(name=r['name'], description='', scope='kendi_birim', screens={}, sensitive=[], all=False, tour=False, active=True, version=1); self.y.rol(self.a, k, d); self.assertEqual(self.oku(k)['screens'], {})
        with self.assertRaises(Conflict): self.y.rol(self.a, k, d)
        with self.assertRaises(Conflict): self.y.rol(self.a, 'yt_z_' + self.x, {**d, 'version': None})  # aynı ad

    def test_gecersiz_roller_reddedilir(self):
        for k in (dict(screens={'ik/yok': 1}), dict(screens={'ik/raporlar': 4}), dict(screens={'ik/raporlar': True}), dict(all=True), dict(tour=True, screens={}), dict(sensitive=['parola']), dict(sensitive=['ucret', 'ucret']), dict(scope='dunya'), dict(scope='kendi_birim'), dict(scope='birim', screens={}, all=True)):
            with self.assertRaises(Invalid, msg=k): self.rol(**k)
        for kod in KILITLI:
            with self.assertRaises(Invalid): self.y.rol(self.a, kod, dict(name='x', description='', scope='kurum', screens={}, sensitive=[], all=False, tour=False, active=True, version=None))

    def test_salt_okunur_role_islem_yetkisi_verilemez(self):
        k = self.rol(all=True, screens={}); r = next(x for x in self.d.listing()['duties'] if x['code'] == k)
        self.assertFalse(r['can_edit'] or r['can_approve'] or r['can_delete'])
        with self.assertRaises(Invalid): self.d.put(self.a, k, dict(name=r['name'], description='', scope='kurum', canView=True, canEdit=True, canApprove=False, canClose=False, canDelete=False, delegable=True, active=True, version=1))
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c, self.assertRaises(psycopg.errors.CheckViolation): c.execute('UPDATE aidexa_people.duty SET can_edit=true WHERE code=%s', (k,))

    def test_unvan_rolu_getirir_ek_rol_ekler_en_yuksek_duzey_gecer(self):
        a, b = self.rol('a', screens={'ik/izin-takvimi': 1, 'ik/performans': 2}), self.rol('b', screens={'ik/izin-takvimi': 3, 'app/fleet-management/bakim': 2}, sensitive=['ucret'], scope='kendi_birim')
        tid, ad = self.unvan(); sub = self.kisi(ad); diger = self.kisi(ad); self.assertEqual(self.y.kisi(sub)['screens'], {}); self.assertEqual(self.y.kisi(sub)['titlesWithoutRole'], [ad])
        self.bagla(tid, a); self.ek(sub, b, today() + timedelta(5)); k = self.y.kisi(sub)
        self.assertEqual({e: v['level'] for e, v in k['screens'].items()}, {'ik/izin-takvimi': 3, 'ik/performans': 2, 'app/fleet-management/bakim': 2})
        self.assertEqual([f['kind'] for f in k['screens']['ik/izin-takvimi']['from']], ['unvan', 'ek']); self.assertEqual(k['sensitive']['ucret'][0]['scope'], 'kendi_birim')
        self.assertEqual({e: v['level'] for e, v in self.y.kisi(diger)['screens'].items()}, {'ik/izin-takvimi': 1, 'ik/performans': 2})  # ek rol yalnız o kişiyi etkiler

    def test_karsilastirma_yalniz_okur_ve_kisi_ekraniyla_ayni_sonucu_verir(self):
        k = self.rol(screens={'ik/izin-takvimi': 3}, sensitive=['ucret']); t = self.rol('t', screens={}, all=True, tour=True); tid, ad = self.unvan(); self.bagla(tid, k); a, b, z = self.kisi(ad), self.kisi(ad), self.kisi(); self.ek(b, t); self.ek(z, t)
        r = self.y.karsilastir(); K = {p['subject']: p for p in r['people']}; self.assertEqual(r['state'], 'hazirlik')
        for s in (a, b, z): self.assertEqual(K[s]['screens'], {e: v['level'] for e, v in self.y.kisi(s)['screens'].items()})
        self.assertEqual((K[a]['screens'], K[a]['sensitive'], K[a]['readOnly'], len(K[a]['roles'])), ({'ik/izin-takvimi': 3}, ['ucret'], False, 1)); self.assertEqual((K[b]['readOnly'], K[z]['readOnly']), (False, True))
        self.assertFalse([e for e in K[z]['screens'] if e.startswith('app/project-proposal-studio/')])

    def test_gecis_onay_ister_geri_donulur_ve_kayda_gecer(self):
        s = self.y.karsilastir()['stateVersion']; g = lambda durum, v, onay=True: self.y.durum(self.a, dict(state=durum, version=v, reviewed=onay))
        with self.assertRaises(Conflict): g('etkin', s)  # hiçbir unvanın rolü yokken geçilmez
        k = self.rol(); tid, _ = self.unvan(); self.bagla(tid, k)
        try:
            for x in (False, None, 1):
                with self.assertRaises(Invalid): g('etkin', s, x)
            with self.assertRaises(Conflict): g('etkin', s + 1)
            with self.assertRaises(Conflict): g('hazirlik', s)
            with self.assertRaises(Invalid): g('acik', s)
            self.assertEqual(g('etkin', s), {'state': 'etkin', 'stateVersion': s + 1}); self.assertEqual(self.y.listing()['state'], 'etkin')
            self.assertEqual(g('hazirlik', s + 1)['state'], 'hazirlik'); self.assertEqual(next(t['role'] for t in self.y.listing()['titles'] if str(t['id']) == tid), k)  # kayıtlar kalır
            with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: self.assertEqual([r[0] for r in c.execute("SELECT action FROM aidexa_people.audit WHERE target='yetki_duzeni' ORDER BY id DESC LIMIT 2").fetchall()], ['duty.duzen:hazirlik', 'duty.duzen:etkin'])
        finally:
            with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute("UPDATE aidexa_people.yetki_duzeni SET durum='hazirlik'")

    def test_suresi_dolan_baslamayan_ve_ayrilan(self):
        k = self.rol(); tid, ad = self.unvan(); self.bagla(tid, k); sub = self.kisi(); self.ek(sub, k, starts=today() + timedelta(3)); self.assertEqual(self.y.kisi(sub)['roles'], [])
        i = self.ek(self.kisi(), k)
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: s2 = c.execute("UPDATE aidexa_people.duty_assignment SET starts=current_date-9,ends=current_date-2 WHERE id=%s RETURNING subject", (i,)).fetchone()[0]
        self.assertEqual(self.y.kisi(s2)['roles'], [])
        s3 = self.kisi(ad); self.assertEqual(len(self.y.kisi(s3)['roles']), 1)
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (s3,))
        self.assertEqual(self.y.kisi(s3)['roles'], [])
        with self.assertRaises(Missing): self.y.kisi('yet-yok')

    def test_unvan_bagi_cakisma_ve_kapali_rol(self):
        k = self.rol(); tid, _ = self.unvan(); self.bagla(tid, k)
        with self.assertRaises(Conflict): self.bagla(tid, None)
        with self.assertRaises(Conflict): self.y.rol(self.a, k, dict(name='Rol ' + k, description='', scope='kurum', screens={}, sensitive=[], all=False, tour=False, active=False, version=1))
        with self.assertRaises(Invalid): self.bagla(tid, self.rol('b', scope='birim'), k)
        with self.assertRaises(Invalid): self.bagla(tid, 'yok_boyle', k)
        with self.assertRaises(Missing): self.bagla(str(uuid4()), k)
        self.bagla(tid, None, k); self.assertIsNone(next(t for t in self.y.listing()['titles'] if str(t['id']) == tid)['role'])

    def test_unvan_birlesince_rol_kaybolmaz(self):
        k = self.rol(); (kaynak, _), (hedef, _) = self.unvan('Kaynak'), self.unvan('Hedef'); self.bagla(kaynak, k); self.t.merge(self.a, kaynak, {'targetId': hedef, 'version': 1})
        R = {str(t['id']): t['role'] for t in self.y.listing()['titles']}; self.assertEqual(R[hedef], k)

    def test_vekalet_devredilebilir_ek_rolu_getirir_saglik_gecmez(self):
        k = self.rol(sensitive=['saglik', 'ucret']); asil, vekil = self.kisi(), self.kisi(); self.ek(asil, k)
        did = uuid4()
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            kol = {r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='aidexa_people' AND table_name='staff_delegation' AND is_nullable='NO' AND column_default IS NULL")}
            deger = {'id': did, 'principal': asil, 'deputy': vekil, 'starts': today(), 'ends': today() + timedelta(2), 'status': 'active', 'reason': 'other', 'created_by': self.a, 'scope': 'Deneme', 'assigned_by': self.a}
            kol |= {'status'}; c.execute('INSERT INTO aidexa_people.staff_delegation(%s) VALUES(%s)' % (','.join(sorted(kol)), ','.join(['%s'] * len(kol))), [deger[x] for x in sorted(kol)])
            c.execute('INSERT INTO aidexa_people.staff_delegation_duty(delegation_id,duty_code) VALUES(%s,%s)', (did, k))
        self.assertEqual(self.y.kisi(vekil)['roles'], []); K = [x['key'] for x in self.y.vekalet('manual', did)['items']]; self.assertNotIn('hassas/saglik', K); self.y.vekalet_ver(self.a, 'manual', did, {'items': K, 'version': None})  # A-270: yalnız Admin'deki seçim geçer
        v = self.y.kisi(vekil); self.assertEqual([r['kind'] for r in v['roles']], ['vekalet']); self.assertEqual(list(v['sensitive']), ['ucret'])

    def vekil(self, asil, vekil, gun=2, basla=0):
        i = str(uuid4())
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends) VALUES(%s,%s,%s,'other',%s,%s)", (i, asil, vekil, today() + timedelta(basla), today() + timedelta(gun)))
        return i

    def test_vekile_yalniz_secilen_yetki_gecer(self):
        k = self.rol(screens={'ik/raporlar': 3, 'ik/ik-butcesi': 2}, sensitive=['saglik', 'ucret', 'iban']); tid, ad = self.unvan(); self.bagla(tid, k); asil, vekil, uc = self.kisi(ad), self.kisi(), self.kisi(); i = self.vekil(asil, vekil)
        self.assertEqual(self.y.kisi(vekil)['roles'], [])  # seçim yoksa unvandan gelen hiçbir yetki geçmez
        g = self.y.vekalet('manual', i); self.assertEqual(([x['key'] for x in g['items']], g['decided'], g['version']), (['ik/ik-butcesi', 'ik/raporlar', 'hassas/ucret', 'hassas/iban'], False, None)); self.assertFalse(any(x['given'] for x in g['items']))
        for kotu in (['hassas/saglik'], ['ik/personel-listesi'], ['yok']):
            with self.assertRaises(Conflict): self.y.vekalet_ver(self.a, 'manual', i, {'items': kotu, 'version': None})
        with self.assertRaises(Invalid): self.y.vekalet_ver(self.a, 'manual', i, {'items': ['ik/raporlar', 'ik/raporlar'], 'version': None})
        self.assertEqual(self.y.vekalet_ver(self.a, 'manual', i, {'items': ['ik/raporlar', 'hassas/ucret'], 'version': None}), {'version': 1, 'given': 2, 'total': 4})
        v = self.y.kisi(vekil); self.assertEqual(({e: x['level'] for e, x in v['screens'].items()}, list(v['sensitive']), [r['kind'] for r in v['roles']]), ({'ik/raporlar': 3}, ['ucret'], ['vekalet']))
        with self.assertRaises(Conflict): self.y.vekalet_ver(self.a, 'manual', i, {'items': [], 'version': None})
        x = next(z for z in self.y.vekaletler()['items'] if str(z['id']) == i); self.assertEqual((x['decided'], x['given'], x['total']), (True, 2, 4))
        j = self.vekil(vekil, uc); self.assertEqual(self.y.vekalet('manual', j)['items'], [])  # vekaletle gelen yetki yeniden devredilemez
        self.y.vekalet_ver(self.a, 'manual', i, {'items': [], 'version': 1}); self.assertEqual(self.y.kisi(vekil)['roles'], [])
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: L = [r[0] for r in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s ORDER BY id', (vekil,)).fetchall()]
        self.assertTrue({'delegation.yetki:2/4', 'delegation.ver:ik/raporlar', 'delegation.ver:hassas/ucret', 'delegation.yetki:0/4', 'delegation.al:ik/raporlar'} <= set(L), L)

    def test_vekilin_yetkisi_kaynagi_ve_suresiyle_biter(self):
        k = self.rol(screens={'ik/raporlar': 1}); tid, ad = self.unvan(); self.bagla(tid, k); asil, vekil, yeni = self.kisi(ad), self.kisi(), self.kisi()
        i = self.vekil(asil, vekil, 9, 3); self.y.vekalet_ver(self.a, 'manual', i, {'items': ['ik/raporlar'], 'version': None}); self.assertEqual(self.y.kisi(vekil)['roles'], [])  # başlamadı
        def yaz(q, *p):
            with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute(q, p)
        yaz('UPDATE aidexa_people.staff_delegation SET starts=%s WHERE id=%s', today(), i); self.assertEqual(list(self.y.kisi(vekil)['screens']), ['ik/raporlar'])
        yaz('UPDATE aidexa_people.staff_delegation SET deputy=%s WHERE id=%s', yeni, i)  # vekil değişti: eski seçim yeni vekile geçmez
        self.assertEqual((self.y.kisi(yeni)['roles'], self.y.kisi(vekil)['roles']), ([], [])); g = self.y.vekalet('manual', i); self.assertEqual((g['decided'], g['version'], [x['given'] for x in g['items']]), (False, 1, [False]))
        self.y.vekalet_ver(self.a, 'manual', i, {'items': ['ik/raporlar'], 'version': 1}); self.assertEqual(list(self.y.kisi(yeni)['screens']), ['ik/raporlar'])
        self.bagla(tid, None, k); self.assertEqual(self.y.kisi(yeni)['roles'], []); self.bagla(tid, k); self.assertEqual(len(self.y.kisi(yeni)['roles']), 1)
        yaz('UPDATE aidexa_people.staff_delegation SET starts=%s,ends=%s WHERE id=%s', today() - timedelta(5), today() - timedelta(1), i); self.assertEqual(self.y.kisi(yeni)['roles'], [])
        with self.assertRaises(Conflict): self.y.vekalet('manual', i)

    def test_izindeki_vekil_ve_onceden_secilen_ek_rol(self):
        k = self.rol(screens={'ik/raporlar': 2}); asil, vekil = self.kisi(), self.kisi(); self.ek(asil, k); i, j = str(uuid4()), self.vekil(asil, vekil)
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute('INSERT INTO aidexa_people.staff_delegation_duty(delegation_id,duty_code) VALUES(%s,%s)', (j, k))
        self.assertEqual([x['given'] for x in self.y.vekalet('manual', j)['items']], [False]); self.assertEqual(self.y.kisi(vekil)['roles'], [])  # A-270: İK ekranında önceden seçilen ek rol Admin seçmeden geçmez
        self.y.vekalet_ver(self.a, 'manual', j, {'items': ['ik/raporlar'], 'version': None}); self.assertEqual(len(self.y.kisi(vekil)['roles']), 1)
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            kol = {r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='aidexa_people' AND table_name='leave_request' AND is_nullable='NO' AND column_default IS NULL")}
            tur = c.execute('SELECT code FROM aidexa_people.leave_type ORDER BY code LIMIT 1').fetchone()[0]; deger = {'id': i, 'subject': asil, 'starts': today(), 'ends': today(), 'days': 1, 'requested': 1, 'charged': 1, 'note': '', 'type': tur, 'leave_type': tur, 'kind': tur, 'status': 'approved', 'deputy': vekil}
            kol |= {'status', 'deputy', 'charged'}; c.execute('INSERT INTO aidexa_people.leave_request(%s) VALUES(%s)' % (','.join(sorted(kol)), ','.join(['%s'] * len(kol))), [deger[x] for x in sorted(kol)])
        try:
            self.y.vekalet_ver(self.a, 'manual', j, {'items': [], 'version': 1})  # elle açılan vekalet kapatılır; izin vekaleti kendi seçimini ister
            self.assertEqual(self.y.kisi(vekil)['roles'], []); self.y.vekalet_ver(self.a, 'leave', i, {'items': ['ik/raporlar'], 'version': None}); self.assertEqual(self.y.kisi(vekil)['screens']['ik/raporlar']['level'], 2)
            with self.assertRaises(Missing): self.y.vekalet('leave', j)
            with self.assertRaises(Invalid): self.y.vekalet('baska', i)
        finally:
            with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c: c.execute('DELETE FROM aidexa_people.leave_request WHERE id=%s', (i,))

    def test_salt_okunur_rolden_vekile_gecen_salt_okunur_kalir(self):
        k, t = self.rol(all=True, screens={}), self.rol('t', all=True, tour=True, screens={}); asil, gezen, vekil = self.kisi(), self.kisi(), self.kisi(); self.ek(asil, k); self.ek(gezen, t); i, j = self.vekil(asil, vekil), self.vekil(gezen, vekil)
        K = [x['key'] for x in self.y.vekalet('manual', i)['items']]; self.assertFalse([x for x in K if x.startswith('app/project-proposal-studio/')]); self.y.vekalet_ver(self.a, 'manual', i, {'items': K[:3], 'version': None})
        self.assertEqual({e: x['level'] for e, x in self.y.kisi(vekil)['screens'].items()}, dict.fromkeys(K[:3], 1)); self.assertEqual(self.y.vekalet('manual', j)['items'], [])  # Tanıtım devredilmez

    def test_oneriler_onaysiz_yazilmaz_ve_var_olani_degistirmez(self):
        disi = 'Önerisiz ' + self.x; self.t.add(self.a, {'name': disi, 'groupId': str(self.t.catalog()['groups'][0]['id'])})  # rol önerisi olmayan unvan
        L = self.y.listing(); self.assertEqual(L['state'], 'hazirlik'); self.assertEqual(len(L['suggestedRoles']), len(oneri.ROLLER)); self.assertTrue(all(t['role'] is None for t in L['titles']))
        T = {t['name']: t for t in L['titles']}; ozel = self.rol(); self.bagla(str(T['Muhasebe Uzmanı']['id']), ozel)
        s = self.y.oneri_uygula(self.a, {'titleIds': [str(T[x]['id']) for x in ('Temsilci', 'Muhasebe Uzmanı', disi)]}); self.assertEqual(s, {'roles': len(oneri.ROLLER), 'titles': 1})
        L = self.y.listing(); T = {t['name']: t['role'] for t in L['titles']}; self.assertEqual((T['Temsilci'], T['Muhasebe Uzmanı'], T[disi], T['İç Denetçi']), ('temsilci', ozel, None, None))
        self.assertEqual(L['suggestedRoles'], []); self.assertEqual(self.y.oneri_uygula(self.a, {'titleIds': []}), {'roles': 0, 'titles': 0})
        sub = self.kisi('Temsilci'); self.assertEqual(self.y.kisi(sub)['sensitive']['ucret'][0]['scope'], 'kendi_birim')
        self.ek(sub, 'tanitim', today() + timedelta(30)); k = self.y.kisi(sub); self.assertEqual(set(self.y.anahtar) - set(k['screens']), {e for e in self.y.anahtar if e.startswith('app/project-proposal-studio/')}); self.assertEqual(k['screens']['ik/izin-takvimi']['level'], 3)


if __name__ == '__main__': unittest.main()
