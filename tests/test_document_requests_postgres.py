"""EXA-104: belge talebi akışı; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import os, unittest
from uuid import uuid4
import psycopg
from aidexa_people.db import Store
from aidexa_people.document_requests import DocumentRequests
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class DocumentRequestsPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); self.d = DocumentRequests(self.s); self.unit = str(next(u for u in self.s.list_units() if u['active'])['id'])
    def person(self, typ='staff'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first='T', last='P', title='', unitId=self.unit if typ == 'staff' else None, start='2020-01-01' if typ == 'staff' else None, type=typ, active=True, version=None)); return sub
    def ask(self, sub, **kw):
        return self.d.create(sub, str(uuid4()), dict(dict(kind='employment', period=None, institution=None, reason='Vize başvurusu için'), **kw))
    def act(self, r, action, delivery=None, note=None, version=None):
        return self.d.decide('test-admin', r['id'], dict(version=version or r['version'], action=action, delivery=delivery, note=note))

    def test_flow(self):
        sub = self.person(); r = self.ask(sub); self.assertEqual((r['status'], r['version']), ('received', 1))
        with self.assertRaises(Conflict): self.ask(sub)
        self.ask(sub, kind='payslip', period='2024-01'); self.ask(sub, kind='payslip', period='2024-02')
        self.act(r, 'prepare')
        with self.assertRaises(Conflict): self.d.cancel(sub, r['id'], {'version': 2})
        with self.assertRaises(Conflict): self.act(r, 'deliver', 'pdf')
        with self.assertRaises(Invalid): self.act(r, 'deliver', version=2)
        self.act(r, 'deliver', 'signed', 'Danışmada', version=2)
        got = next(x for x in self.d.mine(sub)['items'] if x['id'] == r['id']); self.assertEqual((got['status'], got['delivery'], got['note']), ('delivered', 'signed', 'Danışmada'))
        with self.assertRaises(Conflict): self.act(r, 'reject', note='Geç', version=3)
        self.assertEqual(self.ask(sub)['status'], 'received')  # sonuçlanan talep yenisini engellemez

    def test_reject_cancel_and_owner(self):
        a, b = self.person(), self.person(); r = self.ask(a, kind='salary', institution='Banka')
        with self.assertRaises(Conflict): self.ask(a, kind='salary', institution='BANKA')
        self.assertEqual(self.d.mine(b)['items'], [])
        with self.assertRaises(Missing): self.d.cancel(b, r['id'], {'version': 1})
        with self.assertRaises(Invalid): self.act(r, 'reject')
        self.act(r, 'reject', note='Eksik bilgi'); self.assertEqual(self.d.mine(a)['items'][0]['note'], 'Eksik bilgi')
        r = self.ask(a); self.assertIn(r['id'], [x['id'] for x in self.d.queue()['items']]); self.d.cancel(a, r['id'], {'version': 1})
        self.assertNotIn(r['id'], [x['id'] for x in self.d.queue()['items']])
        with self.assertRaises(Forbidden): self.ask(self.person('review'))
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:  # çalışma rolü denetim tablosunu okuyamaz; sahip DSN'i ile doğrulanır
            acts = {x[0] for x in c.execute('SELECT action FROM aidexa_people.audit WHERE target=%s', (a,)).fetchall()}
        self.assertLessEqual({'document.request', 'document.reject', 'document.cancel'}, acts)


if __name__ == '__main__': unittest.main()
