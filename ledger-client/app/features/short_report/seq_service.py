from __future__ import annotations


def next_seq(latest_seq: int) -> str:
    value = max(0, int(latest_seq or 0)) + 1
    return f"S{value:02d}" if value < 100 else f"S{value:03d}"
