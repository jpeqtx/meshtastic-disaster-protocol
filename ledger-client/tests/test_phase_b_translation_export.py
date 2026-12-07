from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.export_service import ExportService
from app.services.seed_loader import SeedLoader
from app.services.translation_service import TranslationService
from app.storage import DatabaseManager


class PhaseBTranslationExportTest(unittest.TestCase):
    def test_translation_and_export_history(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            translation = TranslationService(db)
            export_service = ExportService(db, translation)
            raw = '[[SOS]] MAI-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 0905J'
            external = translation.compose_external(raw, '消防')
            self.assertIn('MAI-Q-20260407-0900', external)
            out_path = Path(tmp_dir) / 'external.txt'
            export_service.export_text(incident_id='MAI-Q-20260407-0900', mode='external', raw_text=raw, audience='消防', path=out_path)
            self.assertTrue(out_path.exists())
            history = export_service.list_history()
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]['mode'], 'external')


if __name__ == '__main__':
    unittest.main()
