from __future__ import annotations

from pathlib import Path

from app.services.map_package_service import MapPackageService


def test_map_package_seed_loads():
    svc = MapPackageService(Path('seeds/map_package_seed.json'))
    packages = svc.list_packages()
    assert len(packages) >= 1
    assert packages[0]['package_id']
    assert svc.default_package_id()
