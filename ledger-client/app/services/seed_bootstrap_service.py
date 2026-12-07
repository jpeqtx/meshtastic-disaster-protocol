from __future__ import annotations

import json
from pathlib import Path

from app.features.short_report.parser import parse_short_report
from app.models import NodeSummary, PacketSummary


class SeedBootstrapService:
    def __init__(self, seeds_dir: Path) -> None:
        self.seeds_dir = Path(seeds_dir)

    def _read(self, name: str) -> dict:
        path = self.seeds_dir / name
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding='utf-8'))

    def load_node_summaries(self) -> list[NodeSummary]:
        payload = self._read('node_seed.json')
        rows = payload.get('nodes', []) if isinstance(payload, dict) else payload
        result = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            result.append(NodeSummary(
                node_id=str(row.get('node_id', '') or ''),
                short_name=str(row.get('short_name', '') or ''),
                long_name=str(row.get('long_name', '') or ''),
                last_heard=str(row.get('last_heard', '') or ''),
                battery_level=str(row.get('battery_level', '') or ''),
                rssi=str(row.get('rssi', '') or ''),
                snr=str(row.get('snr', '') or ''),
                latitude=row.get('latitude'),
                longitude=row.get('longitude'),
                altitude=row.get('altitude'),
                raw=dict(row.get('raw') or {}),
            ))
        return result

    def load_packet_summaries(self) -> list[PacketSummary]:
        payload = self._read('message_seed.json')
        rows = payload.get('messages', []) if isinstance(payload, dict) else payload
        result = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            text = str(row.get('raw_text', '') or '')
            parsed = parse_short_report(text)
            result.append(PacketSummary(
                rx_time=str(row.get('created_at', '') or ''),
                from_id=str(row.get('node', '') or ''),
                to_id=str(row.get('destination', '') or ''),
                channel=int(row.get('channel', 0) or 0),
                text=text or str(row.get('body_raw', '') or ''),
                parse_state='短報' if parsed else '一般',
                raw=dict(row),
            ))
        return result

    def bootstrap_ledger(self, ledger_service) -> dict:
        incident_payload = self._read('incident_seed.json')
        incidents = incident_payload.get('incidents', []) if isinstance(incident_payload, dict) else incident_payload
        message_payload = self._read('message_seed.json')
        messages = message_payload.get('messages', []) if isinstance(message_payload, dict) else message_payload
        inserted_incidents = 0
        inserted_messages = 0
        if not ledger_service.list_incidents(limit=1):
            for row in incidents:
                if not isinstance(row, dict):
                    continue
                ledger_service.repo.upsert_incident(
                    incident_id=str(row.get('incident_id', '') or ''),
                    area=str(row.get('area', '') or ''),
                    category=str(row.get('category', '') or ''),
                    title=str(row.get('title', '') or ''),
                    phase=str(row.get('phase', '') or ''),
                    current_status=str(row.get('current_status', 'NEW') or 'NEW'),
                    seq_number=int(row.get('latest_seq', 0) or 0),
                    region_prefix=str(row.get('region_prefix', '') or ''),
                    latitude=row.get('latitude'),
                    longitude=row.get('longitude'),
                    position_policy=str(row.get('position_policy', 'unknown') or 'unknown'),
                )
                inserted_incidents += 1
        if not ledger_service.list_messages(limit=1):
            for row in messages:
                if not isinstance(row, dict):
                    continue
                raw_text = str(row.get('raw_text', '') or '')
                if not raw_text:
                    continue
                try:
                    ledger_service.save_short_report(
                        raw_text=raw_text,
                        channel=int(row.get('channel', 0) or 0),
                        destination=str(row.get('destination', '^all') or '^all'),
                        source_mode=str(row.get('source_mode', 'seed') or 'seed'),
                        node=str(row.get('node', '') or ''),
                        direction=str(row.get('direction', 'outbound') or 'outbound'),
                        latitude=row.get('latitude'),
                        longitude=row.get('longitude'),
                        position_policy='exact' if row.get('latitude') is not None and row.get('longitude') is not None else 'unknown',
                        is_training=int(row.get('is_training', 0) or 0),
                    )
                    inserted_messages += 1
                except Exception:
                    pass
        return {'incidents': inserted_incidents, 'messages': inserted_messages}
