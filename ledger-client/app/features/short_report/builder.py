from __future__ import annotations

from datetime import datetime


def _normalize_token(value: str) -> str:
    return ' '.join((value or '').replace('\n', ' ').split())


def build_guided_body(*, event: str = '', human: str = '', support: str = '', risk: str = '', target: str = '', free_text: str = '') -> str:
    parts = [_normalize_token(v) for v in [event, human, support, risk, target, free_text]]
    joined = ' '.join(p for p in parts if p)
    return joined.strip() or 'NIL'


def build_raw_short_report(*, priority: str, incident_id: str, seq: str, status: str, action: str, body: str,
                           confidence: str, report_time: str | None = None) -> str:
    report_time = _normalize_token(report_time or f"{datetime.now():%H%M}J")
    body = _normalize_token(body).rstrip('.')
    body = f"{body}." if body else 'NIL.'
    return f"[[{priority}]] {incident_id} {seq} {status} {action}: {body} {confidence} {report_time}".strip()
