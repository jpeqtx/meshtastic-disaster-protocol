from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTextEdit, QVBoxLayout, QWidget, QSplitter,
)

from app.store import AppStore
from app.ui.widgets import NoWheelComboBox


class LogsTab(QWidget):
    def __init__(self, store: AppStore) -> None:
        super().__init__()
        self.store = store

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)
        top = QHBoxLayout()
        top.addWidget(QLabel('種別'))
        self.level_filter = NoWheelComboBox()
        self.level_filter.addItems(['ALL', 'INFO', 'WARN', 'ERROR', 'RX', 'TX', 'NODE', 'CFG', 'MOCK'])
        self.level_filter.currentTextChanged.connect(self._reload_all)
        top.addWidget(self.level_filter)
        top.addWidget(QLabel('検索'))
        self.search_edit = QLineEdit()
        self.search_edit.textChanged.connect(self._reload_all)
        top.addWidget(self.search_edit)
        self.copy_button = QPushButton('コピー')
        self.copy_button.clicked.connect(self._copy_logs)
        self.save_button = QPushButton('保存')
        self.save_button.clicked.connect(self._save_logs)
        self.clear_button = QPushButton('ログ消去')
        self.clear_button.clicked.connect(self.store.clear_logs)
        top.addWidget(self.copy_button)
        top.addWidget(self.save_button)
        top.addWidget(self.clear_button)
        root.addLayout(top)

        self.status_label = QLabel('読込中...')
        root.addWidget(self.status_label)

        splitter = QSplitter()
        self.text = QTextEdit()
        self.text.setReadOnly(True)
        splitter.addWidget(self.text)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText('選択や検索結果の概要がここに表示されます。')
        splitter.addWidget(self.detail)
        splitter.setSizes([760, 220])
        root.addWidget(splitter, 1)

        self.store.logs_changed.connect(self._reload_all)
        self.store.log_added.connect(self._append_if_match)
        self._reload_all()

    def _iter_filtered(self):
        level = self.level_filter.currentText()
        query = self.search_edit.text().strip().casefold()
        for line in self.store.state.logs:
            if level != 'ALL' and f'[{level}]' not in line and not line.startswith(f'[{level}'):
                continue
            if query and query not in line.casefold():
                continue
            yield line

    def _append_if_match(self, line: str) -> None:
        level = self.level_filter.currentText()
        query = self.search_edit.text().strip().casefold()
        if level != 'ALL' and f'[{level}]' not in line and not line.startswith(f'[{level}'):
            return
        if query and query not in line.casefold():
            return
        self.text.append(line)

    def _reload_all(self) -> None:
        self.status_label.setText('読込中...')
        try:
            lines = list(self._iter_filtered())
        except Exception as exc:
            self.text.setPlainText('読込失敗')
            self.detail.setPlainText('読込失敗')
            self.status_label.setText(f'読込失敗: {exc}')
            return
        self.text.setPlainText('\n'.join(lines) if lines else 'ログなし')
        cursor = self.text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.text.setTextCursor(cursor)
        level = self.level_filter.currentText()
        query = self.search_edit.text().strip()
        self.detail.setPlainText(f'表示件数: {len(lines)}\nレベル: {level}\n検索: {query or "(なし)"}')
        self.status_label.setText('ログなし' if not lines else f'表示件数: {len(lines)}')

    def _copy_logs(self) -> None:
        self.text.selectAll()
        self.text.copy()
        cursor = self.text.textCursor()
        cursor.clearSelection()
        self.text.setTextCursor(cursor)

    def _save_logs(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, 'ログ保存', 'meshtastic_logs.txt', 'Text Files (*.txt)')
        if not path:
            return
        with open(path, 'w', encoding='utf-8') as f:
            f.write(self.text.toPlainText())
