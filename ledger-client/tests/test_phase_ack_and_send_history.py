import pytest

pytest.importorskip('PySide6')

from app.store import AppStore
from app.models import SentMessageSummary


def test_store_marks_sent_ack_by_incident():
    store = AppStore()
    store.add_sent_message(SentMessageSummary(tx_time='2026/04/09 12:00:00', destination_id='!abcd', channel=0, text='[[ADM]] AAA-Q-20260409-1200 S01 NEW RPT: NIL C3 1200J', parse_state='短報', incident_id='AAA-Q-20260409-1200', seq='S01'))
    assert store.mark_sent_ack(incident_id='AAA-Q-20260409-1200', ack_state='ACK', from_id='!abcd', channel=0) is True
    assert store.state.sent_messages[0].ack_state == 'ACK'
    assert store.state.sent_messages[0].raw.get('ack_from_id') == '!abcd'


def test_store_marks_generic_response_by_destination():
    store = AppStore()
    store.add_sent_message(SentMessageSummary(tx_time='2026/04/09 12:00:00', destination_id='!node2', channel=1, text='hello', parse_state='一般', ack_state='未確認'))
    assert store.mark_sent_response(destination_id='!node2', channel=1, state='応答あり') is True
    assert store.state.sent_messages[0].ack_state == '応答あり'
