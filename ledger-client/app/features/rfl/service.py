from __future__ import annotations

from datetime import datetime
from pathlib import Path

try:
    from PySide6.QtCore import QObject, Signal
except Exception:
    class _DummySignal:
        def __init__(self, *args, **kwargs):
            self._callbacks = []
        def connect(self, callback):
            self._callbacks.append(callback)
        def emit(self, *args, **kwargs):
            for callback in list(self._callbacks):
                callback(*args, **kwargs)
    class QObject:
        def __init__(self, *args, **kwargs):
            super().__init__()
    def Signal(*args, **kwargs):
        return _DummySignal()

from app.storage import DatabaseManager
from app.storage.audit_chain import insert_audit_event


class RflService(QObject):
    changed = Signal()

    def __init__(self, db: DatabaseManager, actor_getter=None) -> None:
        super().__init__()
        self.db = db
        self.actor_getter = actor_getter

    def upsert_record(self, *, incident_id: str, attribute_summary: str, last_seen_location: str, last_seen_time: str,
                      movement_direction: str, urgency: str, confidence: str, private_name: str = '',
                      private_kana: str = '', private_dob: str = '', private_medical: str = '',
                      private_family_contact: str = '', private_notes: str = '') -> None:
        public_summary = self.build_public_summary(
            incident_id=incident_id,
            attribute_summary=attribute_summary,
            last_seen_location=last_seen_location,
            last_seen_time=last_seen_time,
            movement_direction=movement_direction,
            urgency=urgency,
            confidence=confidence,
        )
        actor = self.actor_getter() if callable(self.actor_getter) else 'ui'
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO rfl_records (
                    incident_id, attribute_summary, last_seen_location, last_seen_time, movement_direction,
                    urgency, confidence, public_summary, private_name, private_kana, private_dob,
                    private_medical, private_family_contact, private_notes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET
                    attribute_summary = excluded.attribute_summary,
                    last_seen_location = excluded.last_seen_location,
                    last_seen_time = excluded.last_seen_time,
                    movement_direction = excluded.movement_direction,
                    urgency = excluded.urgency,
                    confidence = excluded.confidence,
                    public_summary = excluded.public_summary,
                    private_name = excluded.private_name,
                    private_kana = excluded.private_kana,
                    private_dob = excluded.private_dob,
                    private_medical = excluded.private_medical,
                    private_family_contact = excluded.private_family_contact,
                    private_notes = excluded.private_notes,
                    updated_at = excluded.updated_at
                """,
                (
                    incident_id, attribute_summary, last_seen_location, last_seen_time, movement_direction,
                    urgency, confidence, public_summary, private_name, private_kana, private_dob,
                    private_medical, private_family_contact, private_notes, datetime.now().isoformat(timespec='seconds')
                ),
            )
            insert_audit_event(conn, event_type='rfl_saved', object_type='rfl', object_id=incident_id, actor=actor or 'ui', summary='rfl record saved', payload_json='{}', created_at=datetime.now().isoformat(timespec='seconds'))
            conn.commit()
        self.changed.emit()

    def log_inquiry(self, *, incident_id: str, contact_target: str, contact_time: str, contact_person: str, response_summary: str) -> None:
        actor = self.actor_getter() if callable(self.actor_getter) else 'ui'
        with self.db.connect() as conn:
            conn.execute(
                'INSERT INTO rfl_inquiry_logs (incident_id, contact_target, contact_time, contact_person, response_summary, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                (incident_id, contact_target, contact_time, contact_person, response_summary, datetime.now().isoformat(timespec='seconds')),
            )
            insert_audit_event(conn, event_type='rfl_inquiry', object_type='rfl', object_id=incident_id, actor=actor or 'ui', summary=f'inquiry logged to {contact_target}', payload_json='{}', created_at=datetime.now().isoformat(timespec='seconds'))
            conn.commit()
        self.changed.emit()

    def list_records(self, limit: int = 200, text: str = '', urgency: str = '', confidence: str = ''):
        clauses = []
        params: list[object] = []
        if text:
            like = f'%{text}%'
            clauses.append('(incident_id LIKE ? OR attribute_summary LIKE ? OR last_seen_location LIKE ? OR public_summary LIKE ?)')
            params.extend([like, like, like, like])
        if urgency:
            clauses.append('urgency LIKE ?')
            params.append(f'%{urgency}%')
        if confidence:
            clauses.append('confidence LIKE ?')
            params.append(f'%{confidence}%')
        sql = 'SELECT * FROM rfl_records'
        if clauses:
            sql += ' WHERE ' + ' AND '.join(clauses)
        sql += ' ORDER BY updated_at DESC LIMIT ?'
        params.append(limit)
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute(sql, tuple(params)).fetchall()]

    def list_inquiries(self, incident_id: str, limit: int = 100):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM rfl_inquiry_logs WHERE incident_id = ? ORDER BY created_at DESC LIMIT ?', (incident_id, limit)).fetchall()]

    @staticmethod
    def build_public_summary(*, incident_id: str, attribute_summary: str, last_seen_location: str,
                             last_seen_time: str, movement_direction: str, urgency: str, confidence: str) -> str:
        return ' / '.join([
            incident_id,
            attribute_summary or 'ATTR ? ',
            f'LAST {last_seen_location or "?"}',
            last_seen_time or '?',
            f'MOV {movement_direction or "?"}',
            f'URG {urgency or "?"}',
            confidence or '?',
        ])

    def export_records_tsv(self, path: Path, *, text: str = '', urgency: str = '', confidence: str = '', limit: int = 1000, include_private: bool = False) -> Path:
        rows = self.list_records(limit=limit, text=text, urgency=urgency, confidence=confidence)
        if include_private:
            header = 'incident_id	attribute_summary	last_seen_location	last_seen_time	movement_direction	urgency	confidence	public_summary	private_name	private_kana	private_dob	private_medical	private_family_contact	private_notes	updated_at'
        else:
            header = 'incident_id	attribute_summary	last_seen_location	last_seen_time	movement_direction	urgency	confidence	public_summary	updated_at'
        lines = [header]
        for row in rows:
            values = [row['incident_id'], row['attribute_summary'], row['last_seen_location'], row['last_seen_time'], row['movement_direction'], row['urgency'], row['confidence'], row['public_summary'].replace('\t', ' ').replace('\n', ' ')]
            if include_private:
                values.extend([
                    row.get('private_name', ''),
                    row.get('private_kana', ''),
                    row.get('private_dob', ''),
                    row.get('private_medical', ''),
                    row.get('private_family_contact', ''),
                    (row.get('private_notes', '') or '').replace('\t', ' ').replace('\n', ' '),
                ])
            values.append(row['updated_at'])
            lines.append('\t'.join(values))
        path.write_text('\n'.join(lines), encoding='utf-8')
        return path

    def export_inquiries_tsv(self, path: Path, *, incident_id: str, limit: int = 1000, allow_private: bool = True) -> Path:
        if not allow_private:
            raise PermissionError('private inquiry export is disabled in current mode')
        rows = self.list_inquiries(incident_id, limit=limit)
        header = 'incident_id	contact_target	contact_time	contact_person	response_summary	created_at'
        lines = [header]
        for row in rows:
            values = [row['incident_id'], row['contact_target'], row['contact_time'], row['contact_person'], row['response_summary'].replace('\t', ' ').replace('\n', ' '), row['created_at']]
            lines.append('\t'.join(values))
        path.write_text('\n'.join(lines), encoding='utf-8')
        return path

    def export_public_summary(self, *, incident_id: str, path: Path) -> None:
        actor = self.actor_getter() if callable(self.actor_getter) else 'ui'
        with self.db.connect() as conn:
            row = conn.execute('SELECT public_summary FROM rfl_records WHERE incident_id = ?', (incident_id,)).fetchone()
            if not row:
                raise ValueError('RFL record not found')
            path.write_text(str(row['public_summary']), encoding='utf-8')
            insert_audit_event(conn, event_type='rfl_export', object_type='rfl', object_id=incident_id, actor=actor or 'ui', summary=f'public summary exported to {path}', payload_json='{}', created_at=datetime.now().isoformat(timespec='seconds'))
            conn.commit()
        self.changed.emit()
