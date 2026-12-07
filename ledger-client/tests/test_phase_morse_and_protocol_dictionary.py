from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.dictionaries.repository import DictionaryRepository
from app.services.morse_alert_service import MorseAlertService
from app.services.seed_loader import SeedLoader
from app.storage import DatabaseManager


class MorseAndProtocolDictionaryTest(unittest.TestCase):
    def test_alert_sequence_for_tags(self):
        svc = MorseAlertService()
        sos = svc.sequence_for_tag('SOS', repeat=2)
        emg = svc.sequence_for_tag('EMG', repeat=2)
        alr = svc.sequence_for_tag('ALR', repeat=2)
        self.assertEqual(sos[0][0], 'sweep_up')
        self.assertEqual(emg[0][0], 'straight')
        self.assertEqual(alr[0][0], 'sweep_down')
        self.assertEqual(sos.count(('gap_ms', 200)), 1)
        self.assertEqual(emg.count(('gap_ms', 200)), 1)
        self.assertEqual(alr.count(('gap_ms', 200)), 1)

    def test_alert_enable_switch(self):
        svc = MorseAlertService()
        svc.apply_alert_settings({'master_enabled': True, 'sos_enabled': False, 'emg_enabled': True, 'alr_enabled': True})
        self.assertFalse(svc.is_enabled_for('SOS'))
        self.assertTrue(svc.is_enabled_for('EMG'))

    def test_protocol_dictionary_seed_contains_key_codes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = DatabaseManager(path=Path(tmp_dir) / 'ledger.sqlite3')
            SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
            repo = DictionaryRepository(db)
            entries = repo.list_entries('all')
            pairs = {(row['entry_type'], row['code']) for row in entries}
            self.assertIn(('priority', 'SOS'), pairs)
            self.assertIn(('priority', 'EMG'), pairs)
            self.assertIn(('priority', 'ALR'), pairs)
            self.assertIn(('status', 'NEW'), pairs)
            self.assertIn(('action', 'REQ'), pairs)
            self.assertIn(('confidence', 'CFM'), pairs)
            self.assertIn(('category', 'Q'), pairs)
            self.assertIn(('code', 'COL'), pairs)
            self.assertIn(('code', 'RAD'), pairs)
            self.assertIn(('rfl', 'MISS'), pairs)
            self.assertIn(('code', 'POB'), pairs)


if __name__ == '__main__':
    unittest.main()
