from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.rfl.service import RflService
from app.storage import DatabaseManager


class PhaseDRflTest(unittest.TestCase):
    def test_rfl_record_and_inquiry(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            service = RflService(db)
            service.upsert_record(
                incident_id='RFL-MAI-20260329-001',
                attribute_summary='M70 / WHEEL',
                last_seen_location='SEC-B',
                last_seen_time='1410J',
                movement_direction='N',
                urgency='HIGH',
                confidence='C3',
                private_name='TARO YAMADA',
                private_notes='hospital inquiry pending',
            )
            service.log_inquiry(
                incident_id='RFL-MAI-20260329-001',
                contact_target='避難所A',
                contact_time='1505J',
                contact_person='担当者',
                response_summary='該当なし',
            )
            records = service.list_records()
            inquiries = service.list_inquiries('RFL-MAI-20260329-001')
            self.assertEqual(len(records), 1)
            self.assertEqual(len(inquiries), 1)
            self.assertIn('LAST SEC-B', records[0]['public_summary'])
            self.assertEqual(records[0]['private_name'], 'TARO YAMADA')


if __name__ == '__main__':
    unittest.main()
