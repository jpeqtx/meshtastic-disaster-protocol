from __future__ import annotations

import json
from datetime import datetime

from app.features.ledger.models import IncidentRecord, MessageRecord
from app.storage import DatabaseManager
from app.storage.audit_chain import insert_audit_event


class LedgerRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def upsert_incident(self, *, incident_id: str, area: str, category: str, title: str = '', phase: str = '',
                        current_status: str = 'NEW', seq_number: int = 0, region_prefix: str = '',
                        latitude: float | None = None, longitude: float | None = None,
                        position_policy: str = 'unknown') -> None:
        now = datetime.now().isoformat(timespec='seconds')
        with self.db.connect() as conn:
            existing = conn.execute('SELECT latest_seq, opened_at, latitude, longitude, position_policy FROM incidents WHERE incident_id = ?', (incident_id,)).fetchone()
            opened_at = existing['opened_at'] if existing else now
            latest_seq = max(int(existing['latest_seq']) if existing else 0, int(seq_number or 0))
            lat = latitude if latitude is not None else (existing['latitude'] if existing else None)
            lon = longitude if longitude is not None else (existing['longitude'] if existing else None)
            policy = position_policy or (existing['position_policy'] if existing else 'unknown')
            conn.execute(
                """
                INSERT INTO incidents (
                    incident_id, area, category, title, phase, current_status, latest_seq, region_prefix,
                    latitude, longitude, position_policy, opened_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET
                    area = excluded.area,
                    category = excluded.category,
                    title = CASE WHEN excluded.title <> '' THEN excluded.title ELSE incidents.title END,
                    phase = CASE WHEN excluded.phase <> '' THEN excluded.phase ELSE incidents.phase END,
                    current_status = excluded.current_status,
                    latest_seq = excluded.latest_seq,
                    region_prefix = CASE WHEN excluded.region_prefix <> '' THEN excluded.region_prefix ELSE incidents.region_prefix END,
                    latitude = COALESCE(excluded.latitude, incidents.latitude),
                    longitude = COALESCE(excluded.longitude, incidents.longitude),
                    position_policy = CASE WHEN excluded.position_policy <> 'unknown' THEN excluded.position_policy ELSE incidents.position_policy END,
                    updated_at = excluded.updated_at
                """,
                (incident_id, area, category, title, phase, current_status, latest_seq, region_prefix, lat, lon, policy, opened_at, now),
            )
            conn.commit()

    def insert_message(self, record: MessageRecord) -> int:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO messages (
                    incident_id, priority, seq, status, action, body_raw, body_plain, body_external, confidence,
                    report_time, channel, node, destination, created_at, source_mode, direction, is_training,
                    raw_text, latitude, longitude
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.incident_id, record.priority, record.seq, record.status, record.action, record.body_raw,
                    record.body_plain, record.body_external, record.confidence, record.report_time, record.channel,
                    record.node, record.destination, record.created_at, record.source_mode, record.direction,
                    record.is_training, record.raw_text, record.latitude, record.longitude,
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def find_message_by_incident_seq(self, incident_id: str, seq: str):
        with self.db.connect() as conn:
            row = conn.execute('SELECT * FROM messages WHERE incident_id = ? AND seq = ? ORDER BY message_id DESC LIMIT 1', (incident_id, seq)).fetchone()
        return MessageRecord(**dict(row)) if row else None

    def incident_exists(self, incident_id: str) -> bool:
        with self.db.connect() as conn:
            row = conn.execute('SELECT 1 FROM incidents WHERE incident_id = ? LIMIT 1', (incident_id,)).fetchone()
        return row is not None

    def proposed_duplicate_exists(self, proposed_canonical_id: str) -> bool:
        with self.db.connect() as conn:
            row = conn.execute('SELECT 1 FROM duplicate_reports WHERE proposed_canonical_id = ? LIMIT 1', (proposed_canonical_id,)).fetchone()
        return row is not None

    def insert_duplicate_report(self, *, source_node: str, original_incident_id: str, proposed_canonical_id: str, seq: str, raw_text: str) -> int:
        now = datetime.now().isoformat(timespec='seconds')
        with self.db.connect() as conn:
            cur = conn.execute(
                'INSERT INTO duplicate_reports (detected_at, source_node, original_incident_id, proposed_canonical_id, seq, raw_text, notice_generated, notice_sent, notice_text, decision, resolved_at) VALUES (?, ?, ?, ?, ?, ?, 1, 0, ?, ?, ?)',
                (now, source_node, original_incident_id, proposed_canonical_id, seq, raw_text, '', '', ''),
            )
            conn.commit()
            return int(cur.lastrowid)

    def update_duplicate_report(self, duplicate_id: int, *, decision: str, notice_sent: bool = False, notice_text: str = '') -> None:
        now = datetime.now().isoformat(timespec='seconds')
        with self.db.connect() as conn:
            conn.execute('UPDATE duplicate_reports SET decision = ?, notice_sent = ?, notice_text = ?, resolved_at = ? WHERE duplicate_id = ?', (decision, 1 if notice_sent else 0, notice_text, now, duplicate_id))
            conn.commit()

    def list_duplicate_reports(self, limit: int = 200):
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM duplicate_reports ORDER BY duplicate_id DESC LIMIT ?', (limit,)).fetchall()
        return [dict(row) for row in rows]

    def list_duplicate_reports_for_incident(self, incident_id: str, limit: int = 50):
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM duplicate_reports WHERE original_incident_id = ? OR proposed_canonical_id = ? ORDER BY duplicate_id DESC LIMIT ?', (incident_id, incident_id, limit)).fetchall()
        return [dict(row) for row in rows]

    def list_incidents(self, limit: int = 200) -> list[IncidentRecord]:
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM incidents ORDER BY updated_at DESC LIMIT ?', (limit,)).fetchall()
        return [IncidentRecord(**dict(row)) for row in rows]

    def list_incidents_with_location(self, limit: int = 200) -> list[IncidentRecord]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM incidents WHERE latitude IS NOT NULL AND longitude IS NOT NULL ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
        return [IncidentRecord(**dict(row)) for row in rows]

    def list_messages(self, limit: int = 500) -> list[MessageRecord]:
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM messages ORDER BY created_at DESC, message_id DESC LIMIT ?', (limit,)).fetchall()
        return [MessageRecord(**dict(row)) for row in rows]

    def list_messages_for_node(self, node_id: str, limit: int = 100) -> list[MessageRecord]:
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM messages WHERE node = ? OR destination = ? ORDER BY created_at DESC, message_id DESC LIMIT ?', (node_id, node_id, limit)).fetchall()
        return [MessageRecord(**dict(row)) for row in rows]

    def list_incidents_for_node(self, node_id: str, limit: int = 50) -> list[IncidentRecord]:
        with self.db.connect() as conn:
            rows = conn.execute("""
                SELECT i.*
                FROM incidents i
                WHERE EXISTS (
                    SELECT 1 FROM messages m
                    WHERE m.incident_id = i.incident_id AND (m.node = ? OR m.destination = ?)
                )
                ORDER BY i.updated_at DESC
                LIMIT ?
                """, (node_id, node_id, limit)).fetchall()
        return [IncidentRecord(**dict(row)) for row in rows]

    def get_latest_seq(self, incident_id: str) -> int:
        with self.db.connect() as conn:
            row = conn.execute('SELECT latest_seq FROM incidents WHERE incident_id = ?', (incident_id,)).fetchone()
        return int(row['latest_seq']) if row else 0

    def log_audit(self, *, event_type: str, object_type: str, object_id: str, actor: str, summary: str, payload: dict | None = None) -> None:
        with self.db.connect() as conn:
            insert_audit_event(conn, event_type=event_type, object_type=object_type, object_id=object_id, actor=actor, summary=summary, payload_json=json.dumps(payload or {}, ensure_ascii=False), created_at=datetime.now().isoformat(timespec='seconds'))
            conn.commit()
