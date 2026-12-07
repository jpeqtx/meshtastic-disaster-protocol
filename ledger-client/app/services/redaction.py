from __future__ import annotations

import json
import re
from typing import Any

SENSITIVE_KEYS = {
    'password', 'wifi_psk', 'psk', 'secret', 'token',
    'private_name', 'private_kana', 'private_dob', 'private_medical',
    'private_family_contact', 'private_notes',
}

_LONG_DIGIT_RE = re.compile(r'\b\d{7,}\b')
_EMAIL_RE = re.compile(r'\b[^\s@]+@[^\s@]+\.[^\s@]+\b')


def redact_sensitive(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            key = str(k)
            if key in SENSITIVE_KEYS:
                out[key] = '[REDACTED]'
            else:
                out[key] = redact_sensitive(v)
        return out
    if isinstance(value, list):
        return [redact_sensitive(v) for v in value]
    if isinstance(value, tuple):
        return [redact_sensitive(v) for v in value]
    if isinstance(value, str):
        text = _EMAIL_RE.sub('[REDACTED]', value)
        text = _LONG_DIGIT_RE.sub('[REDACTED]', text)
        return text
    return value


def redact_json_text(text: str) -> str:
    raw = str(text or '')
    try:
        data = json.loads(raw)
    except Exception:
        return _LONG_DIGIT_RE.sub('[REDACTED]', _EMAIL_RE.sub('[REDACTED]', raw))
    return json.dumps(redact_sensitive(data), ensure_ascii=False)
