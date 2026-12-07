from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager
from app.features.training.repository import DrillRepository


class TrainingScenarioCountTest(unittest.TestCase):
    def test_many_training_scenarios_seeded(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            repo = DrillRepository(db)
            scenarios = repo.list_scenarios()
            self.assertGreaterEqual(len(scenarios), 14)

if __name__ == '__main__':
    unittest.main()
