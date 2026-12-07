from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.services.settings_service import SettingsService


class SettingsServiceTests(unittest.TestCase):
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'settings.json'
            svc = SettingsService(path)
            svc.save({'ui': {'current_tab': 2}})
            loaded = svc.load()
            self.assertEqual(loaded['ui']['current_tab'], 2)
