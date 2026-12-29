"""Synthetic backup, restore and dashboard tests; never touch existing history."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from history_tools import backup, dashboard, read_history


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.db"
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("CREATE TABLE measurements(id INTEGER PRIMARY KEY, timestamp TEXT, "
                       "hostname TEXT, metric TEXT, value REAL, unit TEXT)")
            db.execute("INSERT INTO measurements VALUES(1, 'sample', '<script>alert(1)</script>', 'cpu', 20, '%')")

    def test_backup_restore_and_original(self):
        saved = self.root / "backup.db"
        restored = self.root / "restored.db"
        self.assertEqual(backup(self.source, saved), 1)
        self.assertEqual(backup(saved, restored), 1)
        self.assertEqual(read_history(restored), read_history(self.source))

    def test_existing_destination_untouched(self):
        saved = self.root / "backup.db"
        saved.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            backup(self.source, saved)
        self.assertEqual(saved.read_bytes(), b"existing")

    def test_missing_and_wrong_schema_rejected(self):
        target = self.root / "backup.db"
        missing = self.root / "missing.db"
        with self.assertRaises(FileNotFoundError):
            backup(missing, target)
        self.assertFalse(missing.exists())
        self.assertFalse(target.exists())
        wrong = self.root / "wrong.db"
        with closing(sqlite3.connect(wrong)) as db:
            db.execute("CREATE TABLE anything(id INTEGER)")
        with self.assertRaises(ValueError):
            backup(wrong, target)
        self.assertFalse(target.exists())

    def test_dashboard_escapes_history_and_marks_missing_data(self):
        target = self.root / "report.html"
        dashboard(target, self.source)
        html = target.read_text(encoding="utf-8")
        self.assertIn("LOCAL HISTORY", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("No valid readings", html)
        with self.assertRaises(FileExistsError):
            dashboard(target, self.source)

    def test_demo_label(self):
        target = self.root / "demo.html"
        dashboard(target)
        self.assertIn("SYNTHETIC DEMO", target.read_text(encoding="utf-8"))
