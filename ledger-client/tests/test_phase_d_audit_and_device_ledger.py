from __future__ import annotations

import unittest
from pathlib import Path
import tempfile

from app.features.audit.service import AuditService
from app.storage import DatabaseManager


class PhaseDAuditDeviceLedgerTest(unittest.TestCase):
    def test_snapshots_and_device_ledger(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            audit = AuditService(db)
            device_id = audit.device_ref(kind='serial', target='COM6')
            intended = {'lora': {'hop_limit': '4'}, 'mqtt': {'enabled': True}, 'network': {}, 'channels': []}
            actual = {'lora': {'hop_limit': '3', 'region': 'JP'}, 'mqtt': {'enabled': False, 'map_reporting_enabled': False, 'json_enabled': False, 'client_proxy_enabled': False}, 'network': {}, 'channels': []}
            audit.save_snapshot(snapshot_kind='intended', device_id=device_id, payload=intended, note='ui-save')
            audit.save_snapshot(snapshot_kind='actual', device_id=device_id, payload=actual, note='device-read')
            audit.upsert_device(device_id=device_id, transport_kind='serial', target='COM6', status='verified', snapshot=actual, mark_verified=True)
            review = audit.latest_review(device_id=device_id)
            devices = audit.list_devices()
            self.assertIn('intended -> actual', review)
            self.assertEqual(len(devices), 1)
            self.assertEqual(devices[0]['device_id'], device_id)


if __name__ == '__main__':
    unittest.main()
