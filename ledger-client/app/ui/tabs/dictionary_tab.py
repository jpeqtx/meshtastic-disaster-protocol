from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.ui.widgets import NoWheelComboBox


class DictionaryTab(QWidget):
    def __init__(self, dictionary_service) -> None:
        super().__init__()
        self.dictionary_service = dictionary_service
        self._entries = []
        self._templates = []
        self._canned = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        top_box = QGroupBox('辞書管理')
        top_layout = QVBoxLayout(top_box)
        row1 = QHBoxLayout()
        self.type_switcher = NoWheelComboBox(); self.type_switcher.addItems(['all', 'code', 'category', 'template', 'prefix'])
        self.type_switcher.currentTextChanged.connect(self.refresh)
        self.search_edit = QLineEdit(); self.search_edit.setPlaceholderText('コード / 意味 / 説明')
        self.search_edit.textChanged.connect(self.refresh)
        row1.addWidget(QLabel('種別'))
        row1.addWidget(self.type_switcher)
        row1.addWidget(QLabel('検索'))
        row1.addWidget(self.search_edit, 1)
        row2 = QHBoxLayout()
        self.export_btn = QPushButton('JSON出力')
        self.export_btn.clicked.connect(self.export_json)
        self.import_btn = QPushButton('JSON読込')
        self.import_btn.clicked.connect(self.import_json)
        row2.addStretch(1)
        row2.addWidget(self.export_btn)
        row2.addWidget(self.import_btn)
        top_layout.addLayout(row1)
        top_layout.addLayout(row2)
        root.addWidget(top_box)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        self.splitter = QSplitter()
        root.addWidget(self.splitter, 1)

        left_box = QGroupBox('一覧 / 詳細')
        left_layout = QVBoxLayout(left_box)
        self.entry_list = QListWidget()
        self.entry_empty_label = QLabel('辞書項目なし')
        self.entry_list.currentRowChanged.connect(self._show_entry_detail)
        self.entry_detail = QTextEdit(); self.entry_detail.setReadOnly(True)
        left_layout.addWidget(self.entry_list, 2)
        left_layout.addWidget(self.entry_empty_label)
        left_layout.addWidget(self.entry_detail, 1)
        self.splitter.addWidget(left_box)

        self.right_tabs = QTabWidget()
        self.splitter.addWidget(self.right_tabs)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 5)
        self.splitter.setSizes([260, 960])

        # entry editor
        entry_page = QWidget()
        entry_layout = QVBoxLayout(entry_page)
        entry_edit_box = QGroupBox('エントリ編集')
        entry_edit_layout = QFormLayout(entry_edit_box)
        self.entry_id = QLineEdit(); self.entry_id.setReadOnly(True)
        self.entry_type_edit = NoWheelComboBox(); self.entry_type_edit.addItems(['code', 'category', 'template', 'prefix'])
        self.code_edit = QLineEdit()
        self.label_edit = QLineEdit()
        self.desc_edit = QTextEdit(); self.desc_edit.setMinimumHeight(100)
        self.sort_order_edit = QLineEdit('0')
        self.enabled_edit = NoWheelComboBox(); self.enabled_edit.addItems(['1', '0'])
        for label, widget in [('ID', self.entry_id), ('種別', self.entry_type_edit), ('コード', self.code_edit), ('意味', self.label_edit), ('説明', self.desc_edit), ('並び順', self.sort_order_edit), ('有効', self.enabled_edit)]:
            entry_edit_layout.addRow(label, widget)
        entry_btn_row = QHBoxLayout()
        self.new_entry_btn = QPushButton('新規entry')
        self.new_entry_btn.clicked.connect(self._new_entry)
        self.save_entry_btn = QPushButton('entry保存')
        self.save_entry_btn.clicked.connect(self._save_entry)
        self.delete_entry_btn = QPushButton('entry削除')
        self.delete_entry_btn.clicked.connect(self._delete_entry)
        entry_btn_row.addWidget(self.new_entry_btn)
        entry_btn_row.addWidget(self.save_entry_btn)
        entry_btn_row.addWidget(self.delete_entry_btn)
        entry_edit_layout.addRow('', entry_btn_row)
        entry_layout.addWidget(entry_edit_box)
        entry_layout.addStretch(1)
        self.right_tabs.addTab(entry_page, 'entry')

        # template editor
        template_page = QWidget()
        template_page_layout = QVBoxLayout(template_page)
        template_box = QGroupBox('テンプレート編集')
        template_layout = QFormLayout(template_box)
        self.template_selector = NoWheelComboBox(); self.template_selector.currentIndexChanged.connect(self._load_template)
        self.template_id = QLineEdit(); self.template_id.setReadOnly(True)
        self.template_type = QLineEdit('external')
        self.template_audience = QLineEdit()
        self.template_title = QLineEdit()
        self.template_body = QTextEdit(); self.template_body.setMinimumHeight(140)
        for label, widget in [('選択', self.template_selector), ('ID', self.template_id), ('種別', self.template_type), ('相手先', self.template_audience), ('タイトル', self.template_title), ('本文テンプレ', self.template_body)]:
            template_layout.addRow(label, widget)
        template_btn_row = QHBoxLayout()
        self.new_template_btn = QPushButton('新規template')
        self.new_template_btn.clicked.connect(self._new_template)
        self.save_template_btn = QPushButton('template保存')
        self.save_template_btn.clicked.connect(self._save_template)
        self.delete_template_btn = QPushButton('template削除')
        self.delete_template_btn.clicked.connect(self._delete_template)
        template_btn_row.addWidget(self.new_template_btn)
        template_btn_row.addWidget(self.save_template_btn)
        template_btn_row.addWidget(self.delete_template_btn)
        template_layout.addRow('', template_btn_row)
        template_page_layout.addWidget(template_box)
        template_page_layout.addStretch(1)
        self.right_tabs.addTab(template_page, 'template')

        # canned editor
        canned_page = QWidget()
        canned_page_layout = QVBoxLayout(canned_page)
        canned_box = QGroupBox('定型文編集')
        canned_layout = QFormLayout(canned_box)
        self.canned_selector = NoWheelComboBox(); self.canned_selector.currentIndexChanged.connect(self._load_canned)
        self.canned_id = QLineEdit(); self.canned_id.setReadOnly(True)
        self.canned_name = QLineEdit()
        self.canned_phase = QLineEdit()
        self.canned_category = QLineEdit()
        self.canned_raw = QTextEdit(); self.canned_raw.setMinimumHeight(120)
        self.canned_notes = QTextEdit(); self.canned_notes.setMinimumHeight(100)
        for label, widget in [('選択', self.canned_selector), ('ID', self.canned_id), ('名称', self.canned_name), ('フェーズ', self.canned_phase), ('カテゴリ', self.canned_category), ('本文', self.canned_raw), ('備考', self.canned_notes)]:
            canned_layout.addRow(label, widget)
        canned_btn_row = QHBoxLayout()
        self.new_canned_btn = QPushButton('新規canned')
        self.new_canned_btn.clicked.connect(self._new_canned)
        self.save_canned_btn = QPushButton('canned保存')
        self.save_canned_btn.clicked.connect(self._save_canned)
        self.delete_canned_btn = QPushButton('canned削除')
        self.delete_canned_btn.clicked.connect(self._delete_canned)
        canned_btn_row.addWidget(self.new_canned_btn)
        canned_btn_row.addWidget(self.save_canned_btn)
        canned_btn_row.addWidget(self.delete_canned_btn)
        canned_layout.addRow('', canned_btn_row)
        canned_page_layout.addWidget(canned_box)
        canned_page_layout.addStretch(1)
        self.right_tabs.addTab(canned_page, 'canned')

        self.entry_list.setMinimumWidth(260)
        self.entry_list.setStyleSheet('font-size:13px;')
        self.entry_detail.setStyleSheet('font-size:13px;')
        for widget in [self.search_edit, self.entry_id, self.code_edit, self.label_edit, self.sort_order_edit,
                       self.template_id, self.template_type, self.template_audience, self.template_title,
                       self.canned_id, self.canned_name, self.canned_phase, self.canned_category]:
            widget.setMinimumHeight(34)
        for widget in [self.type_switcher, self.entry_type_edit, self.enabled_edit, self.template_selector, self.canned_selector]:
            widget.setMinimumHeight(34)
        for btn in [self.export_btn, self.import_btn, self.new_entry_btn, self.save_entry_btn, self.delete_entry_btn,
                    self.new_template_btn, self.save_template_btn, self.delete_template_btn,
                    self.new_canned_btn, self.save_canned_btn, self.delete_canned_btn]:
            btn.setMinimumHeight(34)

        self.dictionary_service.changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        self.status_label.setText('読込中...')
        try:
            self._entries = self.dictionary_service.list_entries(self.type_switcher.currentText(), text=self.search_edit.text().strip())
            self._templates = self.dictionary_service.list_templates()
            self._canned = self.dictionary_service.list_canned_messages()
        except Exception as exc:
            self._entries = []
            self._templates = []
            self._canned = []
            self.entry_list.clear()
            self.template_selector.clear()
            self.canned_selector.clear()
            self.entry_empty_label.setVisible(False)
            self.entry_detail.setPlainText('読込失敗')
            self.template_body.setPlainText('読込失敗')
            self.canned_raw.setPlainText('読込失敗')
            self.status_label.setText(f'読込失敗: {exc}')
            return
        self.entry_list.clear()
        for row in self._entries:
            self.entry_list.addItem(f"[{row['entry_type']}] {row['code']} = {row['label']}")
        self.entry_empty_label.setVisible(not self._entries)
        self.template_selector.blockSignals(True)
        self.template_selector.clear()
        for row in self._templates:
            self.template_selector.addItem(f"[{row['audience']}] {row['title']}", row['template_id'])
        self.template_selector.blockSignals(False)
        self.canned_selector.blockSignals(True)
        self.canned_selector.clear()
        for row in self._canned:
            self.canned_selector.addItem(f"[{row['phase']}/{row['category']}] {row['name']}", row['canned_id'])
        self.canned_selector.blockSignals(False)
        if self._entries:
            self.entry_list.setCurrentRow(0)
        else:
            self.entry_detail.setPlainText('辞書項目なし')
        if self._templates:
            self.template_selector.setCurrentIndex(0)
            self._load_template(0)
        else:
            self._new_template()
            self.template_body.setPlainText('テンプレートなし')
        if self._canned:
            self.canned_selector.setCurrentIndex(0)
            self._load_canned(0)
        else:
            self._new_canned()
            self.canned_raw.setPlainText('定型文なし')
        self.status_label.setText(f'読込: 辞書 {len(self._entries)} / template {len(self._templates)} / canned {len(self._canned)}')

    def _show_entry_detail(self, row_index: int) -> None:
        if row_index < 0 or row_index >= len(self._entries):
            self.entry_detail.clear(); return
        row = self._entries[row_index]
        self.entry_detail.setPlainText(
            f"type: {row['entry_type']}\ncode: {row['code']}\nlabel: {row['label']}\ndescription: {row['description']}\nsort_order: {row['sort_order']}\nis_enabled: {row['is_enabled']}\nupdated_at: {row['updated_at']}"
        )
        self.entry_id.setText(str(row['entry_id']))
        idx = self.entry_type_edit.findText(row['entry_type'])
        self.entry_type_edit.setCurrentIndex(idx if idx >= 0 else 0)
        self.code_edit.setText(row['code'])
        self.label_edit.setText(row['label'])
        self.desc_edit.setPlainText(row['description'])
        self.sort_order_edit.setText(str(row['sort_order']))
        self.enabled_edit.setCurrentText(str(row['is_enabled']))

    def _new_entry(self) -> None:
        self.entry_id.clear()
        self.entry_type_edit.setCurrentIndex(0)
        self.code_edit.clear()
        self.label_edit.clear()
        self.desc_edit.clear()
        self.sort_order_edit.setText('0')
        self.enabled_edit.setCurrentText('1')

    def _save_entry(self) -> None:
        self.dictionary_service.upsert_entry(
            entry_id=int(self.entry_id.text()) if self.entry_id.text().strip() else None,
            entry_type=self.entry_type_edit.currentText(),
            code=self.code_edit.text().strip(),
            label=self.label_edit.text().strip(),
            description=self.desc_edit.toPlainText(),
            sort_order=int(self.sort_order_edit.text().strip() or '0'),
            is_enabled=self.enabled_edit.currentText() == '1',
        )

    def _delete_entry(self) -> None:
        if not self.entry_id.text().strip():
            return
        self.dictionary_service.delete_entry(int(self.entry_id.text()))

    def _load_template(self, row_index: int) -> None:
        if row_index < 0 or row_index >= len(self._templates):
            return
        row = self._templates[row_index]
        self.template_id.setText(str(row['template_id']))
        self.template_type.setText(row['template_type'])
        self.template_audience.setText(row['audience'])
        self.template_title.setText(row['title'])
        self.template_body.setPlainText(row['body_template'])

    def _new_template(self) -> None:
        self.template_id.clear()
        self.template_type.setText('external')
        self.template_audience.clear()
        self.template_title.clear()
        self.template_body.clear()

    def _save_template(self) -> None:
        self.dictionary_service.upsert_template(
            template_id=int(self.template_id.text()) if self.template_id.text().strip() else None,
            template_type=self.template_type.text().strip() or 'external',
            audience=self.template_audience.text().strip(),
            title=self.template_title.text().strip(),
            body_template=self.template_body.toPlainText(),
            is_enabled=True,
        )

    def _delete_template(self) -> None:
        if not self.template_id.text().strip():
            return
        self.dictionary_service.delete_template(int(self.template_id.text()))

    def _load_canned(self, row_index: int) -> None:
        if row_index < 0 or row_index >= len(self._canned):
            return
        row = self._canned[row_index]
        self.canned_id.setText(str(row['canned_id']))
        self.canned_name.setText(row['name'])
        self.canned_phase.setText(row['phase'])
        self.canned_category.setText(row['category'])
        self.canned_raw.setPlainText(row['raw_text'])
        self.canned_notes.setPlainText(row['notes'])

    def _new_canned(self) -> None:
        self.canned_id.clear()
        self.canned_name.clear()
        self.canned_phase.clear()
        self.canned_category.clear()
        self.canned_raw.clear()
        self.canned_notes.clear()

    def _save_canned(self) -> None:
        self.dictionary_service.upsert_canned_message(
            canned_id=int(self.canned_id.text()) if self.canned_id.text().strip() else None,
            name=self.canned_name.text().strip(),
            phase=self.canned_phase.text().strip(),
            category=self.canned_category.text().strip(),
            raw_text=self.canned_raw.toPlainText(),
            notes=self.canned_notes.toPlainText(),
        )

    def _delete_canned(self) -> None:
        if not self.canned_id.text().strip():
            return
        self.dictionary_service.delete_canned_message(int(self.canned_id.text()))

    def export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'JSON出力', str(Path.home() / 'meshtastic_dictionary_bundle.json'), 'JSON (*.json)')
        if not path:
            return
        self.dictionary_service.export_json(Path(path))

    def import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, 'JSON読込', str(Path.home()), 'JSON (*.json)')
        if not path:
            return
        self.dictionary_service.import_json(Path(path))


    def get_ui_state(self) -> dict:
        return {
            'type': self.type_switcher.currentText(),
            'search': self.search_edit.text().strip(),
            'right_tab': self.right_tabs.currentIndex(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if state.get('type'):
            self.type_switcher.setCurrentText(state['type'])
        if state.get('search'):
            self.search_edit.setText(state['search'])
        if state.get('right_tab') is not None:
            self.right_tabs.setCurrentIndex(int(state['right_tab']))
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self.refresh()
