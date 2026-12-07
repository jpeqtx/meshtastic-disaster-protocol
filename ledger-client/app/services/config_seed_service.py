from __future__ import annotations

import json
from pathlib import Path


class ConfigSeedService:
    def __init__(self, *, config_path: Path, channel_path: Path) -> None:
        self.config_path = Path(config_path)
        self.channel_path = Path(channel_path)

    def load(self) -> dict:
        config = {}
        channels = []
        if self.config_path.exists():
            config = json.loads(self.config_path.read_text(encoding='utf-8'))
        if self.channel_path.exists():
            payload = json.loads(self.channel_path.read_text(encoding='utf-8'))
            channels = payload.get('channels', []) if isinstance(payload, dict) else payload
        if isinstance(config, dict):
            config = dict(config)
        else:
            config = {}
        config['channels'] = [dict(item) for item in channels if isinstance(item, dict)]
        return config
