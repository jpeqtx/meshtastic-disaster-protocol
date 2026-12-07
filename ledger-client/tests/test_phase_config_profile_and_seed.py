from pathlib import Path

from app.services.config_profile_service import ConfigProfileService
from app.services.config_seed_service import ConfigSeedService


def test_config_profiles_load():
    svc = ConfigProfileService(Path('seeds/config_profiles.json'))
    rows = svc.list_profiles()
    assert rows
    assert rows[0]['profile_id']


def test_config_seed_loads_channels():
    svc = ConfigSeedService(config_path=Path('seeds/config_seed.json'), channel_path=Path('seeds/channel_seed.json'))
    payload = svc.load()
    assert 'mqtt' in payload
    assert 'channels' in payload
    assert len(payload['channels']) >= 1
