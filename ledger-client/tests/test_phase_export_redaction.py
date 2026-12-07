from __future__ import annotations

from pathlib import Path

from app.features.audit.service import AuditService
from app.storage.db import DatabaseManager


def test_export_events_redacts_sensitive_payload(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    svc = AuditService(db)
    svc.log_event(event_type='test', object_type='rfl', object_id='x', summary='s', payload={'private_name': 'TARO', 'contact': '09012345678', 'mail': 'a@example.com'})
    out = tmp_path / 'audit.tsv'
    svc.export_events_tsv(out)
    txt = out.read_text(encoding='utf-8')
    assert 'TARO' not in txt
    assert '09012345678' not in txt
    assert 'a@example.com' not in txt
    assert '[REDACTED]' in txt


def test_export_snapshots_redacts_sensitive_payload(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    svc = AuditService(db)
    svc.save_snapshot(snapshot_kind='actual', device_id='serial::COM1', payload={'network': {'wifi_psk': 'secretpw'}, 'mqtt': {'password': 'pass1234'}})
    out = tmp_path / 'snap.tsv'
    svc.export_snapshots_tsv(out)
    txt = out.read_text(encoding='utf-8')
    assert 'secretpw' not in txt
    assert 'pass1234' not in txt
    assert '[REDACTED]' in txt
