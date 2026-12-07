from __future__ import annotations

from dataclasses import dataclass

from .parser import parse_short_report


@dataclass
class SendGuardDecision:
    requires_confirmation: bool
    title: str = ''
    message: str = ''
    reasons: list[str] | None = None


def evaluate_send_guard(raw_text: str, destination: str) -> SendGuardDecision:
    parsed = parse_short_report(raw_text or '')
    if not parsed:
        return SendGuardDecision(False)

    reasons: list[str] = []
    priority = str(parsed.get('priority', '')).upper()
    status = str(parsed.get('status', '')).upper()
    destination = (destination or '').strip()

    if destination == '^all' and priority in {'SOS', 'EMG', 'ALR'}:
        reasons.append(f'高優先短報をブロードキャスト送信します（{priority}）。')

    if status == 'COR':
        reasons.append('訂正報（COR）を送信します。前報の修正内容か確認してください。')
    elif status == 'CLO':
        reasons.append('完了報（CLO）を送信します。案件を閉じてよいか確認してください。')
    elif status == 'NEG':
        reasons.append('否定報（NEG）を送信します。対象事象なしでよいか確認してください。')

    if not reasons:
        return SendGuardDecision(False)

    incident_id = str(parsed.get('incident_id', '')).strip()
    seq = str(parsed.get('seq', '')).strip()
    lines = ['次の短報を送信します。', '', f'案件ID: {incident_id}', f'SEQ: {seq}', f'宛先: {destination or "^all"}', '']
    lines.extend(f'・{reason}' for reason in reasons)
    lines.append('')
    lines.append('そのまま送信しますか？')
    return SendGuardDecision(True, '送信前確認', '\n'.join(lines), reasons)
