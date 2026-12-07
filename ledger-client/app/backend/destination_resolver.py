from __future__ import annotations

from typing import Callable


def resolve_destination_id(
    destination_id: str,
    nodes: list[tuple[str, dict]],
    normalize: Callable[[object], str],
) -> int | str | None:
    raw = normalize(destination_id).strip()
    if not raw:
        return None

    lowered = raw.casefold()
    if lowered in {"^all", "all", "broadcast", "全体"}:
        return None

    if raw.startswith("!"):
        return raw

    if raw.isdigit():
        return int(raw)

    for node_key, node in nodes:
        user = node.get("user", {}) or {}
        candidates = {
            str(node_key),
            str(node.get("id") or ""),
            str(node.get("num") or ""),
            str(user.get("id") or ""),
            str(user.get("longName") or ""),
            str(user.get("shortName") or ""),
        }
        normalized = {normalize(c).casefold() for c in candidates if c}
        if lowered in normalized:
            resolved_id = str(user.get("id") or node.get("id") or node_key)
            if resolved_id.startswith("!"):
                return resolved_id
            node_num = node.get("num")
            if isinstance(node_num, int):
                return node_num
            if str(node_num).isdigit():
                return int(str(node_num))
            return str(resolved_id)

    raise ValueError(
        "Destination could not be resolved. Use ^all, !xxxxxxxx, nodeNum, shortName, or longName."
    )
