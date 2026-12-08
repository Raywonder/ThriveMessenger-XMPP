from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


MIGRATION = Path(__file__).resolve().parents[1] / "srv" / "migrate_accounts.py"


class MigrationPreviewTests(unittest.TestCase):
    def test_preview_does_not_create_or_modify_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, destination = root / "source.db", root / "destination.db"
            with sqlite3.connect(source) as database:
                database.executescript("""
                    CREATE TABLE users (username, password, email, is_verified, banned_until, ban_reason);
                    CREATE TABLE contacts (owner, contact, blocked);
                    CREATE TABLE file_bans (username, file_type, until_date, reason);
                    INSERT INTO users VALUES ('example', 'fixture-only', '', 1, NULL, NULL);
                """)
            command = [
                sys.executable, str(MIGRATION), "--dry-run", "--old-db", str(source),
                "--prosody-db", str(destination), "--prosody-data", str(root / "prosody"),
                "--backup-dir", str(root / "backup"), "--admins-file", str(root / "admins.txt"),
                "--domain", "example.invalid",
            ]
            run = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("Would create user: example", run.stdout)
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["source.db"])
            with sqlite3.connect(destination) as database:
                database.execute("CREATE TABLE existing (id INTEGER)")
            original = destination.read_bytes()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(destination.read_bytes(), original)
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["destination.db", "source.db"])
