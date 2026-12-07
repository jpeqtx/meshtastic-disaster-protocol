from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.rfl.service import RflService


class LedgerRflFilterTests(unittest.TestCase):
    def test_rfl_filter_and_export(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'rfl.db'
            ledger = LedgerService(path=db_path)
            rfl = RflService(ledger.db)
            rfl.upsert_record(incident_id='RFL-1', attribute_summary='M70 / WHEEL', last_seen_location='SEC-B', last_seen_time='1410J', movement_direction='N', urgency='HIGH', confidence='C3')
            rfl.upsert_record(incident_id='RFL-2', attribute_summary='F20', last_seen_location='SEC-C', last_seen_time='1420J', movement_direction='S', urgency='LOW', confidence='B2')
            rows = rfl.list_records(text='SEC-B', urgency='HIGH', confidence='C3')
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['incident_id'], 'RFL-1')
            out = Path(td) / 'rfl.tsv'
            rfl.export_records_tsv(out, text='SEC-B')
            data = out.read_text(encoding='utf-8')
            self.assertIn('RFL-1', data)
            self.assertNotIn('RFL-2', data)


if __name__ == '__main__':
    unittest.main()
