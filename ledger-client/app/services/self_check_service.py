from __future__ import annotations

from pathlib import Path
import tempfile


class SelfCheckService:
    def __init__(self, *, audit_service, offline_service, db_maintenance_service, rfl_service, operator_id_getter, alert_state_getter, ui_preferences_getter, pending_ack_getter=None, attention_incidents_getter=None, duplicate_pending_getter=None, reconnect_attempts_getter=None) -> None:
        self.audit_service = audit_service
        self.offline_service = offline_service
        self.db_maintenance_service = db_maintenance_service
        self.rfl_service = rfl_service
        self.operator_id_getter = operator_id_getter
        self.alert_state_getter = alert_state_getter
        self.ui_preferences_getter = ui_preferences_getter
        self.pending_ack_getter = pending_ack_getter
        self.attention_incidents_getter = attention_incidents_getter
        self.duplicate_pending_getter = duplicate_pending_getter
        self.reconnect_attempts_getter = reconnect_attempts_getter

    def run(self) -> dict:
        offline = self.offline_service.check()
        db = self.db_maintenance_service.check()
        chain = self.audit_service.verify_hash_chain()
        actor = str(self.operator_id_getter() or '').strip()
        alerts = dict(self.alert_state_getter() or {})
        prefs = dict(self.ui_preferences_getter() or {})
        rfl_export_safe = False
        try:
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / 'inq.tsv'
                try:
                    self.rfl_service.export_inquiries_tsv(out, incident_id='SELF-CHECK', allow_private=False)
                except PermissionError:
                    rfl_export_safe = True
        except Exception:
            rfl_export_safe = False
        checks = [
            ('audit_chain', bool(chain.get('ok'))),
            ('db_integrity', bool(db.get('integrity_ok'))),
            ('offline_ready', bool(offline.get('offline_ready'))),
            ('operator_id_set', bool(actor)),
            ('rfl_inquiry_export_guard', bool(rfl_export_safe)),
            ('visual_alert_enabled', bool(alerts.get('visual_enabled', False))),
            ('operator_mode_set', bool(str(prefs.get('operator_mode', '') or '').strip())),
        ]
        overall = all(flag for _, flag in checks[:5])
        pending_ack = int(self.pending_ack_getter() if callable(self.pending_ack_getter) else 0)
        attention_incidents = int(self.attention_incidents_getter() if callable(self.attention_incidents_getter) else 0)
        duplicate_pending = int(self.duplicate_pending_getter() if callable(self.duplicate_pending_getter) else 0)
        reconnect_attempts = int(self.reconnect_attempts_getter() if callable(self.reconnect_attempts_getter) else 0)
        return {
            'overall_ok': overall,
            'checks': checks,
            'chain': chain,
            'offline': offline,
            'db': db,
            'actor': actor,
            'alerts': alerts,
            'prefs': prefs,
            'pending_ack': pending_ack,
            'attention_incidents': attention_incidents,
            'duplicate_pending': duplicate_pending,
            'reconnect_attempts': reconnect_attempts,
        }

    @staticmethod
    def format_report(result: dict) -> str:
        lines = [
            f"Overall: {'OK' if result.get('overall_ok') else 'NG'}",
            '',
            '[checks]',
        ]
        for name, ok in result.get('checks', []):
            lines.append(f"{name}: {'OK' if ok else 'NG'}")
        chain = result.get('chain', {})
        lines.extend([
            '',
            '[ops]',
            f"pending_ack: {result.get('pending_ack', 0)}",
            f"attention_incidents: {result.get('attention_incidents', 0)}",
            f"duplicate_pending: {result.get('duplicate_pending', 0)}",
            f"reconnect_attempts: {result.get('reconnect_attempts', 0)}",
            '',
            '[audit chain]',
            f"ok: {chain.get('ok')}",
            f"checked: {chain.get('checked', 0)}",
            f"bad_event_id: {chain.get('bad_event_id')}",
        ])
        return '\n'.join(lines)
