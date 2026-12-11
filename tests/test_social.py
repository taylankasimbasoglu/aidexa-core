import unittest
from datetime import date
from aidexa_people.social import news_fields, transition, upcoming, reaction_for
from aidexa_people.domain import Invalid,Conflict,prefs

class SocialTests(unittest.TestCase):
    def sample(self,**kw):
        return dict(category='graduation',title='Mezuniyet',message='Tebrikler',audience='unit',starts='2026-12-10',ends='2026-12-15',consent=True)|kw
    def test_validation(self):
        self.assertEqual(news_fields(self.sample(),date(2026,12,10))[0],'graduation')
        for kw in [dict(consent='true'),dict(ends='2027-02-15'),dict(audience='private'),dict(category='other-invalid'),dict(starts='2026-12-09'),dict(title=''),dict(message='x'*1201)]:
            with self.subTest(kw=kw), self.assertRaises(Invalid):news_fields(self.sample(**kw),date(2026,12,10))
    def test_approval(self):
        self.assertEqual(transition('consent','confirm',True),'pending')
        self.assertEqual(transition('pending','publish',False),'published')
        for args in [('consent','publish',False),('pending','publish',True),('withdrawn','publish',False),('rejected','confirm',True),('published','confirm',True)]:
            with self.subTest(args=args), self.assertRaises(Conflict):transition(*args)
    def test_withdraw(self):
        self.assertEqual(transition('published','withdraw',True),'withdrawn')
        self.assertEqual(transition('published','withdraw',False),'withdrawn')
    def test_upcoming(self):
        base=dict(first_name='Test',last_name='Person',start_date=date(2020,1,1),month=1,day=1,kind='service')
        self.assertEqual(upcoming([base],date(2026,12,10))[0]['remainingDays'],22)
        self.assertEqual(upcoming([base|dict(start_date=date(2026,12,10),month=12,day=10)],date(2026,12,10)),[])
        self.assertEqual(upcoming([base|dict(kind='self',month=2,day=29)],date(2027,2,27))[0]['date'],'2027-02-28')
    def test_reaction_type(self):
        self.assertEqual(reaction_for('condolence'),'condolence');self.assertEqual(reaction_for('support'),'support');self.assertEqual(reaction_for('graduation'),'congrats')
    def test_preferences(self):
        self.assertEqual(prefs({'shareBirthday':True,'shareService':False}),{'shareBirthday':True,'shareService':False})
        with self.assertRaises(Invalid):prefs({'shareBirthday':'true'})
