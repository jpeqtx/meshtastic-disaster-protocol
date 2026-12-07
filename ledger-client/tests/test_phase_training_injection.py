from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.audit.service import AuditService
from app.features.ledger.service import LedgerService
from app.features.training.service import TrainingService
from app.services.seed_loader import SeedLoader


class TrainingInjectionTests(unittest.TestCase):
    def test_training_event_injection(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'train.db'
            ledger = LedgerService(path=db_path)
            SeedLoader(ledger.db).load_all()
            training = TrainingService(ledger.db)
            audit = AuditService(ledger.db)
            scenarios = training.list_scenarios()
            self.assertTrue(scenarios)
            training.load_scenario(scenarios[0]['scenario_id'])
            injected = training.inject_current_event(ledger, audit_service=audit)
            self.assertIsNotNone(injected)
            msgs = [m for m in ledger.list_messages(limit=20) if m.is_training]
            self.assertTrue(msgs)
            events = audit.list_events(limit=50, event_type='training_injected')
            self.assertTrue(events)


if __name__ == '__main__':
    unittest.main()
