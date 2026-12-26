"""EXA-121 (iş 85): Benim Sayfam metni, konusu, duyurusu ve bildirim tercihi doğrulayıcıları (veritabanısız)."""
import unittest
from datetime import date, datetime
from uuid import uuid4

from aidexa_people.benim import TEXTS, announcement_values, text_values, topic_values
from aidexa_people.bildirim import DEFAULT, preference_values, quiet_now, stage
from aidexa_people.calendar_service import hours
from aidexa_people.celebrations import celebrations
from aidexa_people.content import validate
from aidexa_people.domain import TZ, Invalid, Missing
from aidexa_people.social import news_fields

U = str(uuid4())
DUY = dict(title='Yıl sonu düzeni', body='Mesai düzeni değişti.', date='2026-12-26', ends=None, senderUnitId=U, all=True, unitIds=[])


class Benim(unittest.TestCase):
    def red(self, f, temel, **ek):
        with self.assertRaises(Invalid, msg=ek): f(dict(temel, **ek))

    def test_texts(self):
        for g, d in TEXTS.items(): self.assertEqual(text_values(g, dict(d)), d)
        with self.assertRaises(Missing): text_values('baska', {})
        for g, ek in (('hiz', dict(hiz=2)), ('hiz', dict(hiz=61)), ('hiz', dict(hiz=True)), ('kutlama', dict(kutGun=31)), ('kutlama', dict(service=' ')), ('rutbe', dict(r0='x' * 61)), ('aile', dict(ek=1))):
            with self.assertRaises(Invalid, msg=ek): text_values(g, dict(TEXTS[g], **ek))

    def test_topic_and_announcement(self):
        t = dict(version=None, type='feedback', name=' Yemek ', unitId=None, active=True)
        self.assertEqual(topic_values(t), ('feedback_topic', 'Yemek', None, True))
        for ek in (dict(type='x'), dict(name='a'), dict(name='a' * 81), dict(unitId='x'), dict(active=1)): self.red(topic_values, t, **ek)
        self.assertEqual(announcement_values(DUY)['ends'], '')
        self.assertEqual(announcement_values(dict(DUY, all=False, unitIds=[U, U]))['unitIds'], [U])
        for ek in (dict(ends='2026-12-25'), dict(all=False), dict(unitIds=[U]), dict(title=''), dict(body='x' * 2001), dict(senderUnitId=None)): self.red(announcement_values, DUY, **ek)

    def test_celebration_texts(self):
        f = [dict(id=1, name='Örnek', event='birth', kindCode='child', month=12, day=26)]
        r = celebrations(dict(type='staff', start='2020-12-26'), f, {}, date(2026, 12, 26), texts=dict(birthday='Nice yıllara {ad}', service='{yil} yıl', kutGun=0))
        self.assertEqual({x['text'] for x in r}, {'Nice yıllara Örnek', '6 yıl'})
        self.assertEqual(celebrations(dict(type='staff', start='2020-12-25'), [], {}, date(2026, 12, 26), texts=dict(kutGun=0)), [])

    def test_event_date_is_optional(self):
        d = dict(category='graduation', title='a', message='b', audience='all', starts='2026-12-26', ends='2026-12-27', consent=True)
        self.assertIsNone(news_fields(d, date(2026, 12, 26))[7])
        self.assertEqual(news_fields(dict(d, event='2026-12-20'), date(2026, 12, 26))[7], date(2026, 12, 20))
        with self.assertRaises(Invalid): news_fields(dict(d, event='2020-12-20'), date(2026, 12, 26))

    def test_event_hours_and_price_validity(self):
        d = dict(starts='2027-01-05', ends='2027-01-05', start_time='10:00', end_time='11:30', place='Salon')
        self.assertEqual([str(x) for x in hours(d)], ['10:00:00', '11:30:00', 'Salon']); self.assertIsNone(hours(dict(starts='a', ends='a')))
        for ek in (dict(end_time='10:00'), dict(end_time=None), dict(start_time='9'), dict(ends='2027-01-06')): self.red(hours, d, **ek)
        p = dict(title='a', region='b', unit='c', kind='free', amount=None, currency='TRY', url='https://www.denizfeneri.org.tr/')
        self.assertNotIn('validUntil', validate('price', p)); self.assertEqual(validate('price', dict(p, validUntil='2027-01-01'))['validUntil'], '2027-01-01')


class Bildirim(unittest.TestCase):
    def test_stage(self):
        for lead, left, want in (('30-7-0', 31, None), ('30-7-0', 30, 30), ('30-7-0', 8, 30), ('30-7-0', 7, 7), ('30-7-0', 0, 0), ('30-7-0', -30, 0), ('30-7-0', -31, None), ('7-1', 8, None), ('7-1', 1, 1), ('7-1', 0, 1), ('7-1', -1, None), ('1', 2, None), ('1', 1, 1)):
            self.assertEqual(stage(lead, left), want, (lead, left))

    def test_preferences_and_quiet_hours(self):
        d = dict(DEFAULT, version=None); self.assertEqual(preference_values(d), DEFAULT)
        for ek in (dict(quiet=1), dict(portal={}), dict(lead=dict(DEFAULT['lead'], isg='5')), dict(portal=dict(DEFAULT['portal'], leave=False))):
            with self.assertRaises(Invalid, msg=ek): preference_values(dict(d, **ek))
        saat = lambda h: datetime(2026, 12, 26, h, 30, tzinfo=TZ)
        self.assertEqual([quiet_now(dict(quiet=True), saat(h)) for h in (21, 22, 3, 6, 7)], [False, True, True, True, False]); self.assertFalse(quiet_now(dict(quiet=False), saat(23)))
