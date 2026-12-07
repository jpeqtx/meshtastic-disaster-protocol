from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class MqttConfig:
    enabled: bool = False
    broker_host: str = ""
    broker_port: int = 1883
    username: str = ""
    password: str = ""
    tls_enabled: bool = False
    encryption_enabled: bool = False
    json_enabled: bool = False
    client_proxy_enabled: bool = False
    map_reporting_enabled: bool = False
    root_topic: str = "msh/JP"
    subscribe_topic: str = "msh/#"
    publish_topic: str = "msh/test"

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> 'MqttConfig':
        data = data or {}
        return cls(
            enabled=bool(data.get('enabled', False)),
            broker_host=str(data.get('broker_host', '')),
            broker_port=int(data.get('broker_port', 1883)),
            username=str(data.get('username', '')),
            password=str(data.get('password', '')),
            tls_enabled=bool(data.get('tls_enabled', False)),
            encryption_enabled=bool(data.get('encryption_enabled', False)),
            json_enabled=bool(data.get('json_enabled', False)),
            client_proxy_enabled=bool(data.get('client_proxy_enabled', False)),
            map_reporting_enabled=bool(data.get('map_reporting_enabled', False)),
            root_topic=str(data.get('root_topic', 'msh/JP')),
            subscribe_topic=str(data.get('subscribe_topic', 'msh/#')),
            publish_topic=str(data.get('publish_topic', 'msh/test')),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LoraConfig:
    region: str = "UNSET"
    modem_preset: str = "LONG_FAST"
    frequency_mhz: str = ""
    bandwidth: str = "125"
    spreading_factor: str = "12"
    coding_rate: str = "4/5"
    tx_power: str = "17"
    hop_limit: str = "3"

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> 'LoraConfig':
        data = data or {}
        return cls(
            region=str(data.get('region', 'UNSET')),
            modem_preset=str(data.get('modem_preset', 'LONG_FAST')),
            frequency_mhz=str(data.get('frequency_mhz', '')),
            bandwidth=str(data.get('bandwidth', '125')),
            spreading_factor=str(data.get('spreading_factor', '12')),
            coding_rate=str(data.get('coding_rate', '4/5')),
            tx_power=str(data.get('tx_power', '17')),
            hop_limit=str(data.get('hop_limit', '3')),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NetworkConfig:
    ntp_server: str = ""
    wifi_enabled: bool = False
    wifi_ssid: str = ""
    wifi_psk: str = ""
    ethernet_enabled: bool = False
    ipv4_mode: str = "DHCP"
    static_ip: str = ""
    gateway: str = ""
    subnet: str = ""
    dns: str = ""
    rsyslog_server: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> 'NetworkConfig':
        data = data or {}
        return cls(
            ntp_server=str(data.get('ntp_server', '')),
            wifi_enabled=bool(data.get('wifi_enabled', False)),
            wifi_ssid=str(data.get('wifi_ssid', '')),
            wifi_psk=str(data.get('wifi_psk', '')),
            ethernet_enabled=bool(data.get('ethernet_enabled', False)),
            ipv4_mode=str(data.get('ipv4_mode', 'DHCP')),
            static_ip=str(data.get('static_ip', '')),
            gateway=str(data.get('gateway', '')),
            subnet=str(data.get('subnet', '')),
            dns=str(data.get('dns', '')),
            rsyslog_server=str(data.get('rsyslog_server', '')),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChannelConfig:
    index: int = 0
    name: str = ""
    uplink_enabled: bool = False
    downlink_enabled: bool = False
    mute: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> 'ChannelConfig':
        data = data or {}
        return cls(
            index=int(data.get('index', 0)),
            name=str(data.get('name', '')),
            uplink_enabled=bool(data.get('uplink_enabled', False)),
            downlink_enabled=bool(data.get('downlink_enabled', False)),
            mute=bool(data.get('mute', False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
