from __future__ import annotations

from pathlib import Path

from app.features.audit.service import AuditService
from app.services.startup_check_service import StartupCheckService
from app.storage.db import DatabaseManager


def test_startup_check_warns_when_actor_missing(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    audit = AuditService(db, actor_getter=lambda: 'ui')
    svc = StartupCheckService(audit_service=audit, actor_getter=lambda: 'ui', alert_state_getter=lambda: {'master_enabled': True})
    result = svc.run()
    assert result['ok'] is False
    assert any('運用者ID' in w for w in result['warnings'])
