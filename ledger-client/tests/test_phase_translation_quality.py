from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.seed_loader import SeedLoader
from app.services.translation_service import TranslationService
from app.storage import DatabaseManager


class TranslationQualityTest(unittest.TestCase):
    def test_compose_plain_and_external_are_more_humanized(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            svc = TranslationService(db)
            raw = '[[SOS]] MAI-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 0905J'
            plain = svc.compose_plain(raw)
            external = svc.compose_external(raw, '消防')
            self.assertIn('命の危機・最優先', plain)
            self.assertIn('地震', plain)
            self.assertIn('倒壊', plain)
            self.assertIn('閉じ込め', plain)
            self.assertIn('2名', plain)
            self.assertIn('重症1名', plain)
            self.assertIn('中等症1名', plain)
            self.assertIn('消防要点', external)
            self.assertIn('救助対応', external)
            self.assertIn('医療対応', external)


if __name__ == '__main__':
    unittest.main()
