"""EXA-121: İK yöneticisi (access-human-resources) yalnız İK veri uçlarına erişir; kalan her yönetim ucu portal-admin'indir.

Bütün adres tablosu gezilir. Yeni bir yönetim ucu eklendiğinde bu test, uç IK veya YALNIZ_PORTAL listesine
bilinçli olarak yazılana kadar kalır. Listeler koddan türetilmez.
"""
import importlib.util, os, re, sys, time, unittest
from pathlib import Path
from unittest import mock
from uuid import uuid4

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; ACR = 'aidexa-mfa'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'
P = '/panel/people-v1'; H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}; ID = str(uuid4())
ERISIM, YONETICI, ROL = 'portal-access', 'portal-admin', 'access-human-resources'

IK = set('''
GET /admin/context
GET /admin/people
PUT /admin/people/<sub>
GET /admin/people/<sub>/family
PUT /admin/people/<sub>/family/<ident>
GET /admin/directory-users
GET /admin/registry-no/suggest
GET /admin/units
GET /admin/locations
GET /admin/org/changes
GET /admin/org/history
GET /admin/org/history/<gun>
GET /admin/org/hidden
PUT /admin/org/hidden
GET /admin/unit-types
GET /admin/titles
GET /admin/cities
GET /admin/hr/people
GET /admin/hr/summary
GET /admin/hr/people/<sub>
PUT /admin/hr/people/<sub>/detail
GET /admin/hr/people/<sub>/photo
PUT /admin/hr/people/<sub>/photo
PUT /admin/hr/people/<sub>/movements/<ident>
PUT /admin/hr/people/<sub>/experience/<ident>
DELETE /admin/hr/people/<sub>/experience/<ident>
PUT /admin/hr/people/<sub>/manager
GET /admin/hr/people/<sub>/vehicle
PUT /admin/hr/people/<sub>/vehicle
GET /admin/hr/hassas/yeni
GET /admin/hr/people/<sub>/hassas
GET /admin/hr/people/<sub>/hassas/<alan>
PUT /admin/hr/people/<sub>/hassas/<alan>
PUT /admin/hr/people/<sub>/hassas/belge/<ident>
GET /admin/hr/people/<sub>/hassas/belge/<ident>
DELETE /admin/hr/people/<sub>/hassas/belge/<ident>
GET /admin/hr/records/performans
PUT /admin/hr/records/performans
GET /admin/hr/records/zimmet
PUT /admin/hr/records/zimmet
GET /admin/hr/records/isg
PUT /admin/hr/records/isg
GET /admin/hr/records/egitim
PUT /admin/hr/records/egitim
GET /admin/hr/records/dokuman
PUT /admin/hr/records/dokuman
GET /admin/hr/notices
GET /admin/hr/notices/<ident>
PUT /admin/hr/notices/<ident>
PATCH /admin/hr/notices/<ident>
PUT /admin/hr/notices/<ident>/revision
PATCH /admin/hr/notices/<ident>/decision
PUT /admin/hr/notice-audience
PUT /admin/hr/notice-types
PUT /admin/hr/notice-library/<ident>
PUT /admin/hr/notice-files/<ident>
PUT /admin/hr/notice-files/<ident>/<int:sira>
PUT /admin/hr/notice-settings
PUT /admin/hr/notices/<ident>/remind
PUT /admin/hr/notices/<ident>/questions/<soru>
GET /admin/hr/notices/<ident>/files/<dosya_id>
PUT /admin/hr/notice-series/<ident>
PUT /admin/hr/notice-design
PUT /admin/hr/notice-numbers
PUT /admin/hr/notice-authority/<ident>
GET /admin/hr/notice-sources
PUT /admin/hr/notice-sources/<ident>
GET /admin/hr/notice-sources/<ident>
GET /admin/hr/notice-archive
GET /admin/hr/notice-archive/<ident>
GET /admin/hr/notice-archive/<ident>/files/<dosya_id>
GET /admin/hr/records/kart
PUT /admin/hr/records/kart
GET /admin/hr/changes
GET /admin/hr/people/<sub>/movement-requests
PUT /admin/hr/people/<sub>/movement-requests/<ident>
PATCH /admin/hr/people/<sub>/movement-requests/<ident>
GET /admin/hr/people/<sub>/discipline
GET /admin/hr/people/<sub>/discipline/<ident>
PUT /admin/hr/people/<sub>/discipline/<ident>
GET /admin/hr/people/<sub>/discipline/<ident>/file
DELETE /admin/people/<sub>/family/<ident>
GET /admin/recruitment/candidates/<ident>/cv
PUT /admin/recruitment/candidates/<ident>/cv
GET /admin/hr/documents/<ident>
PUT /admin/hr/documents/instruction/<ident>/remind
PUT /admin/hr/documents/instruction/<ident>/review
PUT /admin/hr/documents/instruction/<ident>/review-interval
PUT /admin/hr/performance/remind
PUT /admin/hr/safety/program/notify
GET /admin/hr/safety/health
PUT /admin/hr/safety/health/<ident>
DELETE /admin/hr/safety/health/<ident>
PUT /admin/hr/safety/health/<ident>/remind
PUT /admin/hr/documents/folder/<ident>
PUT /admin/hr/documents/instruction/<ident>
PUT /admin/hr/documents/personal/<ident>
PATCH /admin/hr/documents/personal/<ident>
GET /admin/hr/learning
PUT /admin/hr/people/<sub>/learning/<ident>
GET /admin/leave-requests
PATCH /admin/leave-requests/<sub>/<ident>
GET /admin/leave-overview
GET /admin/leave/<sub>
PUT /admin/leave/<sub>
PUT /admin/leave-requests/<sub>/<ident>
PATCH /admin/leave-requests/<sub>/<ident>/deputy
PUT /admin/leave-types/<code>
PATCH /admin/leave-types/<code>
DELETE /admin/leave-types/<code>
PATCH /admin/leave-type-order
PUT /admin/leave-settings/<key>
GET /admin/family-requests
PATCH /admin/family-requests/<ident>
GET /admin/contact-requests
PATCH /admin/contact-requests/<ident>
GET /admin/document-requests
PATCH /admin/document-requests/<ident>
GET /admin/hr/delegations
PUT /admin/hr/delegations/<ident>
PATCH /admin/hr/delegations/<ident>
GET /admin/hr/definitions
GET /admin/hr/definitions/<kind>/log
GET /admin/hr/reports
GET /admin/hr/reports/data/<source>
PUT /admin/hr/reports/runs/<ident>
PUT /admin/hr/definitions/<kind>/<ident>
DELETE /admin/hr/definitions/<kind>/<ident>
GET /admin/hr/page
PUT /admin/hr/page/texts/<group>
PUT /admin/hr/page/topics/<ident>
DELETE /admin/hr/page/topics/<ident>
POST /admin/hr/page/reset
PUT /admin/hr/announcements/<ident>
DELETE /admin/hr/announcements/<ident>
GET /admin/feedback
PATCH /admin/feedback/<ident>
PUT /admin/leave-notes/<ident>
GET /admin/hr/reminders
POST /admin/hr/reminders/read
PUT /admin/hr/reminders/preferences
GET /admin/recruitment
PUT /admin/recruitment/definitions/<ident>
PATCH /admin/recruitment/definitions/<ident>
DELETE /admin/recruitment/definitions/<ident>
PUT /admin/recruitment/positions/<ident>
PATCH /admin/recruitment/positions/<ident>
DELETE /admin/recruitment/positions/<ident>
PUT /admin/recruitment/candidates/<ident>
PATCH /admin/recruitment/candidates/<ident>
DELETE /admin/recruitment/candidates/<ident>
GET /admin/onboarding
PUT /admin/onboarding/<sub>
DELETE /admin/onboarding/<sub>
GET /admin/attendance
GET /admin/attendance/<sub>/week/<first>
PUT /admin/attendance/entries/<ident>
PATCH /admin/attendance/entries/<ident>
PUT /admin/attendance/corrections/<ident>
PUT /admin/attendance/<tur>/<talep>/file/<ident>
GET /admin/attendance/files/<ident>
PATCH /admin/attendance/corrections/<ident>
PUT /admin/attendance/overtime/<ident>
PATCH /admin/attendance/overtime/<ident>
GET /admin/para/borc
PATCH /admin/para/borc
GET /admin/para/borc/sinir/<sub>
GET /admin/para/harcama
PATCH /admin/para/harcama
GET /admin/para/harcama/<ident>/belge/<alan>
GET /admin/para/bordro
PATCH /admin/para/bordro
GET /admin/para/bordro/tutar
GET /admin/para/butce
PATCH /admin/para/butce
'''.strip().splitlines())

