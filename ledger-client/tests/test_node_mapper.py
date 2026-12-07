from __future__ import annotations

import unittest

from app.backend.node_mapper import normalize_node
from app.backend.text_utils import normalize_text


class NodeMapperTests(unittest.TestCase):
    def test_lat_lon_integer_fields(self):
        node = {
            'user': {'id': '!abcd1234', 'shortName': 'BASE', 'longName': 'Tokyo Base'},
            'position': {'latitudeI': 356812360, 'longitudeI': 1397671250, 'altitudeMeters': 12},
            'deviceMetrics': {'batteryLevel': 77},
        }
        result = normalize_node('!abcd1234', node, normalize_text)
        self.assertAlmostEqual(result['latitude'], 35.681236)
        self.assertAlmostEqual(result['longitude'], 139.767125)
        self.assertEqual(result['altitude'], 12.0)
