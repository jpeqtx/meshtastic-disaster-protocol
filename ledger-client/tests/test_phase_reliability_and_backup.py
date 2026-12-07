from __future__ import annotations

import json
import sqlite3
import zipfile
from pathlib import Path

from app.features.audit.service import AuditService
from app.services.backup_service import BackupService
from app.services.draft_service import DraftService
from app.storage.db import DatabaseManager


def test_backup_service_roundtrip(tmp_path: Path):
    db_path = tmp_path / 'ledger.sqlite3'
    settings_path = tmp_path / 'settings.json'
    db = DatabaseManager(path=db_path)
    with db.connect() as conn:
        conn.execute("INSERT INTO audit_events (event_type, object_type, object_id, actor, summary, payload_json, created_at) VALUES ('t','o','i','u','s','{}', datetime('now'))")
        conn.commit()
    settings_path.write_text(json.dumps({'ui': {'x': 1}}, ensure_ascii=False), encoding='utf-8')
    archive = tmp_path / 'backup.zip'
    svc = BackupService(db_path=db_path, settings_path=settings_path)
    svc.create_backup(archive)
    assert archive.exists()
    with zipfile.ZipFile(archive, 'r') as zf:
        names = set(zf.namelist())
        assert 'ledger.sqlite3' in names
        assert 'settings.json' in names
        assert 'manifest.json' in names


def test_draft_service_roundtrip(tmp_path: Path):
    draft = DraftService(path=tmp_path / 'draft.json')
    payload = {'incident_id': 'ABC', 'raw_text': '[[SOS]] X-Q-20260409-0900 S01 NEW REQ: COL. CFM 0905J'}
    draft.save(payload)
    assert draft.load()['incident_id'] == 'ABC'
    draft.clear()
    assert draft.load() == {}


def test_audit_prune_old_records(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    audit = AuditService(db)
    with db.connect() as conn:
        conn.execute("INSERT INTO audit_events (event_type, object_type, object_id, actor, summary, payload_json, created_at) VALUES ('old','o','1','ui','x','{}', datetime('now', '-200 days'))")
        conn.execute("INSERT INTO audit_events (event_type, object_type, object_id, actor, summary, payload_json, created_at) VALUES ('new','o','2','ui','x','{}', datetime('now'))")
        conn.execute("INSERT INTO export_history (incident_id, mode, audience, file_path, created_at) VALUES ('i','raw','','x', datetime('now', '-200 days'))")
        conn.execute("INSERT INTO duplicate_reports (detected_at, original_incident_id, proposed_canonical_id, seq, raw_text) VALUES (datetime('now', '-200 days'), 'A', 'B', 'S01', 'x')")
        conn.commit()
    result = audit.prune_old_records(days=90)
    assert result['events_removed'] >= 1
    assert result['exports_removed'] >= 1
    assert result['duplicates_removed'] >= 1
    with db.connect() as conn:
        remaining = conn.execute('SELECT COUNT(*) FROM audit_events').fetchone()[0]
    assert remaining >= 1
