"""Regression coverage for the declared-import CI check."""
import tempfile
import unittest
from pathlib import Path

from tools.check_declared_imports import IMPORT_TO_PACKAGE, check, main

ROOT = Path(__file__).resolve().parents[1]


class DeclaredImportCheck(unittest.TestCase):
    def test_repository_imports_are_declared_or_ignored(self):
        self.assertEqual(check(ROOT), [])

    def test_import_package_aliases_are_mapped(self):
        self.assertEqual(IMPORT_TO_PACKAGE["sklearn"], "scikit-learn")
        self.assertEqual(IMPORT_TO_PACKAGE["yaml"], "PyYAML")
        self.assertEqual(IMPORT_TO_PACKAGE["bs4"], "beautifulsoup4")
        self.assertEqual(IMPORT_TO_PACKAGE["PIL"], "Pillow")

    def test_missing_requirement_fails_and_names_the_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "requirements.txt").write_text("numpy==2.2.6\n", encoding="utf-8")
            (root / "tools" / "declared_imports_ignore.txt").write_text(
                "# test ignore list\n", encoding="utf-8"
            )
            (root / "app.py").write_text("import jsonschema\n", encoding="utf-8")
            errors = check(root)
            self.assertTrue(errors)
            self.assertIn("jsonschema", "\n".join(errors))
            self.assertEqual(main(["--root", str(root)]), 1)

    def test_alias_requirement_satisfies_import_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "requirements.txt").write_text(
                "scikit-learn==1.6.1\nPyYAML==6.0.2\nbeautifulsoup4==4.12.3\nPillow==11.0.0\n",
                encoding="utf-8",
            )
            (root / "tools" / "declared_imports_ignore.txt").write_text(
                "# test ignore list\n", encoding="utf-8"
            )
            (root / "app.py").write_text(
                "import sklearn\nimport yaml\nimport bs4\nfrom PIL import Image\n",
                encoding="utf-8",
            )
            self.assertEqual(check(root), [])
            self.assertEqual(main(["--root", str(root)]), 0)
