from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .constants import ACTION_CODES, CATEGORY_CODES, CONFIDENCE_CODES, PRIORITY_CODES, STATUS_CODES
from .parser import parse_short_report


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    byte_count: int = 0
    parsed: dict | None = None


def _allowed_body_codes() -> set[str]:
    path = Path(__file__).resolve().parents[3] / 'seeds' / 'default_dictionary_set.json'
    if not path.exists():
        return set()
    try:
        rows = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return set()
    allowed = set()
    for row in rows:
        if row.get('entry_type') in {'code', 'rfl', 'contact', 'prefix'}:
            code = str(row.get('code', '')).upper().strip()
            if code:
                allowed.add(code)
    return allowed


ALLOWED_BODY_CODES = _allowed_body_codes()


def _is_allowed_body_token(token: str) -> bool:
    upper = token.upper()
    if upper in ALLOWED_BODY_CODES:
        return True
    if upper in {'N', 'S', 'E', 'W', 'NE', 'NW', 'SE', 'SW'}:
        return True
    if re.fullmatch(r'\d+PAX', upper):
        return True
    if re.fullmatch(r'\d+POB', upper):
        return True
    if re.fullmatch(r'(?:\d+)(?:RED|YLW|GRN|BLK)', upper):
        return True
    if re.fullmatch(r'\d{4}J', upper):
        return True
    if re.fullmatch(r'[A-Z0-9\-/]+', upper) and len(upper) <= 1:
        return True
    return False


def validate_short_report(raw_text: str) -> ValidationResult:
    text = ' '.join((raw_text or '').strip().split())
    byte_count = len(text.encode('utf-8'))
    errors: list[str] = []
    warnings: list[str] = []
    parsed = parse_short_report(text)
    if byte_count > 190:
        errors.append('191 bytes 以上は送信禁止です。')
    elif byte_count > 150:
        warnings.append('151–190 bytes は警告域です。')
    if parsed is None:
        errors.append('短報構文を解釈できません。')
        return ValidationResult(False, errors, warnings, byte_count, None)
    if parsed['priority'] not in PRIORITY_CODES:
        errors.append('priority が許可コード外です。')
    if parsed['status'] not in STATUS_CODES:
        errors.append('status が許可コード外です。')
    if parsed['action'] not in ACTION_CODES:
        errors.append('action が許可コード外です。')
    if parsed['confidence'] not in CONFIDENCE_CODES:
        errors.append('confidence が許可コード外です。')
    if parsed.get('category') not in CATEGORY_CODES:
        errors.append('incident_id 内の category が許可コード外です。')

    if parsed['status'] == 'CLO' and parsed['action'] == 'REQ':
        warnings.append('CLO と REQ の組合せです。完了報と要請が混在していないか確認してください。')
    if parsed['status'] == 'NEW' and parsed['action'] in {'ARRV', 'QSL'}:
        warnings.append('NEW と ARRV/QSL の組合せです。初報か到着/了解報か確認してください。')
    if re.search(r'@[A-Za-z0-9_.-]+', text) or re.search(r'\b\d{7,}\b', text):
        warnings.append('個人情報または連絡先らしき文字列を検出しました。外部共有前に確認してください。')

    body = str(parsed.get('body', '')).replace('.', ' ').replace(',', ' ').replace(':', ' ').replace(';', ' ')
    unknown = []
    for token in [tok for tok in body.split() if tok]:
        if re.search(r'[a-zぁ-んァ-ヶ一-龥]', token):
            continue
        if not _is_allowed_body_token(token):
            unknown.append(token)
    if unknown:
        warnings.append('未登録コードの可能性: ' + ', '.join(unknown[:8]))
    return ValidationResult(not errors, errors, warnings, byte_count, parsed)
