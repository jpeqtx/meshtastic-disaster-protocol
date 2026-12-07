from __future__ import annotations

from datetime import datetime
from pathlib import Path


class ReadinessReportService:
    def __init__(self, *, offline_service, db_maintenance_service, app_version: str, db_schema_version_getter) -> None:
        self.offline_service = offline_service
        self.db_maintenance_service = db_maintenance_service
        self.app_version = app_version
        self.db_schema_version_getter = db_schema_version_getter

    def build_report(self) -> str:
        offline = self.offline_service.check()
        db = self.db_maintenance_service.check()
        counts = db.get('counts', {})
        lines = [
            'Meshtastic Disaster Ops Readiness Report',
            f'Generated: {datetime.now().isoformat(timespec="seconds")}',
            f'App Version: {self.app_version}',
            f'DB Schema Version: {self.db_schema_version_getter()}',
            '',
            '[Offline]',
            f"DB dir ready      : {'OK' if offline.get('db_dir_ready') else 'NG'}",
            f"Settings dir ready: {'OK' if offline.get('settings_dir_ready') else 'NG'}",
            f"Seed dir ready    : {'OK' if offline.get('seed_dir_ready') else 'NG'}",
            f"Offline ready     : {'OK' if offline.get('offline_ready') else 'NG'}",
            '',
            '[Database]',
            f"Exists            : {'OK' if db.get('exists') else 'NG'}",
            f"Integrity         : {'OK' if db.get('integrity_ok') else 'NG'}",
            f"File size         : {db.get('file_size_bytes', 0)} bytes",
            f"Incidents         : {counts.get('incidents', 0)}",
            f"Messages          : {counts.get('messages', 0)}",
            f"Audit events      : {counts.get('audit_events', 0)}",
            f"Exports           : {counts.get('export_history', 0)}",
            f"Duplicates        : {counts.get('duplicate_reports', 0)}",
            f"RFL records       : {counts.get('rfl_records', 0)}",
            f"RFL inquiries     : {counts.get('rfl_inquiry_logs', 0)}",
        ]
        missing = offline.get('missing_seeds', []) or []
        if missing:
            lines.extend(['', '[Missing Seeds]'])
            lines.extend(missing)
        return '\n'.join(lines)

    def export_report(self, path: Path) -> Path:
        path = Path(path)
        path.write_text(self.build_report(), encoding='utf-8')
        return path
