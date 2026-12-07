from __future__ import annotations

import re

from .constants import CATEGORY_CODES
from .parser import parse_short_report

CORE_LABELS = {
    'SOS': '命の危機・最優先', 'EMG': '緊急', 'ALR': '警戒・事前警報', 'SIT': '状況報告', 'ADM': '管理',
    'NEW': '新規', 'ACK': '受付済', 'WIP': '対応中', 'HLD': '保留', 'COR': '訂正', 'CLO': '完了', 'NEG': '否定',
    'REQ': '要請', 'RPT': '報告', 'SEND': '送付中', 'ARRV': '到着', 'EVQ': '避難', 'QSL': '了解', 'CAL': '外部連携', 'NIL': '変化なし',
    'COL': '倒壊', 'TRP': '閉じ込め', 'ISO': '孤立', 'BLK': '閉塞', 'SINK': '浸水', 'RAD': '放射性物質疑い', 'CHEM': '化学災害疑い', 'BIO': '生物災害疑い', 'SEAL': '屋内退避・密閉',
    'MISS': '行方不明', 'SAFE': '無事確認', 'FND': '発見', 'RCO': '再照合', 'MOB': '落水', 'CAPS': '転覆', 'ADRF': '漂流',
    'CFM': '確実', 'PRB': 'おそらく', 'UNC': '未確認', 'A1': '高確度', 'B2': '強い確度', 'C3': '中程度', 'D4': '低い', 'E5': '虚偽疑い',
}
TRIAGE = {'RED': '重症', 'YLW': '中等症', 'GRN': '軽症', 'BLK': '死亡・心肺停止'}


def _normalize_payload(raw_or_payload: str | dict) -> dict | None:
    if isinstance(raw_or_payload, dict):
        return raw_or_payload
    return parse_short_report(raw_or_payload)


def _translate_body(body: str) -> str:
    cleaned = body.replace('.', ' ').replace(',', ' ')
    parts = []
    for token in cleaned.split():
        upper = token.upper()
        if re.fullmatch(r'\d+PAX', upper):
            parts.append(f'{upper[:-3]}名')
            continue
        if re.fullmatch(r'\d+POB', upper):
            parts.append(f'乗船者{upper[:-3]}人')
            continue
        m = re.fullmatch(r'(\d+)(RED|YLW|GRN|BLK)', upper)
        if m:
            n, c = m.groups()
            parts.append(f'{TRIAGE[c]}{n}名')
            continue
        parts.append(CORE_LABELS.get(upper, token))
    return ' '.join(parts)


def _people_hint(body: str) -> str:
    upper = body.upper()
    people = []
    for n in re.findall(r'(\d+)PAX', upper):
        people.append(f'{n}名')
    for n, c in re.findall(r'(\d+)(RED|YLW|GRN|BLK)', upper):
        people.append(f'{TRIAGE[c]}{n}名')
    return ' / '.join(people) if people else '人数不詳'


def to_plain_text(raw_or_payload: str | dict) -> str:
    payload = _normalize_payload(raw_or_payload)
    if not payload:
        return ''
    category_label = CATEGORY_CODES.get(payload.get('category', ''), payload.get('category', ''))
    return (
        f"{payload['incident_id']} / {CORE_LABELS.get(payload.get('priority',''), payload.get('priority',''))} / {category_label} / {payload['seq']} / "
        f"{CORE_LABELS.get(payload['status'], payload['status'])} {CORE_LABELS.get(payload['action'], payload['action'])} / {_translate_body(payload['body'])} / "
        f"{_people_hint(payload['body'])} / {CORE_LABELS.get(payload['confidence'], payload['confidence'])} / {payload['report_time']}"
    )


def to_external_message(raw_or_payload: str | dict) -> str:
    payload = _normalize_payload(raw_or_payload)
    if not payload:
        return ''
    area = payload.get('area', 'GEN')
    return (
        f"{payload['report_time']}、{area}エリア案件 {payload['incident_id']}。"
        f"優先度 {CORE_LABELS.get(payload.get('priority',''), payload.get('priority',''))}。"
        f"状態 {CORE_LABELS.get(payload['status'], payload['status'])}、行動 {CORE_LABELS.get(payload['action'], payload['action'])}。"
        f"内容: {_translate_body(payload['body'])}。人数・属性: {_people_hint(payload['body'])}。"
        f"確度 {CORE_LABELS.get(payload['confidence'], payload['confidence'])}。"
    )
