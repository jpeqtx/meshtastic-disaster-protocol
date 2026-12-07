from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.training.service import TrainingService
from app.services.seed_loader import SeedLoader
from app.services.morse_alert_service import MorseAlertService
from app.storage import DatabaseManager


class TrainingMorseAlertTest(unittest.TestCase):
    def test_training_injected_signal_fires_for_sos(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            ledger = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            training = TrainingService(db)
            seen = []
            training.event_injected.connect(lambda event: seen.append(dict(event)))
            training.load_scenario('drill-earthquake-001')
            training.inject_current_event(ledger)
            self.assertEqual(len(seen), 1)
            self.assertTrue(str(seen[0].get('raw_text', '')).startswith('[[SOS]]'))

    def test_morse_sequence_exists_for_sos(self):
        svc = MorseAlertService()
        seq = svc.sequence_for_tag('SOS', repeat=2)
        self.assertGreater(len(seq), 0)


if __name__ == '__main__':
    unittest.main()
