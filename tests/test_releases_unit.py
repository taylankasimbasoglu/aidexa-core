"""A-33: Yenilikler saf mantik ve uclar (veritabani yok; sahte baglanti). Gorunurluk, okundu/okunmadi, zamanlanmis yayin, surum eslesmesi, yonetici korumasi."""
import importlib.util, json, pathlib, time, unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from aidexa_people import releases as R
from aidexa_people.domain import Invalid, Conflict

ROOT = pathlib.Path(__file__).resolve().parents[1]
MISSING = [m for m in ('flask', 'psycopg') if importlib.util.find_spec(m) is None]
NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
CAT = R.Catalog(json.loads((ROOT / 'portal/catalog.json').read_text()))
G0 = json.loads((ROOT / 'portal/catalog.json').read_text())[0]
APP0 = G0['apps'][0]['slug']; GRP0 = G0['id']
OTHER = json.loads((ROOT / 'portal/catalog.json').read_text())[2]['apps'][0]['slug']
PUB = ('portal-access',)


def note(version='2a7075e', status='published', published=None, scheduled=None, items=None, title='T'):
    nid = uuid4()
    return {'id': nid, 'app_version': version, 'title': title, 'status': status, 'scheduled_at': scheduled, 'published_at': published, 'version': 1, 'created_by': 'x', 'created_at': NOW, 'updated_at': NOW,
            'items': [{'id': uuid4(), 'note_id': nid, 'kind': k, 'body': b, 'module': m, 'sort_order': n * 10} for n, (k, b, m) in enumerate(items or [('yeni', 'Genel madde', 'genel')])]}


class FakeConn:
    def __init__(self, notes, reads=None): self.notes = notes; self.reads = reads or []; self.writes = []
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, q, p=None):
        outer = self
        class Res:
            def fetchall(s):
                if 'release_note_items' in q: return [i for n in outer.notes for i in n['items'] if i['note_id'] in p[0]]
                if 'release_note_reads' in q: return outer.reads
                return [{k: v for k, v in n.items() if k != 'items'} for n in outer.notes]
            def fetchone(s): return None
        if q.lstrip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')): self.writes.append((q, p))
        return Res()


class FakeStore:
    def __init__(self, notes, reads=None): self.conn = FakeConn(notes, reads)
    def tx(self): return self.conn


def rel(notes, reads=None, running='2a7075e'): return R.Releases(FakeStore(notes, reads), CAT, running), None


class VersionMatch(unittest.TestCase):
    def test_equal_prefix_and_prefix_test(self):
        m = R.version_match
        self.assertTrue(m('2a7075e', '2a7075e')); self.assertTrue(m('test-2a7075e', '2a7075e')); self.assertTrue(m('2A7075E', '2a7075e'))
        self.assertTrue(m('2a7075e', '2a7075e9b8c7d6e5f4a3b2c1d0e9f8a7b6c5d4e3'))  # kisa SHA, tam SHA'nin onegi
        self.assertFalse(m('2a7075e', '2a7075f')); self.assertFalse(m('', '2a7075e')); self.assertFalse(m('2a7075e', ''))
        self.assertFalse(m('2a70', '2a7075e'))  # 7 haneden kisa onek eslesmez
        self.assertFalse(m('yapi-ab12cd3', 'yapi-ab12cd4')); self.assertTrue(m('yapi-ab12cd3', 'yapi-ab12cd3'))
        self.assertFalse(m('yapi-ab12cd3', 'yapi-ab12cd3ff'))  # onek kurali yalniz onaltilik SHA icin

    def test_running_version_sources(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / 'VERSION'
            self.assertEqual(R.running_version({}, f), '')  # dosya yok
            f.write_text('abc1234\n'); self.assertEqual(R.running_version({}, f), 'abc1234')
            self.assertEqual(R.running_version({'AIDEXA_APP_VERSION': 'env9999'}, f), 'env9999')  # ortam degiskeni onceliklidir
            f.write_text('gecersiz surum!\n'); self.assertEqual(R.running_version({}, f), '')
            self.assertEqual(R.running_version({'AIDEXA_VERSION_FILE': str(f)}, None), '')


class Scheduling(unittest.TestCase):
    def test_effective_status(self):
        e = R.effective_status
        self.assertEqual(e('draft', None, NOW), 'draft'); self.assertEqual(e('published', None, NOW), 'published')
        self.assertEqual(e('scheduled', NOW + timedelta(minutes=1), NOW), 'scheduled')
        self.assertEqual(e('scheduled', NOW, NOW), 'published'); self.assertEqual(e('scheduled', NOW - timedelta(seconds=1), NOW), 'published')

    def test_scheduled_becomes_visible_when_time_passes_without_worker(self):
        n = note(status='scheduled', scheduled=NOW + timedelta(hours=1))
        r, _ = rel([n])
        self.assertEqual(r.listing('u1', PUB, now=NOW)['items'], [])
        self.assertEqual(r.status('u1', PUB, now=NOW)['update'], None)
        later = NOW + timedelta(hours=1, seconds=1)
        out = r.listing('u1', PUB, now=later); self.assertEqual(len(out['items']), 1); self.assertEqual(out['unread'], 1)
        self.assertEqual(r.status('u1', PUB, now=later)['update']['id'], n['id'])

    def test_draft_never_visible(self):
        r, _ = rel([note(status='draft')]); self.assertEqual(r.listing('u1', PUB, now=NOW)['items'], []); self.assertEqual(r.status('u1', PUB, now=NOW)['unread'], 0)

    def test_parse_when(self):
        self.assertEqual(R.parse_when('2026-12-14T09:00:00+03:00'), datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc))
        self.assertEqual(R.parse_when('2026-12-14T06:00:00.000Z'), datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc))
        for bad in ('2026-12-14T09:00:00', 'yarin', '', None, 5): 
            with self.assertRaises(Invalid): R.parse_when(bad)


