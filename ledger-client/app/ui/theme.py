from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory


APP_STYLESHEET = """
QWidget {
    font-size: 13px;
}
QMainWindow, QWidget {
    background: #0f172a;
    color: #e5e7eb;
}
QStatusBar {
    background: #111827;
    color: #cbd5e1;
    border-top: 1px solid #1f2937;
}
QTabWidget::pane {
    border: 1px solid #1f2937;
    border-radius: 14px;
    background: #111827;
    top: -1px;
}
QTabBar::tab {
    background: #0b1220;
    color: #94a3b8;
    padding: 10px 18px;
    margin-right: 6px;
    border: 1px solid #1f2937;
    border-bottom: none;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    min-width: 88px;
}
QTabBar::tab:selected {
    background: #111827;
    color: #f8fafc;
}
QTabBar::tab:hover {
    color: #e2e8f0;
}
QGroupBox {
    background: #111827;
    border: 1px solid #1f2937;
    border-radius: 16px;
    margin-top: 12px;
    padding: 16px 14px 14px 14px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #cbd5e1;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox, QTableWidget, QListWidget {
    background: #0b1220;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 8px 10px;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}
QTextEdit, QPlainTextEdit {
    padding: 10px 12px;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus, QTableWidget:focus {
    border: 1px solid #3b82f6;
}
QPushButton {
    background: #1d4ed8;
    color: white;
    border: none;
    border-radius: 12px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background: #2563eb;
}
QPushButton:pressed {
    background: #1e40af;
}
QPushButton:disabled {
    background: #334155;
    color: #94a3b8;
}
QHeaderView::section {
    background: #172033;
    color: #cbd5e1;
    border: none;
    border-bottom: 1px solid #334155;
    padding: 8px;
    font-weight: 600;
}
QTableWidget {
    gridline-color: #1f2937;
    alternate-background-color: #0f172a;
}
QTableWidget::item {
    padding: 6px;
}
QTableWidget::item:selected {
    background: #1d4ed8;
    color: white;
}
QScrollBar:vertical {
    background: transparent;
    width: 12px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #334155;
    min-height: 28px;
    border-radius: 6px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 12px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #334155;
    min-width: 28px;
    border-radius: 6px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}
QLabel {
    color: #d1d5db;
}
QCheckBox, QRadioButton {
    color: #e5e7eb;
}
QToolTip {
    background: #111827;
    color: #f8fafc;
    border: 1px solid #334155;
    padding: 6px;
}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle(QStyleFactory.create('Fusion'))

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor('#0f172a'))
    palette.setColor(QPalette.WindowText, QColor('#e5e7eb'))
    palette.setColor(QPalette.Base, QColor('#0b1220'))
    palette.setColor(QPalette.AlternateBase, QColor('#111827'))
    palette.setColor(QPalette.ToolTipBase, QColor('#111827'))
    palette.setColor(QPalette.ToolTipText, QColor('#f8fafc'))
    palette.setColor(QPalette.Text, QColor('#f8fafc'))
    palette.setColor(QPalette.Button, QColor('#1d4ed8'))
    palette.setColor(QPalette.ButtonText, QColor('#ffffff'))
    palette.setColor(QPalette.BrightText, QColor('#ffffff'))
    palette.setColor(QPalette.Link, QColor('#60a5fa'))
    palette.setColor(QPalette.Highlight, QColor('#2563eb'))
    palette.setColor(QPalette.HighlightedText, QColor('#ffffff'))
    app.setPalette(palette)
    app.setStyleSheet(APP_STYLESHEET)
