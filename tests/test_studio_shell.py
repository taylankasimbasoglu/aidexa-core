"""EXA-99: stüdyo V10 kabuk varlıkları ve menü betiği."""
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class StudioShellAssets(unittest.TestCase):
    def test_routes_are_registered(self):
        src = (ROOT / 'portal' / 'portal_backend.py').read_text(encoding='utf-8')
        self.assertIn("app.add_url_rule('/portal-v127/studio-shell.js'", src)
        self.assertIn("app.add_url_rule('/portal-v127/aidx-icons.js'", src)

    def test_dockerfile_ships_the_script(self):
        df = (ROOT / 'portal' / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('portal/studio-shell.js', df)

    def test_icon_source_exists_in_one_place(self):
        candidates = [ROOT / 'aidexa_people' / 'static', ROOT / 'portal' / '..' / 'aidexa_people' / 'static']
        self.assertTrue(any((d / 'aidx-icons.js').exists() for d in candidates))

    def test_menu_links_use_studio_paths(self):
        js = (ROOT / 'portal' / 'studio-shell.js').read_text(encoding='utf-8')
        for href in ('/proje-studyosu/projeler', '/proje-studyosu/oneriler', '/proje-studyosu/sablonlar'):
            self.assertIn(href, js)
        self.assertNotIn('?gorunum=', js)

    def test_script_is_valid_javascript(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node yok')
        subprocess.run([node, '--check', str(ROOT / 'portal' / 'studio-shell.js')], check=True)


if __name__ == '__main__':
    unittest.main()
