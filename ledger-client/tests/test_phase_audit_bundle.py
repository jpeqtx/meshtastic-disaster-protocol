from __future__ import annotations

import zipfile
from pathlib import Path

from app.features.audit.service import AuditService
from app.services.audit_bundle_service import AuditBundleService
from app.services.db_maintenance_service import DatabaseMaintenanceService
from app.services.offline_readiness_service import OfflineReadinessService
from app.services.readiness_report_service import ReadinessReportService
from app.storage.db import DatabaseManager


def test_audit_bundle_export(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    audit = AuditService(db)
    audit.log_event(event_type='demo', object_type='test', object_id='1', summary='demo event', payload={})
    seed_dir = tmp_path / 'seeds'
    seed_dir.mkdir()
    for name in ['default_dictionary_set.json', 'default_translation_templates.json', 'default_canned_messages.json']:
        (seed_dir / name).write_text('{}', encoding='utf-8')
    readiness = ReadinessReportService(
        offline_service=OfflineReadinessService(db_path=db.path, settings_path=tmp_path / 'settings.json', seed_dir=seed_dir),
        db_maintenance_service=DatabaseMaintenanceService(db.path),
        app_version='test',
        db_schema_version_getter=db.schema_version,
    )
    svc = AuditBundleService(audit_service=audit, readiness_report_service=readiness, app_version='test', db_schema_version_getter=db.schema_version)
    out = tmp_path / 'audit_bundle.zip'
    svc.create_bundle(out)
    assert out.exists()
    with zipfile.ZipFile(out, 'r') as zf:
        names = set(zf.namelist())
        assert 'manifest.json' in names
        assert 'audit_events.tsv' in names
        assert 'device_ledger.tsv' in names
        assert 'config_snapshots.tsv' in names
        assert 'readiness_report.txt' in names
