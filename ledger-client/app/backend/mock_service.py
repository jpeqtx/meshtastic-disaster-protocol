from __future__ import annotations

from datetime import datetime
import json
import zipfile
from pathlib import Path
import itertools
import random

from PySide6.QtCore import QObject, QTimer, Signal

from app.backend.device_config_mapper import build_config_diff
from app.config_models import ChannelConfig, LoraConfig, MqttConfig, NetworkConfig


class ServiceSignals(QObject):
    connection_changed = Signal(dict)
    packet_received = Signal(dict)
    ack_received = Signal(dict)
    node_updated = Signal(dict)
    nodes_loaded = Signal(list)
    log_line = Signal(str)
    error = Signal(str)


class MockMeshtasticService:
    def __init__(self) -> None:
        self.signals = ServiceSignals()
        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.connected = False
        self.counter = itertools.count(1)
        self.nodes = [
            {
                'node_id': '!a1b2c3d4', 'short_name': 'BASE', 'long_name': 'Tokyo Base',
                'last_heard': self._now(), 'battery_level': '100', 'rssi': '-71', 'snr': '9.5',
                'latitude': 35.681236, 'longitude': 139.767125, 'altitude': 10, 'raw': {},
            },
            {
                'node_id': '!f0e1d2c3', 'short_name': 'MOB1', 'long_name': 'Field Unit 1',
                'last_heard': self._now(), 'battery_level': '83', 'rssi': '-92', 'snr': '4.2',
                'latitude': 35.689592, 'longitude': 139.700413, 'altitude': 32, 'raw': {},
            },
        ]
        self.device_state = {
            'mqtt': MqttConfig(
                enabled=True,
                broker_host='mqtt.example.jp',
                broker_port=1883,
                username='mesh',
                password='secret',
                tls_enabled=False,
                encryption_enabled=False,
                json_enabled=True,
                client_proxy_enabled=False,
                map_reporting_enabled=False,
                root_topic='msh/JP',
            ).to_dict(),
            'network': NetworkConfig(
                ntp_server='ntp.nict.jp',
                wifi_enabled=True,
                wifi_ssid='MockWiFi',
                wifi_psk='mockpassword',
                ethernet_enabled=False,
                ipv4_mode='DHCP',
                static_ip='',
                gateway='',
                subnet='',
                dns='8.8.8.8',
                rsyslog_server='',
            ).to_dict(),
            'channels': [
                ChannelConfig(index=0, name='Primary', uplink_enabled=True, downlink_enabled=True, mute=False).to_dict(),
                ChannelConfig(index=1, name='Ops', uplink_enabled=False, downlink_enabled=False, mute=False).to_dict(),
            ],
            'lora': LoraConfig(region='JP', modem_preset='LONG_FAST', frequency_mhz='920.875', bandwidth='125', spreading_factor='12', coding_rate='4/5', tx_power='17', hop_limit='3').to_dict(),
        }

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime('%Y/%m/%d %H:%M:%S')


    def export_device_backup(self, path: Path) -> dict:
        payload = {
            'schema': 1,
            'created_at': self._now(),
            'connection_kind': 'mock',
            'connection_target': 'mock',
            'device_config': self.read_device_settings(),
            'local_node_summary': dict(self.nodes[0]),
            'local_node_internal': {'mock': True},
            'nodes': [dict(node) for node in self.nodes],
            'nodes_raw': [dict(node) for node in self.nodes],
            'nodes_by_num_raw': {},
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('device_backup.json', json.dumps(payload, ensure_ascii=False, indent=2))
        self.signals.log_line.emit(f'[MOCK CFG] device backup exported {path}')
        return {'path': str(path), 'node_count': len(self.nodes), 'has_local_summary': True}

    def restore_device_backup(self, path: Path) -> dict:
        with zipfile.ZipFile(path, 'r') as zf:
            payload = json.loads(zf.read('device_backup.json').decode('utf-8'))
        cfg = payload.get('device_config') or {}
        self.apply_device_settings(cfg)
        local = payload.get('local_node_summary') or {}
        if self.nodes:
            self.nodes[0]['short_name'] = str(local.get('short_name', self.nodes[0].get('short_name', '')))
            self.nodes[0]['long_name'] = str(local.get('long_name', self.nodes[0].get('long_name', '')))
        self.signals.log_line.emit(f'[MOCK CFG] device backup restored {path}')
        return {'path': str(path), 'restored_owner': True, 'restored_config': True, 'snapshot_nodes': len(payload.get('nodes') or []), 'includes_internal': True}

    def list_serial_ports(self) -> list[str]:
        return ['COM3', 'COM6', 'COM9']

    def list_ble_devices(self) -> list[str]:
        return ['T-ECHO | AA:BB:CC:DD:EE:01', 'T-DECK | AA:BB:CC:DD:EE:02']

    def connect_serial(self, port: str | None = None) -> None:
        self.connected = True
        self.signals.connection_changed.emit({'connected': True, 'kind': 'serial', 'target': port or 'COM6', 'status_text': 'mock connected'})
        self.signals.nodes_loaded.emit(self.nodes)
        self.signals.log_line.emit(f"[MOCK] serial connected: {port or 'COM6'}")
        self.timer.start(2200)

    def connect_tcp(self, host: str, port: int = 4403) -> None:
        self.connected = True
        self.signals.connection_changed.emit({'connected': True, 'kind': 'tcp', 'target': f'{host}:{port}', 'status_text': 'mock connected'})
        self.signals.nodes_loaded.emit(self.nodes)
        self.signals.log_line.emit(f'[MOCK] tcp connected: {host}:{port}')
        self.timer.start(2200)

    def connect_ble(self, address_or_name: str | None = None) -> None:
        self.connected = True
        target = address_or_name or 'auto'
        self.signals.connection_changed.emit({'connected': True, 'kind': 'ble', 'target': target, 'status_text': 'mock connected'})
        self.signals.nodes_loaded.emit(self.nodes)
        self.signals.log_line.emit(f'[MOCK] ble connected: {target}')
        self.timer.start(2200)

    def disconnect(self) -> None:
        self.connected = False
        self.timer.stop()
        self.signals.connection_changed.emit({'connected': False, 'kind': None, 'target': None, 'status_text': 'disconnected'})
        self.signals.log_line.emit('[MOCK] disconnected')

    def send_text(self, text: str, channel_index: int = 0, destination_id: str = '^all') -> bool:
        self.signals.log_line.emit(f'[MOCK TX] ch={channel_index} to={destination_id} text={text}')
        self.signals.ack_received.emit({'destination_id': destination_id, 'channel': int(channel_index), 'ack_state': '送信受理', 'text': text})
        self.signals.packet_received.emit({'rx_time': self._now(), 'from_id': '!localnode', 'to_id': destination_id, 'channel': channel_index, 'text': text, 'raw': {'mock': True}})
        return True

    def send_waypoint(self, **kwargs) -> bool:
        self.signals.log_line.emit(f'[MOCK TX] waypoint {kwargs}')
        return True

    def set_owner(self, long_name: str = '', short_name: str = '') -> None:
        self.signals.log_line.emit(f'[MOCK CFG] owner long={long_name} short={short_name}')

    def set_url(self, url: str, add_only: bool = False) -> None:
        self.signals.log_line.emit(f'[MOCK CFG] setURL add_only={add_only} url={url}')

    def write_config(self, config_name: str) -> None:
        self.signals.log_line.emit(f'[MOCK CFG] writeConfig {config_name}')

    def get_local_node_summary(self) -> dict:
        return dict(self.nodes[0]) if self.nodes else {}


    def get_local_map_position(self) -> dict:
        return {'latitude': 35.681236, 'longitude': 139.767125, 'label': 'Tokyo Base'}

    def read_device_settings(self) -> dict:
        self.signals.log_line.emit('[MOCK CFG] device settings loaded')
        return {
            'mqtt': dict(self.device_state['mqtt']),
            'network': dict(self.device_state['network']),
            'channels': [dict(item) for item in self.device_state['channels']],
            'lora': dict(self.device_state['lora']),
        }

    def apply_device_settings(self, state: dict) -> dict:
        before = self.read_device_settings()
        self.device_state = {
            'mqtt': MqttConfig.from_dict((state or {}).get('mqtt')).to_dict(),
            'network': NetworkConfig.from_dict((state or {}).get('network')).to_dict(),
            'channels': [ChannelConfig.from_dict(item).to_dict() for item in ((state or {}).get('channels') or [])],
            'lora': LoraConfig.from_dict((state or {}).get('lora')).to_dict(),
        }
        diff = build_config_diff(before, self.device_state)
        self.signals.log_line.emit(f'[MOCK CFG] apply device settings diff={len(diff)}')
        return self.read_device_settings()

    def _tick(self) -> None:
        i = next(self.counter)
        node = random.choice(self.nodes)
        node['last_heard'] = self._now()
        node['rssi'] = str(random.randint(-110, -60))
        node['snr'] = str(round(random.uniform(1.1, 10.2), 1))
        node['latitude'] = float(node['latitude']) + random.uniform(-0.0015, 0.0015)
        node['longitude'] = float(node['longitude']) + random.uniform(-0.0015, 0.0015)
        self.signals.node_updated.emit(dict(node))
        self.signals.packet_received.emit({'rx_time': self._now(), 'from_id': node['node_id'], 'to_id': '^all', 'channel': 0, 'text': f'mock rx packet {i}', 'raw': {'mock': True, 'seq': i}})

    def send_heartbeat(self) -> bool:
        self.signals.log_line.emit('[WATCHDOG] mock heartbeat sent')
        return True
