from __future__ import annotations

from dataclasses import dataclass


@dataclass
class IncidentRecord:
    incident_id: str
    area: str
    category: str
    title: str
    phase: str
    current_status: str
    latest_seq: int
    region_prefix: str
    latitude: float | None
    longitude: float | None
    position_policy: str
    opened_at: str
    updated_at: str
    closed_at: str = ''


@dataclass
class MessageRecord:
    message_id: int | None
    incident_id: str
    priority: str
    seq: str
    status: str
    action: str
    body_raw: str
    body_plain: str
    body_external: str
    confidence: str
    report_time: str
    channel: int
    node: str
    destination: str
    created_at: str
    source_mode: str
    direction: str
    is_training: int
    raw_text: str
    latitude: float | None = None
    longitude: float | None = None
