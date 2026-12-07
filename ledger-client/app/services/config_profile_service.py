from __future__ import annotations

import json
from pathlib import Path


class ConfigProfileService:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def list_profiles(self) -> list[dict]:
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding='utf-8'))
        rows = payload.get('profiles', []) if isinstance(payload, dict) else payload
        result = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            result.append({
                'profile_id': str(row.get('profile_id', '') or ''),
                'label': str(row.get('label', '') or row.get('profile_id', '') or ''),
                'operator_mode': str(row.get('operator_mode', '運用') or '運用'),
                'alert_visual_enabled': bool(row.get('alert_visual_enabled', True)),
                'font_scale': str(row.get('font_scale', '100%') or '100%'),
                'high_contrast_enabled': bool(row.get('high_contrast_enabled', False)),
            })
        return result

    def get_profile(self, profile_id: str) -> dict | None:
        for row in self.list_profiles():
            if row.get('profile_id') == profile_id:
                return row
        return None
