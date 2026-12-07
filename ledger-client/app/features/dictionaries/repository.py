from __future__ import annotations

import json
from datetime import datetime

from app.storage import DatabaseManager


class DictionaryRepository:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def list_entries(self, entry_type: str | None = None, text: str = ''):
        query = 'SELECT * FROM dictionary_entries'
        clauses = []
        params: list[object] = []
        if entry_type and entry_type != 'all':
            clauses.append('entry_type = ?')
            params.append(entry_type)
        if text:
            like = f'%{text}%'
            clauses.append('(code LIKE ? OR label LIKE ? OR description LIKE ?)')
            params.extend([like, like, like])
        if clauses:
            query += ' WHERE ' + ' AND '.join(clauses)
        query += ' ORDER BY sort_order ASC, code ASC'
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute(query, tuple(params)).fetchall()]

    def list_templates(self):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM translation_templates ORDER BY audience, title').fetchall()]

    def list_canned_messages(self):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM canned_messages ORDER BY phase, category, name').fetchall()]

    def upsert_entry(self, *, entry_id: int | None = None, entry_type: str, code: str, label: str, description: str = '', tags: list[str] | None = None, sort_order: int = 0, is_enabled: bool = True) -> None:
        now = datetime.now().isoformat(timespec='seconds')
        tags_json = json.dumps(tags or [], ensure_ascii=False)
        with self.db.connect() as conn:
            if entry_id:
                conn.execute(
                    'UPDATE dictionary_entries SET entry_type = ?, code = ?, label = ?, description = ?, tags_json = ?, sort_order = ?, is_enabled = ?, updated_at = ? WHERE entry_id = ?',
                    (entry_type, code, label, description, tags_json, sort_order, 1 if is_enabled else 0, now, entry_id),
                )
            else:
                conn.execute(
                    'INSERT INTO dictionary_entries (entry_type, code, label, description, tags_json, sort_order, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                    (entry_type, code, label, description, tags_json, sort_order, 1 if is_enabled else 0, now),
                )
            conn.commit()

    def delete_entry(self, entry_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute('DELETE FROM dictionary_entries WHERE entry_id = ?', (entry_id,))
            conn.commit()

    def upsert_template(self, *, template_id: int | None = None, template_type: str, audience: str, title: str, body_template: str, is_enabled: bool = True) -> None:
        now = datetime.now().isoformat(timespec='seconds')
        with self.db.connect() as conn:
            if template_id:
                conn.execute(
                    'UPDATE translation_templates SET template_type = ?, audience = ?, title = ?, body_template = ?, is_enabled = ?, updated_at = ? WHERE template_id = ?',
                    (template_type, audience, title, body_template, 1 if is_enabled else 0, now, template_id),
                )
            else:
                conn.execute(
                    'INSERT INTO translation_templates (template_type, audience, title, body_template, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, ?)',
                    (template_type, audience, title, body_template, 1 if is_enabled else 0, now),
                )
            conn.commit()

    def delete_template(self, template_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute('DELETE FROM translation_templates WHERE template_id = ?', (template_id,))
            conn.commit()

    def upsert_canned_message(self, *, canned_id: int | None = None, name: str, phase: str, category: str, raw_text: str, notes: str = '') -> None:
        now = datetime.now().isoformat(timespec='seconds')
        with self.db.connect() as conn:
            if canned_id:
                conn.execute(
                    'UPDATE canned_messages SET name = ?, phase = ?, category = ?, raw_text = ?, notes = ?, updated_at = ? WHERE canned_id = ?',
                    (name, phase, category, raw_text, notes, now, canned_id),
                )
            else:
                conn.execute(
                    'INSERT INTO canned_messages (name, phase, category, raw_text, notes, updated_at) VALUES (?, ?, ?, ?, ?, ?)',
                    (name, phase, category, raw_text, notes, now),
                )
            conn.commit()

    def delete_canned_message(self, canned_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute('DELETE FROM canned_messages WHERE canned_id = ?', (canned_id,))
            conn.commit()

    def export_bundle(self) -> dict:
        return {
            'dictionary_entries': self.list_entries('all'),
            'translation_templates': self.list_templates(),
            'canned_messages': self.list_canned_messages(),
        }

    def import_bundle(self, payload: dict) -> None:
        with self.db.connect() as conn:
            if 'dictionary_entries' in payload:
                conn.execute('DELETE FROM dictionary_entries')
                for row in payload['dictionary_entries']:
                    conn.execute(
                        'INSERT INTO dictionary_entries (entry_type, code, label, description, tags_json, sort_order, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, datetime("now"))',
                        (
                            row.get('entry_type', 'code'), row.get('code', ''), row.get('label', ''), row.get('description', ''),
                            json.dumps(row.get('tags', json.loads(row.get('tags_json', '[]')) if isinstance(row.get('tags_json'), str) else []), ensure_ascii=False),
                            int(row.get('sort_order', 0)), 1 if row.get('is_enabled', True) else 0,
                        ),
                    )
            if 'translation_templates' in payload:
                conn.execute('DELETE FROM translation_templates')
                for row in payload['translation_templates']:
                    conn.execute(
                        'INSERT INTO translation_templates (template_type, audience, title, body_template, is_enabled, updated_at) VALUES (?, ?, ?, ?, ?, datetime("now"))',
                        (row.get('template_type', 'external'), row.get('audience', 'general'), row.get('title', ''), row.get('body_template', ''), 1 if row.get('is_enabled', True) else 0),
                    )
            if 'canned_messages' in payload:
                conn.execute('DELETE FROM canned_messages')
                for row in payload['canned_messages']:
                    conn.execute(
                        'INSERT INTO canned_messages (name, phase, category, raw_text, notes, updated_at) VALUES (?, ?, ?, ?, ?, datetime("now"))',
                        (row.get('name', ''), row.get('phase', ''), row.get('category', ''), row.get('raw_text', ''), row.get('notes', '')),
                    )
            conn.commit()
