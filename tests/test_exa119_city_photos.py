"""EXA-119: temsilcilik şehirlerinin fotoğrafları ve canlı hava durumu zamanlayıcısı."""
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from aidexa_people import city_photos

ROOT = Path(__file__).resolve().parents[1]
# Kaynak: derneğin resmî sitesi, "Şube ve Temsilcilikler" ve "Hakkımızda" sayfaları (23.12.2026).
CITIES = {'istanbul', 'ankara', 'izmir', 'antalya', 'erzurum', 'kocaeli', 'kastamonu', 'afyonkarahisar', 'sanliurfa', 'bursa', 'gaziantep',
          'agri', 'giresun', 'mersin'}  # son üçü: kullanıcı onayı 29.12.2026


class FakeCursor:
    def __init__(self, row): self.row = row
    def fetchone(self): return self.row


class FakeStore:
    """city_image tablosunun yalnız gereken bölümü."""
    def __init__(self, rows): self.rows, self.log = rows, []
    @contextlib.contextmanager
    def tx(self): yield self
    def execute(self, sql, args=()):
        if sql.startswith('SELECT version'):
            return FakeCursor(self.rows.get(args))
        if sql.startswith('UPDATE'):
            title, attribution, data, city, slot = args
            self.rows[(city, slot)] = {'version': 2, 'uploaded': True, 'title': title}
        return FakeCursor(None)
    def audit(self, c, actor, target, action): self.log.append((actor, target, action))


class PhotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows = city_photos.load()

    def test_every_office_city_has_three_licensed_photos(self):
        self.assertEqual({(r['city'], r['slot']) for r in self.rows}, {(c, s) for c in CITIES for s in (1, 2, 3)})
        self.assertEqual(len({r['sha256'] for r in self.rows}), len(self.rows))
        for r in self.rows:
            with self.subTest(city=r['city'], slot=r['slot']):
                self.assertRegex(r['attribution'], r'CC BY|CC0|Kamu malı|FAL')
                self.assertNotRegex(r['attribution'], r'\bNC\b|\bND\b')
                self.assertTrue(r['source'].startswith('https://commons.wikimedia.org/wiki/File:'))
                with Image.open(io.BytesIO(r['data'])) as im:
                    self.assertGreaterEqual(im.width, 1280)
                    self.assertGreater(im.width, im.height)
                    self.assertFalse(dict(im.getexif()))

    def test_every_city_exists_in_library(self):
        sql = (ROOT / 'migrations/006_city.sql').read_text() + (ROOT / 'migrations/043_temsilcilik_sehirleri.sql').read_text()
        for c in CITIES:
            self.assertIn(f"('{c}',", sql)

    def test_only_untouched_slots_are_filled(self):
        db = {(r['city'], r['slot']): {'version': 1, 'uploaded': False} for r in self.rows}
        db[('istanbul', 1)] = {'version': 2, 'uploaded': True}    # yönetici yüklemiş
        db[('istanbul', 2)] = {'version': 3, 'uploaded': False}   # yönetici kaldırmış
        s = FakeStore(db)
        n = len(self.rows)
        self.assertEqual(city_photos.install(s, self.rows), {'added': n - 2, 'kept': 2, 'missing': []})
        self.assertFalse(db[('istanbul', 2)]['uploaded'])
        self.assertEqual(len(s.log), n - 2)
        self.assertEqual(city_photos.install(s, self.rows), {'added': 0, 'kept': n, 'missing': []})

    def test_missing_city_is_reported(self):
        r = city_photos.install(FakeStore({}), self.rows[:1])
        self.assertEqual((r['added'], len(r['missing'])), (0, 1))

    def test_damaged_file_stops_everything(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'ankara-1.webp').write_bytes(b'bozuk')
            row = {'city': 'ankara', 'slot': 1, 'title': 'x', 'attribution': 'x', 'sha256': hashlib.sha256(b'baska').hexdigest()}
            (Path(d) / 'liste.json').write_text(json.dumps([row]))
            with self.assertRaises(ValueError):
                city_photos.load(Path(d))


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class PhotoPostgresTests(unittest.TestCase):
    def test_hourly_weather_stays_visible_between_runs(self):
        from aidexa_people.city import CityService
        from aidexa_people.db import Store
        store = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); service = CityService(store)
        for minutes, status in ((0, 'available'), (65, 'available'), (100, 'stale'), (155, 'unavailable')):
            with self.subTest(minutes=minutes):
                with store.tx() as c:
                    c.execute("INSERT INTO aidexa_people.city_weather_status(city_code,latitude,longitude,ok) SELECT code,latitude,longitude,true FROM aidexa_people.city WHERE code='sanliurfa' ON CONFLICT(city_code) DO UPDATE SET latitude=EXCLUDED.latitude,longitude=EXCLUDED.longitude,ok=EXCLUDED.ok,attempted_at=now()")
                    c.execute("INSERT INTO aidexa_people.city_weather(city_code,temperature,code,is_day,observed_at,latitude,longitude,fetched_at) SELECT code,12.5,0,true,now()-make_interval(mins=>%s),latitude,longitude,now()-make_interval(mins=>%s) FROM aidexa_people.city WHERE code='sanliurfa' ON CONFLICT(city_code) DO UPDATE SET temperature=EXCLUDED.temperature,code=EXCLUDED.code,is_day=EXCLUDED.is_day,observed_at=EXCLUDED.observed_at,latitude=EXCLUDED.latitude,longitude=EXCLUDED.longitude,fetched_at=EXCLUDED.fetched_at", (minutes, minutes))
                self.assertEqual(service.snapshot({'cityName': 'Şanlıurfa'})['weatherStatus'], status)

    def test_new_cities_and_install(self):
        from aidexa_people.city import CityService
        from aidexa_people.db import Store
        store = Store(os.environ['AIDEXA_PEOPLE_TEST_DSN']); rows = city_photos.load()
        first = city_photos.install(store, rows); again = city_photos.install(store, rows)
        self.assertEqual(first['missing'], [])
        self.assertEqual(first['added'] + first['kept'], len(rows))
        self.assertEqual(again, {'added': 0, 'kept': len(rows), 'missing': []})
        snap = CityService(store).snapshot({'cityName': 'Şanlıurfa'})
        self.assertTrue({'Şanlıurfa', 'Afyonkarahisar'} <= {c['name'] for c in snap['cities']})
        self.assertEqual(len(snap['images']), 3)
        self.assertEqual(CityService(store).image('sanliurfa', 1)[:4], b'RIFF')


class DeployTests(unittest.TestCase):
    D = ROOT / 'deploy/canli'

    def run_script(self, **env):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / 'docker'
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$*"\n'); fake.chmod(0o755)
            return subprocess.run(['sh', str(self.D / 'hava-durumu.sh')], env={'PATH': d + ':' + os.environ['PATH'], **env}, capture_output=True, text=True)

    def test_script_runs_worker_in_live_container(self):
        r = self.run_script(AIDEXA_PORTAL_KONTEYNER='portal', AIDEXA_WEATHER_AUTHORIZED='YES', AIDEXA_WEATHER_MODE='noncommercial')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), 'exec -e AIDEXA_WEATHER_AUTHORIZED -e AIDEXA_WEATHER_MODE portal timeout 230 python -m aidexa_people.weather_worker')

    def test_script_stops_without_authorization(self):
        r = self.run_script(AIDEXA_PORTAL_KONTEYNER='portal', AIDEXA_WEATHER_MODE='noncommercial')
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, '')

    def test_timer_is_hourly_and_has_no_secret(self):
        self.assertIn('OnUnitActiveSec=1h\n', (self.D / 'aidexa-hava-durumu.timer').read_text())
        for f in self.D.iterdir():
            self.assertIsNone(re.search(r'postgres(ql)?://|password=|\b\d{1,3}(\.\d{1,3}){3}\b', f.read_text()), f.name)


if __name__ == '__main__':
    unittest.main()
