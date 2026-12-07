from __future__ import annotations

import json
from pathlib import Path


class RegionPrefixService:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def list_prefixes(self) -> list[dict]:
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding='utf-8'))
        rows = payload.get('region_prefixes', []) if isinstance(payload, dict) else payload
        result = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            code = str(row.get('code', '') or '').strip()
            label = str(row.get('label', '') or '').strip()
            if not code:
                continue
            result.append({'code': code, 'label': label})
        return result
