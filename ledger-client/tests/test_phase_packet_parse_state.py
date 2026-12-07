from __future__ import annotations

from app.features.short_report.parser import parse_short_report


def test_parse_state_short_report_detectable():
    text = '[[SOS]] GEN-Q-20260407-0900 S01 NEW REQ: COL TRP 2PAX. B2 0905J'
    assert parse_short_report(text) is not None


def test_parse_state_general_message_not_short_report():
    text = 'general mesh chat message'
    assert parse_short_report(text) is None
