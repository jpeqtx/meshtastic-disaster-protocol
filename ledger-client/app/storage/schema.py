from __future__ import annotations

import sqlite3

from .audit_chain import rebuild_audit_chain

SCHEMA_VERSION = 6


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    cols = {row[1] for row in conn.execute(f'PRAGMA table_info({table})').fetchall()}
    if column not in cols:
        conn.execute(f'ALTER TABLE {table} ADD COLUMN {ddl}')


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS incidents (
            incident_id TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            phase TEXT NOT NULL DEFAULT '',
            current_status TEXT NOT NULL DEFAULT 'NEW',
            latest_seq INTEGER NOT NULL DEFAULT 0,
            region_prefix TEXT NOT NULL DEFAULT '',
            latitude REAL DEFAULT NULL,
            longitude REAL DEFAULT NULL,
            position_policy TEXT NOT NULL DEFAULT 'unknown',
            opened_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            closed_at TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT NOT NULL,
            priority TEXT NOT NULL,
            seq TEXT NOT NULL,
            status TEXT NOT NULL,
            action TEXT NOT NULL,
            body_raw TEXT NOT NULL,
            body_plain TEXT NOT NULL DEFAULT '',
            body_external TEXT NOT NULL DEFAULT '',
            confidence TEXT NOT NULL,
            report_time TEXT NOT NULL,
            channel INTEGER NOT NULL DEFAULT 0,
            node TEXT NOT NULL DEFAULT '',
            destination TEXT NOT NULL DEFAULT '^all',
            created_at TEXT NOT NULL,
            source_mode TEXT NOT NULL DEFAULT 'expert',
            direction TEXT NOT NULL DEFAULT 'outbound',
            is_training INTEGER NOT NULL DEFAULT 0,
            raw_text TEXT NOT NULL DEFAULT '',
            latitude REAL DEFAULT NULL,
            longitude REAL DEFAULT NULL,
            FOREIGN KEY (incident_id) REFERENCES incidents (incident_id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_messages_incident_id ON messages (incident_id);
        CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages (created_at DESC);

        CREATE TABLE IF NOT EXISTS dictionary_entries (
            entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_type TEXT NOT NULL,
            code TEXT NOT NULL,
            label TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            tags_json TEXT NOT NULL DEFAULT '[]',
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS translation_templates (
            template_id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_type TEXT NOT NULL,
            audience TEXT NOT NULL,
            title TEXT NOT NULL,
            body_template TEXT NOT NULL,
            is_enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS canned_messages (
            canned_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phase TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT '',
            raw_text TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS drill_scenarios (
            drill_id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id TEXT NOT NULL UNIQUE,
            scenario_type TEXT NOT NULL,
            title TEXT NOT NULL,
            timeline_json TEXT NOT NULL,
            expected_outcomes_json TEXT NOT NULL DEFAULT '[]',
            updated_at TEXT NOT NULL
        );


        CREATE TABLE IF NOT EXISTS device_ledger (
            device_id TEXT PRIMARY KEY,
            transport_kind TEXT NOT NULL DEFAULT '',
            target TEXT NOT NULL DEFAULT '',
            owner_label TEXT NOT NULL DEFAULT '',
            firmware TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT '',
            last_seen TEXT NOT NULL DEFAULT '',
            last_verified TEXT NOT NULL DEFAULT '',
            last_snapshot_json TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS config_snapshots (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_kind TEXT NOT NULL,
            device_id TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );


        CREATE TABLE IF NOT EXISTS rfl_records (
            rfl_id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT NOT NULL UNIQUE,
            attribute_summary TEXT NOT NULL DEFAULT '',
            last_seen_location TEXT NOT NULL DEFAULT '',
            last_seen_time TEXT NOT NULL DEFAULT '',
            movement_direction TEXT NOT NULL DEFAULT '',
            urgency TEXT NOT NULL DEFAULT '',
            confidence TEXT NOT NULL DEFAULT '',
            public_summary TEXT NOT NULL DEFAULT '',
            private_name TEXT NOT NULL DEFAULT '',
            private_kana TEXT NOT NULL DEFAULT '',
            private_dob TEXT NOT NULL DEFAULT '',
            private_medical TEXT NOT NULL DEFAULT '',
            private_family_contact TEXT NOT NULL DEFAULT '',
            private_notes TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS rfl_inquiry_logs (
            inquiry_id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT NOT NULL,
            contact_target TEXT NOT NULL DEFAULT '',
            contact_time TEXT NOT NULL DEFAULT '',
            contact_person TEXT NOT NULL DEFAULT '',
            response_summary TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS export_history (
            export_id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id TEXT NOT NULL,
            mode TEXT NOT NULL,
            audience TEXT NOT NULL DEFAULT '',
            file_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        );


        CREATE TABLE IF NOT EXISTS duplicate_reports (
            duplicate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            detected_at TEXT NOT NULL,
            source_node TEXT NOT NULL DEFAULT '',
            original_incident_id TEXT NOT NULL,
            proposed_canonical_id TEXT NOT NULL DEFAULT '',
            seq TEXT NOT NULL DEFAULT '',
            raw_text TEXT NOT NULL DEFAULT '',
            notice_generated INTEGER NOT NULL DEFAULT 0,
            notice_sent INTEGER NOT NULL DEFAULT 0,
            notice_text TEXT NOT NULL DEFAULT '',
            decision TEXT NOT NULL DEFAULT '',
            resolved_at TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS audit_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            object_type TEXT NOT NULL,
            object_id TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            severity TEXT NOT NULL DEFAULT '',
            summary TEXT NOT NULL,
            payload_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            prev_hash TEXT NOT NULL DEFAULT '',
            audit_hash TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS app_meta (
            meta_key TEXT PRIMARY KEY,
            meta_value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    _ensure_column(conn, 'incidents', 'latitude', 'latitude REAL DEFAULT NULL')
    _ensure_column(conn, 'incidents', 'longitude', 'longitude REAL DEFAULT NULL')
    _ensure_column(conn, 'incidents', 'position_policy', "position_policy TEXT NOT NULL DEFAULT 'unknown'")
    _ensure_column(conn, 'messages', 'latitude', 'latitude REAL DEFAULT NULL')
    _ensure_column(conn, 'messages', 'longitude', 'longitude REAL DEFAULT NULL')
    _ensure_column(conn, 'audit_events', 'severity', "severity TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, 'audit_events', 'prev_hash', "prev_hash TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, 'audit_events', 'audit_hash', "audit_hash TEXT NOT NULL DEFAULT ''")
    conn.commit()


def set_schema_version(conn: sqlite3.Connection, version: int) -> None:
    conn.execute("INSERT INTO app_meta (meta_key, meta_value, updated_at) VALUES ('schema_version', ?, datetime('now')) ON CONFLICT(meta_key) DO UPDATE SET meta_value = excluded.meta_value, updated_at = excluded.updated_at", (str(version),))
    conn.commit()


def get_schema_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT meta_value FROM app_meta WHERE meta_key = 'schema_version'").fetchone()
        return int(row[0]) if row else 0
    except Exception:
        return 0


def _migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
    init_schema(conn)


def _migrate_v2_to_v3(conn: sqlite3.Connection) -> None:
    init_schema(conn)


def _migrate_v3_to_v4(conn: sqlite3.Connection) -> None:
    _ensure_column(conn, 'audit_events', 'severity', "severity TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, 'audit_events', 'prev_hash', "prev_hash TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, 'audit_events', 'audit_hash', "audit_hash TEXT NOT NULL DEFAULT ''")
    conn.execute("INSERT INTO app_meta (meta_key, meta_value, updated_at) VALUES ('app_version', 'migration-v4', datetime('now')) ON CONFLICT(meta_key) DO UPDATE SET meta_value = excluded.meta_value, updated_at = excluded.updated_at")
    conn.commit()



def _migrate_v4_to_v5(conn: sqlite3.Connection) -> None:
    init_schema(conn)


def _migrate_v5_to_v6(conn: sqlite3.Connection) -> None:
    _ensure_column(conn, 'audit_events', 'prev_hash', "prev_hash TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, 'audit_events', 'audit_hash', "audit_hash TEXT NOT NULL DEFAULT ''")
    rebuild_audit_chain(conn)
    conn.commit()


def migrate_schema(conn: sqlite3.Connection, from_version: int) -> None:
    current = int(from_version or 0)
    while current < SCHEMA_VERSION:
        if current == 1:
            _migrate_v1_to_v2(conn)
        elif current == 2:
            _migrate_v2_to_v3(conn)
        elif current == 3:
            _migrate_v3_to_v4(conn)
        elif current == 4:
            _migrate_v4_to_v5(conn)
        elif current == 5:
            _migrate_v5_to_v6(conn)
        else:
            init_schema(conn)
        current += 1
        set_schema_version(conn, current)
