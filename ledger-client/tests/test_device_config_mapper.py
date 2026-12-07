import unittest

from app.backend.device_config_mapper import build_config_diff, combine_host_port, split_host_port


class DeviceConfigMapperTests(unittest.TestCase):
    def test_split_host_port(self):
        self.assertEqual(split_host_port('mqtt.example.jp:1884'), ('mqtt.example.jp', 1884))
        self.assertEqual(split_host_port('mqtt.example.jp'), ('mqtt.example.jp', 1883))

    def test_combine_host_port(self):
        self.assertEqual(combine_host_port('mqtt.example.jp', 1883), 'mqtt.example.jp:1883')
        self.assertEqual(combine_host_port('', 1883), '')

    def test_build_config_diff(self):
        before = {
            'mqtt': {'enabled': False, 'broker_host': 'a'},
            'network': {'wifi_enabled': False},
            'lora': {'region': 'JP'},
            'channels': [{'index': 0, 'uplink_enabled': False, 'downlink_enabled': False}],
        }
        after = {
            'mqtt': {'enabled': True, 'broker_host': 'b'},
            'network': {'wifi_enabled': True},
            'lora': {'region': 'JP'},
            'channels': [{'index': 0, 'uplink_enabled': True, 'downlink_enabled': False}],
        }
        lines = build_config_diff(before, after)
        self.assertTrue(any('mqtt.enabled' in line for line in lines))
        self.assertTrue(any('network.wifi_enabled' in line for line in lines))
        self.assertTrue(any('channels[0].uplink_enabled' in line for line in lines))


if __name__ == '__main__':
    unittest.main()
