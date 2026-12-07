from __future__ import annotations

from datetime import datetime
from typing import Any, Callable


def extract_node_id(node: Any) -> str:
    if isinstance(node, dict):
        user = node.get("user", {}) or {}
        return str(user.get("id") or node.get("id") or node.get("num") or "unknown")
    return "unknown"


def normalize_node(node_id: str, node: dict, normalize: Callable[[object], str]) -> dict:
    user = node.get("user", {}) or {}
    device_metrics = node.get("deviceMetrics", {}) or {}
    position = node.get("position", {}) or {}
    last_heard = node.get("lastHeard") or node.get("last_heard") or ""
    if isinstance(last_heard, (int, float)) and last_heard:
        last_heard = datetime.fromtimestamp(last_heard).strftime("%Y/%m/%d %H:%M:%S")
    else:
        last_heard = normalize(last_heard or "")

    latitude = position.get("latitude")
    longitude = position.get("longitude")
    altitude = position.get("altitude")

    if latitude is None and position.get("latitudeI") is not None:
        try:
            latitude = float(position.get("latitudeI")) / 1e7
        except Exception:
            latitude = None
    if longitude is None and position.get("longitudeI") is not None:
        try:
            longitude = float(position.get("longitudeI")) / 1e7
        except Exception:
            longitude = None
    if altitude is None and position.get("altitudeMeters") is not None:
        try:
            altitude = float(position.get("altitudeMeters"))
        except Exception:
            altitude = None

    return {
        "node_id": normalize(user.get("id") or node_id),
        "short_name": normalize(user.get("shortName") or ""),
        "long_name": normalize(user.get("longName") or ""),
        "last_heard": last_heard,
        "battery_level": normalize(device_metrics.get("batteryLevel") or ""),
        "rssi": normalize(node.get("rssi") or device_metrics.get("rssi") or ""),
        "snr": normalize(node.get("snr") or device_metrics.get("snr") or ""),
        "latitude": latitude,
        "longitude": longitude,
        "altitude": altitude,
        "raw": node,
    }
