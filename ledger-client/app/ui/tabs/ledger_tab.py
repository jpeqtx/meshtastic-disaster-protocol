from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QComboBox,
    QFormLayout,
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


class LedgerTab(QWidget):
    incident_selected = Signal(str)
    message_selected = Signal(str)

    def __init__(self, ledger_service, export_service) -> None:
        super().__init__()
        self.ledger_service = ledger_service
        self.export_service = export_service
        self._incidents = []
        self._messages = []
        self._duplicates = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        filter_box = QGroupBox('台帳フィルタ')
        filter_layout = QVBoxLayout(filter_box)
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        self.incident_filter = QLineEdit()
        self.incident_filter.setPlaceholderText('案件ID / 地域 / 区分')
        self.status_filter = QLineEdit()
        self.status_filter.setPlaceholderText('状態')
        self.direction_filter = QLineEdit()
        self.direction_filter.setPlaceholderText('方向')
        self.training_filter = QComboBox()
        self.training_filter.addItems(['全件', '通常のみ', '訓練のみ'])
        self.refresh_btn = QPushButton('再読込')
        self.refresh_btn.clicked.connect(self.refresh)
        self.export_btn = QPushButton('Message TSV出力')
        self.export_btn.clicked.connect(self.export_tsv)
        self.export_incidents_btn = QPushButton('Incident TSV出力')
        self.export_incidents_btn.clicked.connect(self.export_incidents_tsv)
        self.export_handoff_btn = QPushButton('引継ぎサマリ出力')
        self.export_handoff_btn.clicked.connect(self.export_handoff_summary)
        self.incident_filter.textChanged.connect(self.refresh)
        self.status_filter.textChanged.connect(self.refresh)
        self.direction_filter.textChanged.connect(self.refresh)
        self.training_filter.currentIndexChanged.connect(self.refresh)

        row1.addWidget(QLabel('検索'))
        row1.addWidget(self.incident_filter, 2)
        row1.addWidget(QLabel('Status'))
        row1.addWidget(self.status_filter, 1)
        row1.addWidget(QLabel('Direction'))
        row1.addWidget(self.direction_filter, 1)
        row2.addWidget(QLabel('Training'))
        row2.addWidget(self.training_filter)
        row2.addStretch(1)
        row2.addWidget(self.refresh_btn)
        row2.addWidget(self.export_btn)
        row2.addWidget(self.export_incidents_btn)
        row2.addWidget(self.export_handoff_btn)
        filter_layout.addLayout(row1)
        filter_layout.addLayout(row2)
        root.addWidget(filter_box)

        summary_box = QGroupBox('運用概況')
        summary_layout = QVBoxLayout(summary_box)
        self.summary_label = QLabel('集計中...')
        self.summary_label.setWordWrap(True)
        summary_layout.addWidget(self.summary_label)
        root.addWidget(summary_box)

        self.body_splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.body_splitter, 1)

        # left: incident list
        incident_box = QGroupBox('Incident Ledger')
        incident_layout = QVBoxLayout(incident_box)
        self.incident_empty_label = QLabel('案件なし')
        incident_layout.addWidget(self.incident_empty_label)
        self.incident_table = QTableWidget(0, 7)
        self.incident_table.setHorizontalHeaderLabels(['案件ID', '区分', '状態', 'SEQ', '鮮度', '要対応', '更新'])
        self.incident_table.horizontalHeader().setStretchLastSection(True)
        self.incident_table.itemSelectionChanged.connect(self._show_selected_incident)
        incident_layout.addWidget(self.incident_table)
        self.body_splitter.addWidget(incident_box)

        # right: detail tabs
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_tabs = QTabWidget()
        right_layout.addWidget(self.detail_tabs)

        self.message_empty_label = QLabel('メッセージなし')
        self.detail_tabs.addTab(self.message_empty_label, 'メッセージなし')
        self.detail_tabs.removeTab(self.detail_tabs.indexOf(self.message_empty_label))
        self.message_table = QTableWidget(0, 10)
        self.message_table.setHorizontalHeaderLabels(['ID', '案件', '方向', '訓練', 'SEQ', '優先', '状態', '動作', '確度', '報告時刻'])
        self.message_table.horizontalHeader().setStretchLastSection(True)
        self.message_table.itemSelectionChanged.connect(self._show_selected_message)
        self.detail_tabs.addTab(self.message_table, 'メッセージ')

        self.export_table = QTableWidget(0, 5)
        self.export_table.setHorizontalHeaderLabels(['ID', '案件', '方式', '対象', '作成'])
        self.export_table.horizontalHeader().setStretchLastSection(True)
        self.detail_tabs.addTab(self.export_table, 'Export')

        self.duplicate_table = QTableWidget(0, 6)
        self.duplicate_table.setHorizontalHeaderLabels(['検知時刻', 'ノード', 'SEQ', 'Canonical', '判断', '送信'])
        self.duplicate_table.horizontalHeader().setStretchLastSection(True)
        self.detail_tabs.addTab(self.duplicate_table, '重複')


        detail_page = QWidget()
        detail_page_layout = QVBoxLayout(detail_page)
        summary_box = QGroupBox('選択案件サマリ')
        summary_form = QFormLayout(summary_box)
        self.detail_incident_id = QLabel('-')
        self.detail_area = QLabel('-')
        self.detail_category = QLabel('-')
        self.detail_status = QLabel('-')
        self.detail_latest = QLabel('-')
        self.detail_policy = QLabel('-')
        for label, widget in [
            ('案件ID', self.detail_incident_id),
            ('地域', self.detail_area),
            ('区分', self.detail_category),
            ('状態', self.detail_status),
            ('最新SEQ', self.detail_latest),
            ('位置方針', self.detail_policy),
        ]:
            summary_form.addRow(label, widget)
        detail_page_layout.addWidget(summary_box)
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        detail_page_layout.addWidget(self.detail_text, 1)
        self.detail_tabs.addTab(detail_page, '詳細')

        self.body_splitter.addWidget(right_panel)
        self.body_splitter.setStretchFactor(0, 3)
        self.body_splitter.setStretchFactor(1, 5)

        self.ledger_service.ledger_changed.connect(self.refresh)
        self.refresh()

    @staticmethod
    def _freshness(iso_text: str) -> str:
        try:
            dt = datetime.fromisoformat(str(iso_text))
            age_min = max(0, int((datetime.now() - dt).total_seconds() // 60))
        except Exception:
            return '不明'
        if age_min < 30:
            return '最新'
        if age_min < 120:
            return '注意'
        return '陳旧'


    def _attention_reason(self, incident) -> str:
        reasons = []
        freshness = self._freshness(incident.updated_at)
        if freshness == '陳旧':
            reasons.append('陳旧')
        elif freshness == '注意':
            reasons.append('更新要確認')
        dups = self.ledger_service.list_duplicate_reports_for_incident(incident.incident_id, limit=100)
        if any(not str(item.get('decision', '') or '').strip() for item in dups):
            reasons.append('duplicate未処理')
        if str(incident.current_status or '').upper() == 'HLD':
            reasons.append('保留中')
        return ' / '.join(reasons) if reasons else 'なし'

    def focus_incident(self, incident_id: str) -> None:
        if not incident_id:
            return
        self.incident_filter.setText(incident_id)
        self.status_filter.clear()
        self.direction_filter.clear()
        self.training_filter.setCurrentText('all')
        self.refresh()
        for row, item in enumerate(self._incidents):
            if item.incident_id == incident_id:
                self.incident_table.selectRow(row)
                self.incident_table.setCurrentCell(row, 0)
                break

    def _incident_match(self, item) -> bool:
        q = self.incident_filter.text().strip().casefold()
        status_q = self.status_filter.text().strip().casefold()
        if q and q not in ' '.join([item.incident_id, item.area, item.category]).casefold():
            return False
        if status_q and status_q not in item.current_status.casefold():
            return False
        return True

    def _message_match(self, item) -> bool:
        q = self.incident_filter.text().strip().casefold()
        status_q = self.status_filter.text().strip().casefold()
        direction_q = self.direction_filter.text().strip().casefold()
        hay = ' '.join([item.incident_id, item.body_raw, item.status, item.action, item.node, item.destination]).casefold()
        if q and q not in hay:
            return False
        if status_q and status_q not in item.status.casefold():
            return False
        if direction_q and direction_q not in item.direction.casefold():
            return False
        mode = self.training_filter.currentText()
        if mode == '通常のみ' and getattr(item, 'is_training', 0):
            return False
        if mode == '訓練のみ' and not getattr(item, 'is_training', 0):
            return False
        return True

    def refresh(self) -> None:
        self.status_label.setText('読込中...')
        try:
            incidents = [x for x in self.ledger_service.list_incidents(limit=300) if self._incident_match(x)]
            self._incidents = incidents
            self.incident_table.setRowCount(len(incidents))
            for row, item in enumerate(incidents):
                values = [item.incident_id, item.category, item.current_status, str(item.latest_seq), self._freshness(item.updated_at), self._attention_reason(item), item.updated_at]
                for col, value in enumerate(values):
                    self.incident_table.setItem(row, col, QTableWidgetItem(value))
            self.incident_empty_label.setVisible(not incidents)
            self.incident_table.setVisible(bool(incidents))
            self.incident_table.resizeColumnsToContents()

            messages = [x for x in self.ledger_service.list_messages(limit=800) if self._message_match(x)]
            self._messages = messages
            self.message_table.setRowCount(len(messages))
            for row, item in enumerate(messages):
                values = [str(item.message_id or ''), item.incident_id, item.direction, 'Y' if getattr(item, 'is_training', 0) else '', item.seq, item.priority, item.status, item.action, item.confidence, item.report_time]
                for col, value in enumerate(values):
                    self.message_table.setItem(row, col, QTableWidgetItem(value))
            self.message_table.setVisible(bool(messages))
            self.message_table.resizeColumnsToContents()

            selected_incident = ''
            row = self.incident_table.currentRow()
            if row >= 0 and row < len(self._incidents):
                selected_incident = self._incidents[row].incident_id
            self._duplicates = self.ledger_service.list_duplicate_reports_for_incident(selected_incident, limit=100) if selected_incident else []
            self.duplicate_table.setRowCount(len(self._duplicates))
            for row_idx, item in enumerate(self._duplicates):
                values = [item.get('detected_at', ''), item.get('source_node', ''), item.get('seq', ''), item.get('proposed_canonical_id', ''), item.get('decision', ''), 'Y' if item.get('notice_sent') else '']
                for col, value in enumerate(values):
                    self.duplicate_table.setItem(row_idx, col, QTableWidgetItem(str(value)))
            self.duplicate_table.resizeColumnsToContents()

            history = self.export_service.list_history(limit=200)
            self.export_table.setRowCount(len(history))
            for row, item in enumerate(history):
                values = [str(item['export_id']), item['incident_id'], item['mode'], item['audience'], item['created_at']]
                for col, value in enumerate(values):
                    self.export_table.setItem(row, col, QTableWidgetItem(value))
            self.export_table.resizeColumnsToContents()

            freshness_counts = {'最新': 0, '注意': 0, '陳旧': 0, '不明': 0}
            for item in incidents:
                freshness_counts[self._freshness(item.updated_at)] = freshness_counts.get(self._freshness(item.updated_at), 0) + 1
            duplicate_pending = sum(1 for item in self.ledger_service.list_duplicate_reports(limit=500) if not str(item.get('decision', '') or '').strip())
            duplicate_total = len(self.ledger_service.list_duplicate_reports(limit=500))
            attention_count = sum(1 for item in incidents if self._attention_reason(item) != 'なし')
            self.summary_label.setText(
                f"案件 {len(incidents)}件 / 最新 {freshness_counts.get('最新', 0)} / 注意 {freshness_counts.get('注意', 0)} / 陳旧 {freshness_counts.get('陳旧', 0)} / 不明 {freshness_counts.get('不明', 0)} / 要対応 {attention_count}件\n"
                f"表示メッセージ {len(messages)}件 / Export {len(history)}件 / duplicate検知 {duplicate_total}件 / 未処理 {duplicate_pending}件"
            )
            self.status_label.setText('')
            self._show_selected_incident()
        except Exception as exc:
            self.status_label.setText(f'読込失敗: {exc}')


    def _show_selected_incident(self) -> None:
        row = self.incident_table.currentRow()
        if row < 0 or row >= len(self._incidents):
            return
        item = self._incidents[row]
        self.detail_incident_id.setText(item.incident_id)
        self.detail_area.setText(item.area)
        self.detail_category.setText(item.category)
        self.detail_status.setText(item.current_status)
        self.detail_latest.setText(str(item.latest_seq))
        self.detail_policy.setText(item.position_policy)
        duplicates = self.ledger_service.list_duplicate_reports_for_incident(item.incident_id, limit=50)
        lines = [
            f'Incident ID     : {item.incident_id}',
            f'Area            : {item.area}',
            f'Category        : {item.category}',
            f'Status          : {item.current_status}',
            f'Latest Seq      : {item.latest_seq}',
            f'Position Policy : {item.position_policy}',
            f'Latitude        : {item.latitude if item.latitude is not None else ""}',
            f'Longitude       : {item.longitude if item.longitude is not None else ""}',
            f'Opened          : {item.opened_at}',
            f'Updated         : {item.updated_at}',
            f'Freshness       : {self._freshness(item.updated_at)}',
            f'Attention       : {self._attention_reason(item)}',
            f'Duplicate Count : {len(duplicates)}',
        ]
        self.detail_text.setPlainText('\n'.join(lines))
        self.incident_selected.emit(item.incident_id)

    def _show_selected_message(self) -> None:
        row = self.message_table.currentRow()
        if row < 0 or row >= len(self._messages):
            return
        item = self._messages[row]
        duplicates = self.ledger_service.list_duplicate_reports_for_incident(item.incident_id, limit=50)
        lines = [
            f'Message ID    : {item.message_id}',
            f'Incident ID   : {item.incident_id}',
            f'Direction     : {item.direction}',
            f'Training      : {"yes" if getattr(item, "is_training", 0) else "no"}',
            f'Channel       : {item.channel}',
            f'Node          : {item.node}',
            f'Destination   : {item.destination}',
            f'Source Mode   : {item.source_mode}',
            f'Created       : {item.created_at}',
            '',
            '[RAW]',
            item.raw_text or item.body_raw,
            '',
            '[PLAIN]',
            item.body_plain,
            '',
            '[EXTERNAL]',
            item.body_external,
        ]
        self.detail_tabs.setCurrentIndex(2)
        self.detail_text.setPlainText('\n'.join(lines))
        self.message_selected.emit(item.incident_id)

    def export_tsv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'Message TSV出力', 'ledger_messages.tsv', 'TSV Files (*.tsv)')
        if not path:
            return
        self.ledger_service.export_messages_tsv(Path(path), limit=5000, text=self.incident_filter.text().strip(), status=self.status_filter.text().strip(), direction=self.direction_filter.text().strip(), training_mode=self.training_filter.currentText())

    def export_incidents_tsv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'Incident TSV出力', 'ledger_incidents.tsv', 'TSV Files (*.tsv)')
        if not path:
            return
        self.ledger_service.export_incidents_tsv(Path(path), limit=3000, text=self.incident_filter.text().strip(), status=self.status_filter.text().strip())


    def export_handoff_summary(self) -> None:
        row = self.incident_table.currentRow()
        if row < 0 or row >= len(self._incidents):
            return
        incident = self._incidents[row]
        path, _ = QFileDialog.getSaveFileName(self, '引継ぎサマリ出力', f'{incident.incident_id}_handoff.txt', 'Text Files (*.txt)')
        if not path:
            return
        related = [m for m in self.ledger_service.list_messages(limit=5000) if m.incident_id == incident.incident_id]
        self.export_service.export_handoff_summary(incident=incident, messages=related, path=Path(path))


    def get_ui_state(self) -> dict:
        return {
            'incident_filter': self.incident_filter.text().strip(),
            'status_filter': self.status_filter.text().strip(),
            'direction_filter': self.direction_filter.text().strip(),
            'training_filter': self.training_filter.currentText(),
            'detail_tab': self.detail_tabs.currentIndex(),
            'splitter_sizes': self.body_splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('incident_filter'):
            self.incident_filter.setText(state['incident_filter'])
        if state.get('status_filter'):
            self.status_filter.setText(state['status_filter'])
        if state.get('direction_filter'):
            self.direction_filter.setText(state['direction_filter'])
        if state.get('training_filter'):
            self.training_filter.setCurrentText(state['training_filter'])
        if state.get('detail_tab') is not None:
            self.detail_tabs.setCurrentIndex(int(state['detail_tab']))
        if state.get('splitter_sizes'):
            self.body_splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self.refresh()
