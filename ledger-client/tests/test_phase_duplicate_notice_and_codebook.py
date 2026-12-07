from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.short_report.constants import PRIORITY_CODES
from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager


class DuplicateNoticeAndCodebookTest(unittest.TestCase):
    def test_duplicate_notice_builder(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            ledger = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            notice = ledger.build_duplicate_notice('FUK-P-20260407-1800', 'FUK-P-20260407-1800-A', report_time='1812J')
            self.assertIn('[[ADM]]', notice)
            self.assertIn('DUP ID FUK-P-20260407-1800', notice)
            self.assertIn('USE CANONICAL FUK-P-20260407-1800-A', notice)

    def test_duplicate_report_persisted_on_rx_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            ledger = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            raw = '[[SOS]] MAI-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 0905J'
            ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
            ledger.record_incoming_text({'text': raw, 'channel': 0, 'from_id': 'NODE-2', 'to_id': '^all'})
            reports = ledger.list_duplicate_reports()
            self.assertEqual(len(reports), 1)
            self.assertEqual(reports[0]['original_incident_id'], 'MAI-Q-20260407-0900')
            self.assertEqual(reports[0]['source_node'], 'NODE-2')

    def test_duplicate_codes_seeded_without_breaking_priority_codes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            with db.connect() as conn:
                codes = {(r['entry_type'], r['code']) for r in conn.execute('SELECT entry_type, code FROM dictionary_entries').fetchall()}
            self.assertIn(('code', 'DUP'), codes)
            self.assertIn(('code', 'CANONICAL'), codes)
            self.assertIn('ALR', PRIORITY_CODES)

if __name__ == '__main__':
    unittest.main()
