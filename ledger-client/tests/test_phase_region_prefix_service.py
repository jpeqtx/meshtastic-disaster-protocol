from pathlib import Path

from app.services.region_prefix_service import RegionPrefixService


def test_region_prefix_seed_loads():
    svc = RegionPrefixService(Path('seeds/default_region_prefixes.json'))
    rows = svc.list_prefixes()
    assert rows
    assert rows[0]['code']
