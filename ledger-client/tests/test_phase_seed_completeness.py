from __future__ import annotations

from pathlib import Path


def test_required_spec_seeds_exist():
    required = [
        'config_profiles.json',
        'default_canned_messages.json',
        'default_dictionary_set.json',
        'default_region_prefixes.json',
        'default_translation_templates.json',
        'drill_earthquake_001.json',
        'drill_flood_001.json',
        'channel_seed.json',
        'config_seed.json',
        'incident_seed.json',
        'map_package_seed.json',
        'message_seed.json',
        'node_seed.json',
    ]
    for name in required:
        assert (Path('seeds') / name).exists(), name
