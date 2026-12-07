from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.features.dictionaries.service import DictionaryService
from app.storage import DatabaseManager


class DictionaryEditingTests(unittest.TestCase):
    def test_upsert_and_delete_dictionary_assets(self):
        with tempfile.TemporaryDirectory() as td:
            db = DatabaseManager(path=Path(td) / 'dict.db')
            svc = DictionaryService(db)
            svc.upsert_entry(entry_type='code', code='COL', label='Collapse', description='building collapse', sort_order=1, is_enabled=True)
            entries = svc.list_entries('code', text='COL')
            self.assertEqual(len(entries), 1)
            entry_id = entries[0]['entry_id']
            svc.upsert_entry(entry_id=entry_id, entry_type='code', code='COL', label='Collapse2', description='x', sort_order=2, is_enabled=False)
            self.assertEqual(svc.list_entries('code', text='Collapse2')[0]['label'], 'Collapse2')
            svc.upsert_template(template_type='external', audience='消防', title='fire', body_template='body')
            self.assertEqual(len(svc.list_templates()), 1)
            tid = svc.list_templates()[0]['template_id']
            svc.delete_template(tid)
            self.assertEqual(len(svc.list_templates()), 0)
            svc.upsert_canned_message(name='msg', phase='P1', category='LOG', raw_text='[[SIT]] TEST', notes='n')
            self.assertEqual(len(svc.list_canned_messages()), 1)
            cid = svc.list_canned_messages()[0]['canned_id']
            svc.delete_canned_message(cid)
            self.assertEqual(len(svc.list_canned_messages()), 0)
            svc.delete_entry(entry_id)
            self.assertEqual(len(svc.list_entries('code')), 0)


if __name__ == '__main__':
    unittest.main()
