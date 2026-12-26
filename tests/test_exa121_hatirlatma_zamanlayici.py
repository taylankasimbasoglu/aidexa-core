"""EXA-121: hatırlatma ve zamanlı rapor zamanlayıcısının canlı kurulum dosyaları."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'deploy/canli'


class DosyaTesti(unittest.TestCase):
    def calistir(self, **env):
        with tempfile.TemporaryDirectory() as d:
            sahte = Path(d) / 'docker'
            sahte.write_text('#!/bin/sh\nprintf "%s\\n" "$*"\n')
            sahte.chmod(0o755)
            return subprocess.run(['sh', str(D / 'hatirlatma.sh')], env={'PATH': d + ':' + os.environ['PATH'], **env}, capture_output=True, text=True)

    def test_isci_canli_konteynerde_calisir(self):
        r = self.calistir(AIDEXA_PORTAL_KONTEYNER='portal', AIDEXA_CALENDAR_WORKER_ENABLED='YES')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), 'exec -e AIDEXA_CALENDAR_WORKER_ENABLED portal timeout 230 python -m aidexa_people.calendar_worker')

    def test_izin_ya_da_konteyner_adi_yoksa_calismaz(self):
        for env in ({'AIDEXA_PORTAL_KONTEYNER': 'portal'}, {'AIDEXA_CALENDAR_WORKER_ENABLED': 'YES'}):
            r = self.calistir(**env)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(r.stdout, '')

    def test_saat_basi_calisir_ve_dogru_betigi_cagirir(self):
        self.assertIn('OnCalendar=hourly\n', (D / 'aidexa-hatirlatma.timer').read_text())
        s = (D / 'aidexa-hatirlatma.service').read_text()
        self.assertIn('ExecStart=/opt/aidexa/canli/hatirlatma.sh\n', s)
        self.assertIn('EnvironmentFile=/etc/aidexa/hatirlatma.env\n', s)


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES' and os.getenv('AIDEXA_PEOPLE_TEST_DSN'), 'Yalnız test veritabanı')
class GercekVeritabani(unittest.TestCase):
    def test_uygulama_rolu_ile_hatasiz_calisir_ve_yinelenmez(self):
        """Komut canlıdaki gibi ayrı süreçte çalışır; ikinci çalışmada yeni bildirim çıkmaz."""
        from aidexa_people.db import Store
        dsn = os.environ['AIDEXA_PEOPLE_TEST_DSN']

        def say():
            with Store(dsn).tx() as c:
                return c.execute('SELECT count(*) n FROM aidexa_people.calendar_notification').fetchone()['n']
        sayi = []
        for _ in range(2):
            r = subprocess.run([sys.executable, '-m', 'aidexa_people.calendar_worker'], cwd=ROOT, capture_output=True, text=True,
                               env={**os.environ, 'AIDEXA_PEOPLE_DSN': dsn, 'AIDEXA_CALENDAR_WORKER_ENABLED': 'YES'})
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            sayi.append(say())
        self.assertEqual(sayi[0], sayi[1])


if __name__ == '__main__':
    unittest.main()
