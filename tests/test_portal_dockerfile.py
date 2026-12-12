"""Portal imaji: portal/ altindaki her Python modulu Dockerfile ile imaja kopyalanmali.

PR 5 sonrasi portal/mfa_policy.py imaja kopyalanmadigi icin uygulama acilista
'No module named mfa_policy' hatasiyla durdu. Bu test ayni hatanin tekrarini onler.
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class DockerfileCopyTests(unittest.TestCase):
    def test_every_portal_module_is_copied(self):
        dockerfile = (ROOT / "portal" / "Dockerfile").read_text(encoding="utf-8")
        missing = [p.name for p in sorted((ROOT / "portal").glob("*.py"))
                   if not p.name.startswith("test_") and f"portal/{p.name}" not in dockerfile]
        self.assertEqual(missing, [], "Dockerfile COPY satirinda eksik modul: " + ", ".join(missing))


if __name__ == "__main__":
    unittest.main()
