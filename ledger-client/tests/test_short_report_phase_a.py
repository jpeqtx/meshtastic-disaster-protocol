from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.short_report.builder import build_raw_short_report
from app.features.short_report.incident_id_service import build_incident_id
from app.features.short_report.parser import parse_short_report
from app.features.short_report.validator import validate_short_report


class ShortReportPhaseATest(unittest.TestCase):
    def test_build_incident_id(self):
        text = build_incident_id('mai', 'q')
        self.assertTrue(text.startswith('MAI-Q-'))

    def test_parse_and_validate_short_report(self):
        raw = build_raw_short_report(priority='SOS', incident_id='MAI-Q-20260407-0900', seq='S01', status='NEW', action='REQ', body='COL TRP 2PAX 1RED 1YLW', confidence='B2', report_time='0905J')
        parsed = parse_short_report(raw)
        self.assertIsNotNone(parsed)
        result = validate_short_report(raw)
        self.assertTrue(result.is_valid)

    def test_ledger_service_persists_message(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            service = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            raw = build_raw_short_report(priority='SIT', incident_id='KOB-F-20260407-1010', seq='S01', status='NEW', action='RPT', body='ROD BLK BY FLD', confidence='C3', report_time='1015J')
            service.save_short_report(raw_text=raw, channel=1, destination='^all', source_mode='expert')
            incidents = service.list_incidents()
            messages = service.list_messages()
            self.assertEqual(len(incidents), 1)
            self.assertEqual(len(messages), 1)
            self.assertEqual(incidents[0].incident_id, 'KOB-F-20260407-1010')


if __name__ == '__main__':
    unittest.main()
