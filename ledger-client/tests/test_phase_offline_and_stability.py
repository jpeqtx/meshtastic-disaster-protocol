from __future__ import annotations

from pathlib import Path

from app.features.ledger.service import DuplicateIncidentSeqError, LedgerService
from app.services.export_service import ExportService
from app.services.offline_readiness_service import OfflineReadinessService
from app.services.seed_loader import SeedLoader
from app.services.settings_service import SettingsService
from app.services.translation_service import TranslationService


def test_offline_readiness_service(tmp_path: Path):
    seed_dir = tmp_path / 'seeds'
    seed_dir.mkdir()
    for name in ['config_profiles.json', 'default_canned_messages.json', 'default_dictionary_set.json', 'default_region_prefixes.json', 'default_translation_templates.json', 'drill_earthquake_001.json', 'drill_flood_001.json', 'channel_seed.json', 'config_seed.json', 'incident_seed.json', 'map_package_seed.json', 'message_seed.json', 'node_seed.json']:
        (seed_dir / name).write_text('{}', encoding='utf-8')
    service = OfflineReadinessService(
        db_path=tmp_path / 'db' / 'ledger.sqlite3',
        settings_path=tmp_path / 'cfg' / 'settings.json',
        seed_dir=seed_dir,
    )
    (tmp_path / 'db').mkdir()
    (tmp_path / 'cfg').mkdir()
    result = service.check()
    assert result['offline_ready'] is True


def test_long_run_save_and_export(tmp_path: Path):
    ledger = LedgerService(path=tmp_path / 'ledger.sqlite3')
    SeedLoader(ledger.db, seed_dir=Path('seeds').resolve()).load_all()
    translation = TranslationService(ledger.db)
    export = ExportService(ledger.db, translation)
    for i in range(1, 51):
        raw = f'[[SIT]] GEN-Q-20260409-0900 S{i:02d} WIP RPT: COL {i}PAX CFM 0905J'
        ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
    out = tmp_path / 'handoff.txt'
    incident = ledger.list_incidents(limit=1)[0]
    export.export_handoff_summary(incident=incident, messages=ledger.list_messages(limit=200), path=out)
    assert out.exists()
    assert len(ledger.list_messages(limit=200)) >= 50


def test_duplicate_stability(tmp_path: Path):
    ledger = LedgerService(path=tmp_path / 'ledger.sqlite3')
    raw = '[[SOS]] GEN-Q-20260409-0900 S01 NEW REQ: COL TRP 2PAX CFM 0905J'
    ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
    try:
        ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
        raised = False
    except DuplicateIncidentSeqError:
        raised = True
    assert raised is True
