from __future__ import annotations

from pathlib import Path
import sqlite3


class DatabaseMaintenanceService:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    def check(self) -> dict:
        if not self.db_path.exists():
            return {
                'exists': False,
                'integrity_ok': False,
                'file_size_bytes': 0,
                'counts': {},
            }
        counts = {}
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            integrity = conn.execute('PRAGMA integrity_check').fetchone()
            integrity_ok = bool(integrity and str(integrity[0]).lower() == 'ok')
            for table in ['incidents', 'messages', 'audit_events', 'export_history', 'duplicate_reports', 'rfl_records', 'rfl_inquiry_logs']:
                try:
                    counts[table] = int(conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0])
                except Exception:
                    counts[table] = -1
        return {
            'exists': True,
            'integrity_ok': integrity_ok,
            'file_size_bytes': int(self.db_path.stat().st_size),
            'counts': counts,
        }

    def optimize(self) -> dict:
        if not self.db_path.exists():
            return {'optimized': False, 'exists': False, 'file_size_bytes': 0}
        before = int(self.db_path.stat().st_size)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('VACUUM')
        after = int(self.db_path.stat().st_size)
        return {'optimized': True, 'exists': True, 'before_bytes': before, 'after_bytes': after}
