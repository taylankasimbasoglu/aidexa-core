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


class SharedDirectoryPermissionTests(unittest.TestCase):
    """EXA-64 sunucu bulgusu: /app/shared klasorleri 644 ile olusursa x biti olmaz ve tema dogrulamasi 503 verir.
    Klasor 755, dosyalar 644 olmali."""

    def setUp(self):
        self.lines = (ROOT / "portal" / "Dockerfile").read_text(encoding="utf-8").splitlines()

    def test_shared_directory_is_created_with_755_before_copy(self):
        mkdir = [i for i, l in enumerate(self.lines) if l.startswith("RUN") and "install -d -m 755 /app/shared/design-system" in l]
        self.assertEqual(len(mkdir), 1, "RUN install -d -m 755 /app/shared/design-system satiri yok")
        copy = [i for i, l in enumerate(self.lines) if l.startswith("COPY") and "/app/shared/design-system/" in l]
        self.assertEqual(len(copy), 1)
        self.assertLess(mkdir[0], copy[0], "klasor, dosyalar kopyalanmadan once acilmali")

    def test_shared_files_are_644_not_directories(self):
        copy = [l for l in self.lines if l.startswith("COPY") and "/app/shared/design-system/" in l][0]
        self.assertIn("--chmod=644", copy)
        self.assertNotIn("--chmod=755", copy)
        self.assertIn("shared/design-system/theme-color-validator.mjs", copy)
        self.assertIn("shared/design-system/factory-tokens.json", copy)

    def test_every_design_system_file_read_by_theme_is_copied(self):
        """EXA-64 canli hata (21.12.2026): surface-rules.json imaja kopyalanmadigi icin /admin/theme 503 verdi."""
        import re
        src = (ROOT / 'aidexa_people' / 'theme_validation.py').read_text(encoding='utf-8')
        names = set(re.findall(r"DS_DIR\s*/\s*'([^']+)'", src))
        self.assertIn('surface-rules.json', names)
        copy = ' '.join(l for l in self.lines if l.startswith('COPY') and '/app/shared/design-system/' in l)
        for name in sorted(names):
            self.assertIn('shared/design-system/' + name, copy, name + ' portal imajina kopyalanmiyor')


if __name__ == "__main__":
    unittest.main()
