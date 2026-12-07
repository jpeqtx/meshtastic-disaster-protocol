from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
pytest.importorskip('PySide6')

from app.backend.mock_service import MockMeshtasticService


def test_mock_device_backup_export_restore_roundtrip(tmp_path: Path):
    svc = MockMeshtasticService()
    export_path = tmp_path / 'device_backup.zip'
    result = svc.export_device_backup(export_path)
    assert export_path.exists()
    assert result['node_count'] >= 1

    with zipfile.ZipFile(export_path, 'r') as zf:
        payload = json.loads(zf.read('device_backup.json').decode('utf-8'))
    assert 'device_config' in payload
    assert 'nodes' in payload
    assert 'local_node_internal' in payload

    # mutate state then restore
    svc.device_state['mqtt']['broker_host'] = 'changed.local'
    svc.nodes[0]['short_name'] = 'CHG'
    restore = svc.restore_device_backup(export_path)
    assert restore['restored_config'] is True
    assert svc.device_state['mqtt']['broker_host'] == payload['device_config']['mqtt']['broker_host']
    assert svc.nodes[0]['short_name'] == payload['local_node_summary']['short_name']
