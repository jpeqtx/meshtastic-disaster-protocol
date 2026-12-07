from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager


class SeedLoaderMergeTest(unittest.TestCase):
    def test_load_all_updates_existing_templates_and_entries(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            seed_dir = Path('seeds').resolve()
            loader = SeedLoader(db, seed_dir=seed_dir)
            loader.load_all()
            with db.connect() as conn:
                conn.execute("UPDATE dictionary_entries SET label = '旧SOS' WHERE entry_type = 'priority' AND code = 'SOS'")
                conn.execute("UPDATE translation_templates SET body_template = 'old-template' WHERE template_type = 'plain' AND audience = 'internal' AND title = '内部平文化'")
                conn.commit()
            loader.load_all()
            with db.connect() as conn:
                row1 = conn.execute("SELECT label FROM dictionary_entries WHERE entry_type = 'priority' AND code = 'SOS'").fetchone()
                row2 = conn.execute("SELECT body_template FROM translation_templates WHERE template_type = 'plain' AND audience = 'internal' AND title = '内部平文化'").fetchone()
            self.assertEqual(row1['label'], '命の危機・最優先')
            self.assertNotEqual(row2['body_template'], 'old-template')


if __name__ == '__main__':
    unittest.main()
