from __future__ import annotations

from pathlib import Path

from app.features.audit.service import AuditService
from app.storage.db import DatabaseManager


def test_audit_chain_verify_and_tamper(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    audit = AuditService(db, actor_getter=lambda: 'OPS01')
    audit.log_event(event_type='a', object_type='x', object_id='1', summary='one')
    audit.log_event(event_type='b', object_type='x', object_id='2', summary='two')
    ok = audit.verify_hash_chain()
    assert ok['ok'] is True
    with db.connect() as conn:
        conn.execute("UPDATE audit_events SET summary = 'tampered' WHERE event_id = 1")
        conn.commit()
    bad = audit.verify_hash_chain()
    assert bad['ok'] is False
    rebuilt = audit.rebuild_hash_chain()
    assert rebuilt['rebuilt'] >= 2
    ok2 = audit.verify_hash_chain()
    assert ok2['ok'] is True
