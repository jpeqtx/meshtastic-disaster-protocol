from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.audit.service import AuditService
from app.features.ledger.service import LedgerService


class PhaseDPlus3AuditExportTests(unittest.TestCase):
    def test_device_and_snapshot_exports(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'audit2.db'
            ledger = LedgerService(path=db_path)
            audit = AuditService(ledger.db)
            audit.upsert_device(device_id='serial::COM6', transport_kind='serial', target='COM6', status='connected', snapshot={'x': 1}, mark_verified=True)
            audit.save_snapshot(snapshot_kind='actual', device_id='serial::COM6', payload={'mqtt': {'enabled': False}}, note='read')
            device_tsv = Path(td) / 'devices.tsv'
            snap_tsv = Path(td) / 'snaps.tsv'
            audit.export_devices_tsv(device_tsv)
            audit.export_snapshots_tsv(snap_tsv, device_id='serial::COM6')
            self.assertIn('serial::COM6', device_tsv.read_text(encoding='utf-8'))
            snap_text = snap_tsv.read_text(encoding='utf-8')
            self.assertIn('actual', snap_text)
            self.assertIn('serial::COM6', snap_text)


if __name__ == '__main__':
    unittest.main()
