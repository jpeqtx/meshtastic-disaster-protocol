from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import csv

try:
    from PySide6.QtCore import QObject, Signal
except Exception:
    class _DummySignal:
        def __init__(self, *args, **kwargs):
            self._callbacks = []
        def connect(self, callback):
            self._callbacks.append(callback)
        def emit(self, *args, **kwargs):
            for callback in list(self._callbacks):
                callback(*args, **kwargs)
    class QObject:
        def __init__(self, *args, **kwargs):
            super().__init__()
    def Signal(*args, **kwargs):
        return _DummySignal()

from app.backend.device_config_mapper import build_config_diff
from app.storage import DatabaseManager
from app.storage.audit_chain import insert_audit_event, rebuild_audit_chain, verify_audit_chain
from app.services.redaction import redact_json_text


class AuditService(QObject):
    changed = Signal()

    def __init__(self, db: DatabaseManager, actor_getter=None) -> None:
        super().__init__()
        self.db = db
        self.actor_getter = actor_getter

    @staticmethod
    def standard_profile() -> dict:
        return {
            'mqtt': {
                'enabled': False,
                'map_reporting_enabled': False,
                'json_enabled': False,
                'client_proxy_enabled': False,
            },
            'network': {},
            'lora': {
                'hop_limit': '3',
                'region': 'JP',
            },
            'channels': [],
        }

    def device_ref(self, *, kind: str | None, target: str | None) -> str:
        return f"{kind or 'unknown'}::{target or 'unknown'}"

    def upsert_device(self, *, device_id: str, transport_kind: str = '', target: str = '', owner_label: str = '',
                      firmware: str = '', model: str = '', status: str = '', snapshot: dict | None = None,
                      mark_verified: bool = False) -> None:
        now = datetime.now().isoformat(timespec='seconds')
        snapshot_json = json.dumps(snapshot or {}, ensure_ascii=False)
        with self.db.connect() as conn:
            existing = conn.execute('SELECT last_verified FROM device_ledger WHERE device_id = ?', (device_id,)).fetchone()
            last_verified = now if mark_verified else (existing['last_verified'] if existing else '')
            conn.execute(
                """
                INSERT INTO device_ledger (device_id, transport_kind, target, owner_label, firmware, model, status, last_seen, last_verified, last_snapshot_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(device_id) DO UPDATE SET
                    transport_kind = excluded.transport_kind,
                    target = excluded.target,
                    owner_label = CASE WHEN excluded.owner_label <> '' THEN excluded.owner_label ELSE device_ledger.owner_label END,
                    firmware = CASE WHEN excluded.firmware <> '' THEN excluded.firmware ELSE device_ledger.firmware END,
                    model = CASE WHEN excluded.model <> '' THEN excluded.model ELSE device_ledger.model END,
                    status = excluded.status,
                    last_seen = excluded.last_seen,
                    last_verified = ?,
                    last_snapshot_json = CASE WHEN excluded.last_snapshot_json <> '{}' THEN excluded.last_snapshot_json ELSE device_ledger.last_snapshot_json END
                """,
                (device_id, transport_kind, target, owner_label, firmware, model, status, now, last_verified, snapshot_json, last_verified),
            )
            conn.commit()
        self.changed.emit()

    def save_snapshot(self, *, snapshot_kind: str, device_id: str, payload: dict, note: str = '') -> None:
        with self.db.connect() as conn:
            conn.execute(
                'INSERT INTO config_snapshots (snapshot_kind, device_id, payload_json, note, created_at) VALUES (?, ?, ?, ?, ?)',
                (snapshot_kind, device_id, json.dumps(payload or {}, ensure_ascii=False), note, datetime.now().isoformat(timespec='seconds')),
            )
            conn.commit()
        self.changed.emit()

    def log_event(self, *, event_type: str, object_type: str, object_id: str, summary: str, payload: dict | None = None, actor: str | None = None) -> None:
        actor_value = actor or (self.actor_getter() if callable(self.actor_getter) else 'ui') or 'ui'
        with self.db.connect() as conn:
            insert_audit_event(
                conn,
                event_type=event_type,
                object_type=object_type,
                object_id=object_id,
                actor=actor_value,
                summary=summary,
                payload_json=json.dumps(payload or {}, ensure_ascii=False),
                created_at=datetime.now().isoformat(timespec='seconds'),
            )
            conn.commit()
        self.changed.emit()

    def latest_snapshot(self, *, snapshot_kind: str, device_id: str) -> dict | None:
        with self.db.connect() as conn:
            row = conn.execute(
                'SELECT payload_json FROM config_snapshots WHERE snapshot_kind = ? AND device_id = ? ORDER BY snapshot_id DESC LIMIT 1',
                (snapshot_kind, device_id),
            ).fetchone()
        return json.loads(row['payload_json']) if row else None

    def latest_review(self, *, device_id: str) -> str:
        intended = self.latest_snapshot(snapshot_kind='intended', device_id=device_id) or {}
        actual = self.latest_snapshot(snapshot_kind='actual', device_id=device_id) or {}
        standard = self.standard_profile()
        lines = ['[intended -> actual]']
        diff1 = build_config_diff(intended, actual)
        lines.extend(diff1 or ['差分なし'])
        lines.append('')
        lines.append('[standard -> actual]')
        diff2 = build_config_diff(standard, actual)
        lines.extend(diff2 or ['差分なし'])
        return '\n'.join(lines)

    def list_events(self, limit: int = 200, event_type: str = '', text: str = ''):
        clauses = []
        params: list[object] = []
        if event_type:
            clauses.append('event_type = ?')
            params.append(event_type)
        if text:
            clauses.append('(object_type LIKE ? OR object_id LIKE ? OR summary LIKE ? OR payload_json LIKE ?)')
            like = f'%{text}%'
            params.extend([like, like, like, like])
        sql = 'SELECT * FROM audit_events'
        if clauses:
            sql += ' WHERE ' + ' AND '.join(clauses)
        sql += ' ORDER BY created_at DESC, event_id DESC LIMIT ?'
        params.append(limit)
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute(sql, tuple(params)).fetchall()]

    def list_devices(self, limit: int = 100):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM device_ledger ORDER BY last_seen DESC LIMIT ?', (limit,)).fetchall()]

    def get_device(self, device_id: str) -> dict | None:
        with self.db.connect() as conn:
            row = conn.execute('SELECT * FROM device_ledger WHERE device_id = ?', (device_id,)).fetchone()
        return dict(row) if row else None

    def list_snapshots(self, device_id: str = '', limit: int = 100):
        sql = 'SELECT * FROM config_snapshots'
        params: list[object] = []
        if device_id:
            sql += ' WHERE device_id = ?'
            params.append(device_id)
        sql += ' ORDER BY created_at DESC, snapshot_id DESC LIMIT ?'
        params.append(limit)
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute(sql, tuple(params)).fetchall()]

    def export_events_tsv(self, path: Path, *, event_type: str = '', text: str = '', limit: int = 1000) -> Path:
        rows = self.list_events(limit=limit, event_type=event_type, text=text)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow(['created_at', 'event_type', 'object_type', 'object_id', 'summary', 'payload_json'])
            for row in rows:
                writer.writerow([row['created_at'], row['event_type'], row['object_type'], row['object_id'], row['summary'], redact_json_text(row['payload_json'])])
        return path

    def export_devices_tsv(self, path: Path, *, limit: int = 1000) -> Path:
        rows = self.list_devices(limit=limit)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow(['device_id', 'transport_kind', 'target', 'owner_label', 'firmware', 'model', 'status', 'last_seen', 'last_verified'])
            for row in rows:
                writer.writerow([row['device_id'], row['transport_kind'], row['target'], row['owner_label'], row['firmware'], row['model'], row['status'], row['last_seen'], row['last_verified']])
        return path

    def export_snapshots_tsv(self, path: Path, *, device_id: str = '', limit: int = 1000) -> Path:
        rows = self.list_snapshots(device_id=device_id, limit=limit)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow(['snapshot_id', 'snapshot_kind', 'device_id', 'note', 'created_at', 'payload_json'])
            for row in rows:
                writer.writerow([row['snapshot_id'], row['snapshot_kind'], row['device_id'], row['note'], row['created_at'], redact_json_text(row['payload_json'])])
        return path

    def verify_hash_chain(self) -> dict:
        with self.db.connect() as conn:
            return verify_audit_chain(conn)

    def rebuild_hash_chain(self) -> dict:
        with self.db.connect() as conn:
            result = rebuild_audit_chain(conn)
            conn.commit()
        self.changed.emit()
        return result

    def prune_old_records(self, *, days: int = 90) -> dict:
        cutoff = f'-{int(days)} days'
        with self.db.connect() as conn:
            before_events = conn.execute('SELECT COUNT(*) AS c FROM audit_events').fetchone()['c']
            before_exports = conn.execute('SELECT COUNT(*) AS c FROM export_history').fetchone()['c']
            before_duplicates = conn.execute('SELECT COUNT(*) AS c FROM duplicate_reports').fetchone()['c']
            conn.execute("DELETE FROM audit_events WHERE datetime(created_at) < datetime('now', ?)", (cutoff,))
            conn.execute("DELETE FROM export_history WHERE datetime(created_at) < datetime('now', ?)", (cutoff,))
            conn.execute("DELETE FROM duplicate_reports WHERE datetime(detected_at) < datetime('now', ?)", (cutoff,))
            conn.commit()
            after_events = conn.execute('SELECT COUNT(*) AS c FROM audit_events').fetchone()['c']
            after_exports = conn.execute('SELECT COUNT(*) AS c FROM export_history').fetchone()['c']
            after_duplicates = conn.execute('SELECT COUNT(*) AS c FROM duplicate_reports').fetchone()['c']
        result = {
            'events_removed': int(before_events - after_events),
            'exports_removed': int(before_exports - after_exports),
            'duplicates_removed': int(before_duplicates - after_duplicates),
        }
        if any(result.values()):
            self.changed.emit()
        return result
