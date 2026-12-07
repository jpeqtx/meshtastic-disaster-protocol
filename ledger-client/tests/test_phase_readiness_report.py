from __future__ import annotations

from pathlib import Path

from app.services.db_maintenance_service import DatabaseMaintenanceService
from app.services.offline_readiness_service import OfflineReadinessService
from app.services.readiness_report_service import ReadinessReportService
from app.storage.db import DatabaseManager


def test_readiness_report_build_and_export(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    seed_dir = tmp_path / 'seeds'
    seed_dir.mkdir()
    for name in ['default_dictionary_set.json', 'default_translation_templates.json', 'default_canned_messages.json']:
        (seed_dir / name).write_text('{}', encoding='utf-8')
    offline = OfflineReadinessService(db_path=db.path, settings_path=tmp_path / 'settings.json', seed_dir=seed_dir)
    maintenance = DatabaseMaintenanceService(db.path)
    svc = ReadinessReportService(offline_service=offline, db_maintenance_service=maintenance, app_version='test', db_schema_version_getter=db.schema_version)
    report = svc.build_report()
    assert 'Readiness Report' in report
    out = tmp_path / 'readiness.txt'
    svc.export_report(out)
    assert out.exists()
