import unittest
from unittest.mock import MagicMock
from aidexa_people.notification_retention import policy, run

class RetentionTests(unittest.TestCase):
    def test_disabled(self):
        self.assertIsNone(policy({}))
    def test_explicit_policy(self):
        self.assertEqual(policy({'AIDEXA_RETENTION_ENABLED':'YES','AIDEXA_RETENTION_READ_DAYS':'90','AIDEXA_RETENTION_UNREAD_DAYS':'180'}),(90,180))
    def test_invalid(self):
        with self.assertRaises(ValueError): run(MagicMock(),0,180)
    def test_batch_and_audit(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        c.execute.return_value.rowcount=12
        self.assertEqual(run(store,90,180),12)
        calls=c.execute.call_args_list
        self.assertIn('FOR UPDATE SKIP LOCKED',calls[1].args[0])
        self.assertEqual(calls[1].args[1],(90,90,180,500))
        self.assertEqual(calls[2].args[1],(90,180,12))
    def test_preview_no_delete_or_audit(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        c.execute.return_value.fetchone.return_value={'count':7}
        self.assertEqual(run(store,90,180,preview=True),7)
        self.assertEqual(c.execute.call_count,2)
        self.assertIn('SELECT count(*)',c.execute.call_args.args[0])
        self.assertNotIn('DELETE',c.execute.call_args.args[0])
