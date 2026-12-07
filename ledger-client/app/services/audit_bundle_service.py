from __future__ import annotations

import json
import zipfile
from datetime import datetime
from pathlib import Path


class AuditBundleService:
    def __init__(self, *, audit_service, readiness_report_service, app_version: str, db_schema_version_getter) -> None:
        self.audit_service = audit_service
        self.readiness_report_service = readiness_report_service
        self.app_version = app_version
        self.db_schema_version_getter = db_schema_version_getter

    def create_bundle(self, output_path: Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_dir = output_path.parent / f'.audit_bundle_{output_path.stem}'
        tmp_dir.mkdir(parents=True, exist_ok=True)
        events = self.audit_service.export_events_tsv(tmp_dir / 'audit_events.tsv')
        devices = self.audit_service.export_devices_tsv(tmp_dir / 'device_ledger.tsv')
        snaps = self.audit_service.export_snapshots_tsv(tmp_dir / 'config_snapshots.tsv')
        readiness = self.readiness_report_service.export_report(tmp_dir / 'readiness_report.txt')
        manifest = {
            'created_at': datetime.now().isoformat(timespec='seconds'),
            'app_version': self.app_version,
            'db_schema_version': self.db_schema_version_getter(),
            'files': ['audit_events.tsv', 'device_ledger.tsv', 'config_snapshots.tsv', 'readiness_report.txt'],
        }
        with zipfile.ZipFile(output_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
            for file_path in [events, devices, snaps, readiness]:
                zf.write(file_path, file_path.name)
        for file_path in [events, devices, snaps, readiness]:
            try:
                file_path.unlink()
            except Exception:
                pass
        try:
            tmp_dir.rmdir()
        except Exception:
            pass
        return output_path
