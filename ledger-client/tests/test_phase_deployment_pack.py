from __future__ import annotations

import json
import zipfile
from pathlib import Path

from app.features.dictionaries.service import DictionaryService
from app.features.training.service import TrainingService
from app.services.deployment_pack_service import DeploymentPackService
from app.services.seed_loader import SeedLoader
from app.storage.db import DatabaseManager


def test_deployment_pack_created(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    SeedLoader(db, seed_dir=Path('seeds').resolve()).load_all()
    dictionary_service = DictionaryService(db)
    training_service = TrainingService(db)
    svc = DeploymentPackService(
        settings_state_getter=lambda: {'ui': {'window': {'width': 1200, 'height': 800}}},
        dictionary_service=dictionary_service,
        training_service=training_service,
        db_schema_version_getter=db.schema_version,
    )
    out = tmp_path / 'deploy.zip'
    svc.create_pack(out)
    assert out.exists()
    with zipfile.ZipFile(out, 'r') as zf:
        names = set(zf.namelist())
        assert 'manifest.json' in names
        assert 'settings_runtime.json' in names
        assert 'dictionary_bundle.json' in names
        assert 'drill_scenarios.json' in names
        manifest = json.loads(zf.read('manifest.json').decode('utf-8'))
        assert manifest['counts']['dictionary_entries'] > 0



def test_deployment_pack_import_roundtrip(tmp_path: Path):
    db = DatabaseManager(path=tmp_path / 'ledger.sqlite3')
    dictionary = DictionaryService(db)
    training = TrainingService(db)
    applied = {}
    svc = DeploymentPackService(
        settings_state_getter=lambda: {'config': {'mqtt': {'enabled': True}}, 'ui': {'preferences': {'operator_mode': '簡易'}}},
        dictionary_service=dictionary,
        training_service=training,
        db_schema_version_getter=db.schema_version,
        settings_apply_callback=lambda payload: applied.update(payload),
    )
    out = tmp_path / 'pack.zip'
    svc.create_pack(out)
    manifest = svc.apply_pack(out)
    assert manifest['db_schema_version'] == db.schema_version()
    assert applied['ui']['preferences']['operator_mode'] == '簡易'
