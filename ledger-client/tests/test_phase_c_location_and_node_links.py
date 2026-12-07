from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.short_report.builder import build_raw_short_report


class PhaseCLocationAndNodeLinksTest(unittest.TestCase):
    def test_incident_location_and_node_links(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            service = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            raw = build_raw_short_report(priority='SIT', incident_id='SEN-Q-20260407-0900', seq='S01', status='NEW', action='RPT', body='ROD BLK BRIDGE NO', confidence='C3', report_time='0907J')
            service.save_short_report(raw_text=raw, channel=1, destination='^all', source_mode='rx-parse', node='!abcd1234', direction='inbound', latitude=38.2682, longitude=140.8694, position_policy='exact')
            incidents = service.list_incidents_with_location()
            self.assertEqual(len(incidents), 1)
            self.assertEqual(incidents[0].position_policy, 'exact')
            linked_incidents = service.list_incidents_for_node('!abcd1234')
            linked_messages = service.list_messages_for_node('!abcd1234')
            self.assertEqual(len(linked_incidents), 1)
            self.assertEqual(len(linked_messages), 1)


if __name__ == '__main__':
    unittest.main()
