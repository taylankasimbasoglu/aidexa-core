"""EXA-97 Paket 1: amir kurali, kart ayrintisi dogrulamasi ve uc yetkileri (veritabani yok)."""
import importlib.util, time, unittest
from datetime import date, timedelta
from unittest import mock
from uuid import uuid4
from aidexa_people import personnel as P
from aidexa_people.domain import Invalid, Missing, today

MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'
H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}; A = '/panel/people-v1/admin'


def person(s, unit, active=True): return {'subject': s, 'unit_id': unit, 'active': active}
def unit(i, parent=None, head=None, func=None): return {'id': i, 'parent_id': parent, 'manager_subject': head, 'functional_unit_id': func}
def detail(**kw): return {**{k: None for k in P.FIELDS}, **kw}


class Managers(unittest.TestCase):
    units = {u['id']: u for u in (unit('gm', None, 'boss'), unit('m1', 'gm', 'head'), unit('t1', 'm1', None, 'f1'), unit('f1', 'gm', 'fhead'))}
    people = [person('boss', 'gm'), person('head', 'm1'), person('w', 't1'), person('fhead', 'f1'), person('x', None)]

    def test_nearest_head_then_parent(self):
        r = P.managers(self.people, self.units, {})
        self.assertEqual((r['w']['manager'], r['w']['source'], r['w']['functional']), ('head', 'birim', 'fhead'))
        self.assertEqual(r['head']['manager'], 'boss'); self.assertIsNone(r['boss']['manager']); self.assertIsNone(r['x']['manager'])
        self.assertEqual(P.manager_line('w', r), ['head', 'boss'])

    def test_manual_override_and_future_start(self):
        now = today(); o = lambda s: {'w': {'manager_subject': 'fhead', 'starts': s}}
        self.assertEqual(P.managers(self.people, self.units, o(now))['w'], {'manager': 'fhead', 'source': 'elle', 'functional': 'fhead'})
        self.assertEqual(P.managers(self.people, self.units, o(now + timedelta(days=1)))['w']['manager'], 'head')

    def test_passive_manager_is_skipped(self):
        people = [person('head', 'm1', False) if p['subject'] == 'head' else p for p in self.people]
        self.assertEqual(P.managers(people, self.units, {})['w']['manager'], 'boss')

    def test_cycles_end(self):
        units = {'a': unit('a', 'b'), 'b': unit('b', 'a')}
        self.assertIsNone(P.managers([person('w', 'a')], units, {})['w']['manager'])
        self.assertEqual(P.manager_line('a', {'a': {'manager': 'b'}, 'b': {'manager': 'a'}}), ['b'])


class Detail(unittest.TestCase):
    def test_empty_is_unknown(self):
        r = P.clean_detail(detail()); self.assertIsNone(r['gender']); self.assertIsNone(r['birth_date']); self.assertEqual(r['mobile'], '')

    def test_rejects(self):
        for bad in (dict(gender='x'), dict(gender=['kadin']), dict(mobile='abc'), dict(work_email='yok'), dict(birth_date=today().isoformat()), dict(contract_end='2030-01-01'), dict(leave_reason='x'), dict(address='a' * 401)):
            with self.subTest(bad), self.assertRaises(Invalid): P.clean_detail(detail(**bad))
        with self.assertRaises(Invalid): P.clean_detail({**detail(), 'tc': '1'})
        with self.assertRaises(Invalid): P.clean_detail({'gender': None})

    def test_extra_fields(self):
        dil, egt = {'name': 'İngilizce', 'level': 'B2', 'document': ''}, {'name': 'İlk yardım', 'provider': '', 'taken': '2024-01-01', 'until': None}
        r = P.clean_detail(detail(weekly_hours='22.5', insurance_type='4a', clothing_size='M', education_level='lise', languages=[dil], trainings=[egt], work_permit_until='2030-01-01'))
        self.assertEqual((str(r['weekly_hours']), r['languages'], r['trainings']), ('22.5', [dil], [egt])); r = P.clean_detail(detail()); self.assertEqual((r['weekly_hours'], r['languages'], r['trainings']), (None, [], []))
        for bad in (dict(weekly_hours='45.5'), dict(weekly_hours='0.5'), dict(weekly_hours=True), dict(insurance_type='4b'), dict(clothing_size='m'), dict(field_suitability='belki'), dict(languages='x'), dict(languages=[{**dil, 'level': 'D1'}]),
                    dict(languages=[dil, dil]), dict(languages=[{'name': 'x'}]), dict(trainings=[{**egt, 'until': '2023-01-01'}]), dict(trainings=[{**egt, 'taken': '2999-01-01'}]), dict(trainings=[egt] * 51)):
            with self.subTest(bad), self.assertRaises(Invalid): P.clean_detail(detail(**bad))

    def test_photo_rejects_non_jpeg(self):
        for bad in ('', None, '***', 'aGVsbG8='):
            with self.subTest(bad), self.assertRaises(Invalid): P.check_photo(bad)

    @unittest.skipIf(importlib.util.find_spec('PIL') is None, 'Pillow yok')
    def test_photo_ratio_size_and_metadata(self):
        import base64, io
        from PIL import Image
        def enc(w, h):
            b = io.BytesIO(); ex = Image.Exif(); ex[0x010F] = 'GizliMarka'; Image.new('RGB', (w, h), 'white').save(b, 'JPEG', exif=ex); return base64.b64encode(b.getvalue()).decode()
        out = P.check_photo(enc(600, 720)); self.assertEqual(out[:3], b'\xff\xd8\xff'); self.assertNotIn(b'GizliMarka', out)
        for size in ((500, 600), (720, 720)):
            with self.subTest(size), self.assertRaises(Invalid): P.check_photo(enc(*size))


