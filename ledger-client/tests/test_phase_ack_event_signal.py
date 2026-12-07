import pytest

pytest.importorskip('PySide6')

from app.store import AppStore
from app.models import SentMessageSummary


def test_store_marks_sent_delivery_state():
    store = AppStore()
    store.add_sent_message(SentMessageSummary(tx_time='2026/04/09 12:00:00', destination_id='!node3', channel=2, text='hello', parse_state='一般', ack_state='未確認'))
    assert store.mark_sent_delivery(destination_id='!node3', channel=2, state='送信受理') is True
    assert store.state.sent_messages[0].ack_state == '送信受理'
