import unittest
from datetime import date,timedelta
from decimal import Decimal
from aidexa_people.leave import request_values,decision_values,transition,available,check_start,check_yearly
from aidexa_people.domain import today,Invalid,Conflict,Forbidden

class LeaveTests(unittest.TestCase):
    def valid(self=None):
        return dict(version=1,start=(today()+timedelta(days=3)).isoformat(),end=(today()+timedelta(days=7)).isoformat(),days='3.5')
    def test_valid_request(self): self.assertEqual(request_values(self.valid())[3],Decimal('3.5'))
    def test_past(self):
        now=date(2030,5,20)
        for back,late,ok in ((0,0,True),(0,1,False),(30,30,True),(30,31,False)):
            t={'backdate_days':back};a=now-timedelta(days=late)
            if ok: check_start(t,a,now)
            else:
                with self.assertRaises(Invalid):check_start(t,a,now)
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


from aidexa_people.leave import check_kind,check_return,first_workday,manager_values,manager_transition,deputy_ref


class LeaveTypeRules(unittest.TestCase):
    """EXA-105 (A-107 ek, kullanici kararlari 24.12.2026)."""
    marriage=dict(code='marriage',name='Evlilik izni',fixed_days=3,active=True,uses_balance=False)
    def test_defaults_to_annual(self): self.assertEqual(request_values(LeaveTests.valid(None))[4:],('annual',None,None))
    def test_fixed_length_must_match(self):
        a=date(2030,5,6); check_kind(self.marriage,a,a+timedelta(days=2),Decimal(3))
        for b,n in [(a+timedelta(days=3),Decimal(4)),(a+timedelta(days=2),Decimal(2))]:
            with self.assertRaises(Invalid): check_kind(self.marriage,a,b,n)
    def test_inactive_or_unknown_type(self):
        a=date(2030,5,6)
        for t in (None,dict(self.marriage,active=False)):
            with self.assertRaises(Invalid): check_kind(t,a,a,Decimal(1))
    def test_free_length_type(self): check_kind(dict(self.marriage,fixed_days=None),date(2030,5,6),date(2030,5,20),Decimal(10))
    def test_yearly_limit(self):
        t={'yearly_days':10}; check_yearly(t,Decimal('6.5'),Decimal('3.5')); check_yearly({'yearly_days':None},Decimal(50),Decimal(5))
        with self.assertRaisesRegex(Invalid,'kalan: 3,5 gün'): check_yearly(t,Decimal('6.5'),Decimal(4))
    def test_return_date(self):
        b=date(2030,5,8); check_return(b,None); check_return(b,date(2030,5,9))
        for r in (b,date(2030,5,7),b+timedelta(days=15)):
            with self.assertRaises(Invalid): check_return(b,r)
    def test_first_workday_skips_weekend(self):
        self.assertEqual(first_workday(date(2030,5,8)),date(2030,5,9))   # Çarşamba -> Perşembe
        self.assertEqual(first_workday(date(2030,5,10)),date(2030,5,13)) # Cuma -> Pazartesi
        self.assertEqual(first_workday(date(2030,5,11)),date(2030,5,13)) # Cumartesi -> Pazartesi
    def test_deputy_ref_shape(self):
        r=deputy_ref('abc'); self.assertEqual(len(r),32); self.assertNotIn('abc',r)
        with self.assertRaises(Invalid): request_values(dict(LeaveTests.valid(None),deputy='abc'))
    def test_manager_decision(self):
        self.assertEqual(manager_values(dict(version=2,action='approve')),(2,'approve',''))
        with self.assertRaises(Invalid): manager_values(dict(version=2,action='reject'))
        with self.assertRaises(Invalid): manager_values(dict(version=2,action='complete'))
        self.assertEqual(manager_transition('pending','pending','approve'),('pending','approved'))
        self.assertEqual(manager_transition('pending','pending','reject'),('rejected','rejected'))
        for s,m in [('pending','approved'),('pending','none'),('cancelled','pending')]:
            with self.assertRaises(Conflict): manager_transition(s,m,'approve')
