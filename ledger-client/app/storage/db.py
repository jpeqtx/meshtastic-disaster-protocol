from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .schema import SCHEMA_VERSION, get_schema_version, init_schema, migrate_schema, set_schema_version


class DatabaseManager:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (Path.home() / '.meshtastic_python_ui' / 'ledger.sqlite3')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.last_migration: dict | None = None
        previous_version = self._probe_schema_version()
        backup_path = self._backup_before_migration(previous_version)
        try:
            self._ensure_initialized()
        except Exception as exc:
            self._restore_after_failed_migration(backup_path)
            self.last_migration = {
                'from': previous_version,
                'to': previous_version,
                'failed': True,
                'restored_from_backup': bool(backup_path),
                'error': str(exc),
            }
            raise
        current_version = self.schema_version()
        if previous_version and previous_version < current_version:
            self.last_migration = {'from': previous_version, 'to': current_version}

    def _probe_schema_version(self) -> int:
        if not self.path.exists():
            return 0
        try:
            conn = sqlite3.connect(self.path)
            row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='app_meta'").fetchone()
            if not row:
                conn.close()
                return 0
            row = conn.execute("SELECT meta_value FROM app_meta WHERE meta_key='schema_version'").fetchone()
            conn.close()
            return int(row[0]) if row else 0
        except Exception:
            return 0

    def _backup_before_migration(self, previous_version: int) -> Path | None:
        if not self.path.exists() or previous_version <= 0:
            return None
        target_version = SCHEMA_VERSION
        if previous_version >= target_version:
            return None
        backup_dir = self.path.parent / 'migrations'
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = backup_dir / f'{self.path.stem}_pre_v{previous_version}_{datetime.now():%Y%m%d_%H%M%S}.sqlite3.bak'
        shutil.copy2(self.path, backup_path)
        return backup_path


    def _restore_after_failed_migration(self, backup_path: Path | None) -> None:
        if not backup_path or not backup_path.exists():
            return
        shutil.copy2(backup_path, self.path)

    def _ensure_initialized(self) -> None:
        with self.connect() as conn:
            init_schema(conn)
            current = get_schema_version(conn)
            if current <= 0:
                set_schema_version(conn, SCHEMA_VERSION)
            elif current < SCHEMA_VERSION:
                migrate_schema(conn, current)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


    def schema_version(self) -> int:
        with self.connect() as conn:
            return get_schema_version(conn)
