import unittest
from datetime import date,timedelta
from aidexa_people.calendar_reminders import reminders
from aidexa_people.domain import prefs,Invalid

class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.now=date(2026,12,30)
        self.row=dict(kind='statutory',title='Yılbaşı',starts=self.now+timedelta(days=2),ends=self.now+timedelta(days=2))
        self.cal={'holidays':[self.row,self.row], 'events':[]}
    def test_dedup_cross_year(self):
        self.assertEqual(len(reminders(self.cal,{},self.now)),1)
        self.assertEqual(reminders(self.cal,{},self.now)[0]['days'],2)
    def test_preferences(self):
        for p in ({'calendarReminders':False},{'holidays':False},{'calendarReminderDays':1}):
            self.assertEqual(reminders(self.cal,p,self.now),[])
    def test_today_and_past(self):
        self.assertEqual(len(reminders(self.cal,{'calendarReminderDays':0},self.row['starts'])),1)
        self.assertEqual(reminders(self.cal,{},self.row['starts']+timedelta(days=1)),[])
    def test_validation(self):
        self.assertEqual(prefs({'calendarReminderDays':30,'calendarReminders':True})['calendarReminderDays'],30)
        for v in (-1,31,True,'3'):
            with self.assertRaises(Invalid): prefs({'calendarReminderDays':v})
    def test_missing(self):
        self.assertEqual(reminders(None,{},self.now),[])
