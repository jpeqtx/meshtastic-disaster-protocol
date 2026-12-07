from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from app.store import AppStore


class NodesTab(QWidget):
    dm_requested = Signal(str, str)
    node_selected = Signal(str)

    def __init__(self, store: AppStore, ledger_service) -> None:
        super().__init__()
        self.store = store
        self.ledger_service = ledger_service
        self._nodes = []
        self._selected_node_id = ''

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel('検索'))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('ノードID / 短縮名 / 正式名 / prefix')
        self.search_edit.textChanged.connect(self._refresh_table)
        search_row.addWidget(self.search_edit, 1)
        search_row.addWidget(QLabel('位置'))
        self.pos_filter = QComboBox()
        self.pos_filter.addItems(['all', 'with-pos', 'no-pos'])
        self.pos_filter.currentIndexChanged.connect(self._refresh_table)
        search_row.addWidget(self.pos_filter)
        self.dm_button = QPushButton('選択ノードへDM')
        self.dm_button.clicked.connect(self._send_dm_to_selected)
        search_row.addWidget(self.dm_button)
        root.addLayout(search_row)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.splitter, 1)

        box = QGroupBox('ノード一覧')
        layout = QVBoxLayout(box)
        self.table = QTableWidget(0, 13)
        self.empty_label = QLabel('ノードなし')
        self.table.setHorizontalHeaderLabels(['ノードID', '短縮名', '正式名', 'Prefix', '役割', '最終受信', '位置', '案件', 'メッセージ', '電池', 'RSSI', '緯度', '経度'])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.itemDoubleClicked.connect(lambda *_: self._send_dm_to_selected())
        self.table.itemSelectionChanged.connect(self._update_detail)
        layout.addWidget(self.table)
        layout.addWidget(self.empty_label)
        self.splitter.addWidget(box)

        detail_box = QGroupBox('選択ノード詳細')
        detail_layout = QVBoxLayout(detail_box)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        detail_layout.addWidget(self.detail)
        self.splitter.addWidget(detail_box)
        self.splitter.setStretchFactor(0, 5)
        self.splitter.setStretchFactor(1, 4)

        self.store.nodes_changed.connect(self._refresh_table)
        self.ledger_service.ledger_changed.connect(self._update_detail)
        self._refresh_table()

    @staticmethod
    def _region_prefix(node) -> str:
        long_name = (node.long_name or '').strip()
        if '_' in long_name:
            return long_name.split('_', 1)[0]
        return node.node_id[:5].upper()

    @staticmethod
    def _role(node) -> str:
        raw = node.raw or {}
        return str(raw.get('role') or raw.get('user', {}).get('role') or 'CLIENT')

    @staticmethod
    def _position_precision(node) -> str:
        if node.latitude is None or node.longitude is None:
            return 'unknown'
        return 'exact'

    def _node_counts(self, node_id: str) -> tuple[int, int]:
        incidents = self.ledger_service.list_incidents_for_node(node_id, limit=9999)
        messages = self.ledger_service.list_messages_for_node(node_id, limit=9999)
        return len(incidents), len(messages)

    def _filtered_nodes(self):
        query = self.search_edit.text().strip().casefold()
        pos_mode = self.pos_filter.currentText()
        nodes = list(self.store.state.nodes.values())
        nodes.sort(key=lambda x: (x.last_heard, x.node_id), reverse=True)
        if query:
            nodes = [
                node for node in nodes
                if query in node.node_id.casefold()
                or query in node.short_name.casefold()
                or query in node.long_name.casefold()
                or query in self._region_prefix(node).casefold()
            ]
        if pos_mode == 'with-pos':
            nodes = [node for node in nodes if node.latitude is not None and node.longitude is not None]
        elif pos_mode == 'no-pos':
            nodes = [node for node in nodes if node.latitude is None or node.longitude is None]
        return nodes

    def _selected_node(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        node_id = str(item.data(Qt.ItemDataRole.UserRole) or item.text() or '').strip()
        if not node_id:
            return None
        self._selected_node_id = node_id
        return self.store.state.nodes.get(node_id)

    def _send_dm_to_selected(self) -> None:
        node = self._selected_node()
        if node is None:
            self.store.set_error('ノード一覧から1台選択してください')
            return
        label = node.long_name or node.short_name or node.node_id
        self.dm_requested.emit(node.node_id, label)

    def _update_detail(self) -> None:
        node = self._selected_node()
        if node is None:
            self.detail.setPlainText('ノードなし')
            return
        self.node_selected.emit(node.node_id)
        incidents = self.ledger_service.list_incidents_for_node(node.node_id, limit=10)
        messages = self.ledger_service.list_messages_for_node(node.node_id, limit=10)
        incident_lines = [f"- {item.incident_id} [{item.current_status}]" for item in incidents] or ['- なし']
        message_lines = [f"- {item.incident_id} {item.seq} {item.direction} {item.report_time}" for item in messages] or ['- なし']
        lines = [
            f'ノードID        : {node.node_id}',
            f'短縮名          : {node.short_name}',
            f'正式名          : {node.long_name}',
            f'地域Prefix      : {self._region_prefix(node)}',
            f'役割            : {self._role(node)}',
            f'位置精度        : {self._position_precision(node)}',
            f'Incident Count  : {len(incidents)}',
            f'Message Count   : {len(messages)}',
            f'最終受信        : {node.last_heard}',
            f'電池            : {node.battery_level}',
            f'RSSI            : {node.rssi}',
            f'SNR             : {node.snr}',
            f'Lat             : {node.latitude if node.latitude is not None else ""}',
            f'Lon             : {node.longitude if node.longitude is not None else ""}',
            '',
            '[関連案件]',
            *incident_lines,
            '',
            '[関連メッセージ]',
            *message_lines,
        ]
        self.detail.setPlainText('\n'.join(lines))

    def _refresh_table(self) -> None:
        self.status_label.setText('読込中...')
        try:
            self._nodes = self._filtered_nodes()
        except Exception as exc:
            self._nodes = []
            self.table.setRowCount(0)
            self.empty_label.setVisible(False)
            self.detail.setPlainText('読込失敗')
            self.status_label.setText(f'読込失敗: {exc}')
            return
        previous_selected = self._selected_node_id
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self._nodes))
        selected_row = -1
        for row, node in enumerate(self._nodes):
            incident_count, message_count = self._node_counts(node.node_id)
            values = [
                node.node_id, node.short_name, node.long_name, self._region_prefix(node), self._role(node), node.last_heard,
                self._position_precision(node), str(incident_count), str(message_count), node.battery_level, node.rssi,
                '' if node.latitude is None else f'{node.latitude:.6f}',
                '' if node.longitude is None else f'{node.longitude:.6f}',
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, node.node_id)
                self.table.setItem(row, col, item)
            if node.node_id == previous_selected:
                selected_row = row
        self.table.setSortingEnabled(True)
        self.table.resizeColumnsToContents()
        self.empty_label.setVisible(not self._nodes)
        if selected_row >= 0:
            self.table.selectRow(selected_row)
            self.table.setCurrentCell(selected_row, 0)
        elif self._nodes:
            self.table.selectRow(0)
            self.table.setCurrentCell(0, 0)
        self._update_detail()
        self.status_label.setText('ノードなし' if not self._nodes else f'読込件数: {len(self._nodes)}')


    def get_ui_state(self) -> dict:
        return {
            'search': self.search_edit.text().strip(),
            'pos_filter': self.pos_filter.currentText(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('search'):
            self.search_edit.setText(state['search'])
        if state.get('pos_filter'):
            self.pos_filter.setCurrentText(state['pos_filter'])
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self._refresh_table()
