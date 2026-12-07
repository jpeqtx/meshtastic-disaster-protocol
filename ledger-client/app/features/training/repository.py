from __future__ import annotations

import json

from app.storage import DatabaseManager


class DrillRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def list_scenarios(self):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM drill_scenarios ORDER BY scenario_type, title').fetchall()]

    def get_scenario(self, scenario_id: str) -> dict | None:
        with self.db.connect() as conn:
            row = conn.execute('SELECT * FROM drill_scenarios WHERE scenario_id = ?', (scenario_id,)).fetchone()
        return dict(row) if row else None


    def import_scenarios(self, scenarios: list[dict]) -> None:
        with self.db.connect() as conn:
            for row in scenarios:
                conn.execute(
                    '''
                    INSERT INTO drill_scenarios (scenario_id, title, scenario_type, timeline_json, expected_outcomes_json)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(scenario_id) DO UPDATE SET
                        title = excluded.title,
                        scenario_type = excluded.scenario_type,
                        timeline_json = excluded.timeline_json,
                        expected_outcomes_json = excluded.expected_outcomes_json
                    ''',
                    (
                        row.get('scenario_id', ''),
                        row.get('title', ''),
                        row.get('scenario_type', ''),
                        row.get('timeline_json', '[]'),
                        row.get('expected_outcomes_json', '[]'),
                    ),
                )
            conn.commit()

    @staticmethod
    def decode_timeline(row: dict) -> list[dict]:
        return json.loads(row.get('timeline_json', '[]'))

    @staticmethod
    def decode_expected(row: dict) -> list[str]:
        return json.loads(row.get('expected_outcomes_json', '[]'))
