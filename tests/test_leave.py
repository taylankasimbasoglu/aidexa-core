import unittest
from datetime import timedelta
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4
from aidexa_people.leave import request_values,decision_values,transition,available,LeaveWorkflow
from aidexa_people.domain import today,Invalid,Conflict,Forbidden

class LeaveTests(unittest.TestCase):
    def valid(self):
        return dict(version=1,start=(today()+timedelta(days=3)).isoformat(),end=(today()+timedelta(days=7)).isoformat(),days='3.5')
    def test_valid_request(self): self.assertEqual(request_values(self.valid())[3],Decimal('3.5'))
    def test_past(self):
        with self.assertRaises(Invalid):request_values(dict(self.valid(),start=(today()-timedelta(days=1)).isoformat()))
    def test_exceeds_interval(self):
        with self.assertRaises(Invalid):request_values(dict(self.valid(),days=6))
    def test_zero(self):
        with self.assertRaises(Invalid):request_values(dict(self.valid(),days=0))
    def test_staff_half_day_increments(self):
        for n in ('0.5','0.50','1','1.5','2.00','3.5','5'):
            with self.subTest(days=n):
                self.assertEqual(request_values(dict(self.valid(),days=n))[3],Decimal(n))
    def test_staff_rejects_non_half_day_increments(self):
        for n in ('0.01','0.25','0.49','0.51','0.75','1.01','1.25','1.99','4.99'):
            with self.subTest(days=n), self.assertRaisesRegex(Invalid,'0,5 gün ve katları'):
                request_values(dict(self.valid(),days=n))
    def test_staff_boundary_intervals(self):
        start=today()+timedelta(days=1)
        for n in ('0.5','1'):
            self.assertEqual(request_values(dict(version=1,start=start.isoformat(),end=start.isoformat(),days=n))[3],Decimal(n))
        self.assertEqual(request_values(dict(version=1,start=start.isoformat(),end=(start+timedelta(days=365)).isoformat(),days='366'))[3],Decimal('366'))
        for n in ('1.5','366.5'):
            with self.subTest(days=n), self.assertRaises(Invalid):
                request_values(dict(version=1,start=start.isoformat(),end=start.isoformat(),days=n))
    def test_invalid_staff_request_rejected_before_transaction(self):
        store=Mock()
        with self.assertRaisesRegex(Invalid,'0,5 gün ve katları'):
            LeaveWorkflow(store).create('staff-fixture',str(uuid4()),dict(self.valid(),days='0.75'))
        store.tx.assert_not_called()
    def test_hr_approval_retains_two_decimal_precision(self):
        for n in ('0.01','0.25','1.75','2.99'):
            self.assertEqual(decision_values(dict(version=1,action='approve',charged=n)),(1,'approve',Decimal(n)))
    def test_decimal_balance_precision_unchanged(self):
        self.assertEqual(available(dict(carry=Decimal('3.25'),earned=Decimal('20.50'),used=Decimal('8.01'),pending=Decimal('2.24')),Decimal('4.15')),Decimal('9.35'))
    def test_approve(self): self.assertEqual(decision_values(dict(version=1,action='approve',charged='2.5')),(1,'approve',Decimal('2.5')))
    def test_missing_charge(self):
        with self.assertRaises(Invalid):decision_values(dict(version=1,action='approve'))
    def test_charge_on_reject(self):
        with self.assertRaises(Invalid):decision_values(dict(version=1,action='reject',charged=2))
    def test_transitions(self):
        for status,action,result in [('pending','approve','approved'),('pending','reject','rejected'),('approved','complete','completed'),('approved','cancel','cancelled')]: self.assertEqual(transition(status,action),result)
    def test_no_double_completion(self):
        with self.assertRaises(Conflict):transition('completed','complete')
    def test_owner_cannot_approve(self):
        with self.assertRaises(Forbidden):transition('pending','approve',True)
    def test_owner_cancel(self): self.assertEqual(transition('pending','cancel',True),'cancelled')
    def test_available(self): self.assertEqual(available(dict(carry=3,earned=20,used=8,pending=2),4),9)
