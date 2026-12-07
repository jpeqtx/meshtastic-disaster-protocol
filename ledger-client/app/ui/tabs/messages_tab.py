from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.store import AppStore
from app.ui.widgets import NoWheelComboBox, NoWheelSpinBox


class MessagesTab(QWidget):
    def __init__(self, service, store: AppStore) -> None:
        super().__init__()
        self.service = service
        self.store = store

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.splitter, 1)

        compose_box = QGroupBox('送信')
        compose_layout = QVBoxLayout(compose_box)
        compose_form = QVBoxLayout()
        self.destination = QLineEdit('^all')
        self.destination_info = QLabel('現在: ブロードキャスト')
        self.destination_node_combo = NoWheelComboBox()
        self.destination_node_combo.currentIndexChanged.connect(self._apply_selected_node_destination)
        self.channel = NoWheelSpinBox()
        self.channel.setRange(0, 7)
        self.message = QTextEdit()
        self.message.setMinimumHeight(140)
        self.message.textChanged.connect(self._update_byte_counter)
        self.byte_counter = QLabel('200/200')
        compose_form.addWidget(QLabel('宛先'))
        compose_form.addWidget(self.destination)
        compose_form.addWidget(self.destination_info)
        compose_form.addWidget(QLabel('取得済みノードから選択'))
        compose_form.addWidget(self.destination_node_combo)
        compose_form.addWidget(QLabel('チャンネル'))
        compose_form.addWidget(self.channel)
        compose_form.addWidget(QLabel('本文'))
        compose_form.addWidget(self.message, 1)
        compose_form.addWidget(self.byte_counter)
        compose_layout.addLayout(compose_form)
        btn_row = QHBoxLayout()
        self.broadcast_button = QPushButton('ブロードキャスト')
        self.broadcast_button.clicked.connect(self.set_broadcast_destination)
        self.refresh_nodes_button = QPushButton('ノード候補更新')
        self.refresh_nodes_button.clicked.connect(self._reload_node_destinations)
        self.send_button = QPushButton('送信')
        self.send_button.clicked.connect(self._send)
        btn_row.addWidget(self.broadcast_button)
        btn_row.addWidget(self.refresh_nodes_button)
        btn_row.addStretch(1)
        btn_row.addWidget(self.send_button)
        compose_layout.addLayout(btn_row)
        self.splitter.addWidget(compose_box)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel('表示チャンネル'))
        self.history_channel_filter = NoWheelComboBox()
        self.history_channel_filter.addItem('全ch', -1)
        for idx in range(8):
            self.history_channel_filter.addItem(f'ch{idx}', idx)
        self.history_channel_filter.currentIndexChanged.connect(self._refresh_histories)
        filter_row.addWidget(self.history_channel_filter)
        filter_row.addStretch(1)
        right_layout.addLayout(filter_row)

        self.history_tabs = QTabWidget()

        recv_box = QGroupBox('受信履歴')
        recv_layout = QVBoxLayout(recv_box)
        self.recv_empty_label = QLabel('受信履歴なし')
        recv_layout.addWidget(self.recv_empty_label)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(['時刻', '送信元', '宛先', 'Ch', '解析', '本文'])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.itemSelectionChanged.connect(self._show_selected)
        recv_layout.addWidget(self.table)
        self.history_tabs.addTab(recv_box, '受信')

        sent_box = QGroupBox('送信履歴')
        sent_layout = QVBoxLayout(sent_box)
        self.sent_empty_label = QLabel('送信履歴なし')
        sent_layout.addWidget(self.sent_empty_label)
        self.sent_table = QTableWidget(0, 6)
        self.sent_table.setHorizontalHeaderLabels(['時刻', '宛先', 'Ch', '解析', 'ACK', '本文'])
        self.sent_table.horizontalHeader().setStretchLastSection(True)
        self.sent_table.setAlternatingRowColors(True)
        self.sent_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sent_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.sent_table.itemSelectionChanged.connect(self._show_selected)
        sent_layout.addWidget(self.sent_table)
        self.history_tabs.addTab(sent_box, '送信')

        right_layout.addWidget(self.history_tabs, 2)

        detail_box = QGroupBox('選択メッセージ詳細')
        detail_layout = QVBoxLayout(detail_box)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        detail_layout.addWidget(self.detail)
        right_layout.addWidget(detail_box, 1)
        self.splitter.addWidget(right)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 5)

        self.store.packets_changed.connect(self._refresh_table)
        self.store.sent_messages_changed.connect(self._refresh_sent_table)
        self.store.nodes_changed.connect(self._reload_node_destinations)
        self.history_tabs.currentChanged.connect(self._show_selected)
        self._refresh_histories()
        self._reload_node_destinations()
        self._update_byte_counter()

    def get_ui_state(self) -> dict:
        return {
            'destination': self.destination.text().strip(),
            'destination_info': self.destination_info.text(),
            'channel': int(self.channel.value()),
            'splitter_sizes': self.splitter.sizes(),
            'history_tab': int(self.history_tabs.currentIndex()),
            'history_channel_filter': int(self.history_channel_filter.currentData()),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('destination'):
            self.destination.setText(state['destination'])
        if state.get('destination_info'):
            self.destination_info.setText(state['destination_info'])
        if state.get('channel') is not None:
            self.channel.setValue(int(state['channel']))
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        if state.get('history_tab') is not None:
            self.history_tabs.setCurrentIndex(int(state['history_tab']))
        if state.get('history_channel_filter') is not None:
            value = int(state['history_channel_filter'])
            idx = self.history_channel_filter.findData(value)
            if idx >= 0:
                self.history_channel_filter.setCurrentIndex(idx)

    def _reload_node_destinations(self) -> None:
        current = self.destination.text().strip() or '^all'
        self.destination_node_combo.blockSignals(True)
        self.destination_node_combo.clear()
        self.destination_node_combo.addItem('ブロードキャスト (^all)', '^all')
        nodes = sorted(self.store.state.nodes.values(), key=lambda n: (n.short_name or n.long_name or n.node_id))
        for node in nodes:
            label = node.short_name or node.long_name or node.node_id
            self.destination_node_combo.addItem(f'{label} ({node.node_id})', node.node_id)
        idx = self.destination_node_combo.findData(current)
        if idx >= 0:
            self.destination_node_combo.setCurrentIndex(idx)
        self.destination_node_combo.blockSignals(False)

    def _apply_selected_node_destination(self) -> None:
        destination_id = str(self.destination_node_combo.currentData() or '^all')
        label = self.destination_node_combo.currentText() or destination_id
        if destination_id == '^all':
            self.set_broadcast_destination()
        else:
            self.set_direct_destination(destination_id, label)

    def set_broadcast_destination(self) -> None:
        self.destination.setText('^all')
        self.destination_info.setText('現在: ブロードキャスト')

    def set_direct_destination(self, destination_id: str, label: str = '') -> None:
        self.destination.setText(destination_id)
        self.destination_info.setText(f'現在: {label or destination_id}')

    @staticmethod
    def _message_bytes(text: str) -> int:
        return len(text.encode('utf-8'))

    def _update_byte_counter(self) -> None:
        remaining = 200 - self._message_bytes(self.message.toPlainText())
        self.byte_counter.setText(f'{remaining}/200')
        if remaining < 0:
            self.byte_counter.setStyleSheet('color:#ef4444; font-weight:700;')
        else:
            self.byte_counter.setStyleSheet('')

    def _send(self) -> None:
        from datetime import datetime
        from app.features.short_report.parser import parse_short_report
        text = self.message.toPlainText().strip()
        if not text:
            self.store.set_error('送信本文が空です')
            return
        if self._message_bytes(text) > 200:
            self.store.set_error('本文が200バイトを超えています')
            return
        destination = self.destination.text().strip() or '^all'
        channel = int(self.channel.value())
        ok = self.service.send_text(text=text, channel_index=channel, destination_id=destination)
        if ok:
            parsed = parse_short_report(text)
            from app.models import SentMessageSummary
            self.store.add_sent_message(SentMessageSummary(
                tx_time=datetime.now().strftime('%Y/%m/%d %H:%M:%S'),
                destination_id=destination,
                channel=channel,
                text=text,
                parse_state='短報' if parsed else '一般',
                ack_state='未確認',
                incident_id=str(parsed.get('incident_id', '')) if parsed else '',
                seq=str(parsed.get('seq', '')) if parsed else '',
                raw={'direction': 'outbound'},
            ))
            self.message.clear()

    def _selected_history_channel(self) -> int:
        data = self.history_channel_filter.currentData()
        try:
            return int(data)
        except Exception:
            return -1

    def _refresh_histories(self) -> None:
        self.status_label.setText('読込中...')
        try:
            self._refresh_table()
            self._refresh_sent_table()
            self.status_label.setText('')
        except Exception as exc:
            self.status_label.setText(f'読込失敗: {exc}')

    def _refresh_table(self) -> None:
        channel_filter = self._selected_history_channel()
        packets = [p for p in self.store.state.packets if channel_filter < 0 or int(p.channel) == channel_filter]
        self._visible_packets = packets
        self.table.setRowCount(len(packets))
        for row, packet in enumerate(packets):
            values = [packet.rx_time, packet.from_id, packet.to_id, str(packet.channel), packet.parse_state or '', packet.text]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row)
                self.table.setItem(row, col, item)
        self.recv_empty_label.setVisible(not packets)
        self.table.setVisible(bool(packets))
        self.table.resizeColumnsToContents()
        self._show_selected()

    def _refresh_sent_table(self) -> None:
        channel_filter = self._selected_history_channel()
        items = [m for m in self.store.state.sent_messages if channel_filter < 0 or int(m.channel) == channel_filter]
        self._visible_sent_messages = items
        self.sent_table.setRowCount(len(items))
        for row, msg in enumerate(items):
            values = [msg.tx_time, msg.destination_id, str(msg.channel), msg.parse_state or '', msg.ack_state or '', msg.text]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row)
                self.sent_table.setItem(row, col, item)
        self.sent_empty_label.setVisible(not items)
        self.sent_table.setVisible(bool(items))
        self.sent_table.resizeColumnsToContents()
        self._show_selected()

    def _show_selected(self) -> None:
        row = self.table.currentRow()
        packets = getattr(self, '_visible_packets', self.store.state.packets)
        if row < 0 or row >= len(packets):
            self.detail.clear()
            return
        packet = packets[row]
        lines = [
            f'受信時刻 : {packet.rx_time}',
            f'送信元   : {packet.from_id}',
            f'宛先     : {packet.to_id}',
            f'Ch       : {packet.channel}',
            f'解析状態 : {packet.parse_state or ""}',
            '',
            '[本文]',
            packet.text,
            '',
            '[RAW]',
            str(packet.raw),
        ]
        self.detail.setPlainText('\n'.join(lines))
