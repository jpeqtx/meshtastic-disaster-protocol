from __future__ import annotations

import hashlib


def compute_audit_hash(*, prev_hash: str, event_type: str, object_type: str, object_id: str, actor: str, summary: str, payload_json: str, created_at: str) -> str:
    base = '|'.join([prev_hash or '', event_type or '', object_type or '', object_id or '', actor or '', summary or '', payload_json or '', created_at or ''])
    return hashlib.sha256(base.encode('utf-8')).hexdigest()


def insert_audit_event(conn, *, event_type: str, object_type: str, object_id: str, actor: str, summary: str, payload_json: str, created_at: str):
    prev_row = conn.execute('SELECT audit_hash FROM audit_events ORDER BY event_id DESC LIMIT 1').fetchone()
    prev_hash = str(prev_row['audit_hash']) if prev_row and prev_row['audit_hash'] else ''
    audit_hash = compute_audit_hash(prev_hash=prev_hash, event_type=event_type, object_type=object_type, object_id=object_id, actor=actor, summary=summary, payload_json=payload_json, created_at=created_at)
    conn.execute(
        'INSERT INTO audit_events (event_type, object_type, object_id, actor, summary, payload_json, created_at, prev_hash, audit_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (event_type, object_type, object_id, actor, summary, payload_json, created_at, prev_hash, audit_hash),
    )


def rebuild_audit_chain(conn) -> dict:
    prev_hash = ''
    rows = conn.execute('SELECT event_id, event_type, object_type, object_id, actor, summary, payload_json, created_at FROM audit_events ORDER BY event_id ASC').fetchall()
    count = 0
    for row in rows:
        audit_hash = compute_audit_hash(
            prev_hash=prev_hash,
            event_type=row['event_type'],
            object_type=row['object_type'],
            object_id=row['object_id'],
            actor=row['actor'],
            summary=row['summary'],
            payload_json=row['payload_json'],
            created_at=row['created_at'],
        )
        conn.execute('UPDATE audit_events SET prev_hash = ?, audit_hash = ? WHERE event_id = ?', (prev_hash, audit_hash, row['event_id']))
        prev_hash = audit_hash
        count += 1
    return {'rebuilt': count}


def verify_audit_chain(conn) -> dict:
    prev_hash = ''
    checked = 0
    bad_event_id = None
    rows = conn.execute('SELECT event_id, event_type, object_type, object_id, actor, summary, payload_json, created_at, prev_hash, audit_hash FROM audit_events ORDER BY event_id ASC').fetchall()
    for row in rows:
        expected = compute_audit_hash(
            prev_hash=prev_hash,
            event_type=row['event_type'],
            object_type=row['object_type'],
            object_id=row['object_id'],
            actor=row['actor'],
            summary=row['summary'],
            payload_json=row['payload_json'],
            created_at=row['created_at'],
        )
        if str(row['prev_hash'] or '') != prev_hash or str(row['audit_hash'] or '') != expected:
            bad_event_id = int(row['event_id'])
            return {'ok': False, 'checked': checked, 'bad_event_id': bad_event_id}
        prev_hash = expected
        checked += 1
    return {'ok': True, 'checked': checked, 'bad_event_id': None}
