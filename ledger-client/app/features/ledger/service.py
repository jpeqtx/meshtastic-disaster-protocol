from __future__ import annotations

from dataclasses import dataclass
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

from app.features.ledger.models import MessageRecord
from app.features.ledger.repository import LedgerRepository
from app.features.short_report.incident_id_service import build_incident_id
from app.features.short_report.parser import parse_short_report
from app.features.short_report.preview_service import to_external_message, to_plain_text
from app.features.short_report.seq_service import next_seq
from app.storage import DatabaseManager


@dataclass
class DuplicateIncidentSeqError(ValueError):
    incident_id: str
    seq: str
    existing_node: str = ''
    def __str__(self) -> str:
        return '同一 incident_id / seq の短報は既に保存されています。'


class LedgerService(QObject):
    ledger_changed = Signal()
    duplicate_detected = Signal(dict)

    def __init__(self, path: Path | None = None) -> None:
        super().__init__()
        self.db = DatabaseManager(path=path)
        self.repo = LedgerRepository(self.db)

    def build_incident_id(self, area: str, category: str) -> str:
        return build_incident_id(area=area, category=category)

    def next_seq(self, incident_id: str) -> str:
        return next_seq(self.repo.get_latest_seq(incident_id))

    def suggest_canonical_id(self, incident_id: str) -> str:
        suffixes = ['A'] + [chr(x) for x in range(ord('B'), ord('Z') + 1)]
        for suffix in suffixes:
            candidate = f'{incident_id}-{suffix}'
            if not self.repo.incident_exists(candidate) and not self.repo.proposed_duplicate_exists(candidate):
                return candidate
        return f'{incident_id}-{datetime.now():%H%M%S}'

    def build_duplicate_notice(self, original_incident_id: str, proposed_canonical_id: str, report_time: str | None = None) -> str:
        dup_incident = self.build_incident_id('DUP', 'Q')
        seq = self.next_seq(dup_incident)
        hhmmj = report_time or f'{datetime.now():%H%M}J'
        return f'[[ADM]] {dup_incident} {seq} NEW RPT: DUP ID {original_incident_id}. USE CANONICAL {proposed_canonical_id}. C3 {hhmmj}'

    def list_incidents(self, limit: int = 200):
        return self.repo.list_incidents(limit=limit)
    def list_incidents_with_location(self, limit: int = 200):
        return self.repo.list_incidents_with_location(limit=limit)
    def list_messages(self, limit: int = 500):
        return self.repo.list_messages(limit=limit)
    def list_messages_for_node(self, node_id: str, limit: int = 100):
        return self.repo.list_messages_for_node(node_id, limit=limit)
    def list_incidents_for_node(self, node_id: str, limit: int = 50):
        return self.repo.list_incidents_for_node(node_id, limit=limit)
    def list_duplicate_reports(self, limit: int = 200):
        return self.repo.list_duplicate_reports(limit=limit)
    def list_duplicate_reports_for_incident(self, incident_id: str, limit: int = 50):
        return self.repo.list_duplicate_reports_for_incident(incident_id, limit=limit)

    def save_short_report(self, *, raw_text: str, channel: int, destination: str, source_mode: str,
                          node: str = '', direction: str = 'outbound', latitude: float | None = None,
                          longitude: float | None = None, position_policy: str = 'unknown', is_training: int = 0) -> None:
        parsed = parse_short_report(raw_text)
        if not parsed:
            raise ValueError('短報構文を解釈できません。')
        duplicate = self.repo.find_message_by_incident_seq(parsed['incident_id'], parsed['seq'])
        if duplicate is not None:
            raise DuplicateIncidentSeqError(parsed['incident_id'], parsed['seq'], existing_node=duplicate.node)
        seq_value = int(parsed['seq'][1:]) if parsed['seq'][1:].isdigit() else 0
        self.repo.upsert_incident(
            incident_id=parsed['incident_id'], area=parsed.get('area', ''), category=parsed.get('category', ''), title=parsed['body'][:80],
            current_status=parsed['status'], seq_number=seq_value, region_prefix=parsed.get('area', ''), latitude=latitude, longitude=longitude, position_policy=position_policy,
        )
        self.repo.insert_message(MessageRecord(
            message_id=None, incident_id=parsed['incident_id'], priority=parsed['priority'], seq=parsed['seq'], status=parsed['status'], action=parsed['action'],
            body_raw=parsed['body'], body_plain=to_plain_text(parsed), body_external=to_external_message(parsed), confidence=parsed['confidence'],
            report_time=parsed['report_time'], channel=int(channel), node=node, destination=destination, created_at=datetime.now().isoformat(timespec='seconds'),
            source_mode=source_mode, direction=direction, is_training=is_training, raw_text=raw_text, latitude=latitude, longitude=longitude,
        ))
        self.repo.log_audit(event_type='message_saved', object_type='message', object_id=parsed['incident_id'], actor='ui', summary=f"{direction} {parsed['incident_id']} {parsed['seq']}", payload={'channel': channel, 'destination': destination, 'source_mode': source_mode, 'position_policy': position_policy, 'is_training': is_training})
        self.ledger_changed.emit()

    def resolve_duplicate_notice(self, duplicate_id: int, *, decision: str, notice_sent: bool = False, notice_text: str = '') -> None:
        self.repo.update_duplicate_report(duplicate_id, decision=decision, notice_sent=notice_sent, notice_text=notice_text)
        self.repo.log_audit(event_type='duplicate_notice_resolution', object_type='duplicate', object_id=str(duplicate_id), actor='ui', summary=decision, payload={'notice_sent': notice_sent, 'notice_text': notice_text})
        self.ledger_changed.emit()

    def record_incoming_text(self, payload: dict, *, latitude: float | None = None, longitude: float | None = None, position_policy: str = 'unknown') -> None:
        text = str(payload.get('text', '') or '').strip()
        if not text:
            return
        parsed = parse_short_report(text)
        if not parsed:
            return
        try:
            self.save_short_report(raw_text=text, channel=int(payload.get('channel', 0) or 0), destination=str(payload.get('to_id', '^all') or '^all'), source_mode='rx-parse', node=str(payload.get('from_id', '') or ''), direction='inbound', latitude=latitude, longitude=longitude, position_policy=position_policy)
        except DuplicateIncidentSeqError as exc:
            proposed = self.suggest_canonical_id(parsed['incident_id'])
            dup_id = self.repo.insert_duplicate_report(source_node=str(payload.get('from_id', '') or ''), original_incident_id=parsed['incident_id'], proposed_canonical_id=proposed, seq=parsed['seq'], raw_text=text)
            self.repo.log_audit(event_type='duplicate_rx_detected', object_type='duplicate', object_id=str(dup_id), actor='system', summary=str(exc), payload={'incident_id': parsed['incident_id'], 'seq': parsed['seq'], 'source_node': str(payload.get('from_id', '') or ''), 'proposed_canonical_id': proposed})
            self.duplicate_detected.emit({'duplicate_id': dup_id, 'incident_id': parsed['incident_id'], 'seq': parsed['seq'], 'source_node': str(payload.get('from_id', '') or ''), 'proposed_canonical_id': proposed, 'raw_text': text})
            self.ledger_changed.emit()