class Visibility(unittest.TestCase):
    ITEMS = [('yeni', 'genel', 'genel'), ('yeni', 'uygulama', APP0), ('yeni', 'modul', GRP0), ('yeni', 'baska', OTHER), ('yeni', 'yonetici', 'personel')]

    def texts(self, roles):
        r, _ = rel([note(published=NOW, items=self.ITEMS)])
        return [i['text'] for i in r.listing('u1', roles, now=NOW)['items'][0]['items']]

    def test_user_sees_general_and_own_modules_only(self):
        self.assertEqual(self.texts(PUB), ['genel'])
        self.assertEqual(self.texts(PUB + ('access-' + APP0,)), ['genel', 'uygulama', 'modul'])
        self.assertEqual(self.texts(PUB + ('access-' + G0['apps'][1]['slug'],)), ['genel', 'modul'])  # moduldeki baska uygulama -> modul maddesi
        self.assertEqual(self.texts(PUB + ('access-' + OTHER,)), ['genel', 'baska'])

    def test_admin_sees_all(self):
        self.assertEqual(self.texts(PUB + ('portal-admin',)), ['genel', 'uygulama', 'modul', 'baska', 'yonetici'])

    def test_note_without_visible_items_is_hidden_and_not_counted(self):
        r, _ = rel([note(published=NOW, items=[('yeni', 'x', APP0)])])
        self.assertEqual(r.listing('u1', PUB, now=NOW)['items'], []); self.assertEqual(r.status('u1', PUB, now=NOW)['unread'], 0); self.assertIsNone(r.status('u1', PUB, now=NOW)['update'])

    def test_unknown_module_key_hidden_from_non_admin(self):
        self.assertFalse(R.module_visible('yok-boyle-bir-modul', PUB, CAT)); self.assertTrue(R.module_visible('yok-boyle-bir-modul', PUB, CAT, admin=True))

    def test_without_catalog_slug_roles_still_work(self):
        self.assertTrue(R.module_visible('x-app', PUB + ('access-x-app',), None)); self.assertFalse(R.module_visible('x-app', PUB, None))

    def test_catalog_keys_do_not_collide(self):
        self.assertFalse(set(CAT.groups) & set(CAT.apps)); self.assertNotIn('genel', CAT.keys()); self.assertNotIn('personel', CAT.keys())


