import unittest
from unittest.mock import MagicMock
from aidexa_people.notification_retention import run
from aidexa_people.retention_audit import run as audit

class HoldTests(unittest.TestCase):
    def test_hold_predicate(self):
        for preview in (True,False):
            store=MagicMock(); c=store.tx.return_value.__enter__.return_value
            run(store,90,180,preview=preview)
            self.assertIn('NOT EXISTS (SELECT 1 FROM aidexa_people.notification_retention_hold',c.execute.call_args_list[1].args[0])
    def test_audit_preview(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        audit(store,90)
        self.assertNotIn('DELETE',c.execute.call_args.args[0])
    def test_audit_apply(self):
        store=MagicMock(); c=store.tx.return_value.__enter__.return_value
        audit(store,90,apply=True)
        self.assertIn('DELETE FROM aidexa_people.notification_retention_log',c.execute.call_args.args[0])
    def test_invalid(self):
        with self.assertRaises(ValueError): audit(MagicMock(),0)
