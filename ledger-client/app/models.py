from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ConnectionState:
    connected: bool = False
    kind: Optional[str] = None
    target: Optional[str] = None
    status_text: str = "未接続"


@dataclass
class NodeSummary:
    node_id: str
    short_name: str = ""
    long_name: str = ""
    last_heard: str = ""
    battery_level: str = ""
    rssi: str = ""
    snr: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PacketSummary:
    rx_time: str
    from_id: str = ""
    to_id: str = ""
    channel: int = 0
    text: str = ""
    parse_state: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SentMessageSummary:
    tx_time: str
    destination_id: str = ""
    channel: int = 0
    text: str = ""
    parse_state: str = ""
    ack_state: str = "未確認"
    incident_id: str = ""
    seq: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AppState:
    connection: ConnectionState = field(default_factory=ConnectionState)
    nodes: Dict[str, NodeSummary] = field(default_factory=dict)
    packets: List[PacketSummary] = field(default_factory=list)
    sent_messages: List[SentMessageSummary] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)
    last_error: str = ""