class ReadState(unittest.TestCase):
    def test_unread_then_read(self):
        a, b = note(published=NOW), note(published=NOW - timedelta(days=1))
        r, _ = rel([a, b], reads=[{'note_id': a['id'], 'read_at': NOW, 'notified_at': NOW}])
        out = r.listing('u1', PUB, now=NOW)
        self.assertEqual(out['unread'], 1); self.assertEqual({x['id']: x['read'] for x in out['items']}, {a['id']: True, b['id']: False})
        self.assertEqual([x['id'] for x in out['items']], [a['id'], b['id']])  # en yeni once
        r2, _ = rel([a, b], reads=[{'note_id': a['id'], 'read_at': NOW, 'notified_at': NOW}, {'note_id': b['id'], 'read_at': NOW, 'notified_at': None}])
        self.assertEqual(r2.status('u1', PUB, now=NOW)['unread'], 0)

    def test_mark_list_writes_only_visible_published(self):
        pub, hid, drf = note(published=NOW), note(published=NOW, items=[('yeni', 'x', APP0)]), note(status='draft')
        r, _ = rel([pub, hid, drf]); out = r.mark('u1', PUB, {'scope': 'list'}, now=NOW)
        self.assertEqual(out['marked'], 1); w = r.store.conn.writes; self.assertEqual(len(w), 1); self.assertEqual(w[0][1], ('u1', pub['id']))
        self.assertIn('read_at', w[0][0])

    def test_mark_notice_sets_only_notified(self):
        n = note(published=NOW); r, _ = rel([n]); r.mark('u1', PUB, {'scope': 'notice', 'ids': [str(n['id'])]}, now=NOW)
        q = r.store.conn.writes[0][0]; self.assertIn('notified_at', q); self.assertNotIn('read_at,', q.split('VALUES')[0].replace('release_note_reads(person_subject,note_id,notified_at)', ''))

    def test_mark_validation(self):
        r, _ = rel([])
        for bad in ({'scope': 'x'}, {'scope': 'notice'}, {'scope': 'notice', 'ids': []}, {}, {'scope': 'list', 'ids': 'a'}, {'scope': 'list', 'ids': ['degil-uuid']}):
            with self.assertRaises(Invalid): r.mark('u1', PUB, bad, now=NOW)


class UpdateNotification(unittest.TestCase):
    def test_requires_unseen_and_version_match(self):
        n = note(version='2a7075e', published=NOW)
        ok = lambda running, reads=None: R.pick_update([n], reads or {}, running, PUB, CAT, NOW)
        self.assertEqual(ok('2a7075e')['id'], n['id']); self.assertEqual(ok('test-2a7075e')['id'], n['id'])
        self.assertIsNone(ok('1111111')); self.assertIsNone(ok(''))  # surum uyusmaz / bilinmez
        self.assertIsNone(ok('2a7075e', {n['id']: {'notified_at': NOW}}))  # yanitlanmis
        self.assertEqual(ok('2a7075e', {n['id']: {'read_at': NOW, 'notified_at': None}})['id'], n['id'])  # yalniz liste okundu: kutu yine de bir kez gosterilir

    def test_picks_newest_and_summarises_2_3_items(self):
        old = note(version='2a7075e', published=NOW - timedelta(days=2)); new = note(version='2a7075e', published=NOW, items=[('yeni', 'a', 'genel'), ('guncellendi', 'b', 'genel'), ('duzeltildi', 'c', 'genel'), ('yeni', 'd', 'genel'), ('yeni', 'e', 'genel')])
        u = R.pick_update([old, new], {}, '2a7075e', PUB, CAT, NOW)
        self.assertEqual(u['id'], new['id']); self.assertEqual([i['text'] for i in u['items']], ['a', 'b', 'c']); self.assertEqual(u['more'], 2)
        self.assertEqual([i['kindLabel'] for i in u['items']], ['Yeni', 'Güncellendi', 'Düzeltildi'])

    def test_summary_uses_only_items_visible_to_user(self):
        n = note(version='2a7075e', published=NOW, items=[('yeni', 'gizli', APP0), ('yeni', 'acik', 'genel')])
        self.assertEqual([i['text'] for i in R.pick_update([n], {}, '2a7075e', PUB, CAT, NOW)['items']], ['acik'])

    def test_status_endpoint_payload_has_key_and_no_sub(self):
        n = note(published=NOW); r, _ = rel([n]); s = r.status('kisi-1', PUB, now=NOW)
        self.assertEqual(s['unread'], 1); self.assertEqual(s['running'], '2a7075e'); self.assertEqual(len(s['key']), 24); self.assertNotIn('kisi-1', json.dumps(s, default=str))
        self.assertNotEqual(s['key'], r.status('kisi-2', PUB, now=NOW)['key'])


