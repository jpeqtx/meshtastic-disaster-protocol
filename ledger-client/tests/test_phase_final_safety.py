from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.short_report.validator import validate_short_report
from app.services.seed_loader import SeedLoader
from app.services.translation_service import TranslationService
from app.storage import DatabaseManager


class FinalSafetyTest(unittest.TestCase):
    def test_duplicate_incident_seq_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            ledger = LedgerService(path=Path(tmp_dir) / "ledger.sqlite3")
            raw = "[[SOS]] MAI-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 0905J"
            ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
            with self.assertRaises(ValueError):
                ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')

    def test_validator_warns_on_suspicious_status_action_and_pii(self):
        raw = "[[SIT]] MAI-Q-20260407-0900 S01 CLO REQ: COL mail@test.example 09012345678 C3 0905J"
        result = validate_short_report(raw)
        self.assertTrue(result.is_valid)
        self.assertTrue(any('CLO と REQ' in w for w in result.warnings))
        self.assertTrue(any('個人情報' in w for w in result.warnings))

    def test_external_redaction_masks_contact_like_strings(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            svc = TranslationService(db)
            raw = "[[ADM]] MAI-Q-20260407-0900 S01 NEW RPT: CONTACT 09012345678 test@example.com C3 0905J"
            text = svc.compose_external(raw, '自治体')
            self.assertIn('[REDACTED]', text)


if __name__ == '__main__':
    unittest.main()