YALNIZ_PORTAL = set('''
GET /admin/yetki
GET /admin/yetki/kisi/<sub>
PUT /admin/yetki/rol/<code>
PUT /admin/yetki/unvanlar
PUT /admin/yetki/oneri
GET /admin/yetki/karsilastir
GET /admin/yetki/vekalet
GET /admin/yetki/vekalet/<source>/<ident>
PUT /admin/yetki/vekalet/<source>/<ident>
PUT /admin/yetki/durum
GET /admin/hr/audit
PUT /admin/hr/definitions/seen
DELETE /admin/page-items/<kind>/<ident>
POST /admin/life-news/<ident>/revise
POST /admin/recognition/<ident>/revise
GET /admin/calendar
POST /admin/calendar-audience-count
GET /admin/calendar-candidates/<int:year>
POST /admin/calendar-candidates/<int:year>/decision
POST /admin/calendar-candidates/<int:year>/publication
GET /admin/calendar-reviews
PUT /admin/calendar-reviews/<int:year>
GET /admin/calendar-reviews/<int:year>/history
POST /admin/calendar-reviews/<int:year>/withdraw
PUT /admin/calendar/<ident>
PUT /admin/cities/<ident>
GET /admin/city-image/<ident>/<int:slot>
PUT /admin/city-image/<ident>/<int:slot>
POST /admin/city-order/<ident>
GET /admin/competencies
POST /admin/competencies
DELETE /admin/competencies/<ident>
PUT /admin/competencies/<ident>
POST /admin/competencies/<ident>/merge
GET /admin/content-history/<ident>
GET /admin/content/<kind>
PUT /admin/content/<kind>/<ident>
GET /admin/development/<sub>/<kind>
PUT /admin/development/<sub>/<kind>/<ident>
GET /admin/duties
PUT /admin/duties/<code>
PATCH /admin/duty-assignments/<ident>
PUT /admin/duty-assignments/<ident>
GET /admin/hassas/goruntulemeler
GET /admin/sifreli
POST /admin/sifreli/yedek
POST /admin/sifreli/denetle
PUT /admin/sifreli/kisi/<ident>
GET /admin/life-news
PATCH /admin/life-news/<ident>
PUT /admin/life-news/<sub>/<ident>
GET /admin/recognition
PATCH /admin/recognition/<ident>
PUT /admin/recognition/<sub>/<ident>
GET /admin/releases
DELETE /admin/releases/<ident>
PUT /admin/releases/<ident>
POST /admin/releases/<ident>/publish
GET /admin/retention
POST /admin/retention-preview
GET /admin/support
GET /admin/support/<ident>
PATCH /admin/support/<ident>
GET /admin/surveys
PATCH /admin/surveys/<ident>
PUT /admin/surveys/<ident>
GET /admin/surveys/<ident>/results
GET /admin/theme
POST /admin/theme/active/<area>/<scope>/rollback
GET /admin/theme/audit
GET /admin/theme/logo
POST /admin/theme/logo/revisions
GET /admin/theme/logo/revisions/<ident>/image
POST /admin/theme/logo/revisions/<ident>/publish
POST /admin/theme/logo/rollback
GET /admin/theme/notifications
POST /admin/theme/notifications/<int:ident>/read
POST /admin/theme/preview
POST /admin/theme/revisions
GET /admin/theme/revisions/<ident>
PUT /admin/theme/revisions/<ident>
POST /admin/theme/revisions/<ident>/publish
POST /admin/theme/revisions/<ident>/validate
POST /admin/theme/revisions/<ident>/withdraw
POST /admin/titles
DELETE /admin/titles/<ident>
PUT /admin/titles/<ident>
POST /admin/titles/<ident>/merge
POST /admin/training-lookup/registry
GET /admin/training-lookup/unit
GET /admin/training-report
GET /admin/training-sessions
GET /admin/training-sessions/<ident>
PUT /admin/training-sessions/<ident>
GET /admin/trainings
POST /admin/trainings
DELETE /admin/trainings/<ident>
PUT /admin/trainings/<ident>
POST /admin/trainings/<ident>/merge
DELETE /admin/unit-types/<ident>
PUT /admin/unit-types/<ident>
PUT /admin/units/<ident>
DELETE /admin/units/<ident>
POST /admin/units/<ident>/move
PUT /admin/units/<ident>/titles/<title>
PUT /admin/locations/<ident>
GET /admin/vehicle-notice
PUT /admin/vehicle-notice
'''.strip().splitlines())

