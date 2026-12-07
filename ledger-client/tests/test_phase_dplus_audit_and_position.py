from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.audit.service import AuditService
from app.features.ledger.position_policy import project_position
from app.features.ledger.service import LedgerService


class PhaseDPlusAuditAndPositionTests(unittest.TestCase):
    def test_project_position(self):
        self.assertIsNone(project_position(35.68, 139.76, 'hidden'))
        coarse = project_position(35.67891, 139.76543, 'coarse')
        self.assertEqual(coarse['display_policy'], 'coarse')
        self.assertEqual(coarse['latitude'], round(35.67891, 2))
        area = project_position(35.67891, 139.76543, 'area-only')
        self.assertEqual(area['render_policy'], 'area')
        self.assertEqual(area['latitude'], round(35.67891, 1))

    def test_audit_filter_and_export(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'audit.db'
            ledger = LedgerService(path=db_path)
            audit = AuditService(ledger.db)
            audit.log_event(event_type='rfl_saved', object_type='rfl', object_id='INC-1', summary='saved rfl', payload={'x': 1})
            audit.log_event(event_type='message_saved', object_type='message', object_id='INC-2', summary='saved message', payload={'x': 2})
            rows = audit.list_events(limit=50, event_type='rfl_saved')
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['object_id'], 'INC-1')
            out = Path(td) / 'audit.tsv'
            audit.export_events_tsv(out, event_type='rfl_saved')
            data = out.read_text(encoding='utf-8')
            self.assertIn('rfl_saved', data)
            self.assertNotIn('message_saved', data)


if __name__ == '__main__':
    unittest.main()
