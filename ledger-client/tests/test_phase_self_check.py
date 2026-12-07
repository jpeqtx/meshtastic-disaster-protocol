from __future__ import annotations

from pathlib import Path

from app.features.audit.service import AuditService
from app.features.rfl.service import RflService
from app.services.db_maintenance_service import DatabaseMaintenanceService
from app.services.offline_readiness_service import OfflineReadinessService
from app.services.self_check_service import SelfCheckService
from app.storage.db import DatabaseManager


def test_self_check_runs(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    seed_dir = tmp_path / 'seeds'
    seed_dir.mkdir()
    for name in ['default_dictionary_set.json', 'default_translation_templates.json', 'default_canned_messages.json']:
        (seed_dir / name).write_text('{}', encoding='utf-8')
    svc = SelfCheckService(
        audit_service=AuditService(db, actor_getter=lambda: 'OPS01'),
        offline_service=OfflineReadinessService(db_path=db.path, settings_path=tmp_path / 'settings.json', seed_dir=seed_dir),
        db_maintenance_service=DatabaseMaintenanceService(db.path),
        rfl_service=RflService(db, actor_getter=lambda: 'OPS01'),
        operator_id_getter=lambda: 'OPS01',
        alert_state_getter=lambda: {'visual_enabled': True},
        ui_preferences_getter=lambda: {'operator_mode': '管理'},
    )
    result = svc.run()
    assert 'overall_ok' in result
    report = SelfCheckService.format_report(result)
    assert 'Overall:' in report
