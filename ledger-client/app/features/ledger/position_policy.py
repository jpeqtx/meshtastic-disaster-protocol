from __future__ import annotations


def project_position(latitude: float | None, longitude: float | None, policy: str) -> dict | None:
    if latitude is None or longitude is None:
        return None
    policy = (policy or 'unknown').strip().lower()
    if policy in ('hidden', 'unknown'):
        return None if policy == 'hidden' else {
            'latitude': float(latitude),
            'longitude': float(longitude),
            'render_policy': 'point',
            'display_policy': 'unknown',
        }
    if policy == 'coarse':
        return {
            'latitude': round(float(latitude), 2),
            'longitude': round(float(longitude), 2),
            'render_policy': 'point',
            'display_policy': 'coarse',
        }
    if policy == 'area-only':
        return {
            'latitude': round(float(latitude), 1),
            'longitude': round(float(longitude), 1),
            'render_policy': 'area',
            'display_policy': 'area-only',
        }
    return {
        'latitude': float(latitude),
        'longitude': float(longitude),
        'render_policy': 'point',
        'display_policy': 'exact',
    }
