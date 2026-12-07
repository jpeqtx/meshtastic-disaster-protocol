from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class RflTab(QWidget):
    incident_selected = Signal(str)

    def __init__(self, rfl_service) -> None:
        super().__init__()
        self.rfl_service = rfl_service
        self._records = []
        self._private_access_enabled = True

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        filter_box = QGroupBox('RFL検索')
        filter_layout = QVBoxLayout(filter_box)
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('案件ID / 属性 / 地点')
        self.urgency_filter = QLineEdit()
        self.urgency_filter.setPlaceholderText('緊急度')
        self.confidence_filter = QLineEdit()
        self.confidence_filter.setPlaceholderText('確度')
        self.export_records_btn = QPushButton('RFL TSV出力')
        self.export_records_btn.clicked.connect(self._export_records)
        self.export_inquiries_btn = QPushButton('照会履歴TSV出力')
        self.export_inquiries_btn.clicked.connect(self._export_inquiries)
        for widget in [self.search_edit, self.urgency_filter, self.confidence_filter]:
            widget.textChanged.connect(self.refresh)
        row1.addWidget(QLabel('検索'))
        row1.addWidget(self.search_edit, 2)
        row1.addWidget(QLabel('緊急度'))
        row1.addWidget(self.urgency_filter, 1)
        row1.addWidget(QLabel('確度'))
        row1.addWidget(self.confidence_filter, 1)
        row2.addStretch(1)
        row2.addWidget(self.export_records_btn)
        row2.addWidget(self.export_inquiries_btn)
        filter_layout.addLayout(row1)
        filter_layout.addLayout(row2)
        root.addWidget(filter_box)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self.splitter, 1)

        left_box = QGroupBox('RFL一覧')
        left_layout = QVBoxLayout(left_box)
        self.record_list = QListWidget()
        self.empty_label = QLabel('RFL記録なし')
        self.record_list.currentRowChanged.connect(self._load_selected)
        left_layout.addWidget(self.record_list)
        left_layout.addWidget(self.empty_label)
        self.splitter.addWidget(left_box)

        self.private_access_label = QLabel('private情報: 表示中')
        self.private_access_label.setStyleSheet('font-weight:700; color:#065f46;')
        root.addWidget(self.private_access_label)

        self.right_tabs = QTabWidget()
        self.splitter.addWidget(self.right_tabs)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 7)
        self.splitter.setSizes([180, 1020])

        # detail tab
        detail_scroll = QScrollArea()
        detail_scroll.setWidgetResizable(True)
        detail_page = QWidget()
        detail_layout = QVBoxLayout(detail_page)
        public_box = QGroupBox('RFL記録')
        public_form = QFormLayout(public_box)
        public_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        public_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.incident_id = QLineEdit('RFL-GEN-20260407-001')
        self.attribute_summary = QLineEdit('M70 / WHEEL')
        self.last_seen_location = QLineEdit('SEC-B')
        self.last_seen_time = QLineEdit('1410J')
        self.movement_direction = QLineEdit('N')
        self.urgency = QLineEdit('HIGH')
        self.confidence = QLineEdit('C3')
        self.private_name = QLineEdit()
        self.private_kana = QLineEdit()
        self.private_dob = QLineEdit()
        self.private_medical = QLineEdit()
        self.private_family_contact = QLineEdit()
        self.private_notes = QTextEdit()
        self.private_notes.setMinimumHeight(110)
        for label, widget in [
            ('案件ID', self.incident_id), ('属性要約', self.attribute_summary),
            ('最終地点', self.last_seen_location), ('最終時刻', self.last_seen_time),
            ('移動方向', self.movement_direction), ('緊急度', self.urgency), ('確度', self.confidence),
            ('氏名', self.private_name), ('カナ', self.private_kana), ('生年月日', self.private_dob),
            ('医療情報', self.private_medical), ('家族連絡先', self.private_family_contact), ('備考', self.private_notes)
        ]:
            public_form.addRow(label, widget)
        detail_layout.addWidget(public_box)

        action_row = QHBoxLayout()
        self.save_btn = QPushButton('保存')
        self.save_btn.clicked.connect(self._save_record)
        self.export_btn = QPushButton('public 出力')
        self.export_btn.clicked.connect(self._export_public)
        action_row.addStretch(1)
        action_row.addWidget(self.save_btn)
        action_row.addWidget(self.export_btn)
        detail_layout.addLayout(action_row)

        self.public_preview = QTextEdit()
        self.public_preview.setReadOnly(True)
        self.public_preview.setMinimumHeight(160)
        detail_layout.addWidget(QLabel('公開要約'))
        detail_layout.addWidget(self.public_preview)
        detail_layout.addStretch(1)
        detail_scroll.setWidget(detail_page)
        self.right_tabs.addTab(detail_scroll, '記録')

        # inquiry tab
        inquiry_scroll = QScrollArea()
        inquiry_scroll.setWidgetResizable(True)
        inquiry_page = QWidget()
        inquiry_layout = QVBoxLayout(inquiry_page)
        inquiry_box = QGroupBox('照会ログ')
        inquiry_form = QFormLayout(inquiry_box)
        inquiry_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        inquiry_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.contact_target = QLineEdit('避難所A')
        self.contact_time = QLineEdit('1505J')
        self.contact_person = QLineEdit('担当者名')
        self.response_summary = QTextEdit()
        self.response_summary.setMinimumHeight(120)
        inquiry_form.addRow('照会先', self.contact_target)
        inquiry_form.addRow('照会時刻', self.contact_time)
        inquiry_form.addRow('担当者', self.contact_person)
        inquiry_form.addRow('回答要旨', self.response_summary)
        self.log_btn = QPushButton('照会ログ保存')
        self.log_btn.clicked.connect(self._save_inquiry)
        inquiry_form.addRow('', self.log_btn)
        inquiry_layout.addWidget(inquiry_box)

        self.inquiry_preview = QTextEdit()
        self.inquiry_preview.setReadOnly(True)
        self.inquiry_preview.setMinimumHeight(160)
        inquiry_layout.addWidget(QLabel('照会履歴'))
        inquiry_layout.addWidget(self.inquiry_preview)
        inquiry_layout.addStretch(1)
        inquiry_scroll.setWidget(inquiry_page)
        self.right_tabs.addTab(inquiry_scroll, '照会')

        for widget in [self.incident_id, self.attribute_summary, self.last_seen_location, self.last_seen_time, self.movement_direction, self.urgency, self.confidence]:
            widget.textChanged.connect(self._refresh_public_preview)

        for widget in [self.search_edit, self.urgency_filter, self.confidence_filter,
                       self.incident_id, self.attribute_summary, self.last_seen_location, self.last_seen_time,
                       self.movement_direction, self.urgency, self.confidence,
                       self.private_name, self.private_kana, self.private_dob, self.private_medical,
                       self.private_family_contact, self.contact_target, self.contact_time, self.contact_person]:
            widget.setMinimumHeight(34)
        for btn in [self.export_records_btn, self.export_inquiries_btn, self.save_btn, self.export_btn, self.log_btn]:
            btn.setMinimumHeight(34)
        self.record_list.setMinimumWidth(240)
        self.record_list.setStyleSheet('font-size:13px;')
        self.public_preview.setStyleSheet('font-size:13px;')
        self.inquiry_preview.setStyleSheet('font-size:13px;')

        public_form.setVerticalSpacing(8)
        public_form.setHorizontalSpacing(12)
        inquiry_form.setVerticalSpacing(8)
        inquiry_form.setHorizontalSpacing(12)
        for widget in [self.incident_id, self.attribute_summary, self.last_seen_location, self.last_seen_time,
                       self.movement_direction, self.urgency, self.confidence,
                       self.private_name, self.private_kana, self.private_dob,
                       self.private_medical, self.private_family_contact,
                       self.contact_target, self.contact_time, self.contact_person]:
            widget.setMinimumHeight(30)
        self.private_notes.setMinimumHeight(96)
        self.response_summary.setMinimumHeight(96)
        self.public_preview.setMinimumHeight(140)
        self.inquiry_preview.setMinimumHeight(140)
        self.rfl_service.changed.connect(self.refresh)
        self.refresh()


    def set_private_access(self, enabled: bool) -> None:
        self._private_access_enabled = bool(enabled)
        if enabled:
            self.private_access_label.setText('private情報: 表示中')
            self.private_access_label.setStyleSheet('font-weight:700; color:#065f46;')
        else:
            self.private_access_label.setText('private情報: 非表示（管理モードで表示）')
            self.private_access_label.setStyleSheet('font-weight:700; color:#92400e;')
        self._apply_private_access_state()

    def _apply_private_access_state(self) -> None:
        widgets = [self.private_name, self.private_kana, self.private_dob, self.private_medical, self.private_family_contact, self.private_notes]
        for widget in widgets:
            widget.setEnabled(self._private_access_enabled)
        self.export_inquiries_btn.setEnabled(self._private_access_enabled)
        self.log_btn.setEnabled(self._private_access_enabled)
        for widget in [self.contact_target, self.contact_time, self.contact_person, self.response_summary]:
            widget.setEnabled(self._private_access_enabled)
        row_index = self.record_list.currentRow()
        if row_index >= 0:
            self._load_selected(row_index)
        else:
            if not self._private_access_enabled:
                self.private_name.setText('')
                self.private_kana.setText('')
                self.private_dob.setText('')
                self.private_medical.setText('')
                self.private_family_contact.setText('')
                self.private_notes.setPlainText('[管理モードで表示]')
            self.contact_target.setText('')
            self.contact_time.setText('')
            self.contact_person.setText('')
            self.response_summary.setPlainText('[管理モードで表示]')
            self.inquiry_preview.setPlainText('[管理モードで表示]')

    def refresh(self) -> None:
        self.status_label.setText('読込中...')
        try:
            self._records = self.rfl_service.list_records(
                limit=300,
                text=self.search_edit.text().strip(),
                urgency=self.urgency_filter.text().strip(),
                confidence=self.confidence_filter.text().strip(),
            )
        except Exception as exc:
            self._records = []
            self.record_list.blockSignals(True)
            self.record_list.clear()
            self.record_list.blockSignals(False)
            self.empty_label.setVisible(False)
            self.public_preview.setPlainText('読込失敗')
            self.inquiry_preview.setPlainText('読込失敗')
            self.status_label.setText(f'読込失敗: {exc}')
            return
        current_id = self.incident_id.text().strip()
        self.record_list.blockSignals(True)
        self.record_list.clear()
        selected_index = -1
        for i, row in enumerate(self._records):
            self.record_list.addItem(f"{row['incident_id']} / {row['attribute_summary']}")
            if row['incident_id'] == current_id:
                selected_index = i
        self.record_list.blockSignals(False)
        self.empty_label.setVisible(not self._records)
        if selected_index >= 0:
            self.record_list.setCurrentRow(selected_index)
        elif self._records:
            self.record_list.setCurrentRow(0)
        else:
            self.public_preview.setPlainText('RFL記録なし')
            self.inquiry_preview.setPlainText('[管理モードで表示]' if not self._private_access_enabled else '照会履歴なし')
        self._refresh_public_preview()
        self._refresh_inquiry_preview()
        self.status_label.setText(f'読込件数: {len(self._records)}')

    def _load_selected(self, row_index: int) -> None:
        if row_index < 0 or row_index >= len(self._records):
            return
        row = self._records[row_index]
        self.incident_id.setText(row['incident_id'])
        self.attribute_summary.setText(row['attribute_summary'])
        self.last_seen_location.setText(row['last_seen_location'])
        self.last_seen_time.setText(row['last_seen_time'])
        self.movement_direction.setText(row['movement_direction'])
        self.urgency.setText(row['urgency'])
        self.confidence.setText(row['confidence'])
        if self._private_access_enabled:
            self.private_name.setText(row['private_name'])
            self.private_kana.setText(row['private_kana'])
            self.private_dob.setText(row['private_dob'])
            self.private_medical.setText(row['private_medical'])
            self.private_family_contact.setText(row['private_family_contact'])
            self.private_notes.setPlainText(row['private_notes'])
        else:
            self.private_name.setText('')
            self.private_kana.setText('')
            self.private_dob.setText('')
            self.private_medical.setText('')
            self.private_family_contact.setText('')
            self.private_notes.setPlainText('[管理モードで表示]')
            self.contact_target.setText('')
            self.contact_time.setText('')
            self.contact_person.setText('')
            self.response_summary.setPlainText('[管理モードで表示]')
            self.inquiry_preview.setPlainText('[管理モードで表示]')
        self._refresh_public_preview()
        self._refresh_inquiry_preview()
        self.incident_selected.emit(row['incident_id'])

    def _refresh_public_preview(self) -> None:
        self.public_preview.setPlainText(self.rfl_service.build_public_summary(
            incident_id=self.incident_id.text().strip(),
            attribute_summary=self.attribute_summary.text().strip(),
            last_seen_location=self.last_seen_location.text().strip(),
            last_seen_time=self.last_seen_time.text().strip(),
            movement_direction=self.movement_direction.text().strip(),
            urgency=self.urgency.text().strip(),
            confidence=self.confidence.text().strip(),
        ))

    def _refresh_inquiry_preview(self) -> None:
        if not self._private_access_enabled:
            self.inquiry_preview.setPlainText('[管理モードで表示]')
            return
        incident_id = self.incident_id.text().strip()
        inquiries = self.rfl_service.list_inquiries(incident_id, limit=50) if incident_id else []
        if not inquiries:
            self.inquiry_preview.setPlainText('照会履歴なし')
            return
        self.inquiry_preview.setPlainText('\n\n'.join(
            f"[{row['contact_time']}] {row['contact_target']} / {row['contact_person']}\n{row['response_summary']}" for row in inquiries
        ))

    def _save_record(self) -> None:
        incident_id = self.incident_id.text().strip()
        private_payload = {
            'private_name': self.private_name.text().strip(),
            'private_kana': self.private_kana.text().strip(),
            'private_dob': self.private_dob.text().strip(),
            'private_medical': self.private_medical.text().strip(),
            'private_family_contact': self.private_family_contact.text().strip(),
            'private_notes': self.private_notes.toPlainText(),
        }
        if not self._private_access_enabled:
            existing = next((row for row in self._records if row['incident_id'] == incident_id), None)
            if existing:
                private_payload = {
                    'private_name': existing.get('private_name', ''),
                    'private_kana': existing.get('private_kana', ''),
                    'private_dob': existing.get('private_dob', ''),
                    'private_medical': existing.get('private_medical', ''),
                    'private_family_contact': existing.get('private_family_contact', ''),
                    'private_notes': existing.get('private_notes', ''),
                }
            else:
                private_payload = {k: '' for k in private_payload}
        self.rfl_service.upsert_record(
            incident_id=incident_id,
            attribute_summary=self.attribute_summary.text().strip(),
            last_seen_location=self.last_seen_location.text().strip(),
            last_seen_time=self.last_seen_time.text().strip(),
            movement_direction=self.movement_direction.text().strip(),
            urgency=self.urgency.text().strip(),
            confidence=self.confidence.text().strip(),
            **private_payload,
        )

    def _save_inquiry(self) -> None:
        if not self._private_access_enabled:
            return
        self.rfl_service.log_inquiry(
            incident_id=self.incident_id.text().strip(),
            contact_target=self.contact_target.text().strip(),
            contact_time=self.contact_time.text().strip(),
            contact_person=self.contact_person.text().strip(),
            response_summary=self.response_summary.toPlainText(),
        )
        self.response_summary.clear()
        self._refresh_inquiry_preview()

    def _export_public(self) -> None:
        incident_id = self.incident_id.text().strip()
        path, _ = QFileDialog.getSaveFileName(self, 'RFL public 出力', f'{incident_id}_public.txt', 'Text (*.txt)')
        if not path:
            return
        self.rfl_service.export_public_summary(incident_id=incident_id, path=Path(path))

    def _export_records(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'RFL TSV出力', 'rfl_records.tsv', 'TSV (*.tsv)')
        if not path:
            return
        self.rfl_service.export_records_tsv(
            Path(path),
            text=self.search_edit.text().strip(),
            urgency=self.urgency_filter.text().strip(),
            confidence=self.confidence_filter.text().strip(),
            limit=2000,
            include_private=False,
        )

    def _export_inquiries(self) -> None:
        if not self._private_access_enabled:
            return
        incident_id = self.incident_id.text().strip()
        if not incident_id:
            return
        path, _ = QFileDialog.getSaveFileName(self, 'RFL照会履歴TSV出力', f'{incident_id}_inquiries.tsv', 'TSV (*.tsv)')
        if not path:
            return
        self.rfl_service.export_inquiries_tsv(Path(path), incident_id=incident_id, limit=2000, allow_private=self._private_access_enabled)


    def get_ui_state(self) -> dict:
        return {
            'search': self.search_edit.text().strip(),
            'urgency_filter': self.urgency_filter.text().strip(),
            'confidence_filter': self.confidence_filter.text().strip(),
            'right_tab': self.right_tabs.currentIndex(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('search'):
            self.search_edit.setText(state['search'])
        if state.get('urgency_filter'):
            self.urgency_filter.setText(state['urgency_filter'])
        if state.get('confidence_filter'):
            self.confidence_filter.setText(state['confidence_filter'])
        if state.get('right_tab') is not None:
            self.right_tabs.setCurrentIndex(int(state['right_tab']))
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self.refresh()