# EXA-109: yeni Görevler'in yönetim uçları; yalnız AIDEXA_GOREVLER_YENI açıkken vardır ve yalnız portal yöneticisinindir.
GOREVLER = set('''
GET /admin/gorevler/tanimlar
PUT /admin/gorevler/ayarlar
PUT /admin/gorevler/ekipler/<ident>
PUT /admin/gorevler/renkler
PUT /admin/gorevler/sablonlar/<ident>
DELETE /admin/gorevler/sablonlar/<ident>
PUT /admin/gorevler/otomasyon/<ident>
PATCH /admin/gorevler/otomasyon/<ident>
DELETE /admin/gorevler/otomasyon/<ident>
'''.strip().splitlines())

# Kaldırılmış uç: veri okumaz, herkese sabit 410 döner.
KALDIRILDI = {'POST /admin/theme/revisions/<ident>/approve'}


def make(roles, acik=True, auth_age=10, store=None, gorevler=False, **claim):
    from flask import Flask
    from aidexa_people.api import register
    env = {'AIDEXA_THEME_ENABLED': '1', 'AIDEXA_IK_ACIK': '1' if acik else '', 'AIDEXA_GOREVLER_YENI': '1' if gorevler else ''}
    app = Flask('t'); app.secret_key = 'test'; app.logger.disabled = True
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age, **claim}
    with mock.patch.dict(os.environ, env):
        register(app, store or mock.MagicMock(), lambda: set(roles), lambda: claims, lambda s: True, ACR, public_origin=ORIGIN, verified_directory_users=lambda: [])
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