class Validation(unittest.TestCase):
    def test_items(self):
        ok = R.clean_items([{'kind': 'yeni', 'text': ' x ', 'module': 'genel'}], CAT); self.assertEqual(ok[0]['body'], 'x')
        for bad in ([], 'a', [{'kind': 'yok', 'text': 'x'}], [{'kind': 'yeni', 'text': ''}], [{'kind': 'yeni', 'text': 'x', 'module': 'Büyük'}], [{'kind': 'yeni', 'text': 'x', 'module': 'bilinmeyen-modul'}], [{'kind': 'yeni', 'text': 'x' * 501}], [{'kind': 'yeni'}], [{'kind': 'yeni', 'text': 'x', 'baska': 1}]):
            with self.assertRaises(Invalid): R.clean_items(bad, CAT)
        self.assertEqual(R.clean_items([{'kind': 'yeni', 'text': 'x', 'module': APP0}, {'kind': 'duzeltildi', 'text': 'y', 'module': 'personel'}], CAT)[1]['order'], 20)

    def test_version(self):
        self.assertEqual(R.clean_version(' 2a7075e '), '2a7075e')
        for bad in ('', 'a b', '-x', 'x' * 65, None, 5): 
            with self.assertRaises(Invalid): R.clean_version(bad)


ORIGIN = 'https://portal.example.test'; SUB = '0b6f4c2e-1111-4a3b-9c2d-123456789abc'; ACR = 'aidexa-mfa'; H = {'Origin': ORIGIN, 'X-CSRF-Token': 'c' * 32}


def make(roles=('portal-access', 'portal-admin'), auth_age=10, running='2a7075e'):
    from flask import Flask
    from aidexa_people.api import register
    app = Flask('t'); app.secret_key = 'test'
    claims = {'active': True, 'sub': SUB, 'acr': ACR, 'auth_time': time.time() - auth_age}
    register(app, object(), lambda: set(roles), lambda: claims, lambda s: False, ACR, public_origin=ORIGIN, catalog=json.loads((ROOT / 'portal/catalog.json').read_text()), running_version=running)
    c = app.test_client()
    with c.session_transaction() as s: s['sub'] = SUB; s['access_token'] = 'at'; s['csrf'] = 'c' * 32
    return c


