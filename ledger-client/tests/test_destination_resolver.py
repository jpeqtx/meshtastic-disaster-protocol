from __future__ import annotations

import unittest

from app.backend.destination_resolver import resolve_destination_id
from app.backend.text_utils import normalize_text


class DestinationResolverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.nodes = [
            ('!abcd1234', {'user': {'id': '!abcd1234', 'shortName': 'BASE', 'longName': 'Tokyo Base'}, 'num': 123}),
        ]

    def test_broadcast(self):
        self.assertIsNone(resolve_destination_id('^all', self.nodes, normalize_text))

    def test_short_name(self):
        self.assertEqual(resolve_destination_id('BASE', self.nodes, normalize_text), '!abcd1234')

    def test_node_num(self):
        self.assertEqual(resolve_destination_id('123', self.nodes, normalize_text), 123)
