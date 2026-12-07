from __future__ import annotations


class StartupCheckService:
    def __init__(self, *, audit_service, actor_getter, alert_state_getter) -> None:
        self.audit_service = audit_service
        self.actor_getter = actor_getter
        self.alert_state_getter = alert_state_getter

    def run(self) -> dict:
        warnings: list[str] = []
        chain = self.audit_service.verify_hash_chain()
        if not chain.get('ok'):
            warnings.append(f"監査チェーン異常: bad_event_id={chain.get('bad_event_id')}")
        actor = str(self.actor_getter() or '').strip()
        if not actor or actor == 'ui':
            warnings.append('運用者IDが未設定です')
        alerts = dict(self.alert_state_getter() or {})
        if not alerts.get('master_enabled', True):
            warnings.append('警告音が無効です')
        return {'ok': not warnings, 'warnings': warnings, 'chain': chain, 'actor': actor, 'alerts': alerts}
