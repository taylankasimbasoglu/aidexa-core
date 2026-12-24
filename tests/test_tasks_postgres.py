"""EXA-109: görev akışı; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Missing
from aidexa_people.social import Social
from aidexa_people.tasks import Tasks, key, notices


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TasksPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.t = Tasks(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id'])
    def person(self, typ='staff'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=self.unit if typ == 'staff' else None, start='2020-01-01' if typ == 'staff' else None, type=typ, active=True, version=None)); return sub
    def give(self, sub, to=None, **kw):
        return self.t.create(sub, str(uuid4()), dict(dict(to=to and key(to), title='İş', description='', due=None, priority='normal'), **kw))['id']
    def act(self, sub, i, action, version, note=None): return self.t.act(sub, i, dict(version=version, action=action, note=note))
    def notes(self, sub):
        with self.s.tx() as c: return [n['text'] for n in notices(c, sub)]

    def test_give_and_finish(self):
        a, b = self.person(), self.person(); i = self.give(a, b, due='2099-01-01')
        self.assertEqual([x['id'] for x in self.t.listing(b)['mine']], [i]); self.assertEqual([x['id'] for x in self.t.listing(a)['given']], [i]); self.assertEqual(self.t.listing(a)['mine'], [])
        self.assertEqual(self.notes(b), ['Size yeni bir görev verildi']); self.assertEqual(self.notes(a), [])
        self.assertEqual([Social(self.s).snapshot(x)['openTasks'] for x in (a, b)], [0, 1])
        with self.assertRaises(Missing): self.act(a, i, 'finish', 1)   # veren kişi görevi tamamlayamaz
        with self.assertRaises(Missing): self.act(b, i, 'cancel', 1)   # görevi alan listeden çıkaramaz
        with self.assertRaises(Missing): self.act(self.person(), i, 'start', 1)
        self.act(b, i, 'start', 1)
        with self.assertRaises(Conflict): self.act(b, i, 'finish', 1)
        self.act(b, i, 'finish', 2, 'Bitti'); self.assertEqual(self.t.listing(a)['given'][0]['note'], 'Bitti')
        self.assertEqual(self.notes(a), ['Verdiğiniz bir görev tamamlandı']); self.assertEqual(self.notes(b), [])
        with self.assertRaises(Conflict): self.act(a, i, 'cancel', 3)
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            acts = {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (b,)).fetchall()}
        self.assertLessEqual({'task.create', 'task.start', 'task.finish'}, acts)

    def test_own_and_people(self):
        a, b = self.person(), self.person(); i = self.give(a); self.assertTrue(self.t.listing(a)['mine'][0]['own']); self.assertEqual(self.notes(a), [])
        self.act(a, i, 'cancel', 1); self.assertEqual(self.t.listing(a), {'mine': [], 'given': []})
        people = self.t.people(a)['items']; keys = {x['key'] for x in people}
        self.assertIn(key(b), keys); self.assertNotIn(key(a), keys); self.assertEqual(set(people[0]), {'key', 'name', 'unit'})
        r = self.person('review'); self.assertNotIn(key(r), keys)
        with self.assertRaises(Missing): self.give(a, r)
        with self.assertRaises(Forbidden): self.t.listing(r)


if __name__ == '__main__': unittest.main()
