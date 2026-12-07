from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.features.rfl.service import RflService
from app.storage.db import DatabaseManager


def test_migration_backup_created(tmp_path: Path):
    db_path = tmp_path / 'ledger.sqlite3'
    conn = sqlite3.connect(db_path)
    conn.execute('CREATE TABLE app_meta (meta_key TEXT PRIMARY KEY, meta_value TEXT NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute("INSERT INTO app_meta (meta_key, meta_value, updated_at) VALUES ('schema_version', '1', datetime('now'))")
    conn.commit()
    conn.close()
    db = DatabaseManager(path=db_path)
    assert db.schema_version() >= 1
    backup_dir = db_path.parent / 'migrations'
    backups = list(backup_dir.glob('ledger_pre_v1_*.sqlite3.bak'))
    assert backups


def test_migration_runner_upgrades_v3_to_v6(tmp_path: Path):
    db_path = tmp_path / 'ledger.sqlite3'
    conn = sqlite3.connect(db_path)
    conn.execute('CREATE TABLE app_meta (meta_key TEXT PRIMARY KEY, meta_value TEXT NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute("INSERT INTO app_meta (meta_key, meta_value, updated_at) VALUES ('schema_version', '3', datetime('now'))")
    conn.execute("CREATE TABLE audit_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, object_type TEXT NOT NULL, object_id TEXT NOT NULL, actor TEXT NOT NULL DEFAULT 'system', summary TEXT NOT NULL, payload_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL)")
    conn.commit()
    conn.close()
    db = DatabaseManager(path=db_path)
    assert db.schema_version() == 6
    with db.connect() as conn2:
        cols = {row[1] for row in conn2.execute('PRAGMA table_info(audit_events)').fetchall()}
        assert 'severity' in cols


def test_rfl_record_export_stays_public_by_default(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    svc = RflService(db)
    svc.upsert_record(
        incident_id='RFL-TEST-001',
        attribute_summary='M70',
        last_seen_location='SEC-A',
        last_seen_time='1010J',
        movement_direction='N',
        urgency='high',
        confidence='CFM',
        private_name='TARO YAMADA',
        private_notes='sensitive note',
    )
    out = tmp_path / 'rfl.tsv'
    svc.export_records_tsv(out)
    txt = out.read_text(encoding='utf-8')
    assert 'private_name' not in txt
    assert 'TARO YAMADA' not in txt
    assert 'sensitive note' not in txt


def test_rfl_inquiry_export_blocked_when_private_not_allowed(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    svc = RflService(db)
    svc.log_inquiry(
        incident_id='RFL-TEST-002',
        contact_target='PFIRE',
        contact_time='1030J',
        contact_person='OPS1',
        response_summary='family matched',
    )
    out = tmp_path / 'inq.tsv'
    with pytest.raises(PermissionError):
        svc.export_inquiries_tsv(out, incident_id='RFL-TEST-002', allow_private=False)


def test_failed_migration_restores_backup(tmp_path: Path, monkeypatch):
    db_path = tmp_path / 'ledger.sqlite3'
    conn = sqlite3.connect(db_path)
    conn.execute('CREATE TABLE app_meta (meta_key TEXT PRIMARY KEY, meta_value TEXT NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute("INSERT INTO app_meta (meta_key, meta_value, updated_at) VALUES ('schema_version', '3', datetime('now'))")
    conn.execute("CREATE TABLE audit_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, object_type TEXT NOT NULL, object_id TEXT NOT NULL, actor TEXT NOT NULL DEFAULT 'system', summary TEXT NOT NULL, payload_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL)")
    conn.commit()
    conn.close()

    def broken_migrate(conn, current):
        conn.execute('CREATE TABLE temp_broken (x TEXT)')
        conn.commit()
        raise RuntimeError('boom')

    monkeypatch.setattr('app.storage.db.migrate_schema', broken_migrate)

    with pytest.raises(RuntimeError):
        DatabaseManager(path=db_path)

    conn2 = sqlite3.connect(db_path)
    tables = {row[0] for row in conn2.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    row = conn2.execute("SELECT meta_value FROM app_meta WHERE meta_key='schema_version'").fetchone()
    conn2.close()

    assert 'temp_broken' not in tables
    assert row[0] == '3'