@unittest.skipIf(MISSING, 'bagimlilik eksik: ' + ','.join(MISSING))
class Endpoints(unittest.TestCase):
    P = '/panel/people-v1'

    def admin_calls(self, c, i):
        return [lambda: c.get(self.P + '/admin/releases'), lambda: c.put(self.P + '/admin/releases/' + i, json={}, headers=H),
                lambda: c.post(self.P + '/admin/releases/' + i + '/publish', json={'mode': 'now', 'version': 1}, headers=H),
                lambda: c.delete(self.P + '/admin/releases/' + i, json={'version': 1}, headers=H), lambda: c.get(self.P + '/admin/releases-ui')]

    def test_admin_guard_non_admin_and_stale_mfa(self):
        from unittest import mock
        with mock.patch.multiple('aidexa_people.releases.Releases', admin_list=mock.DEFAULT, put=mock.DEFAULT, publish=mock.DEFAULT, delete=mock.DEFAULT) as m:
            for kw in (dict(roles=('portal-access',)), dict(auth_age=100000)):
                c = make(**kw)
                for call in self.admin_calls(c, str(uuid4())): self.assertEqual(call().status_code, 403, kw)
            for v in m.values(): v.assert_not_called()

    def test_admin_writes_need_csrf_and_origin(self):
        from unittest import mock
        c = make(); i = str(uuid4())
        with mock.patch('aidexa_people.releases.Releases.put') as put, mock.patch('aidexa_people.releases.Releases.publish') as pub:
            self.assertEqual(c.put(self.P + '/admin/releases/' + i, json={}).status_code, 403)
            self.assertEqual(c.post(self.P + '/admin/releases/' + i + '/publish', json={}, headers={**H, 'X-CSRF-Token': 'x' * 32}).status_code, 403)
            self.assertEqual(c.post(self.P + '/me/releases/read', json={'scope': 'list'}, headers={'Origin': 'https://evil.test', 'X-CSRF-Token': 'c' * 32}).status_code, 403)
            put.assert_not_called(); pub.assert_not_called()

    def test_staff_endpoints_pass_actor_and_roles(self):
        from unittest import mock
        c = make(roles=('portal-access', 'access-' + APP0))
        with mock.patch('aidexa_people.releases.Releases.status', return_value={'unread': 2, 'update': None}) as st, mock.patch('aidexa_people.releases.Releases.listing', return_value={'items': []}) as ls, mock.patch('aidexa_people.releases.Releases.mark', return_value={'marked': 0}) as mk:
            r = c.get(self.P + '/me/releases/status'); self.assertEqual(r.status_code, 200); self.assertIn('no-store', r.headers['Cache-Control'])
            self.assertEqual(st.call_args.args[0], SUB); self.assertEqual(st.call_args.args[1], {'portal-access', 'access-' + APP0})
            self.assertEqual(c.get(self.P + '/me/releases').status_code, 200); ls.assert_called_once()
            self.assertEqual(c.post(self.P + '/me/releases/read', json={'scope': 'list'}, headers=H).status_code, 200); self.assertEqual(mk.call_args.args[2], {'scope': 'list'})

    def test_staff_endpoints_need_portal_access_and_login(self):
        self.assertEqual(make(roles=()).get(self.P + '/me/releases/status').status_code, 403)
        from flask import Flask
        c = make(); 
        with c.session_transaction() as s: s.clear()
        self.assertEqual(c.get(self.P + '/me/releases/status').status_code, 401)

    def test_pages_served_with_csp_and_admin_page_guarded(self):
        c = make(); r = c.get(self.P + '/me/releases-ui'); self.assertEqual(r.status_code, 200); self.assertIn("script-src 'self'", r.headers['Content-Security-Policy']); self.assertIn('Yenilikler'.encode(), r.data)
        for a in ('releases.js', 'releases.css', 'update-notice.js', 'update-notice.css'):
            self.assertEqual(c.get(self.P + '/self-assets/' + a).status_code, 200, a); self.assertEqual(c.get(self.P + '/home-assets/' + a if a.startswith('update') else self.P + '/ui/' + a).status_code, 200, a)
        self.assertEqual(c.get(self.P + '/admin/releases-ui').status_code, 200)
        self.assertEqual(make(roles=('portal-access',)).get(self.P + '/admin/releases-ui').status_code in (302, 403), True)

    def test_publish_validation_errors_map_to_400_409(self):
        from unittest import mock
        c = make()
        with mock.patch('aidexa_people.releases.Releases.publish', side_effect=Conflict('x')): self.assertEqual(c.post(self.P + '/admin/releases/' + str(uuid4()) + '/publish', json={'mode': 'now', 'version': 1}, headers=H).status_code, 409)
        with mock.patch('aidexa_people.releases.Releases.publish', side_effect=Invalid('x')): self.assertEqual(c.post(self.P + '/admin/releases/' + str(uuid4()) + '/publish', json={'mode': 'now', 'version': 1}, headers=H).status_code, 400)


class Packaging(unittest.TestCase):
    def test_dockerfile_writes_version_file_with_build_arg_and_fallback(self):
        d = (ROOT / 'portal/Dockerfile').read_text()
        self.assertIn('ARG AIDEXA_VERSION', d); self.assertIn('/app/VERSION', d); self.assertIn('yapi-', d)
        self.assertLess(d.index('COPY --chmod=755 aidexa_people/'), d.index('ARG AIDEXA_VERSION'))  # parmak izi tum dosyalar kopyalandiktan sonra

    def test_migration_and_grants(self):
        sql = (ROOT / 'migrations/033_release_notes.sql').read_text(); m = (ROOT / 'migrate.py').read_text()
        for t in ('release_notes', 'release_note_items', 'release_note_reads'):
            self.assertIn('CREATE TABLE IF NOT EXISTS aidexa_people.' + t, sql); self.assertIn("'" + t + "':", m)
        self.assertIn("'draft'", sql); self.assertNotIn("'published')\nON CONFLICT", sql)  # tohum yayinlanmaz
        self.assertIn('ON CONFLICT (id) DO NOTHING', sql)


if __name__ == '__main__':
    unittest.main()
