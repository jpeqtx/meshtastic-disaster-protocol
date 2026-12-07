from __future__ import annotations

import unittest

from app.features.short_report.validator import validate_short_report


class ValidationStrictnessTest(unittest.TestCase):
    def test_unknown_body_code_warns(self):
        raw = '[[SIT]] MAI-Q-20260407-0900 S01 NEW RPT: COL ZZTOP 2PAX C3 0905J'
        result = validate_short_report(raw)
        self.assertTrue(result.is_valid)
        self.assertTrue(any('未登録コードの可能性' in w for w in result.warnings))

    def test_invalid_category_errors(self):
        raw = '[[SIT]] MAI-ZZ-20260407-0900 S01 NEW RPT: COL 2PAX C3 0905J'
        result = validate_short_report(raw)
        self.assertFalse(result.is_valid)
        self.assertTrue(any('category' in e for e in result.errors))


if __name__ == '__main__':
    unittest.main()
