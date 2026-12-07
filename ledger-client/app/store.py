from __future__ import annotations

from threading import RLock

from PySide6.QtCore import QObject, Signal

from .models import AppState, ConnectionState, NodeSummary, PacketSummary, SentMessageSummary


class AppStore(QObject):
    state_changed = Signal()
    connection_changed = Signal()
    nodes_changed = Signal()
    packets_changed = Signal()
    sent_messages_changed = Signal()
    logs_changed = Signal()
    error_changed = Signal(str)
    log_added = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._lock = RLock()
        self.state = AppState()

    def set_connection(self, connection: ConnectionState) -> None:
        with self._lock:
            self.state.connection = connection
        self.connection_changed.emit()
        self.state_changed.emit()

    def upsert_node(self, node: NodeSummary) -> None:
        with self._lock:
            self.state.nodes[node.node_id] = node
        self.nodes_changed.emit()
        self.state_changed.emit()

    def set_nodes(self, nodes: list[NodeSummary]) -> None:
        with self._lock:
            self.state.nodes = {node.node_id: node for node in nodes}
        self.nodes_changed.emit()
        self.state_changed.emit()

    def add_packet(self, packet: PacketSummary, limit: int = 500) -> None:
        with self._lock:
            self.state.packets.insert(0, packet)
            self.state.packets = self.state.packets[:limit]
        self.packets_changed.emit()
        self.state_changed.emit()

    def add_sent_message(self, message: SentMessageSummary, limit: int = 500) -> None:
        with self._lock:
            self.state.sent_messages.insert(0, message)
            self.state.sent_messages = self.state.sent_messages[:limit]
        self.sent_messages_changed.emit()
        self.state_changed.emit()

    def mark_sent_ack(self, *, incident_id: str, ack_state: str, from_id: str = '', channel: int | None = None) -> bool:
        updated = False
        with self._lock:
            for item in self.state.sent_messages:
                if not item.incident_id or item.incident_id != incident_id:
                    continue
                if channel is not None and int(item.channel) != int(channel):
                    continue
                item.ack_state = ack_state
                if from_id:
                    item.raw = {**(item.raw or {}), 'ack_from_id': from_id}
                updated = True
                break
        if updated:
            self.sent_messages_changed.emit()
            self.state_changed.emit()
        return updated

    def mark_sent_response(self, *, destination_id: str, channel: int | None = None, state: str = '応答あり') -> bool:
        updated = False
        with self._lock:
            for item in self.state.sent_messages:
                if not destination_id or item.destination_id != destination_id:
                    continue
                if channel is not None and int(item.channel) != int(channel):
                    continue
                if item.ack_state not in {'未確認', '送信済', '送信受理'}:
                    continue
                item.ack_state = state
                updated = True
                break
        if updated:
            self.sent_messages_changed.emit()
            self.state_changed.emit()
        return updated

    def mark_sent_delivery(self, *, destination_id: str, channel: int | None = None, state: str = '送信受理') -> bool:
        return self.mark_sent_response(destination_id=destination_id, channel=channel, state=state)

    def add_log(self, message: str, limit: int = 3000) -> None:
        with self._lock:
            self.state.logs.append(message)
            self.state.logs = self.state.logs[-limit:]
        self.log_added.emit(message)
        self.logs_changed.emit()
        self.state_changed.emit()

    def set_error(self, message: str) -> None:
        with self._lock:
            self.state.last_error = message
        self.error_changed.emit(message)
        self.state_changed.emit()

    def clear_logs(self) -> None:
        with self._lock:
            self.state.logs.clear()
        self.logs_changed.emit()
        self.state_changed.emit()
