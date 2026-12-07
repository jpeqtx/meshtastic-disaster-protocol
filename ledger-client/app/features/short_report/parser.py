from __future__ import annotations

import re
from typing import Any

REPORT_RE = re.compile(
    r"^\[\[(?P<priority>[A-Z]+)\]\]\s+"
    r"(?P<incident_id>[A-Z0-9]{1,5}-[A-Z0-9]{1,5}-\d{8}-\d{3,4}(?:-[A-Z0-9]+)?)\s+"
    r"(?P<seq>S\d{2,3})\s+"
    r"(?P<status>[A-Z]+)\s+"
    r"(?P<action>[A-Z]+):\s+"
    r"(?P<body>.+?)\s+"
    r"(?P<confidence>(?:[A-E][1-5]|CFM|PRB|UNC))\s+"
    r"(?P<report_time>\d{4}J)$"
)


def parse_short_report(raw_text: str) -> dict[str, Any] | None:
    text = ' '.join((raw_text or '').strip().split())
    match = REPORT_RE.match(text)
    if not match:
        return None
    payload = match.groupdict()
    parts = payload['incident_id'].split('-')
    payload['area'] = parts[0] if parts else ''
    payload['category'] = parts[1] if len(parts) > 1 else ''
    payload['raw_text'] = text
    return payload
