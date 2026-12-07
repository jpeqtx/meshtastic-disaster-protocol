from pathlib import Path

from app.services.seed_loader import SeedLoader
from app.storage.db import DatabaseManager


def test_seed_drills_upserts_when_db_already_has_rows(tmp_path: Path):
    db_path = tmp_path / 'app.db'
    db = DatabaseManager(db_path)

    seed_dir = tmp_path / 'seeds'
    seed_dir.mkdir()
    (seed_dir / 'default_dictionary_set.json').write_text('[]', encoding='utf-8')
    (seed_dir / 'default_translation_templates.json').write_text('[]', encoding='utf-8')
    (seed_dir / 'default_canned_messages.json').write_text('[]', encoding='utf-8')
    (seed_dir / 'drill_a.json').write_text(
        '[{"scenario_id":"A","scenario_type":"earthquake","title":"A","timeline":[],"expected_outcomes":[]}]',
        encoding='utf-8',
    )
    loader = SeedLoader(db, seed_dir)
    loader.load_all()

    (seed_dir / 'drill_b.json').write_text(
        '[{"scenario_id":"B","scenario_type":"flood","title":"B","timeline":[],"expected_outcomes":[]}]',
        encoding='utf-8',
    )
    loader.load_all()

    with db.connect() as conn:
        rows = conn.execute('SELECT scenario_id FROM drill_scenarios ORDER BY scenario_id').fetchall()
    assert [r['scenario_id'] for r in rows] == ['A', 'B']
