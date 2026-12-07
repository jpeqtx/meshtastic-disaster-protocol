from pathlib import Path
import json


def test_runtime_setting_seed_files_present():
    payload = json.loads(Path('seeds/config_profiles.json').read_text(encoding='utf-8'))
    rows = payload.get('profiles', []) if isinstance(payload, dict) else payload
    assert rows
    assert all('profile_id' in row for row in rows)
