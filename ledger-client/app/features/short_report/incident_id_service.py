from __future__ import annotations

from datetime import datetime


def sanitize_area(area: str) -> str:
    clean = ''.join(ch for ch in (area or '').upper() if ch.isalnum())
    return (clean or 'GEN')[:5]


def build_incident_id(area: str, category: str, when: datetime | None = None) -> str:
    when = when or datetime.now()
    return f"{sanitize_area(area)}-{(category or 'Q').upper()[:5]}-{when:%Y%m%d-%H%M}"
