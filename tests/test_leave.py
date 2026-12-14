import unittest
from datetime import timedelta
from decimal import Decimal
from aidexa_people.leave import request_values,decision_values,transition,available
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
