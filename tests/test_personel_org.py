import unittest
from aidexa_people.db import code_or_none, Store
from aidexa_people.domain import Invalid
class PersonelOrgTests(unittest.TestCase):
    def test_city_code(self):
        self.assertIsNone(code_or_none(None)); self.assertIsNone(code_or_none(''))
        self.assertEqual(code_or_none('ankara'),'ankara')
        for bad in ('Ankara','a b','../x',5,'x'*41):
            with self.assertRaises(Invalid): code_or_none(bad)
    def test_notice_settings_order_before_db(self):
        st=Store.__new__(Store)  # validation runs before any database access
        base={'version':1}
        for warn,near,expire in [(7,30,0),(30,7,8),(30,7,-1),(400,7,0),('30',7,0)]:
            with self.assertRaises(Invalid):
                st.put_vehicle_notice_settings('a',dict(base,warnDays=warn,nearDays=near,expireDays=expire))
if __name__=='__main__': unittest.main()
