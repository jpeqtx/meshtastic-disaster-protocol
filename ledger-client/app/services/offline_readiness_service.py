from __future__ import annotations

from pathlib import Path


class OfflineReadinessService:
    def __init__(self, *, db_path: Path, settings_path: Path, seed_dir: Path) -> None:
        self.db_path = Path(db_path)
        self.settings_path = Path(settings_path)
        self.seed_dir = Path(seed_dir)

    def check(self) -> dict:
        seeds = [
            'config_profiles.json',
            'default_canned_messages.json',
            'default_dictionary_set.json',
            'default_region_prefixes.json',
            'default_translation_templates.json',
            'drill_earthquake_001.json',
            'drill_flood_001.json',
            'channel_seed.json',
            'config_seed.json',
            'incident_seed.json',
            'map_package_seed.json',
            'message_seed.json',
            'node_seed.json',
        ]
        missing = [name for name in seeds if not (self.seed_dir / name).exists()]
        writable_dir = self.db_path.parent.exists() and self.db_path.parent.is_dir()
        return {
            'db_dir_ready': writable_dir,
            'settings_dir_ready': self.settings_path.parent.exists() and self.settings_path.parent.is_dir(),
            'seed_dir_ready': self.seed_dir.exists(),
            'missing_seeds': missing,
            'offline_ready': writable_dir and self.seed_dir.exists() and not missing,
        }
