from __future__ import annotations

from pathlib import Path

from app.services.db_maintenance_service import DatabaseMaintenanceService
from app.storage.db import DatabaseManager


def test_db_maintenance_check_and_optimize(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    with db.connect() as conn:
        conn.execute("INSERT INTO incidents (incident_id, area, category, title, phase, current_status, latest_seq, region_prefix, latitude, longitude, position_policy, opened_at, updated_at, closed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'), ?)", ('AAA-Q-20260409-0900', '', 'Q', '', '', 'NEW', 1, '', None, None, 'unknown', ''))
        conn.commit()
    svc = DatabaseMaintenanceService(db.path)
    result = svc.check()
    assert result['exists'] is True
    assert result['integrity_ok'] is True
    assert result['counts']['incidents'] >= 1
    opt = svc.optimize()
    assert opt['optimized'] is True
    assert opt['exists'] is True
