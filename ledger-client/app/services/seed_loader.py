from __future__ import annotations

import json
from pathlib import Path

from app.storage import DatabaseManager


class SeedLoader:
    def __init__(self, db: DatabaseManager, seed_dir: Path | None = None) -> None:
        self.db = db
        self.seed_dir = seed_dir or (Path(__file__).resolve().parents[2] / 'seeds')

    def load_all(self) -> None:
        self._seed_dictionary_entries()
        self._seed_translation_templates()
        self._seed_canned_messages()
        self._seed_drills()

    def _read_json(self, name: str):
        path = self.seed_dir / name
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding='utf-8'))

    def _seed_dictionary_entries(self) -> None:
        rows = self._read_json('default_dictionary_set.json')
        with self.db.connect() as conn:
            for row in rows:
                existing = conn.execute(
                    'SELECT entry_id FROM dictionary_entries WHERE entry_type = ? AND code = ? LIMIT 1',
                    (row.get('entry_type', 'code'), row.get('code', '')),
                ).fetchone()
                payload = (
                    row.get('entry_type', 'code'),
                    row.get('code', ''),
                    row.get('label', ''),
                    row.get('description', ''),
                    json.dumps(row.get('tags', []), ensure_ascii=False),
                    int(row.get('sort_order', 0)),
                    1 if row.get('is_enabled', True) else 0,
                )
                if existing:
                    conn.execute(
                        'UPDATE dictionary_entries SET entry_type = ?, code = ?, label = ?, description = ?, tags_json = ?, sort_order = ?, is_enabled = ?, updated_at = datetime("now") WHERE entry_id = ?',
                        payload + (int(existing['entry_id']),),
                    )
                else:
                    conn.execute(
                        'INSERT INTO dictionary_entries (entry_type, code, label, description, tags_json, sort_order, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, datetime("now"))',
                        payload,
                    )
            conn.commit()

    def _seed_translation_templates(self) -> None:
        rows = self._read_json('default_translation_templates.json')
        with self.db.connect() as conn:
            for row in rows:
                existing = conn.execute(
                    'SELECT template_id FROM translation_templates WHERE template_type = ? AND audience = ? AND title = ? LIMIT 1',
                    (row.get('template_type', 'external'), row.get('audience', 'general'), row.get('title', '')),
                ).fetchone()
                payload = (
                    row.get('template_type', 'external'),
                    row.get('audience', 'general'),
                    row.get('title', ''),
                    row.get('body_template', ''),
                    1 if row.get('is_enabled', True) else 0,
                )
                if existing:
                    conn.execute(
                        'UPDATE translation_templates SET template_type = ?, audience = ?, title = ?, body_template = ?, is_enabled = ?, updated_at = datetime("now") WHERE template_id = ?',
                        payload + (int(existing['template_id']),),
                    )
                else:
                    conn.execute(
                        'INSERT INTO translation_templates (template_type, audience, title, body_template, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, datetime("now"))',
                        payload,
                    )
            conn.commit()

    def _seed_canned_messages(self) -> None:
        rows = self._read_json('default_canned_messages.json')
        with self.db.connect() as conn:
            count = conn.execute('SELECT COUNT(*) AS c FROM canned_messages').fetchone()['c']
            if count:
                return
            for row in rows:
                conn.execute(
                    'INSERT INTO canned_messages (name, phase, category, raw_text, notes, updated_at) VALUES (?, ?, ?, ?, ?, datetime("now"))',
                    (
                        row.get('name', ''),
                        row.get('phase', ''),
                        row.get('category', ''),
                        row.get('raw_text', ''),
                        row.get('notes', ''),
                    ),
                )
            conn.commit()

    def _seed_drills(self) -> None:
        rows = []
        for path in sorted(self.seed_dir.glob('drill_*.json')):
            rows.extend(json.loads(path.read_text(encoding='utf-8')))
        with self.db.connect() as conn:
            for row in rows:
                conn.execute(
                    'INSERT INTO drill_scenarios (scenario_id, scenario_type, title, timeline_json, expected_outcomes_json, updated_at) VALUES (?, ?, ?, ?, ?, datetime("now")) '
                    'ON CONFLICT(scenario_id) DO UPDATE SET '
                    'scenario_type=excluded.scenario_type, '
                    'title=excluded.title, '
                    'timeline_json=excluded.timeline_json, '
                    'expected_outcomes_json=excluded.expected_outcomes_json, '
                    'updated_at=datetime("now")',
                    (
                        row.get('scenario_id', ''),
                        row.get('scenario_type', ''),
                        row.get('title', ''),
                        json.dumps(row.get('timeline', []), ensure_ascii=False),
                        json.dumps(row.get('expected_outcomes', []), ensure_ascii=False),
                    ),
                )
            conn.commit()
