from __future__ import annotations

from collections import Counter
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class AuditTab(QWidget):
    def __init__(self, audit_service, device_ref_getter, admin_guard=None) -> None:
        super().__init__()
        self.audit_service = audit_service
        self.device_ref_getter = device_ref_getter
        self.admin_guard = admin_guard

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        summary_box = QGroupBox('監査サマリ')
        summary_layout = QVBoxLayout(summary_box)
        self.device_label = QLabel('-')
        self.review_text = QTextEdit(); self.review_text.setReadOnly(True)
        self.review_text.setMinimumHeight(120)
        self.metrics_text = QTextEdit(); self.metrics_text.setReadOnly(True)
        self.metrics_text.setMinimumHeight(120)
        summary_layout.addWidget(self.device_label)
        summary_layout.addWidget(self.review_text)
        summary_layout.addWidget(self.metrics_text)
        root.addWidget(summary_box)

        filter_box = QGroupBox('監査フィルタ')
        filter_layout = QVBoxLayout(filter_box)
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        self.event_type_edit = QLineEdit(); self.event_type_edit.setPlaceholderText('イベント種別で絞り込み')
        self.text_filter_edit = QLineEdit(); self.text_filter_edit.setPlaceholderText('対象 / 概要 / payload 検索')
        row1.addWidget(QLabel('種別'))
        row1.addWidget(self.event_type_edit)
        row1.addWidget(QLabel('検索'))
        row1.addWidget(self.text_filter_edit, 1)
        self.apply_filter_btn = QPushButton('絞り込み')
        self.apply_filter_btn.clicked.connect(self.refresh)
        self.export_btn = QPushButton('監査TSV出力')
        self.export_btn.clicked.connect(self._export_events)
        self.export_devices_btn = QPushButton('Device TSV出力')
        self.export_devices_btn.clicked.connect(self._export_devices)
        self.export_snapshots_btn = QPushButton('Snapshot TSV出力')
        self.export_snapshots_btn.clicked.connect(self._export_snapshots)
        self.verify_chain_btn = QPushButton('監査整合確認')
        self.verify_chain_btn.clicked.connect(self._verify_chain)
        self.rebuild_chain_btn = QPushButton('チェーン再構築')
        self.rebuild_chain_btn.clicked.connect(self._rebuild_chain)
        row2.addStretch(1)
        row2.addWidget(self.apply_filter_btn)
        row2.addWidget(self.export_btn)
        row2.addWidget(self.export_devices_btn)
        row2.addWidget(self.export_snapshots_btn)
        row2.addWidget(self.verify_chain_btn)
        row2.addWidget(self.rebuild_chain_btn)
        filter_layout.addLayout(row1)
        filter_layout.addLayout(row2)
        root.addWidget(filter_box)

        self.splitter = QSplitter()
        root.addWidget(self.splitter, 1)

        self.tabs = QTabWidget()
        self.splitter.addWidget(self.tabs)

        events_page = QWidget()
        events_layout = QVBoxLayout(events_page)
        self.events_empty_label = QLabel('イベントなし')
        events_layout.addWidget(self.events_empty_label)
        self.events_table = QTableWidget(0, 5)
        self.events_table.setHorizontalHeaderLabels(['時刻', 'イベント', '種別', '対象', '概要'])
        self.events_table.horizontalHeader().setStretchLastSection(True)
        self.events_table.itemSelectionChanged.connect(self._show_selected_event)
        events_layout.addWidget(self.events_table)
        self.tabs.addTab(events_page, 'イベント')

        devices_page = QWidget()
        devices_layout = QVBoxLayout(devices_page)
        self.devices_empty_label = QLabel('端末台帳なし')
        devices_layout.addWidget(self.devices_empty_label)
        self.devices_table = QTableWidget(0, 6)
        self.devices_table.setHorizontalHeaderLabels(['端末', '接続', '対象', '状態', '最終確認', '確認済み'])
        self.devices_table.horizontalHeader().setStretchLastSection(True)
        self.devices_table.itemSelectionChanged.connect(self._show_selected_device)
        devices_layout.addWidget(self.devices_table)
        self.tabs.addTab(devices_page, '端末')

        snapshots_page = QWidget()
        snapshots_layout = QVBoxLayout(snapshots_page)
        self.snapshots_empty_label = QLabel('スナップショットなし')
        snapshots_layout.addWidget(self.snapshots_empty_label)
        self.snapshots_table = QTableWidget(0, 5)
        self.snapshots_table.setHorizontalHeaderLabels(['時刻', '端末', '種別', '備考', 'Payload'])
        self.snapshots_table.horizontalHeader().setStretchLastSection(True)
        self.snapshots_table.itemSelectionChanged.connect(self._show_selected_snapshot)
        snapshots_layout.addWidget(self.snapshots_table)
        self.tabs.addTab(snapshots_page, 'スナップショット')

        detail_box = QGroupBox('詳細')
        detail_layout = QVBoxLayout(detail_box)
        self.detail_text = QTextEdit(); self.detail_text.setReadOnly(True)
        detail_layout.addWidget(self.detail_text)
        self.splitter.addWidget(detail_box)
        self.splitter.setStretchFactor(0, 5)
        self.splitter.setStretchFactor(1, 4)

        self.audit_service.changed.connect(self.refresh)
        self.refresh()

    def set_admin_capabilities(self, enabled: bool) -> None:
        for widget in [self.export_snapshots_btn, self.rebuild_chain_btn]:
            widget.setEnabled(enabled)
            widget.setToolTip('管理モードで利用できます。' if not enabled else '')

    def _require_admin(self, action_label: str) -> bool:
        if self.admin_guard is None:
            return True
        return bool(self.admin_guard(action_label))

    def refresh(self) -> None:
        self.status_label.setText('読込中...')
        try:
            device_ref = self.device_ref_getter()
            self.device_label.setText(f'対象端末: {device_ref}')
            review = self.audit_service.latest_review(device_id=device_ref)
            self.review_text.setPlainText(review)
            events = self.audit_service.list_events(limit=500, event_type=self.event_type_edit.text().strip(), text=self.text_filter_edit.text().strip())
            self.events_empty_label.setVisible(not events)
            self.events_table.setVisible(bool(events))
            self.events_table.setRowCount(len(events))
            for row, item in enumerate(events):
                values = [item['created_at'], item['event_type'], item['object_type'], item['object_id'], item['summary']]
                for col, value in enumerate(values):
                    self.events_table.setItem(row, col, QTableWidgetItem(str(value)))
            self.events_table.resizeColumnsToContents()

            devices = self.audit_service.list_devices(limit=200)
            self.devices_empty_label.setVisible(not devices)
            self.devices_table.setVisible(bool(devices))
            self.devices_table.setRowCount(len(devices))
            for row, item in enumerate(devices):
                values = [item['device_id'], item['transport_kind'], item['target'], item['status'], item['last_seen'], item['last_verified']]
                for col, value in enumerate(values):
                    self.devices_table.setItem(row, col, QTableWidgetItem(str(value)))
            self.devices_table.resizeColumnsToContents()

            snapshots = self.audit_service.list_snapshots(device_id=device_ref, limit=200)
            self.snapshots_empty_label.setVisible(not snapshots)
            self.snapshots_table.setVisible(bool(snapshots))
            self.snapshots_table.setRowCount(len(snapshots))
            for row, item in enumerate(snapshots):
                payload_preview = str(item['payload_json'])[:80]
                values = [item['created_at'], item['device_id'], item['snapshot_kind'], item['note'], payload_preview]
                for col, value in enumerate(values):
                    self.snapshots_table.setItem(row, col, QTableWidgetItem(str(value)))
            self.snapshots_table.resizeColumnsToContents()

            counts = Counter(item['event_type'] for item in events)
            chain = self.audit_service.verify_hash_chain()
            lines = [
                f"Audit Chain       : {'OK' if chain.get('ok') else 'NG'}",
                f"Chain Checked     : {chain.get('checked', 0)}",
                f"Bad Event ID      : {chain.get('bad_event_id') or '-'}",
                '',
                f'Visible Events    : {len(events)}',
                f'Visible Devices   : {len(devices)}',
                f'Visible Snapshots : {len(snapshots)}',
                '',
                '[event_type counts]',
            ]
            for key, value in sorted(counts.items()):
                lines.append(f'{key}: {value}')
            self.metrics_text.setPlainText('\n'.join(lines))
            self._events = events
            self._devices = devices
            self._snapshots = snapshots
            self.status_label.setText('')
        except Exception as exc:
            self.status_label.setText(f'読込失敗: {exc}')


    def _show_selected_event(self) -> None:
        row = self.events_table.currentRow()
        if row < 0 or row >= len(getattr(self, '_events', [])):
            return
        item = self._events[row]
        lines = [
            f"created_at : {item['created_at']}",
            f"event_type : {item['event_type']}",
            f"object_type: {item['object_type']}",
            f"object_id  : {item['object_id']}",
            f"summary    : {item['summary']}",
            '',
            '[payload]',
            str(item['payload_json']),
        ]
        self.detail_text.setPlainText('\n'.join(lines))

    def _show_selected_device(self) -> None:
        row = self.devices_table.currentRow()
        if row < 0 or row >= len(getattr(self, '_devices', [])):
            return
        item = self._devices[row]
        latest = self.audit_service.latest_snapshot(snapshot_kind='actual', device_id=item['device_id'])
        lines = [
            f"device_id      : {item['device_id']}",
            f"transport_kind : {item['transport_kind']}",
            f"target         : {item['target']}",
            f"status         : {item['status']}",
            f"last_seen      : {item['last_seen']}",
            f"last_verified  : {item['last_verified']}",
            '',
            '[latest snapshot]',
            str(latest['payload_json']) if latest else 'none',
        ]
        self.detail_text.setPlainText('\n'.join(lines))

    def _show_selected_snapshot(self) -> None:
        row = self.snapshots_table.currentRow()
        if row < 0 or row >= len(getattr(self, '_snapshots', [])):
            return
        item = self._snapshots[row]
        lines = [
            f"created_at    : {item['created_at']}",
            f"device_id     : {item['device_id']}",
            f"snapshot_kind : {item['snapshot_kind']}",
            f"note          : {item['note']}",
            '',
            '[payload]',
            str(item['payload_json']),
        ]
        self.detail_text.setPlainText('\n'.join(lines))

    def _export_events(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, '監査TSV出力', 'audit_events.tsv', 'TSV Files (*.tsv)')
        if not path:
            return
        self.audit_service.export_events_tsv(Path(path), limit=5000, event_type=self.event_type_edit.text().strip(), text=self.text_filter_edit.text().strip())

    def _export_devices(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'Device TSV出力', 'device_ledger.tsv', 'TSV Files (*.tsv)')
        if not path:
            return
        self.audit_service.export_devices_tsv(Path(path), limit=2000)

    def _export_snapshots(self) -> None:
        if not self._require_admin('スナップショットTSV出力'):
            return
        path, _ = QFileDialog.getSaveFileName(self, 'Snapshot TSV出力', 'config_snapshots.tsv', 'TSV Files (*.tsv)')
        if not path:
            return
        self.audit_service.export_snapshots_tsv(Path(path), device_id=self.device_ref_getter(), limit=2000)

    def _verify_chain(self) -> None:
        result = self.audit_service.verify_hash_chain()
        self.detail_text.setPlainText(f"Audit Chain: {'OK' if result.get('ok') else 'NG'}\nChecked: {result.get('checked', 0)}\nBad Event ID: {result.get('bad_event_id') or '-'}")
        self.refresh()

    def _rebuild_chain(self) -> None:
        if not self._require_admin('監査チェーン再構築'):
            return
        result = self.audit_service.rebuild_hash_chain()
        self.detail_text.setPlainText(f"監査チェーンを再構築しました。\nRebuilt: {result.get('rebuilt', 0)}")
        self.refresh()


    def get_ui_state(self) -> dict:
        return {
            'event_type': self.event_type_edit.text().strip(),
            'text_filter': self.text_filter_edit.text().strip(),
            'tab_index': self.tabs.currentIndex(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('event_type'):
            self.event_type_edit.setText(state['event_type'])
        if state.get('text_filter'):
            self.text_filter_edit.setText(state['text_filter'])
        if state.get('tab_index') is not None:
            self.tabs.setCurrentIndex(int(state['tab_index']))
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self.refresh()