def make(roles=('portal-access', 'portal-admin'), auth_age=10):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'; app.config['MAX_CONTENT_LENGTH'] = 16384
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}
    register(app, object(), lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class Endpoints(unittest.TestCase):
    i = str(uuid4())
    READS = ['/hr/people', '/hr/summary', '/hr/people/u1', '/hr/people/u1/photo', '/duties']
    WRITES = [('put', '/hr/people/u1/detail'), ('put', '/hr/people/u1/photo'), ('put', '/hr/people/u1/movements/' + i), ('put', '/hr/people/u1/experience/' + i), ('delete', '/hr/people/u1/experience/' + i),
              ('put', '/hr/people/u1/manager'), ('put', '/duties/ik'), ('put', '/duty-assignments/' + i), ('patch', '/duty-assignments/' + i)]

    def test_only_fresh_admin(self):
        for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
            c = make(**kw)
            for p in self.READS: self.assertEqual(c.get(A + p).status_code, 403, p)
            for m, p in self.WRITES: self.assertEqual(getattr(c, m)(A + p, json={}, headers=H).status_code, 403, p)

    def test_own_photo_reads_only_own_record(self):
        c = make(roles=('portal-access',))
        with mock.patch('aidexa_people.personnel.Personnel.photo', return_value=b'\xff\xd8\xff') as f:
            r = c.get('/panel/people-v1/me/photo?subject=u1'); self.assertEqual((r.status_code, r.mimetype), (200, 'image/jpeg')); own = f.call_args.args[-1]
            self.assertNotEqual(own, 'u1'); self.assertEqual(c.get(A + '/hr/people/u1/photo').status_code, 403); f.assert_called_once()
        with mock.patch('aidexa_people.personnel.Personnel.photo', side_effect=Missing('Fotoğraf yok')): self.assertEqual(c.get('/panel/people-v1/me/photo').status_code, 404)

    def test_writes_need_csrf_and_origin(self):
        c = make()
        for m, p in self.WRITES:
            for h in ({}, {**H, 'X-CSRF-Token': 'x' * 32}, {**H, 'Origin': 'https://evil.test'}): self.assertEqual(getattr(c, m)(A + p, json={}, headers=h).status_code, 403, p)

    def test_photo_limit_is_only_for_photo(self):
        c = make(); big = {'content': 'A' * 100000}
        with mock.patch('aidexa_people.personnel.Personnel.put_photo', return_value={'version': 1}) as f:
            self.assertEqual(c.put(A + '/hr/people/u1/photo', json=big, headers=H).status_code, 200); f.assert_called_once()
        with mock.patch('aidexa_people.personnel.Personnel.put_detail') as f:
            self.assertIn(c.put(A + '/hr/people/u1/detail', json=big, headers=H).status_code, (400, 413)); f.assert_not_called()

    def test_old_personnel_address_goes_to_new_screens(self):
        # EXA-121: eski ekran silindi; yer imi önce aynı kapıdan geçer, sonra yeni ekrana gider.
        c = make()
        for q, hedef in (('', 'personel-listesi'), ('?ekran=izin', 'izin-takvimi'), ('?ekran=baska', 'personel-listesi'), ('?next=https://evil.test', 'personel-listesi')):
            r = c.get('/personel' + q); self.assertEqual((r.status_code, r.headers['Location'], r.headers['Cache-Control']), (301, '/insan-kaynaklari/' + hedef, 'no-store'), q)
        for f in ('personel.html', 'personel.js', 'personel.css'): self.assertEqual(c.get('/panel/people-v1/ui/' + f).status_code, 404, f)
        self.assertIn(b'management.js', c.get('/organizasyon-yonetimi').data); self.assertIn(b'management.js', c.get('/panel/people-v1/ui/management.html').data)

    def test_old_personnel_address_uses_page_rules(self):
        for q in ('', '?ekran=izin'):
            self.assertEqual(make(roles=('portal-access',)).get('/personel' + q).status_code, 403)
            self.assertNotIn('insan-kaynaklari', make(auth_age=100000).get('/personel' + q).headers.get('Location', ''))
            c = make()
            with c.session_transaction() as s: s.clear()
            r = c.get('/personel' + q); self.assertEqual((r.status_code, r.headers.get('Location')), (302, '/giris'), q)


class Birthdays(unittest.TestCase):
    def test_only_subject_and_day_within_window(self):
        rows = [dict(subject=s, birth_date=d) for s, d in (('a', date(1990, 1, 3)), ('b', date(1985, 12, 25)), ('c', date(1992, 12, 24)), ('d', date(1970, 1, 25)), ('e', date(1970, 1, 24)))]
        out = P.upcoming_birthdays(rows, date(2026, 12, 25))
        self.assertEqual(out, [{'subject': 'b', 'on': date(2026, 12, 25)}, {'subject': 'a', 'on': date(2027, 1, 3)}, {'subject': 'e', 'on': date(2027, 1, 24)}])

    def test_29_february(self):
        rows = [dict(subject='a', birth_date=date(1996, 2, 29))]
        self.assertEqual(P.upcoming_birthdays(rows, date(2028, 2, 20))[0]['on'], date(2028, 2, 29))
        self.assertIn(P.upcoming_birthdays(rows, date(2027, 2, 20))[0]['on'], (date(2027, 2, 28), date(2027, 3, 1)))


if __name__ == '__main__': unittest.main()
