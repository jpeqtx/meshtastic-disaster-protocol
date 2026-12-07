from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QSplitter, QStackedWidget, QVBoxLayout, QWidget, QTextEdit
)

from app.store import AppStore
from app.ui.widgets import NoWheelComboBox, NoWheelSpinBox


class ConnectTab(QWidget):
    connect_requested = Signal(dict)
    disconnect_requested = Signal()

    def __init__(self, service, store: AppStore) -> None:
        super().__init__()
        self.service = service
        self.store = store

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.splitter = QSplitter()
        root.addWidget(self.splitter, 1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        info = QLabel('Meshtastic 接続先を選んで接続します。実機なしなら run.py --mock で確認できます。')
        self.status_banner = QLabel('読込中...')
        info.setWordWrap(True)
        left_layout.addWidget(info)
        left_layout.addWidget(self.status_banner)

        type_box = QGroupBox('接続方式')
        type_layout = QVBoxLayout(type_box)
        self.conn_type = NoWheelComboBox()
        self.conn_type.addItems(['Serial', 'TCP', 'BLE'])
        self.conn_type.currentIndexChanged.connect(self._on_connection_type_changed)
        type_layout.addWidget(self.conn_type)
        left_layout.addWidget(type_box)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_serial_page())
        self.stack.addWidget(self._build_tcp_page())
        self.stack.addWidget(self._build_ble_page())
        left_layout.addWidget(self.stack)

        button_row = QHBoxLayout()
        self.refresh_button = QPushButton('再読込')
        self.refresh_button.clicked.connect(self.refresh_targets)
        self.connect_button = QPushButton('接続')
        self.connect_button.clicked.connect(self.connect_selected)
        self.heartbeat_button = QPushButton('疎通確認')
        self.heartbeat_button.clicked.connect(self._send_heartbeat)
        self.disconnect_button = QPushButton('切断')
        self.disconnect_button.clicked.connect(self._disconnect_selected)
        button_row.addWidget(self.refresh_button)
        button_row.addStretch(1)
        button_row.addWidget(self.connect_button)
        button_row.addWidget(self.heartbeat_button)
        button_row.addWidget(self.disconnect_button)
        left_layout.addLayout(button_row)
        self.splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        status_box = QGroupBox('状態')
        status_layout = QFormLayout(status_box)
        self.status_label = QLabel('未接続')
        self.target_label = QLabel('-')
        self.node_count_label = QLabel('0')
        status_layout.addRow('接続状態', self.status_label)
        status_layout.addRow('対象', self.target_label)
        status_layout.addRow('ノード数', self.node_count_label)
        right_layout.addWidget(status_box)

        summary_box = QGroupBox('接続先ノード / ローカル端末')
        summary_layout = QVBoxLayout(summary_box)
        self.node_summary = QTextEdit()
        self.node_summary.setReadOnly(True)
        self.node_summary.setMinimumHeight(180)
        summary_layout.addWidget(self.node_summary)
        right_layout.addWidget(summary_box)

        hint_box = QGroupBox('接続ヒント')
        hint_layout = QVBoxLayout(hint_box)
        self.hint = QTextEdit()
        self.hint.setReadOnly(True)
        self.hint.setMinimumHeight(180)
        self.hint.setPlainText('Serial: 端末接続で最優先。\nTCP: 既存サービスに接続。\nBLE: 近距離接続。\n\n接続後は台帳・短報・RFL を中心に運用します。')
        hint_layout.addWidget(self.hint)
        right_layout.addWidget(hint_box, 1)
        self.splitter.addWidget(right)
        self.splitter.setStretchFactor(0, 4)
        self.splitter.setStretchFactor(1, 3)

        self.store.connection_changed.connect(self._refresh_view)
        self.store.nodes_changed.connect(self._refresh_view)
        self.refresh_targets()
        self._refresh_view()

    def _build_serial_page(self) -> QWidget:
        page = QWidget()
        layout = QFormLayout(page)
        self.serial_combo = NoWheelComboBox()
        layout.addRow('シリアルポート', self.serial_combo)
        return page

    def _build_tcp_page(self) -> QWidget:
        page = QWidget()
        layout = QFormLayout(page)
        self.tcp_host = QLineEdit('localhost')
        self.tcp_port = NoWheelSpinBox()
        self.tcp_port.setRange(1, 65535)
        self.tcp_port.setValue(4403)
        layout.addRow('ホスト', self.tcp_host)
        layout.addRow('ポート', self.tcp_port)
        return page

    def _build_ble_page(self) -> QWidget:
        page = QWidget()
        layout = QFormLayout(page)
        self.ble_combo = NoWheelComboBox()
        self.ble_combo.setEditable(True)
        self.ble_combo.setInsertPolicy(NoWheelComboBox.NoInsert)
        self.ble_combo.setPlaceholderText('空欄なら自動検出')
        layout.addRow('BLE', self.ble_combo)
        return page

    def _on_connection_type_changed(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.refresh_targets()

    def refresh_targets(self) -> None:
        self.status_banner.setText('読込中...')
        current_type = self.conn_type.currentText()
        try:
            if current_type == 'Serial':
                current = self.serial_combo.currentText()
                ports = self.service.list_serial_ports()
                self.serial_combo.clear()
                self.serial_combo.addItems(ports)
                if current:
                    idx = self.serial_combo.findText(current)
                    if idx >= 0:
                        self.serial_combo.setCurrentIndex(idx)
                self.status_banner.setText('シリアルポートなし' if not ports else f'シリアル候補: {len(ports)}')
            elif current_type == 'BLE':
                current = self.ble_combo.currentText()
                devices = self.service.list_ble_devices()
                self.ble_combo.clear()
                self.ble_combo.addItems(devices)
                if current:
                    idx = self.ble_combo.findText(current)
                    if idx >= 0:
                        self.ble_combo.setCurrentIndex(idx)
                    else:
                        self.ble_combo.setEditText(current)
                self.status_banner.setText('BLE候補なし' if not devices else f'BLE候補: {len(devices)}')
            else:
                self.status_banner.setText('TCP 接続先を入力してください')
        except Exception as exc:
            self.status_banner.setText(f'読込失敗: {exc}')

    def connect_selected(self, background: bool = False) -> None:
        if not background:
            self.connect_requested.emit(self.get_ui_state())
        current = self.conn_type.currentText()
        if current == 'Serial':
            self.service.connect_serial(self.serial_combo.currentText() or None)
        elif current == 'TCP':
            self.service.connect_tcp(self.tcp_host.text().strip() or 'localhost', int(self.tcp_port.value()))
        elif current == 'BLE':
            self.service.connect_ble(self.ble_combo.currentText().strip() or None)

    def get_ui_state(self) -> dict:
        return {
            'connection_type': self.conn_type.currentText(),
            'serial_port': self.serial_combo.currentText(),
            'tcp_host': self.tcp_host.text().strip(),
            'tcp_port': int(self.tcp_port.value()),
            'ble_target': self.ble_combo.currentText().strip(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        conn_type = state.get('connection_type')
        if conn_type in ('Serial', 'TCP', 'BLE'):
            self.conn_type.setCurrentText(conn_type)
        self.refresh_targets()
        if state.get('serial_port'):
            self.serial_combo.setCurrentText(state['serial_port'])
        if state.get('tcp_host'):
            self.tcp_host.setText(state['tcp_host'])
        if state.get('tcp_port'):
            self.tcp_port.setValue(int(state['tcp_port']))
        if state.get('ble_target'):
            self.ble_combo.setEditText(state['ble_target'])
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])

    def _refresh_view(self) -> None:
        conn = self.store.state.connection
        self.status_label.setText(conn.status_text)
        self.target_label.setText(str(conn.target or '-'))
        nodes = list(self.store.state.nodes.values())
        self.node_count_label.setText(str(len(nodes)))
        lines = []
        try:
            local_summary = getattr(self.service, 'get_local_node_summary', lambda: None)()
        except Exception:
            local_summary = None
        try:
            home = self.service.get_local_map_position()
        except Exception:
            home = None
        if local_summary:
            lines.extend([
                '[ローカル端末]',
                f"ノードID   : {local_summary.get('node_id', '')}",
                f"短縮名     : {local_summary.get('short_name', '')}",
                f"正式名     : {local_summary.get('long_name', '')}",
                f"最終受信   : {local_summary.get('last_heard', '')}",
                '',
            ])
        if home:
            lines.extend([
                '[ローカル端末位置]',
                f"緯度       : {home.get('latitude')}",
                f"経度       : {home.get('longitude')}",
                f"ラベル     : {home.get('label', '')}",
                '',
            ])
        if nodes:
            lines.append('[取得済みノード]')
            for node in nodes[:8]:
                lines.append(f"- {node.node_id} / {node.short_name or node.long_name} / {node.last_heard}")
        else:
            lines.append('取得済みノードなし')
        self.node_summary.setPlainText('\n'.join(lines))
        if conn.status_text == '未接続' and not nodes:
            self.status_banner.setText('接続待ち')


    def _send_heartbeat(self) -> None:
        sender = getattr(self.service, 'send_heartbeat', None)
        if not callable(sender):
            self.status_banner.setText('疎通確認未対応')
            return
        try:
            ok = bool(sender())
        except Exception as exc:
            self.status_banner.setText(f'疎通確認失敗: {exc}')
            return
        self.status_banner.setText('疎通確認送信' if ok else '疎通確認失敗')

    def _disconnect_selected(self) -> None:
        self.disconnect_requested.emit()
        self.service.disconnect()

    def connect_using_state(self, state: dict, background: bool = False) -> None:
        self.apply_ui_state(state)
        self.connect_selected(background=background)
