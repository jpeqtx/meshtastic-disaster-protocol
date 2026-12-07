from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.features.short_report.builder import build_guided_body, build_raw_short_report
from app.features.short_report.constants import ACTION_CODES, CATEGORY_CODES, CONFIDENCE_CODES, PRIORITY_CODES, STATUS_CODES
from app.features.short_report.send_guard import evaluate_send_guard
from app.features.short_report.validator import validate_short_report
from app.store import AppStore
from app.ui.widgets import NoWheelComboBox, NoWheelSpinBox
from app.services.draft_service import DraftService


class ShortReportInputPage(QWidget):
    def __init__(self, service, store: AppStore, ledger_service, dictionary_service, translation_service, export_service, region_prefix_choices: list[tuple[str, str]] | None = None) -> None:
        super().__init__()
        self.service = service
        self.store = store
        self.ledger_service = ledger_service
        self.dictionary_service = dictionary_service
        self.translation_service = translation_service
        self.export_service = export_service
        self.region_prefix_choices = list(region_prefix_choices or [])
        self.draft_service = DraftService()
        self._draft_timer = QTimer(self)
        self._draft_timer.setSingleShot(True)
        self._draft_timer.setInterval(700)
        self._draft_timer.timeout.connect(self._save_draft_state)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header_box = QGroupBox('短報ヘッダ')
        header_layout = QFormLayout(header_box)
        self.connection_label = QLabel('未接続')
        self.target_label = QLabel('-')
        self.position_label = QLabel('unknown')
        self.header_channel = NoWheelSpinBox(); self.header_channel.setRange(0, 7)
        self.destination = QLineEdit('^all')
        self.current_incident_label = QLabel('-')
        state_row = QHBoxLayout()
        state_row.addWidget(QLabel('接続'))
        state_row.addWidget(self.connection_label)
        state_row.addSpacing(12)
        state_row.addWidget(QLabel('接続先'))
        state_row.addWidget(self.target_label)
        state_row.addSpacing(12)
        state_row.addWidget(QLabel('位置'))
        state_row.addWidget(self.position_label)
        state_row.addStretch(1)
        channel_row = QHBoxLayout()
        channel_row.addWidget(self.header_channel)
        channel_row.addWidget(QLabel('宛先'))
        channel_row.addWidget(self.destination, 1)
        header_layout.addRow('状態', state_row)
        header_layout.addRow('送信先', channel_row)
        header_layout.addRow('現在案件ID', self.current_incident_label)
        root.addWidget(header_box)

        mode_box = QGroupBox('モード')
        mode_layout = QHBoxLayout(mode_box)
        self.mode_combo = NoWheelComboBox(); self.mode_combo.addItems(['Expert', 'Guided'])
        self.mode_combo.currentTextChanged.connect(self._toggle_mode)
        self.validate_btn = QPushButton('検証')
        self.validate_btn.clicked.connect(self._refresh_preview)
        self.reset_time_btn = QPushButton('時刻リセット')
        self.reset_time_btn.clicked.connect(self._reset_report_time)
        mode_layout.addWidget(QLabel('入力方式'))
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch(1)
        mode_layout.addWidget(self.validate_btn)
        mode_layout.addWidget(self.reset_time_btn)
        root.addWidget(mode_box)

        context_box = QGroupBox('案件コンテキスト')
        context_layout = QVBoxLayout(context_box)
        top_form = QFormLayout()
        self.area_input = NoWheelComboBox()
        self.area_input.setEditable(True)
        self.area_input.lineEdit().setText('GEN')
        for code, label in self.region_prefix_choices:
            self.area_input.addItem(f'{code} {label}' if label else code, code)
        self.category_combo = NoWheelComboBox()
        for code, label in CATEGORY_CODES.items():
            self.category_combo.addItem(f'{code} {label}', code)
        self.incident_id_input = QLineEdit()
        self.new_incident_btn = QPushButton('新規案件化')
        incident_row = QHBoxLayout()
        incident_row.addWidget(self.incident_id_input, 1)
        incident_row.addWidget(self.new_incident_btn)
        self.new_incident_btn.clicked.connect(self._new_incident)
        self.existing_incidents = NoWheelComboBox()
        self.use_existing_btn = QPushButton('既存案件使用')
        self.use_existing_btn.clicked.connect(self._use_selected_incident)
        existing_row = QHBoxLayout()
        existing_row.addWidget(self.existing_incidents, 1)
        existing_row.addWidget(self.use_existing_btn)
        self.seq_label = QLabel('S01')
        self.seq_btn = QPushButton('SEQ 自動採番')
        self.seq_btn.clicked.connect(self._refresh_seq)
        seq_row = QHBoxLayout()
        seq_row.addWidget(self.seq_label)
        seq_row.addWidget(self.seq_btn)
        seq_row.addStretch(1)
        self.report_time_input = QLineEdit(f'{datetime.now():%H%M}J')
        self.position_policy_combo = NoWheelComboBox()
        self.position_policy_combo.addItems(['exact', 'coarse', 'area-only', 'hidden', 'unknown'])
        top_form.addRow('area', self.area_input)
        top_form.addRow('category', self.category_combo)
        top_form.addRow('案件ID', incident_row)
        top_form.addRow('既存案件', existing_row)
        top_form.addRow('SEQ', seq_row)
        top_form.addRow('報告時刻', self.report_time_input)
        top_form.addRow('位置公開方針', self.position_policy_combo)
        context_layout.addLayout(top_form)

        aux_row = QHBoxLayout()
        self.audience_combo = NoWheelComboBox(); self.audience_combo.addItems(['自治体', '消防', '医療', '避難所', '警察'])
        self.audience_combo.currentTextChanged.connect(self._refresh_preview)
        self.canned_combo = NoWheelComboBox()
        self.insert_canned_btn = QPushButton('定型文挿入')
        self.insert_canned_btn.clicked.connect(self._insert_canned)
        aux_row.addWidget(QLabel('外部橋渡し先'))
        aux_row.addWidget(self.audience_combo)
        aux_row.addSpacing(8)
        aux_row.addWidget(QLabel('Canned'))
        aux_row.addWidget(self.canned_combo, 1)
        aux_row.addWidget(self.insert_canned_btn)
        context_layout.addLayout(aux_row)
        root.addWidget(context_box)

        io_splitter = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(io_splitter, 1)

        input_box = QGroupBox('入力')
        input_layout = QVBoxLayout(input_box)
        self.body_stack = QTabWidget()
        self.body_stack.setTabBarAutoHide(True)

        expert = QWidget()
        expert_layout = QVBoxLayout(expert)
        top = QHBoxLayout()
        self.priority_combo = NoWheelComboBox(); self.priority_combo.addItems(PRIORITY_CODES)
        self.status_combo = NoWheelComboBox(); self.status_combo.addItems(STATUS_CODES)
        self.action_combo = NoWheelComboBox(); self.action_combo.addItems(ACTION_CODES)
        self.confidence_combo = NoWheelComboBox(); self.confidence_combo.addItems(CONFIDENCE_CODES)
        for label, widget in [('priority', self.priority_combo), ('status', self.status_combo), ('action', self.action_combo), ('confidence', self.confidence_combo)]:
            box = QVBoxLayout()
            box.addWidget(QLabel(label))
            box.addWidget(widget)
            top.addLayout(box)
        top.addStretch(1)
        expert_layout.addLayout(top)
        self.raw_editor = QTextEdit()
        self.raw_editor.setMinimumHeight(160)
        self.raw_editor.setPlaceholderText('[[SOS]] GEN-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX 1RED 1YLW. B2 0905J')
        self.raw_editor.textChanged.connect(self._refresh_preview)
        expert_layout.addWidget(self.raw_editor, 1)
        self.quick_insert_btn = QPushButton('Guided から raw 生成')
        self.quick_insert_btn.clicked.connect(self._guided_to_raw)
        expert_layout.addWidget(self.quick_insert_btn, alignment=Qt.AlignmentFlag.AlignRight)

        guided = QWidget()
        guided_layout = QFormLayout(guided)
        self.event_input = QLineEdit()
        self.human_input = QLineEdit()
        self.support_input = QLineEdit()
        self.risk_input = QLineEdit()
        self.target_input = QLineEdit()
        self.guided_status = NoWheelComboBox(); self.guided_status.addItems(STATUS_CODES)
        self.guided_action = NoWheelComboBox(); self.guided_action.addItems(ACTION_CODES)
        self.guided_confidence = NoWheelComboBox(); self.guided_confidence.addItems(CONFIDENCE_CODES)
        self.free_text_input = QTextEdit(); self.free_text_input.setMinimumHeight(120)
        guided_layout.addRow('event', self.event_input)
        guided_layout.addRow('human', self.human_input)
        guided_layout.addRow('support', self.support_input)
        guided_layout.addRow('risk', self.risk_input)
        guided_layout.addRow('target', self.target_input)
        guided_layout.addRow('status', self.guided_status)
        guided_layout.addRow('action', self.guided_action)
        guided_layout.addRow('confidence', self.guided_confidence)
        guided_layout.addRow('free_text', self.free_text_input)
        self.body_stack.addTab(expert, 'expert')
        self.body_stack.addTab(guided, 'guided')
        input_layout.addWidget(self.body_stack)
        io_splitter.addWidget(input_box)

        preview_box = QGroupBox('プレビュー / 保存')
        preview_layout = QVBoxLayout(preview_box)
        assist_row = QHBoxLayout()
        self.byte_label = QLabel('0 bytes')
        self.validation_banner = QLabel('未検証')
        assist_row.addWidget(self.byte_label)
        assist_row.addStretch(1)
        assist_row.addWidget(self.validation_banner)
        preview_layout.addLayout(assist_row)
        self.preview_tabs = QTabWidget()
        self.preview_raw = QTextEdit(); self.preview_raw.setReadOnly(True)
        self.preview_plain = QTextEdit(); self.preview_plain.setReadOnly(True)
        self.preview_external = QTextEdit(); self.preview_external.setReadOnly(True)
        self.preview_raw.setMinimumHeight(150)
        self.preview_plain.setMinimumHeight(150)
        self.preview_external.setMinimumHeight(150)
        self.preview_tabs.addTab(self.preview_raw, 'raw')
        self.preview_tabs.addTab(self.preview_plain, 'plain')
        self.preview_tabs.addTab(self.preview_external, 'external')
        preview_layout.addWidget(self.preview_tabs, 1)
        action_row = QHBoxLayout()
        self.export_raw_btn = QPushButton('raw出力')
        self.export_raw_btn.clicked.connect(lambda: self._export_mode('raw'))
        self.export_plain_btn = QPushButton('plain出力')
        self.export_plain_btn.clicked.connect(lambda: self._export_mode('plain'))
        self.export_external_btn = QPushButton('external出力')
        self.export_external_btn.clicked.connect(lambda: self._export_mode('external'))
        self.save_btn = QPushButton('保存のみ')
        self.save_btn.clicked.connect(self._save_only)
        self.save_send_btn = QPushButton('保存して送信')
        self.save_send_btn.clicked.connect(self._save_and_send)
        action_row.addStretch(1)
        for btn in [self.export_raw_btn, self.export_plain_btn, self.export_external_btn, self.save_btn, self.save_send_btn]:
            action_row.addWidget(btn)
        preview_layout.addLayout(action_row)
        io_splitter.addWidget(preview_box)
        io_splitter.setStretchFactor(0, 3)
        io_splitter.setStretchFactor(1, 2)

        for widget in [self.report_time_input, self.event_input, self.human_input, self.support_input, self.risk_input, self.target_input, self.incident_id_input, self.destination]:
            widget.textChanged.connect(self._refresh_preview)
            widget.textChanged.connect(self._schedule_draft_save)
        self.area_input.currentTextChanged.connect(self._refresh_preview)
        self.area_input.currentTextChanged.connect(self._schedule_draft_save)
        self.raw_editor.textChanged.connect(self._refresh_preview)
        self.raw_editor.textChanged.connect(self._schedule_draft_save)
        for widget in [self.category_combo, self.priority_combo, self.status_combo, self.action_combo, self.confidence_combo, self.guided_status, self.guided_action, self.guided_confidence, self.audience_combo, self.position_policy_combo, self.mode_combo]:
            widget.currentIndexChanged.connect(self._refresh_preview)
            widget.currentIndexChanged.connect(self._schedule_draft_save)
        self.free_text_input.textChanged.connect(self._refresh_preview)
        self.free_text_input.textChanged.connect(self._schedule_draft_save)
        self.store.connection_changed.connect(self._refresh_header)
        self.ledger_service.ledger_changed.connect(self._reload_incidents)
        self.dictionary_service.changed.connect(self._reload_canned_messages)
        self._refresh_header()
        self._new_incident()
        self._reload_incidents()
        self._reload_canned_messages()
        self._toggle_mode(self.mode_combo.currentText())
        self._load_draft_state()

    def _refresh_header(self) -> None:
        conn = self.store.state.connection
        self.connection_label.setText('接続中' if conn.connected else '未接続')
        self.target_label.setText(conn.target or '-')
        pos_getter = getattr(self.service, 'get_local_map_position', None)
        pos = pos_getter() if callable(pos_getter) else None
        if isinstance(pos, dict) and pos.get('latitude') is not None and pos.get('longitude') is not None:
            lat = float(pos.get('latitude'))
            lon = float(pos.get('longitude'))
            label = str(pos.get('label', '') or '')
            self.position_label.setText('利用可')
            self.position_label.setToolTip(f'緯度: {lat:.6f}\n経度: {lon:.6f}\nラベル: {label}')
        else:
            self.position_label.setText('取得なし')
            self.position_label.setToolTip('自局位置が取得できていません。送信時は position_policy=unknown になります。')

    def _area_text(self) -> str:
        text = self.area_input.currentText().strip()
        data = self.area_input.currentData()
        if data and text == self.area_input.itemText(self.area_input.currentIndex()):
            return str(data).strip()
        return text

    def _set_area_text(self, value: str) -> None:
        value = str(value or '').strip()
        for idx in range(self.area_input.count()):
            if str(self.area_input.itemData(idx) or '').strip() == value:
                self.area_input.setCurrentIndex(idx)
                return
        self.area_input.setEditText(value)

    def _toggle_mode(self, mode: str) -> None:
        self.body_stack.setCurrentIndex(0 if mode == 'Expert' else 1)
        self._refresh_preview()

    def select_incident(self, incident_id: str) -> None:
        if not incident_id:
            return
        selected = next((item for item in self.ledger_service.list_incidents(limit=1000) if item.incident_id == incident_id), None)
        if selected is not None:
            if selected.area:
                self._set_area_text(selected.area)
            idx = self.category_combo.findData(selected.category)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)
            if selected.position_policy:
                policy_idx = self.position_policy_combo.findText(selected.position_policy)
                if policy_idx >= 0:
                    self.position_policy_combo.setCurrentIndex(policy_idx)
        else:
            parts = str(incident_id).split('-')
            if len(parts) >= 2:
                area = (parts[0] or '').strip()
                category = (parts[1] or '').strip()
                if area:
                    self._set_area_text(area)
                idx = self.category_combo.findData(category)
                if idx >= 0:
                    self.category_combo.setCurrentIndex(idx)
        self.incident_id_input.setText(incident_id)
        self.current_incident_label.setText(incident_id)
        index = self.existing_incidents.findData(incident_id)
        if index >= 0:
            self.existing_incidents.setCurrentIndex(index)
        self._refresh_seq()
        self._refresh_preview()

    def _new_incident(self) -> None:
        category = str(self.category_combo.currentData() or 'Q')
        incident_id = self.ledger_service.build_incident_id(self._area_text(), category)
        self.incident_id_input.setText(incident_id)
        self.current_incident_label.setText(incident_id)
        self._refresh_seq()
        self._refresh_preview()

    def _refresh_seq(self) -> None:
        incident_id = self.incident_id_input.text().strip()
        self.seq_label.setText(self.ledger_service.next_seq(incident_id) if incident_id else 'S01')

    def _use_selected_incident(self) -> None:
        incident_id = str(self.existing_incidents.currentData() or '')
        if not incident_id:
            return
        self.incident_id_input.setText(incident_id)
        self.current_incident_label.setText(incident_id)
        self._refresh_seq()
        self._refresh_preview()

    def _reload_incidents(self) -> None:
        current_id = str(self.existing_incidents.currentData() or '')
        self.existing_incidents.blockSignals(True)
        self.existing_incidents.clear()
        self.existing_incidents.addItem('(新規案件)', '')
        for item in self.ledger_service.list_incidents(limit=200):
            self.existing_incidents.addItem(f'{item.incident_id} / {item.current_status}', item.incident_id)
        index = self.existing_incidents.findData(current_id)
        self.existing_incidents.setCurrentIndex(index if index >= 0 else 0)
        self.existing_incidents.blockSignals(False)

    def _reset_report_time(self) -> None:
        self.report_time_input.setText(f'{datetime.now():%H%M}J')

    def _guided_to_raw(self) -> None:
        body = build_guided_body(event=self.event_input.text(), human=self.human_input.text(), support=self.support_input.text(), risk=self.risk_input.text(), target=self.target_input.text(), free_text=self.free_text_input.toPlainText())
        raw = build_raw_short_report(priority=self.priority_combo.currentText(), incident_id=self.incident_id_input.text().strip(), seq=self.seq_label.text().strip(), status=self.guided_status.currentText(), action=self.guided_action.currentText(), body=body, confidence=self.guided_confidence.currentText(), report_time=self.report_time_input.text().strip())
        self.raw_editor.setPlainText(raw)
        self.mode_combo.setCurrentText('Expert')

    def _current_raw(self) -> str:
        if self.mode_combo.currentText() == 'Guided':
            body = build_guided_body(event=self.event_input.text(), human=self.human_input.text(), support=self.support_input.text(), risk=self.risk_input.text(), target=self.target_input.text(), free_text=self.free_text_input.toPlainText())
            return build_raw_short_report(priority=self.priority_combo.currentText(), incident_id=self.incident_id_input.text().strip(), seq=self.seq_label.text().strip(), status=self.guided_status.currentText(), action=self.guided_action.currentText(), body=body, confidence=self.guided_confidence.currentText(), report_time=self.report_time_input.text().strip())
        return self.raw_editor.toPlainText().strip()

    def _refresh_preview(self) -> None:
        raw = self._current_raw().strip()
        result = validate_short_report(raw)
        self.byte_label.setText(f'{result.byte_count} bytes')
        if result.errors:
            self.validation_banner.setText(' / '.join(result.errors))
            self.validation_banner.setStyleSheet('color:#ef4444; font-weight:700;')
        elif result.warnings:
            self.validation_banner.setText(' / '.join(result.warnings))
            self.validation_banner.setStyleSheet('color:#f59e0b; font-weight:700;')
        else:
            self.validation_banner.setText('検証OK')
            self.validation_banner.setStyleSheet('color:#10b981; font-weight:700;')
        self.preview_raw.setPlainText(raw)
        self.preview_plain.setPlainText(self.translation_service.compose_plain(raw))
        self.preview_external.setPlainText(self.translation_service.compose_external(raw, self.audience_combo.currentText()))

    def _reload_canned_messages(self) -> None:
        current = str(self.canned_combo.currentData() or '')
        self.canned_combo.blockSignals(True)
        self.canned_combo.clear()
        self.canned_combo.addItem('(選択なし)', '')
        for row in self.dictionary_service.list_canned_messages():
            self.canned_combo.addItem(f"[{row['phase']}/{row['category']}] {row['name']}", row['raw_text'])
        idx = self.canned_combo.findData(current)
        self.canned_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.canned_combo.blockSignals(False)

    def _insert_canned(self) -> None:
        raw_text = str(self.canned_combo.currentData() or '')
        if not raw_text:
            return
        self.raw_editor.setPlainText(raw_text)
        self.mode_combo.setCurrentText('Expert')

    def _export_mode(self, mode: str) -> None:
        raw = self._current_raw().strip()
        result = validate_short_report(raw)
        self._refresh_preview()
        if not result.is_valid:
            QMessageBox.critical(self, '短報エラー', '\n'.join(result.errors))
            return
        incident_id = self.incident_id_input.text().strip()
        default_name = f"{incident_id}_{mode}.txt"
        path, _ = QFileDialog.getSaveFileName(self, f'{mode}出力', default_name, 'Text (*.txt)')
        if not path:
            return
        self.export_service.export_text(incident_id=incident_id, mode=mode, raw_text=raw, audience=self.audience_combo.currentText(), path=Path(path))
        self.store.add_log(f'[EXPORT] mode={mode} incident={incident_id} path={path}')

    def _persist(self, *, send: bool) -> None:
        raw = self._current_raw().strip()
        result = validate_short_report(raw)
        self._refresh_preview()
        if not result.is_valid:
            QMessageBox.critical(self, '短報エラー', '\n'.join(result.errors))
            return
        destination = self.destination.text().strip() or '^all'
        channel = int(self.header_channel.value())
        pos_getter = getattr(self.service, 'get_local_map_position', None)
        pos = pos_getter() if callable(pos_getter) else None
        latitude = pos.get('latitude') if isinstance(pos, dict) else None
        longitude = pos.get('longitude') if isinstance(pos, dict) else None
        position_policy = self.position_policy_combo.currentText() if latitude is not None and longitude is not None else 'unknown'
        self.ledger_service.save_short_report(raw_text=raw, channel=channel, destination=destination, source_mode=self.mode_combo.currentText().lower(), node='local', direction='outbound', latitude=latitude, longitude=longitude, position_policy=position_policy)
        self.store.add_log(f'[LEDGER] saved {self.incident_id_input.text().strip()} {self.seq_label.text().strip()}')
        if send:
            guard = evaluate_send_guard(raw, destination)
            if guard.requires_confirmation:
                answer = QMessageBox.question(self, guard.title, guard.message, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    self.store.add_log(f'[TX SHORT] cancelled by guard incident={self.incident_id_input.text().strip()}')
                    return
            ok = self.service.send_text(text=raw, channel_index=channel, destination_id=destination)
            if not ok:
                QMessageBox.critical(self, '送信失敗', 'Meshtastic 送信に失敗しました。')
                return
            self.store.add_log(f'[TX SHORT] ch={channel} to={destination} incident={self.incident_id_input.text().strip()}')
        self.draft_service.clear()
        self._reload_incidents()
        self._refresh_seq()
        self._reload_canned_messages()

    def _save_only(self) -> None:
        self._persist(send=False)

    def _save_and_send(self) -> None:
        self._persist(send=True)

    def set_default_position_export_policy(self, policy: str) -> None:
        policy = str(policy or 'unknown')
        idx = self.position_policy_combo.findText(policy)
        if idx >= 0:
            self.position_policy_combo.setCurrentIndex(idx)
        else:
            self.position_policy_combo.setCurrentText('unknown')

    def get_draft_state(self) -> dict:
        return {
            'mode': self.mode_combo.currentText(),
            'area': self._area_text(),
            'category': str(self.category_combo.currentData() or 'Q'),
            'incident_id': self.incident_id_input.text(),
            'destination': self.destination.text(),
            'report_time': self.report_time_input.text(),
            'position_policy': self.position_policy_combo.currentText(),
            'audience': self.audience_combo.currentText(),
            'priority': self.priority_combo.currentText(),
            'status': self.status_combo.currentText(),
            'action': self.action_combo.currentText(),
            'confidence': self.confidence_combo.currentText(),
            'raw_text': self.raw_editor.toPlainText(),
            'guided_event': self.event_input.text(),
            'guided_human': self.human_input.text(),
            'guided_support': self.support_input.text(),
            'guided_risk': self.risk_input.text(),
            'guided_target': self.target_input.text(),
            'guided_status': self.guided_status.currentText(),
            'guided_action': self.guided_action.currentText(),
            'guided_confidence': self.guided_confidence.currentText(),
            'guided_free_text': self.free_text_input.toPlainText(),
        }

    def apply_draft_state(self, state: dict | None) -> None:
        state = state or {}
        if not state:
            return
        self.mode_combo.setCurrentText(str(state.get('mode', 'Expert')))
        self.area_input.setCurrentText(str(state.get('area', self._area_text())))
        category = str(state.get('category', self.category_combo.currentData() or 'Q'))
        idx = self.category_combo.findData(category)
        if idx >= 0:
            self.category_combo.setCurrentIndex(idx)
        self.incident_id_input.setText(str(state.get('incident_id', self.incident_id_input.text())))
        self.current_incident_label.setText(self.incident_id_input.text().strip() or '-')
        self.destination.setText(str(state.get('destination', self.destination.text())))
        self.report_time_input.setText(str(state.get('report_time', self.report_time_input.text())))
        self.position_policy_combo.setCurrentText(str(state.get('position_policy', self.position_policy_combo.currentText())))
        self.audience_combo.setCurrentText(str(state.get('audience', self.audience_combo.currentText())))
        self.priority_combo.setCurrentText(str(state.get('priority', self.priority_combo.currentText())))
        self.status_combo.setCurrentText(str(state.get('status', self.status_combo.currentText())))
        self.action_combo.setCurrentText(str(state.get('action', self.action_combo.currentText())))
        self.confidence_combo.setCurrentText(str(state.get('confidence', self.confidence_combo.currentText())))
        self.raw_editor.setPlainText(str(state.get('raw_text', '')))
        self.event_input.setText(str(state.get('guided_event', '')))
        self.human_input.setText(str(state.get('guided_human', '')))
        self.support_input.setText(str(state.get('guided_support', '')))
        self.risk_input.setText(str(state.get('guided_risk', '')))
        self.target_input.setText(str(state.get('guided_target', '')))
        self.guided_status.setCurrentText(str(state.get('guided_status', self.guided_status.currentText())))
        self.guided_action.setCurrentText(str(state.get('guided_action', self.guided_action.currentText())))
        self.guided_confidence.setCurrentText(str(state.get('guided_confidence', self.guided_confidence.currentText())))
        self.free_text_input.setPlainText(str(state.get('guided_free_text', '')))
        self._refresh_seq()
        self._refresh_preview()

    def _schedule_draft_save(self, *args) -> None:
        self._draft_timer.start()

    def _save_draft_state(self) -> None:
        self.draft_service.save(self.get_draft_state())

    def _load_draft_state(self) -> None:
        self.apply_draft_state(self.draft_service.load())
