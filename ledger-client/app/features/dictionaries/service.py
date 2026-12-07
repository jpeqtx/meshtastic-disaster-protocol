from __future__ import annotations

import json
from pathlib import Path

try:
    from PySide6.QtCore import QObject, Signal
except Exception:
    class _DummySignal:
        def __init__(self, *args, **kwargs):
            self._callbacks = []
        def connect(self, callback):
            self._callbacks.append(callback)
        def emit(self, *args, **kwargs):
            for callback in list(self._callbacks):
                callback(*args, **kwargs)
    class QObject:
        def __init__(self, *args, **kwargs):
            super().__init__()
    def Signal(*args, **kwargs):
        return _DummySignal()

from app.features.dictionaries.repository import DictionaryRepository
from app.storage import DatabaseManager


class DictionaryService(QObject):
    changed = Signal()

    def __init__(self, db: DatabaseManager) -> None:
        super().__init__()
        self.repo = DictionaryRepository(db)

    def list_entries(self, entry_type: str | None = None, text: str = ''):
        return self.repo.list_entries(entry_type, text=text)

    def list_templates(self):
        return self.repo.list_templates()

    def list_canned_messages(self):
        return self.repo.list_canned_messages()

    def upsert_entry(self, **kwargs) -> None:
        self.repo.upsert_entry(**kwargs)
        self.changed.emit()

    def delete_entry(self, entry_id: int) -> None:
        self.repo.delete_entry(entry_id)
        self.changed.emit()

    def upsert_template(self, **kwargs) -> None:
        self.repo.upsert_template(**kwargs)
        self.changed.emit()

    def delete_template(self, template_id: int) -> None:
        self.repo.delete_template(template_id)
        self.changed.emit()

    def upsert_canned_message(self, **kwargs) -> None:
        self.repo.upsert_canned_message(**kwargs)
        self.changed.emit()

    def delete_canned_message(self, canned_id: int) -> None:
        self.repo.delete_canned_message(canned_id)
        self.changed.emit()

    def export_json(self, path: Path) -> None:
        path.write_text(json.dumps(self.repo.export_bundle(), ensure_ascii=False, indent=2), encoding='utf-8')

    def import_json(self, path: Path) -> None:
        self.repo.import_bundle(json.loads(path.read_text(encoding='utf-8')))
        self.changed.emit()
