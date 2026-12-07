from __future__ import annotations

from pathlib import Path

from app.features.audit.service import AuditService
from app.features.rfl.service import RflService
from app.storage.db import DatabaseManager


def test_audit_service_uses_operator_actor(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    audit = AuditService(db, actor_getter=lambda: 'OPS01')
    audit.log_event(event_type='demo', object_type='test', object_id='1', summary='demo')
    rows = audit.list_events(limit=5)
    assert rows[0]['actor'] == 'OPS01'


def test_rfl_service_uses_operator_actor(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    svc = RflService(db, actor_getter=lambda: 'LOG02')
    svc.upsert_record(incident_id='RFL-ACT-1', attribute_summary='M70', last_seen_location='SEC-A', last_seen_time='1010J', movement_direction='N', urgency='high', confidence='CFM')
    with db.connect() as conn:
        row = conn.execute("SELECT actor FROM audit_events WHERE event_type = 'rfl_saved' ORDER BY event_id DESC LIMIT 1").fetchone()
        assert row['actor'] == 'LOG02'
