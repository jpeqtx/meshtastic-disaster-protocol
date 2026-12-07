from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.ledger.service import LedgerService
from app.features.training.service import TrainingService
from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager


class TrainingEvaluationTest(unittest.TestCase):
    def test_expected_outcomes_evaluation_returns_ok_lines(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            ledger = LedgerService(path=Path(tmp_dir) / 'ledger.sqlite3')
            training = TrainingService(db)
            training.load_scenario('drill-earthquake-001')
            training.inject_all_events(ledger)
            results = training.evaluate_expected_outcomes(ledger)
            text = '\n'.join(results)
            self.assertIn('[OK] 案件ID維持', text)
            self.assertIn('[OK] SEQ順維持', text)
            self.assertIn('[OK] 外部橋渡し文を生成', text)


if __name__ == '__main__':
    unittest.main()
