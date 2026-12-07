from app.features.short_report.send_guard import evaluate_send_guard


def test_send_guard_requires_confirmation_for_broadcast_sos():
    raw = '[[SOS]] TKY-Q-20260409-0900 S01 NEW REQ: COL TRP 1PAX B2 0905J'
    decision = evaluate_send_guard(raw, '^all')
    assert decision.requires_confirmation is True
    assert 'ブロードキャスト' in decision.message


def test_send_guard_requires_confirmation_for_cor_even_unicast():
    raw = '[[SIT]] TKY-Q-20260409-0900 S02 COR RPT: ROAD BLK CFM 0910J'
    decision = evaluate_send_guard(raw, '!abcd1234')
    assert decision.requires_confirmation is True
    assert '訂正報' in decision.message


def test_send_guard_does_not_block_normal_unicast_sit():
    raw = '[[SIT]] TKY-Q-20260409-0900 S02 WIP RPT: ROAD BLK CFM 0910J'
    decision = evaluate_send_guard(raw, '!abcd1234')
    assert decision.requires_confirmation is False
