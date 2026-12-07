from __future__ import annotations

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

from app.features.training.repository import DrillRepository
from app.storage import DatabaseManager


class TrainingService(QObject):
    changed = Signal()
    event_injected = Signal(dict)

    def __init__(self, db: DatabaseManager) -> None:
        super().__init__()
        self.repo = DrillRepository(db)
        self.current_scenario_id = ''
        self.current_index = 0

    def list_scenarios(self):
        return self.repo.list_scenarios()

    def import_scenarios(self, scenarios: list[dict]) -> None:
        self.repo.import_scenarios(scenarios)
        self.changed.emit()

    def load_scenario(self, scenario_id: str) -> dict | None:
        row = self.repo.get_scenario(scenario_id)
        if not row:
            return None
        self.current_scenario_id = scenario_id
        self.current_index = 0
        self.changed.emit()
        return row

    def timeline(self, scenario_id: str | None = None):
        row = self.repo.get_scenario(scenario_id or self.current_scenario_id)
        return self.repo.decode_timeline(row) if row else []

    def expected_outcomes(self, scenario_id: str | None = None):
        row = self.repo.get_scenario(scenario_id or self.current_scenario_id)
        return self.repo.decode_expected(row) if row else []

    def current_event(self):
        timeline = self.timeline()
        if not timeline:
            return None
        self.current_index = max(0, min(self.current_index, len(timeline) - 1))
        return timeline[self.current_index]

    def step_next(self):
        timeline = self.timeline()
        if not timeline:
            return None
        self.current_index = min(self.current_index + 1, len(timeline) - 1)
        self.changed.emit()
        return self.current_event()

    def step_prev(self):
        timeline = self.timeline()
        if not timeline:
            return None
        self.current_index = max(self.current_index - 1, 0)
        self.changed.emit()
        return self.current_event()

    def inject_current_event(self, ledger_service, audit_service=None) -> dict | None:
        event = self.current_event()
        if not event or not event.get('raw_text'):
            return None
        ledger_service.save_short_report(
            raw_text=str(event.get('raw_text', '')),
            channel=int(event.get('channel', 0) or 0),
            destination='^train',
            source_mode='training',
            node='training',
            direction='training',
            position_policy='unknown',
            is_training=1,
        )
        if audit_service is not None:
            audit_service.log_event(
                event_type='training_injected',
                object_type='training',
                object_id=self.current_scenario_id,
                summary=f"training event injected index={self.current_index}",
                payload={'title': event.get('title', ''), 'offset_min': event.get('offset_min', 0)},
            )
        self.event_injected.emit(dict(event))
        self.changed.emit()
        return event

    def inject_all_events(self, ledger_service, audit_service=None) -> int:
        timeline = self.timeline()
        count = 0
        for idx in range(len(timeline)):
            self.current_index = idx
            if self.inject_current_event(ledger_service, audit_service=audit_service):
                count += 1
        self.changed.emit()
        return count

    def evaluate_expected_outcomes(self, ledger_service) -> list[str]:
        timeline = self.timeline()
        expected = self.expected_outcomes()
        if not timeline:
            return ['シナリオ未読込']
        messages = [m for m in ledger_service.list_messages(limit=2000) if getattr(m, 'is_training', 0)]
        incident_ids = {m.incident_id for m in messages}
        seqs_by_incident: dict[str, list[str]] = {}
        directions = {m.direction for m in messages}
        non_empty_external = sum(1 for m in messages if getattr(m, 'body_external', '').strip())
        for m in messages:
            seqs_by_incident.setdefault(m.incident_id, []).append(m.seq)
        results: list[str] = []
        for item in expected:
            status = '未評価'
            if '案件ID維持' in item:
                status = 'OK' if len(incident_ids) == 1 else 'NG'
            elif 'SEQ順維持' in item:
                ok = False
                if len(seqs_by_incident) == 1:
                    seqs = next(iter(seqs_by_incident.values()))
                    nums = []
                    for seq in seqs:
                        try:
                            nums.append(int(str(seq).lstrip('S')))
                        except Exception:
                            pass
                    if nums:
                        ordered = sorted(set(nums))
                        ok = ordered == list(range(min(ordered), max(ordered) + 1))
                status = 'OK' if ok else 'NG'
            elif '外部橋渡し文を生成' in item:
                status = 'OK' if non_empty_external > 0 else 'NG'
            elif '監査記録を残す' in item:
                status = '要監査画面確認'
            elif 'Phase 2 の送信規律を維持' in item:
                status = '参考確認'
            elif '不要な長文化を抑止' in item:
                status = '参考確認'
            elif '定型文を再利用' in item:
                status = '参考確認'
            results.append(f'[{status}] {item}')
        return results