def admin_rules(app):
    """Eski adres yönlendirmeleri (people_moved…) hariç /admin/ altındaki bütün (yöntem, kural) çiftleri."""
    return {m + ' ' + r.rule[len(P):] for r in app.url_map.iter_rules() if r.rule.startswith(P + '/admin/') and not r.endpoint.startswith('people_moved')
            for m in r.methods - {'HEAD', 'OPTIONS'}}


def call(c, row, sub='u1'):
    method, rule = row.split(' ', 1)
    path = rule.replace('<sub>', sub).replace('<ident>', ID)
    path = re.sub(r'<int:\w+>', '1', path); path = re.sub(r'<\w+>', 'x', path)
    kw = {} if method == 'GET' else dict(json={}, headers=H)
    return c.open(P + path, method=method, **kw)


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class IkErisim(unittest.TestCase):
    def denied(self, c, rows):
        for row in sorted(rows):
            with self.subTest(row): self.assertEqual(call(c, row).status_code, 403)

    def passed(self, c, rows):
        # Yetki kapısı geçildi: gövde boş olduğu için 400/404/500 olabilir, 401/403 olamaz.
        for row in sorted(rows):
            with self.subTest(row): self.assertNotIn(call(c, row).status_code, (401, 403))

    def test_every_admin_endpoint_has_a_decision(self):
        self.assertFalse(IK & YALNIZ_PORTAL)
        self.assertEqual(admin_rules(make([ERISIM]).application), IK | YALNIZ_PORTAL | KALDIRILDI)
        for row in KALDIRILDI: self.assertEqual(call(make([ERISIM, ROL]), row).status_code, 410)
        self.assertEqual(admin_rules(make([ERISIM], gorevler=True).application), IK | YALNIZ_PORTAL | KALDIRILDI | GOREVLER)  # yeni Görevler açıkken

    def test_gorevler_admin_is_portal_only(self):
        from aidexa_people import ik_erisim
        self.assertFalse(GOREVLER & {m + ' ' + r for m, r in ik_erisim.IZINLI})
        for roles in ([], [ERISIM], [ROL], [YONETICI], [ERISIM, ROL]): self.denied(make(roles, gorevler=True), GOREVLER)
        self.passed(make([ERISIM, YONETICI], gorevler=True), GOREVLER); self.passed(make([ERISIM, ROL], gorevler=True), IK)

    def test_code_list_equals_decision(self):
        from aidexa_people import ik_erisim
        self.assertEqual({m + ' ' + r for m, r in ik_erisim.IZINLI}, IK)
        for bad in (('GET', None), ('GET', '/admin/people'), ('HEAD', P + '/admin/people'), ('GET', P + 'x/admin/people'), ('POST', P + '/admin/people/<sub>')):
            self.assertFalse(ik_erisim.izinli(*bad, P), bad)

    def test_role_name_is_the_same_in_portal(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portal'))
        try: import insan_kaynaklari
        finally: sys.path.pop(0)
        from aidexa_people import ik_erisim
        self.assertEqual(insan_kaynaklari.ROL_IK, ik_erisim.ROL_IK); self.assertEqual(ROL, ik_erisim.ROL_IK)

    def test_hr_role_reaches_only_hr_endpoints(self):
        c = make([ERISIM, ROL]); self.passed(c, IK); self.denied(c, YALNIZ_PORTAL)

    def test_portal_admin_unchanged(self):
        for roles in ([ERISIM, YONETICI], [ERISIM, YONETICI, ROL]):
            for acik in (True, False): self.passed(make(roles, acik), IK | YALNIZ_PORTAL)

    def test_everyone_else_is_denied(self):
        for roles in ([], [ERISIM], [ROL], [YONETICI], [ERISIM, 'access-fleet-management']):
            self.denied(make(roles), IK | YALNIZ_PORTAL)

    def test_switch_closed_gives_nothing(self):
        self.denied(make([ERISIM, ROL], acik=False), IK | YALNIZ_PORTAL)

    def test_same_mfa_and_freshness_as_portal_admin(self):
        for roles in ([ERISIM, ROL], [ERISIM, YONETICI]):
            for kw in (dict(auth_age=7300), dict(auth_age=-60), dict(acr='pwd'), dict(acr=None), dict(auth_time=None), dict(active=False), dict(sub='baska')):
                with self.subTest(roles=roles, kw=kw): self.denied(make(roles, **kw), IK)

    def test_session_window_is_shared(self):
        c = make([ERISIM, ROL], auth_age=7300); touched = []
        c.application.extensions['aidexa_admin_session_v1'] = {'seen': lambda: time.time() - 60, 'max_age': lambda: 7200, 'touch': lambda: touched.append(1)}
        self.assertEqual(c.get(P + '/admin/context').status_code, 200); self.assertEqual(len(touched), 1)
        self.assertEqual(c.get(P + '/admin/duties').status_code, 403); self.assertEqual(len(touched), 1)
        c.application.extensions['aidexa_admin_session_v1']['max_age'] = lambda: 30
        self.assertEqual(c.get(P + '/admin/context').status_code, 403)

    def test_pages_and_files_stay_closed(self):
        from portal.page_paths import ADMIN_PAGES
        c = make([ERISIM, ROL])
        for path in sorted(ADMIN_PAGES.values()) + [P + '/ui/' + f for f in ('management.html', 'management.js', 'personel.html', 'personel.js', 'personel.css')]:
            with self.subTest(path): self.assertEqual(c.get(path).status_code, 403)

    def test_writes_need_csrf_and_origin(self):
        c = make([ERISIM, ROL])
        for row in sorted(r for r in IK if not r.startswith('GET')):
            method, rule = row.split(' ', 1); path = P + rule.replace('<sub>', 'u1').replace('<ident>', ID).replace('<soru>', ID).replace('<dosya_id>', ID).replace('<int:sira>', '0')
            for h in ({}, {**H, 'X-CSRF-Token': 'x' * 32}, {**H, 'Origin': 'https://evil.test'}):
                with self.subTest(row): self.assertEqual(c.open(path, method=method, json={}, headers=h).status_code, 403)

    def test_hr_cannot_write_own_record_but_can_read(self):
        c = make([ERISIM, ROL]); admin = make([ERISIM, YONETICI])
        for row in sorted(r for r in IK if '<sub>' in r):
            with self.subTest(row):
                if row.startswith('GET'): self.assertNotEqual(call(c, row, SUB).status_code, 403); continue
                for own in (SUB, SUB.upper()):
                    r = call(c, row, own); self.assertEqual(r.status_code, 403); self.assertIn('Kendi kaydınızı', r.get_json()['error'])
                # portal-admin kuralı değişmedi; hassas veride kendi kaydına yazma yasağı ona da uygulanır (tests/test_hassas.py)
                if '/hassas' not in row: self.assertNotEqual(call(admin, row, SUB).status_code, 403)

    def test_hr_cannot_decide_own_family_or_document_request(self):
        bodies = {'/admin/family-requests/': dict(version=1, action='approve', note=None),
                  '/admin/contact-requests/': dict(version=1, action='approve', note=None),
                  '/admin/document-requests/': dict(version=1, action='prepare', delivery=None, note=None)}
        for path, d in bodies.items():
            for roles, owner, want in (([ERISIM, ROL], SUB, 403), ([ERISIM, ROL], 'u1', 409), ([ERISIM, YONETICI], SUB, 409)):
                store = mock.MagicMock(); db = store.tx.return_value.__enter__.return_value
                db.execute.return_value.fetchone.return_value = {'subject': owner, 'status': 'cancelled', 'version': 1, 'durum': 'hazirlik'}  # 409: karar aşamasına gelindi
                with self.subTest(path=path, roles=roles, owner=owner):
                    r = make(roles, store=store).patch(P + path + ID, json=d, headers=H); self.assertEqual(r.status_code, want)
                    if want == 403:
                        self.assertIn('Kendi talebinizi', r.get_json()['error']); self.assertEqual(db.execute.call_count, 2); store.audit.assert_not_called()  # iki okuma: yetki düzeninin durumu ve talebin sahibi



class EkranKaynaklari(unittest.TestCase):
    def test_bagli_ekranlarin_okudugu_her_uc_ik_rolune_acik(self):
        """Bir ekranın kaynağı kapalı kalırsa ekran İK yöneticisine hiç açılmaz."""
        portal = str(Path(__file__).resolve().parents[1] / 'portal'); sys.path.insert(0, portal)
        try: import insan_kaynaklari
        finally: sys.path.remove(portal)
        from aidexa_people import ik_erisim
        # Yönetici ucu olmayan kaynaklar tek tek yazılır: yalnız oturum sahibinin kendi bilgisi.
        kisisel = {'oturum': '/context'}
        js = (Path(__file__).resolve().parents[1] / 'portal/insan_kaynaklari/gercek.js').read_text(encoding='utf-8')
        kaynak = dict(re.findall(r"(\w+): \['(/admin/[^'?]+)", js))
        self.assertEqual({k: y for k, y in re.findall(r"(\w+): \['(/[^'?]+)", js) if not y.startswith('/admin/')}, kisisel)
        istenen = {'baglam'} | {k for kaynaklar, _ in insan_kaynaklari.BAGLI.values() for k in kaynaklar.split()}
        self.assertLessEqual(istenen, set(kaynak) | set(kisisel))
        for k in sorted(istenen - set(kisisel)):
            self.assertIn(('GET', kaynak[k]), ik_erisim.IZINLI, k)


if __name__ == '__main__': unittest.main()
