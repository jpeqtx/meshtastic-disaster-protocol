from __future__ import annotations

from pathlib import Path

from app.services.export_service import ExportService
from app.services.seed_loader import SeedLoader
from app.services.translation_service import TranslationService
from app.storage.db import DatabaseManager
from app.storage.schema import SCHEMA_VERSION
from app.features.ledger.service import LedgerService


def test_schema_version_meta(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    assert db.schema_version() == SCHEMA_VERSION


def test_handoff_summary_export(tmp_path: Path):
    ledger = LedgerService(path=tmp_path / 'ledger.sqlite3')
    SeedLoader(ledger.db, seed_dir=Path('seeds').resolve()).load_all()
    translation = TranslationService(ledger.db)
    export = ExportService(ledger.db, translation)
    raw = '[[SOS]] MAI-Q-20260409-0900 S01 NEW REQ: COL TRP 2PAX 1RED. CFM 0905J'
    ledger.save_short_report(raw_text=raw, channel=0, destination='^all', source_mode='expert')
    incident = ledger.list_incidents(limit=1)[0]
    messages = ledger.list_messages(limit=10)
    out = tmp_path / 'handoff.txt'
    export.export_handoff_summary(incident=incident, messages=messages, path=out)
    text = out.read_text(encoding='utf-8')
    assert '[案件引継ぎサマリ]' in text
    assert 'Incident ID	MAI-Q-20260409-0900' in text
