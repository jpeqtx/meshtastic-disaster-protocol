from __future__ import annotations

import json
from pathlib import Path


class MapPackageService:
    def __init__(self, seed_path: Path) -> None:
        self.seed_path = Path(seed_path)

    def list_packages(self) -> list[dict]:
        if not self.seed_path.exists():
            return []
        payload = json.loads(self.seed_path.read_text(encoding='utf-8'))
        rows = payload.get('map_packages', []) if isinstance(payload, dict) else payload
        result = []
        for item in rows or []:
            if not isinstance(item, dict):
                continue
            result.append({
                'package_id': str(item.get('package_id', '') or ''),
                'label': str(item.get('label', '') or ''),
                'description': str(item.get('description', '') or ''),
                'tile_url': str(item.get('tile_url', '') or ''),
                'attribution': str(item.get('attribution', '') or ''),
                'max_zoom': int(item.get('max_zoom', 19) or 19),
            })
        return result

    def get_package(self, package_id: str) -> dict | None:
        for item in self.list_packages():
            if item.get('package_id') == package_id:
                return item
        return None

    def default_package_id(self) -> str:
        packages = self.list_packages()
        return str(packages[0].get('package_id', '')) if packages else ''
