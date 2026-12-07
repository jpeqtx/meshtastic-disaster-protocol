from __future__ import annotations

import unittest

from app.config_models import ChannelConfig, LoraConfig, MqttConfig, NetworkConfig


class ConfigModelTests(unittest.TestCase):
    def test_mqtt_roundtrip(self):
        cfg = MqttConfig(broker_host='localhost', broker_port=1884, subscribe_topic='msh/#', json_enabled=True)
        loaded = MqttConfig.from_dict(cfg.to_dict())
        self.assertEqual(loaded.broker_port, 1884)
        self.assertTrue(loaded.json_enabled)

    def test_lora_roundtrip(self):
        cfg = LoraConfig(region='JP', modem_preset='LONG_FAST', tx_power='20')
        self.assertEqual(LoraConfig.from_dict(cfg.to_dict()).region, 'JP')

    def test_network_roundtrip(self):
        cfg = NetworkConfig(wifi_enabled=True, wifi_ssid='SSID', ipv4_mode='STATIC', static_ip='192.168.1.2')
        loaded = NetworkConfig.from_dict(cfg.to_dict())
        self.assertTrue(loaded.wifi_enabled)
        self.assertEqual(loaded.static_ip, '192.168.1.2')

    def test_channel_roundtrip(self):
        cfg = ChannelConfig(index=1, name='Ops', uplink_enabled=True, downlink_enabled=False, mute=True)
        loaded = ChannelConfig.from_dict(cfg.to_dict())
        self.assertEqual(loaded.index, 1)
        self.assertTrue(loaded.mute)


if __name__ == '__main__':
    unittest.main()
