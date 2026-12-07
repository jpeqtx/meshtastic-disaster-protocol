from __future__ import annotations

from typing import Any


def normalize_text(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bytes):
        for enc in ("utf-8", "utf-8-sig", "cp932", "shift_jis", "latin1"):
            try:
                text = value.decode(enc)
                break
            except Exception:
                continue
        else:
            text = value.decode("utf-8", errors="replace")
    else:
        text = str(value)

    if any(ch in text for ch in ("ã", "â", "ï", "ð", "Ã", "Â")):
        try:
            text = text.encode("latin1").decode("utf-8")
        except Exception:
            pass

    text = text.replace("･", "・")
    text = text.replace("·", "・")
    text = text.replace("•", "・")
    return text
