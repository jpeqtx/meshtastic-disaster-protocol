from pathlib import Path
import json


def test_channel_seed_exists_and_has_channels():
    payload = json.loads(Path('seeds/channel_seed.json').read_text(encoding='utf-8'))
    rows = payload.get('channels', []) if isinstance(payload, dict) else payload
    assert rows
    assert all('index' in row for row in rows)
