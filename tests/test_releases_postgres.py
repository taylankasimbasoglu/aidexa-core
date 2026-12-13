"""A-33 opt-in kabul: gercek PostgreSQL (tek kullanimlik test veritabani); 033 dahil tum migration'lar gerekir. Calisma rolu ile calisir (grant'ler de sinanir)."""
import json, os, pathlib, unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.releases import Releases, Catalog
from aidexa_people.domain import Invalid, Conflict, Missing

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / 'portal/catalog.json').read_text())
APP0 = CATALOG[0]['apps'][0]['slug']
SEED_ID = 'a3300000-0000-4000-8000-000000000001'
PUB = {'portal-access'}


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class ReleasesPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.r = Releases(self.s, Catalog(CATALOG), '2a7075e'); self.actor = 'test-admin'; self.user = 'u-' + uuid4().hex[:12]

    def audited(self, action, target):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            return c.execute('SELECT 1 FROM aidexa_people.audit WHERE action=%s AND target=%s AND actor=%s', (action, str(target), self.actor)).fetchone() is not None

    def create(self, version='2a7075e', items=None, title=None):
        i = uuid4(); self.r.put(self.actor, i, dict(appVersion=version, title=title or 'Test ' + uuid4().hex[:6], items=items or [dict(kind='yeni', text='Genel madde', module='genel')], version=None)); return i

    def note(self, i): return next(n for n in self.r.admin_list()['items'] if n['id'] == i)

    def test_seed_is_a_draft_with_nine_items_and_never_published(self):
        n = self.note(__import__('uuid').UUID(SEED_ID)); self.assertEqual(n['status'], 'draft'); self.assertEqual(n['effective_status'], 'draft'); self.assertIsNone(n['published_at']); self.assertEqual(len(n['items']), 9)
        self.assertEqual(n['app_version'], '2a7075e'); self.assertEqual({i['kind'] for i in n['items']}, {'yeni', 'guncellendi'})
        self.assertNotIn(n['id'], [x['id'] for x in self.r.listing(self.user, PUB | {'portal-admin'})['items']])  # taslak kimseye gorunmez

    def test_migration_is_idempotent(self):
        sql = (ROOT / 'migrations/033_release_notes.sql').read_text()
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            before = [c.execute('SELECT count(*) FROM aidexa_people.' + t).fetchone()[0] for t in ('release_notes', 'release_note_items')]
            c.execute(sql); c.execute(sql)
            self.assertEqual([c.execute('SELECT count(*) FROM aidexa_people.' + t).fetchone()[0] for t in ('release_notes', 'release_note_items')], before)

    def test_create_update_audit_and_optimistic_lock(self):
        i = self.create(); n = self.note(i); self.assertEqual((n['status'], n['version']), ('draft', 1)); self.assertTrue(self.audited('release.create', i))
        self.r.put(self.actor, i, dict(appVersion='abc1234', title='Yeni ad', items=[dict(kind='duzeltildi', text='B', module='personel'), dict(kind='yeni', text='A', module=APP0)], version=1))
        n = self.note(i); self.assertEqual((n['title'], n['app_version'], n['version']), ('Yeni ad', 'abc1234', 2)); self.assertEqual([x['text'] for x in n['items']], ['B', 'A']); self.assertTrue(self.audited('release.update', i))
        with self.assertRaises(Conflict): self.r.put(self.actor, i, dict(appVersion='abc1234', title='x', items=[dict(kind='yeni', text='A')], version=1))
        with self.assertRaises(Missing): self.r.put(self.actor, uuid4(), dict(appVersion='abc1234', title='x', items=[dict(kind='yeni', text='A')], version=3))
        with self.assertRaises(Invalid): self.r.put(self.actor, i, dict(appVersion='abc1234', title='x', items=[], version=2))
        with self.assertRaises(Invalid): self.r.put(self.actor, uuid4(), dict(appVersion='abc1234', title='x', items=[dict(kind='yeni', text='A', module='bilinmeyen')], version=None))

    def test_publish_now_makes_visible_and_tracks_read_state(self):
        i = self.create(items=[dict(kind='yeni', text='Genel', module='genel'), dict(kind='yeni', text='Uygulama', module=APP0)])
        self.assertNotIn(i, [x['id'] for x in self.r.listing(self.user, PUB)['items']])
        self.r.publish(self.actor, i, dict(mode='now', version=1)); self.assertTrue(self.audited('release.publish', i))
        n = self.note(i); self.assertEqual((n['status'], n['effective_status']), ('published', 'published')); self.assertIsNotNone(n['published_at'])
        mine = next(x for x in self.r.listing(self.user, PUB)['items'] if x['id'] == i); self.assertEqual([t['text'] for t in mine['items']], ['Genel']); self.assertFalse(mine['read'])
        withapp = next(x for x in self.r.listing(self.user, PUB | {'access-' + APP0})['items'] if x['id'] == i); self.assertEqual(len(withapp['items']), 2)
        st = self.r.status(self.user, PUB); self.assertGreaterEqual(st['unread'], 1); self.assertEqual(st['update']['id'], i)
        # kutu yanitlandi -> bildirim kalkar, nokta (okunmamis) kalir
        self.r.mark(self.user, PUB, dict(scope='notice', ids=[str(i)]))
        st2 = self.r.status(self.user, PUB); self.assertNotEqual((st2['update'] or {}).get('id'), i); self.assertEqual(st2['unread'], st['unread'])  # baska testlerin notlari ayni surumde olabilir
        self.r.mark(self.user, PUB, dict(scope='list')); self.assertEqual(self.r.status(self.user, PUB)['unread'], 0)
        self.assertTrue(next(x for x in self.r.listing(self.user, PUB)['items'] if x['id'] == i)['read'])
        self.assertGreaterEqual(self.r.status('u-baska-' + uuid4().hex[:6], PUB)['unread'], 1)  # okunma kisiye ozel
        self.r.mark(self.user, PUB, dict(scope='list'))  # tekrar: hata yok (idempotent)
        with self.assertRaises(Conflict): self.r.publish(self.actor, i, dict(mode='now', version=2))

    def test_version_mismatch_gives_no_update_box_but_stays_listed(self):
        i = self.create(version='ffffff0'); self.r.publish(self.actor, i, dict(mode='now', version=1))
        self.assertNotEqual((self.r.status(self.user, PUB)['update'] or {}).get('id'), i); self.assertIn(i, [x['id'] for x in self.r.listing(self.user, PUB)['items']])
        self.assertIsNone(Releases(self.s, Catalog(CATALOG), '').status(self.user, PUB)['update'])  # calisan surum bilinmiyor

    def test_schedule_publishes_at_read_time_and_can_be_cancelled(self):
        i = self.create(); soon = datetime.now(timezone.utc) + timedelta(minutes=30)
        self.r.publish(self.actor, i, dict(mode='schedule', at=soon.isoformat(), version=1)); self.assertTrue(self.audited('release.schedule', i))
        n = self.note(i); self.assertEqual((n['status'], n['effective_status']), ('scheduled', 'scheduled')); self.assertIsNone(n['published_at'])
        self.assertNotIn(i, [x['id'] for x in self.r.listing(self.user, PUB)['items']])
        later = soon + timedelta(seconds=5)  # saat ilerler; is parcacigi yok, okuma aninda yayinda sayilir
        self.assertIn(i, [x['id'] for x in self.r.listing(self.user, PUB, now=later)['items']]); self.assertEqual(self.r.status(self.user, PUB, now=later)['update']['id'], i)
        self.assertEqual(self.note(i)['status'], 'scheduled')  # saklanan durum degismez
        with self.assertRaises(Conflict): self.r.publish(self.actor, i, dict(mode='now', version=2), now=later)  # zamani gecmis not zaten yayinda
        j = self.create(); self.r.publish(self.actor, j, dict(mode='schedule', at=soon.isoformat(), version=1))
        self.r.publish(self.actor, j, dict(mode='draft', version=2)); self.assertEqual(self.note(j)['status'], 'draft'); self.assertTrue(self.audited('release.unschedule', j))
        with self.assertRaises(Invalid): self.r.publish(self.actor, j, dict(mode='schedule', at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), version=3))
        with self.assertRaises(Invalid): self.r.publish(self.actor, j, dict(mode='schedule', at='2099-01-01T10:00:00', version=3))  # saat dilimsiz
        with self.assertRaises(Conflict): self.r.publish(self.actor, j, dict(mode='draft', version=3))  # taslak zaten

    def test_cannot_publish_without_items_or_with_stale_version(self):
        i = self.create()
        with self.assertRaises(Conflict): self.r.publish(self.actor, i, dict(mode='now', version=9))
        with self.assertRaises(Missing): self.r.publish(self.actor, uuid4(), dict(mode='now', version=1))

    def test_delete_only_drafts(self):
        i = self.create(); self.r.delete(self.actor, i, dict(version=1)); self.assertTrue(self.audited('release.delete', i)); self.assertNotIn(i, [n['id'] for n in self.r.admin_list()['items']])
        j = self.create(); self.r.publish(self.actor, j, dict(mode='now', version=1))
        with self.assertRaises(Conflict): self.r.delete(self.actor, j, dict(version=2))
        with self.assertRaises(Missing): self.r.delete(self.actor, uuid4(), dict(version=1))

    def test_db_constraints(self):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            with self.assertRaises(psycopg.errors.CheckViolation): c.execute("INSERT INTO aidexa_people.release_notes(id,app_version,title,status) VALUES(gen_random_uuid(),'v1','t','published')")
            c.rollback()
            with self.assertRaises(psycopg.errors.CheckViolation): c.execute("INSERT INTO aidexa_people.release_notes(id,app_version,title,status) VALUES(gen_random_uuid(),'v 1','t','draft')")


if __name__ == '__main__':
    unittest.main()
