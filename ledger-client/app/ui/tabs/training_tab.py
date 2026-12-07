from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QLabel, QListWidget, QMessageBox, QPushButton, QSplitter, QTabWidget, QTextEdit, QVBoxLayout, QWidget

from app.ui.widgets import NoWheelComboBox


class TrainingTab(QWidget):
    incident_selected = Signal(str)

    def __init__(self, training_service, ledger_service, audit_service) -> None:
        super().__init__()
        self.training_service = training_service
        self.ledger_service = ledger_service
        self.audit_service = audit_service
        self._timer = QTimer(self)
        self._timer.setInterval(1200)
        self._timer.timeout.connect(self._autoplay_step)
        self.training_guard_enabled = True

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        header_box = QGroupBox('訓練シナリオ')
        header_layout = QVBoxLayout(header_box)
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        self.scenario_combo = NoWheelComboBox()
        self.scenario_combo.currentIndexChanged.connect(self._scenario_changed)
        self.position_label = QLabel('0 / 0')
        row1.addWidget(QLabel('scenario'))
        row1.addWidget(self.scenario_combo, 1)
        row1.addWidget(self.position_label)
        self.prev_btn = QPushButton('前へ')
        self.prev_btn.clicked.connect(self._step_prev)
        self.next_btn = QPushButton('次へ')
        self.next_btn.clicked.connect(self._step_next)
        self.autoplay_btn = QPushButton('自動再生')
        self.autoplay_btn.clicked.connect(self._toggle_autoplay)
        self.inject_btn = QPushButton('現在イベントを台帳投入')
        self.inject_btn.clicked.connect(self._inject_current)
        self.inject_all_btn = QPushButton('全件台帳投入')
        self.inject_all_btn.clicked.connect(self._inject_all)
        self.evaluate_btn = QPushButton('結果評価')
        self.evaluate_btn.clicked.connect(self._evaluate)
        for btn in [self.prev_btn, self.next_btn, self.autoplay_btn, self.inject_btn, self.inject_all_btn, self.evaluate_btn]:
            row2.addWidget(btn)
        row2.addStretch(1)
        header_layout.addLayout(row1)
        header_layout.addLayout(row2)
        root.addWidget(header_box)

        self.splitter = QSplitter()
        root.addWidget(self.splitter, 1)

        left_box = QGroupBox('イベント一覧')
        left_layout = QVBoxLayout(left_box)
        self.empty_label = QLabel('訓練シナリオなし')
        left_layout.addWidget(self.empty_label)
        self.event_list = QListWidget()
        self.event_list.currentRowChanged.connect(self._show_selected_event)
        left_layout.addWidget(self.event_list)
        self.splitter.addWidget(left_box)

        self.right_tabs = QTabWidget()
        self.splitter.addWidget(self.right_tabs)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 5)

        self.preview_text = QTextEdit(); self.preview_text.setReadOnly(True)
        self.right_tabs.addTab(self.preview_text, 'preview')

        self.expected_text = QTextEdit(); self.expected_text.setReadOnly(True)
        self.right_tabs.addTab(self.expected_text, 'expected outcomes')

        self.linked_text = QTextEdit(); self.linked_text.setReadOnly(True)
        self.right_tabs.addTab(self.linked_text, 'linked views')

        self.aar_text = QTextEdit(); self.aar_text.setReadOnly(True)
        self.right_tabs.addTab(self.aar_text, 'after action')

        self.training_service.changed.connect(self.refresh_current)
        self.ledger_service.ledger_changed.connect(self._refresh_linked_view)
        self._scenarios = []
        self.reload_scenarios()

    def reload_scenarios(self) -> None:
        self.status_label.setText('読込中...')
        try:
            self._scenarios = self.training_service.list_scenarios()
            self.scenario_combo.blockSignals(True)
            self.scenario_combo.clear()
            for row in self._scenarios:
                self.scenario_combo.addItem(f"[{row['scenario_type']}] {row['title']}", row['scenario_id'])
            self.scenario_combo.blockSignals(False)
            self.empty_label.setVisible(not self._scenarios)
            self.event_list.setVisible(bool(self._scenarios))
            if self._scenarios:
                self.scenario_combo.setCurrentIndex(0)
                self._scenario_changed(0)
            else:
                self.preview_text.setPlainText('訓練シナリオなし')
                self.expected_text.setPlainText('訓練シナリオなし')
                self.linked_text.setPlainText('training ledger なし')
                self.aar_text.setPlainText('訓練シナリオなし')
            self.status_label.setText('')
        except Exception as exc:
            self.status_label.setText(f'読込失敗: {exc}')


    def _scenario_changed(self, _: int) -> None:
        scenario_id = str(self.scenario_combo.currentData() or '')
        row = self.training_service.load_scenario(scenario_id)
        if not row:
            return
        self.event_list.clear()
        for event in self.training_service.timeline(scenario_id):
            self.event_list.addItem(f"T+{event.get('offset_min', 0)}m  {event.get('title', '')}")
        self.expected_text.setPlainText('\n'.join(self.training_service.expected_outcomes(scenario_id)))
        self.refresh_current()

    def refresh_current(self) -> None:
        timeline = self.training_service.timeline()
        current = self.training_service.current_event()
        self.position_label.setText(f"{self.training_service.current_index + 1 if timeline else 0} / {len(timeline)}")
        if timeline:
            self.event_list.blockSignals(True)
            self.event_list.setCurrentRow(self.training_service.current_index)
            self.event_list.blockSignals(False)
        if not current:
            self.preview_text.clear(); return
        self.preview_text.setPlainText(
            f"title: {current.get('title', '')}\n"
            f"offset_min: {current.get('offset_min', 0)}\n"
            f"priority: {current.get('priority', '')}\n"
            f"raw: {current.get('raw_text', '')}\n"
            f"notes: {current.get('notes', '')}"
        )
        self._refresh_linked_view()

    def _refresh_linked_view(self) -> None:
        msgs = [m for m in self.ledger_service.list_messages(limit=100) if getattr(m, 'is_training', 0)]
        lines = [f"{m.incident_id} {m.seq} {m.direction} {m.report_time}" for m in msgs[:20]]
        self.linked_text.setPlainText('\n'.join(lines) if lines else 'training ledger なし')

    def _show_selected_event(self, row_index: int) -> None:
        if row_index < 0:
            return
        self.training_service.current_index = row_index
        self.refresh_current()

    def _step_prev(self) -> None:
        self.training_service.step_prev()

    def _step_next(self) -> None:
        self.training_service.step_next()

    def _inject_current(self) -> None:
        if self.training_guard_enabled:
            reply = QMessageBox.question(self, '訓練投入確認', '現在イベントを台帳投入しますか？', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
        event = self.training_service.inject_current_event(self.ledger_service, audit_service=self.audit_service)
        if event and event.get('raw_text'):
            parts = str(event.get('raw_text')).split()
            if len(parts) > 1:
                self.incident_selected.emit(parts[1])

    def _inject_all(self) -> None:
        if self.training_guard_enabled:
            reply = QMessageBox.question(self, '訓練投入確認', '全件を台帳投入しますか？', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
        self.training_service.inject_all_events(self.ledger_service, audit_service=self.audit_service)
        event = self.training_service.current_event()
        if event and event.get('raw_text'):
            parts = str(event.get('raw_text')).split()
            if len(parts) > 1:
                self.incident_selected.emit(parts[1])

    def _evaluate(self) -> None:
        results = self.training_service.evaluate_expected_outcomes(self.ledger_service)
        self.expected_text.setPlainText('\n'.join(results))
        self.right_tabs.setCurrentIndex(1)

    def set_training_guard_enabled(self, enabled: bool) -> None:
        self.training_guard_enabled = bool(enabled)

    def _toggle_autoplay(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
            self.autoplay_btn.setText('自動再生')
        else:
            self._timer.start()
            self.autoplay_btn.setText('停止')

    def _autoplay_step(self) -> None:
        before = self.training_service.current_index
        self.training_service.step_next()
        if self.training_service.current_index == before:
            self._timer.stop()
            self.autoplay_btn.setText('自動再生')


    def get_ui_state(self) -> dict:
        current = self.scenario_list.currentItem()
        return {
            'scenario_id': current.data(0) if current else '',
            'right_tab': self.right_tabs.currentIndex(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('scenario_id'):
            for i in range(self.scenario_list.count()):
                item = self.scenario_list.item(i)
                if item.data(0) == state['scenario_id']:
                    self.scenario_list.setCurrentRow(i)
                    self._load_selected()
                    break
        if state.get('right_tab') is not None:
            self.right_tabs.setCurrentIndex(int(state['right_tab']))
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
