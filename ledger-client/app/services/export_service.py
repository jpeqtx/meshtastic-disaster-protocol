from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.services.translation_service import TranslationService
from app.storage import DatabaseManager


class ExportService:
    @staticmethod
    def freshness_label(iso_text: str) -> str:
        try:
            dt = datetime.fromisoformat(str(iso_text))
            age_min = max(0, int((datetime.now() - dt).total_seconds() // 60))
        except Exception:
            return '不明'
        if age_min < 30:
            return '最新'
        if age_min < 120:
            return '注意'
        return '陳旧'

    def __init__(self, db: DatabaseManager, translation_service: TranslationService) -> None:
        self.db = db
        self.translation_service = translation_service

    def export_text(self, *, incident_id: str, mode: str, raw_text: str, audience: str, path: Path) -> None:
        mode = mode.lower()
        if mode == 'raw':
            text = raw_text
        elif mode == 'plain':
            text = self.translation_service.compose_plain(raw_text)
        else:
            text = self.translation_service.compose_external(raw_text, audience)
        path.write_text(text, encoding='utf-8')
        with self.db.connect() as conn:
            conn.execute(
                'INSERT INTO export_history (incident_id, mode, audience, file_path, created_at) VALUES (?, ?, ?, ?, ?)',
                (incident_id, mode, audience, str(path), datetime.now().isoformat(timespec='seconds')),
            )
            conn.commit()

    def list_history(self, limit: int = 100):
        with self.db.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM export_history ORDER BY created_at DESC, export_id DESC LIMIT ?', (limit,)).fetchall()]


    def export_handoff_summary(self, *, incident, messages: list, path: Path, duplicates: list | None = None) -> None:
        duplicates = duplicates or []
        lines = [
            '[案件引継ぎサマリ]',
            f'Incident ID	{incident.incident_id}',
            f'Area	{incident.area}',
            f'Category	{incident.category}',
            f'Status	{incident.current_status}',
            f'Latest Seq	{incident.latest_seq}',
            f'Position Policy	{incident.position_policy}',
            f'Opened	{incident.opened_at}',
            f'Updated	{incident.updated_at}',
            f'Freshness	{self.freshness_label(incident.updated_at)}',
            f'Duplicate Count	{len(duplicates)}',
        ]
        if duplicates:
            lines.extend(['', '[重複ID検知]', 'detected_at	source_node	seq	proposed_canonical_id	decision	notice_sent'])
            for dup in duplicates:
                lines.append('\t'.join([
                    str(dup.get('detected_at', '')), str(dup.get('source_node', '')), str(dup.get('seq', '')),
                    str(dup.get('proposed_canonical_id', '')), str(dup.get('decision', '')), str(dup.get('notice_sent', '')),
                ]))
        lines.extend(['', '[関連メッセージ]', 'created_at	seq	priority	status	action	confidence	report_time	body_plain'])
        for item in messages:
            body_plain = str(item.body_plain).replace('\t', ' ').replace('\n', ' ')
            lines.append('\t'.join([
                str(item.created_at), str(item.seq), str(item.priority), str(item.status), str(item.action),
                str(item.confidence), str(item.report_time), body_plain,
            ]))
        path.write_text('\n'.join(lines), encoding='utf-8')
        with self.db.connect() as conn:
            conn.execute(
                'INSERT INTO export_history (incident_id, mode, audience, file_path, created_at) VALUES (?, ?, ?, ?, ?)',
                (incident.incident_id, 'handoff', '', str(path), datetime.now().isoformat(timespec='seconds')),
            )
            conn.commit()
