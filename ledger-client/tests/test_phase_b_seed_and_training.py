from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager
from app.features.dictionaries.repository import DictionaryRepository
from app.features.training.repository import DrillRepository


class PhaseBSeedAndTrainingTest(unittest.TestCase):
    def test_seed_loader_populates_tables(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            seed_dir = Path('seeds').resolve()
            SeedLoader(db, seed_dir=seed_dir).load_all()
            repo = DictionaryRepository(db)
            self.assertGreater(len(repo.list_entries('all')), 0)
            self.assertGreater(len(repo.list_templates()), 0)
            self.assertGreater(len(repo.list_canned_messages()), 0)

    def test_drill_repository_reads_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            seed_dir = Path('seeds').resolve()
            SeedLoader(db, seed_dir=seed_dir).load_all()
            repo = DrillRepository(db)
            scenarios = repo.list_scenarios()
            self.assertGreaterEqual(len(scenarios), 2)
            scenario = repo.get_scenario('drill-earthquake-001')
            self.assertIsNotNone(scenario)
            self.assertGreater(len(repo.decode_timeline(scenario)), 0)


if __name__ == '__main__':
    unittest.main()
