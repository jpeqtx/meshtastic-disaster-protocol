from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class AdminTab(QWidget):
    def __init__(self, *, state_getter: Callable[[], dict], save_callback: Callable[[str, str], None]) -> None:
        super().__init__()
        self.state_getter = state_getter
        self.save_callback = save_callback

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        box = QGroupBox('管理者登録')
        layout = QFormLayout(box)
        self.operator_id = QLineEdit()
        self.operator_id.setPlaceholderText('例: OPS01')
        self.admin_pin = QLineEdit()
        self.admin_pin.setEchoMode(QLineEdit.Password)
        self.admin_pin.setPlaceholderText('管理PINを入力')
        self.status_label = QLabel('管理者権限: 未登録')
        self.status_label.setWordWrap(True)
        button_row = QHBoxLayout()
        self.save_btn = QPushButton('管理者設定を保存')
        self.save_btn.clicked.connect(self._save)
        self.reload_btn = QPushButton('再読込')
        self.reload_btn.clicked.connect(self.reload_state)
        button_row.addWidget(self.save_btn)
        button_row.addWidget(self.reload_btn)
        button_row.addStretch(1)
        layout.addRow('運用者ID', self.operator_id)
        layout.addRow('管理PIN', self.admin_pin)
        layout.addRow('', button_row)
        layout.addRow('状態', self.status_label)
        root.addWidget(box)
        root.addStretch(1)

        self.reload_state()

    def reload_state(self) -> None:
        state = dict(self.state_getter() or {})
        self.operator_id.setText(str(state.get('operator_id', '') or ''))
        self.admin_pin.clear()
        registered = bool(state.get('admin_pin_hash', '') or '')
        operator_id = self.operator_id.text().strip()
        if operator_id and registered:
            text = f'管理者権限: 設定済み ({operator_id})'
        elif operator_id:
            text = f'管理者権限: PIN未設定 ({operator_id})'
        else:
            text = '管理者権限: 未登録'
        self.status_label.setText(text)

    def _save(self) -> None:
        self.save_callback(self.operator_id.text().strip(), self.admin_pin.text())
        self.reload_state()
