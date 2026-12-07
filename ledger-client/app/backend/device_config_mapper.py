from __future__ import annotations

from typing import Any, Iterable

from app.config_models import ChannelConfig, LoraConfig, MqttConfig, NetworkConfig


def split_host_port(address: str | None, default_port: int = 1883) -> tuple[str, int]:
    text = str(address or '').strip()
    if not text:
        return '', default_port
    if text.startswith('[') and ']:' in text:
        host, port_text = text.rsplit(']:', 1)
        host = f"{host}]"
        try:
            return host, int(port_text)
        except Exception:
            return host, default_port
    if text.count(':') == 1:
        host, port_text = text.rsplit(':', 1)
        try:
            return host, int(port_text)
        except Exception:
            return text, default_port
    return text, default_port


def combine_host_port(host: str | None, port: int | str | None, default_port: int = 1883) -> str:
    host_text = str(host or '').strip()
    if not host_text:
        return ''
    try:
        port_num = int(port) if port not in (None, '') else default_port
    except Exception:
        port_num = default_port
    if ':' in host_text and not host_text.startswith('['):
        return host_text
    return f'{host_text}:{port_num}'


def _message_to_dict(message: Any) -> dict[str, Any]:
    if message is None:
        return {}
    try:
        from google.protobuf.json_format import MessageToDict
        return MessageToDict(message, preserving_proto_field_name=True, use_integers_for_enums=False)
    except Exception:
        result: dict[str, Any] = {}
        descriptor = getattr(message, 'DESCRIPTOR', None)
        fields = getattr(descriptor, 'fields', []) or []
        for field in fields:
            name = getattr(field, 'name', '')
            if not name or not hasattr(message, name):
                continue
            value = getattr(message, name)
            if value in (None, '', 0, False):
                continue
            result[name] = value
        return result


def _enum_or_text(value: Any, default: str = '') -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _first(data: dict[str, Any], keys: Iterable[str], default: Any = None) -> Any:
    for key in keys:
        if key in data and data.get(key) not in (None, ''):
            return data.get(key)
    return default


def _coerce_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'yes', 'on'}
    return bool(value)


def _field_descriptor_map(message: Any) -> dict[str, Any]:
    descriptor = getattr(message, 'DESCRIPTOR', None)
    fields = getattr(descriptor, 'fields', []) or []
    return {getattr(field, 'name', ''): field for field in fields if getattr(field, 'name', '')}


def _coerce_for_field(field: Any, value: Any) -> Any:
    try:
        from google.protobuf.descriptor import FieldDescriptor
        type_id = getattr(field, 'type', None)
        enum_type = getattr(field, 'enum_type', None)
        if enum_type is not None:
            if isinstance(value, str):
                candidate = value.strip()
                values = getattr(enum_type, 'values_by_name', {}) or {}
                if candidate in values:
                    return values[candidate].number
                if candidate.upper() in values:
                    return values[candidate.upper()].number
                if candidate.isdigit() or (candidate.startswith('-') and candidate[1:].isdigit()):
                    return int(candidate)
            return int(value)
        if type_id in (FieldDescriptor.TYPE_BOOL,):
            if isinstance(value, str):
                return value.strip().lower() in {'1', 'true', 'yes', 'on'}
            return bool(value)
        if type_id in (
            FieldDescriptor.TYPE_INT32,
            FieldDescriptor.TYPE_INT64,
            FieldDescriptor.TYPE_UINT32,
            FieldDescriptor.TYPE_UINT64,
            FieldDescriptor.TYPE_SINT32,
            FieldDescriptor.TYPE_SINT64,
            FieldDescriptor.TYPE_FIXED32,
            FieldDescriptor.TYPE_FIXED64,
            FieldDescriptor.TYPE_SFIXED32,
            FieldDescriptor.TYPE_SFIXED64,
        ):
            return int(float(value))
        if type_id in (FieldDescriptor.TYPE_FLOAT, FieldDescriptor.TYPE_DOUBLE):
            return float(value)
        return '' if value is None else str(value)
    except Exception:
        return value if isinstance(value, str) else value


def _set_proto_field(message: Any, field_name: str, value: Any) -> bool:
    if message is None or not hasattr(message, field_name):
        return False
    field_map = _field_descriptor_map(message)
    field = field_map.get(field_name)
    new_value = _coerce_for_field(field, value) if field is not None else value
    old_value = getattr(message, field_name)
    try:
        changed = old_value != new_value
    except Exception:
        changed = True
    if not changed:
        return False
    setattr(message, field_name, new_value)
    return True


def _set_first_alias(message: Any, aliases: Iterable[str], value: Any) -> str | None:
    aliases = list(aliases)
    if message is None:
        return None
    existing = [name for name in aliases if hasattr(message, name) or name in _field_descriptor_map(message)]
    for name in existing:
        if _set_proto_field(message, name, value):
            return name
    return None


def _iter_channel_entries(local_node: Any) -> list[tuple[int, Any]]:
    channels = getattr(local_node, 'channels', None)
    result: list[tuple[int, Any]] = []
    if isinstance(channels, dict):
        iterable = channels.items()
    elif isinstance(channels, (list, tuple)):
        iterable = enumerate(channels)
    else:
        return result
    for key, channel in iterable:
        if channel is None:
            continue
        idx = getattr(channel, 'index', None)
        if idx in (None, ''):
            try:
                idx = int(key)
            except Exception:
                idx = len(result)
        result.append((int(idx), channel))
    result.sort(key=lambda item: item[0])
    return result


def _channel_settings_message(channel: Any) -> Any:
    settings = getattr(channel, 'settings', None)
    return settings if settings is not None else channel


def _read_channel_configs(local_node: Any) -> list[dict[str, Any]]:
    configs: list[dict[str, Any]] = []
    for index, channel in _iter_channel_entries(local_node):
        raw = _message_to_dict(_channel_settings_message(channel))
        configs.append(ChannelConfig(
            index=index,
            name=str(raw.get('name', '')),
            uplink_enabled=_coerce_bool(_first(raw, ('uplink_enabled', 'uplinkEnabled'), False)),
            downlink_enabled=_coerce_bool(_first(raw, ('downlink_enabled', 'downlinkEnabled'), False)),
            mute=_coerce_bool(raw.get('mute', False)),
        ).to_dict())
    return configs


def _write_channel(local_node: Any, index: int, channel: Any) -> None:
    writer = getattr(local_node, 'writeChannel', None)
    if not callable(writer):
        return
    try:
        writer(index)
        return
    except TypeError:
        pass
    try:
        writer(channel)
    except Exception:
        return


def read_device_config_state(local_node: Any) -> dict[str, Any]:
    local_config = getattr(local_node, 'localConfig', None)
    module_config = getattr(local_node, 'moduleConfig', None)
    lora_message = getattr(local_config, 'lora', None)
    mqtt_message = getattr(module_config, 'mqtt', None)
    network_message = getattr(local_config, 'network', None)

    lora_raw = _message_to_dict(lora_message)
    mqtt_raw = _message_to_dict(mqtt_message)
    network_raw = _message_to_dict(network_message)

    host, port = split_host_port(_first(mqtt_raw, ('address', 'broker_address', 'server_address'), ''))
    mqtt = MqttConfig(
        enabled=_coerce_bool(mqtt_raw.get('enabled', False)),
        broker_host=host,
        broker_port=port,
        username=str(mqtt_raw.get('username', '')),
        password=str(mqtt_raw.get('password', '')),
        tls_enabled=_coerce_bool(_first(mqtt_raw, ('tls_enabled', 'tls'), False)),
        encryption_enabled=_coerce_bool(mqtt_raw.get('encryption_enabled', False)),
        json_enabled=_coerce_bool(mqtt_raw.get('json_enabled', False)),
        client_proxy_enabled=_coerce_bool(_first(mqtt_raw, ('client_proxy_enabled', 'proxy_to_client_enabled', 'proxy_to_client'), False)),
        map_reporting_enabled=_coerce_bool(mqtt_raw.get('map_reporting_enabled', False)),
        root_topic=str(_first(mqtt_raw, ('root', 'root_topic'), 'msh/JP')),
        subscribe_topic='msh/#',
        publish_topic='msh/test',
    )
    lora = LoraConfig(
        region=_enum_or_text(_first(lora_raw, ('region',), 'UNSET'), 'UNSET'),
        modem_preset=_enum_or_text(_first(lora_raw, ('modem_preset', 'modemPreset'), 'LONG_FAST'), 'LONG_FAST'),
        frequency_mhz=str(_first(lora_raw, ('frequency', 'frequency_mhz', 'frequencyMHz', 'frequencyMhz'), '')),
        bandwidth=str(_first(lora_raw, ('bandwidth',), '125')),
        spreading_factor=str(_first(lora_raw, ('spreading_factor', 'spreadingFactor'), '12')),
        coding_rate=str(_first(lora_raw, ('coding_rate', 'codingRate'), '4/5')),
        tx_power=str(_first(lora_raw, ('tx_power', 'txPower'), '17')),
        hop_limit=str(_first(lora_raw, ('hop_limit', 'hopLimit'), '3')),
    )
    network = NetworkConfig(
        ntp_server=str(_first(network_raw, ('ntp_server', 'ntpServer'), '')),
        wifi_enabled=_coerce_bool(_first(network_raw, ('wifi_enabled', 'wifiEnabled'), False)),
        wifi_ssid=str(_first(network_raw, ('wifi_ssid', 'wifiSsid', 'ssid'), '')),
        wifi_psk=str(_first(network_raw, ('wifi_psk', 'wifiPsk', 'psk'), '')),
        ethernet_enabled=_coerce_bool(_first(network_raw, ('ethernet_enabled', 'eth_enabled', 'ethEnabled'), False)),
        ipv4_mode=_enum_or_text(_first(network_raw, ('address_mode', 'ipv4_mode', 'ipv4_networking_mode', 'networking_mode'), 'DHCP'), 'DHCP'),
        static_ip=str(_first(network_raw, ('ipv4_static_address', 'static_ip', 'static_address'), '')),
        gateway=str(_first(network_raw, ('ipv4_gateway', 'gateway'), '')),
        subnet=str(_first(network_raw, ('ipv4_subnet', 'subnet'), '')),
        dns=str(_first(network_raw, ('dns_server', 'dns', 'ipv4_dns'), '')),
        rsyslog_server=str(_first(network_raw, ('rsyslog_server', 'rsyslogServer'), '')),
    )

    return {
        'mqtt': mqtt.to_dict(),
        'lora': lora.to_dict(),
        'network': network.to_dict(),
        'channels': _read_channel_configs(local_node),
    }


def apply_device_config_state(local_node: Any, state: dict[str, Any]) -> dict[str, list[str]]:
    result = {'mqtt': [], 'lora': [], 'network': [], 'channels': []}
    local_config = getattr(local_node, 'localConfig', None)
    module_config = getattr(local_node, 'moduleConfig', None)
    lora_message = getattr(local_config, 'lora', None)
    mqtt_message = getattr(module_config, 'mqtt', None)
    network_message = getattr(local_config, 'network', None)

    mqtt = MqttConfig.from_dict((state or {}).get('mqtt'))
    lora = LoraConfig.from_dict((state or {}).get('lora'))
    network = NetworkConfig.from_dict((state or {}).get('network'))
    channels = [ChannelConfig.from_dict(item) for item in ((state or {}).get('channels') or [])]

    mqtt_address = combine_host_port(mqtt.broker_host, mqtt.broker_port)
    for aliases, value, label in [
        (('enabled',), mqtt.enabled, 'enabled'),
        (('address', 'broker_address', 'server_address'), mqtt_address, 'address'),
        (('username',), mqtt.username, 'username'),
        (('password',), mqtt.password, 'password'),
        (('root', 'root_topic'), mqtt.root_topic, 'root_topic'),
        (('tls_enabled', 'tls'), mqtt.tls_enabled, 'tls_enabled'),
        (('encryption_enabled',), mqtt.encryption_enabled, 'encryption_enabled'),
        (('json_enabled',), mqtt.json_enabled, 'json_enabled'),
        (('client_proxy_enabled', 'proxy_to_client_enabled', 'proxy_to_client'), mqtt.client_proxy_enabled, 'client_proxy_enabled'),
        (('map_reporting_enabled',), mqtt.map_reporting_enabled, 'map_reporting_enabled'),
    ]:
        if _set_first_alias(mqtt_message, aliases, value):
            result['mqtt'].append(label)

    for aliases, value, label in [
        (('region',), lora.region, 'region'),
        (('modem_preset', 'modemPreset'), lora.modem_preset, 'modem_preset'),
        (('frequency', 'frequency_mhz', 'frequencyMHz', 'frequencyMhz'), lora.frequency_mhz, 'frequency_mhz'),
        (('bandwidth',), lora.bandwidth, 'bandwidth'),
        (('spreading_factor', 'spreadingFactor'), lora.spreading_factor, 'spreading_factor'),
        (('coding_rate', 'codingRate'), lora.coding_rate, 'coding_rate'),
        (('tx_power', 'txPower'), lora.tx_power, 'tx_power'),
        (('hop_limit', 'hopLimit'), lora.hop_limit, 'hop_limit'),
    ]:
        if _set_first_alias(lora_message, aliases, value):
            result['lora'].append(label)

    for aliases, value, label in [
        (('ntp_server', 'ntpServer'), network.ntp_server, 'ntp_server'),
        (('wifi_enabled', 'wifiEnabled'), network.wifi_enabled, 'wifi_enabled'),
        (('wifi_ssid', 'wifiSsid', 'ssid'), network.wifi_ssid, 'wifi_ssid'),
        (('wifi_psk', 'wifiPsk', 'psk'), network.wifi_psk, 'wifi_psk'),
        (('ethernet_enabled', 'eth_enabled', 'ethEnabled'), network.ethernet_enabled, 'ethernet_enabled'),
        (('address_mode', 'ipv4_mode', 'ipv4_networking_mode', 'networking_mode'), network.ipv4_mode, 'ipv4_mode'),
        (('ipv4_static_address', 'static_ip', 'static_address'), network.static_ip, 'static_ip'),
        (('ipv4_gateway', 'gateway'), network.gateway, 'gateway'),
        (('ipv4_subnet', 'subnet'), network.subnet, 'subnet'),
        (('dns_server', 'dns', 'ipv4_dns'), network.dns, 'dns'),
        (('rsyslog_server', 'rsyslogServer'), network.rsyslog_server, 'rsyslog_server'),
    ]:
        if _set_first_alias(network_message, aliases, value):
            result['network'].append(label)

    channel_map = {index: channel for index, channel in _iter_channel_entries(local_node)}
    for cfg in channels:
        channel = channel_map.get(cfg.index)
        if channel is None:
            continue
        settings_message = _channel_settings_message(channel)
        changed_labels: list[str] = []
        for aliases, value, label in [
            (('name',), cfg.name, 'name'),
            (('uplink_enabled', 'uplinkEnabled'), cfg.uplink_enabled, 'uplink_enabled'),
            (('downlink_enabled', 'downlinkEnabled'), cfg.downlink_enabled, 'downlink_enabled'),
            (('mute',), cfg.mute, 'mute'),
        ]:
            if _set_first_alias(settings_message, aliases, value):
                changed_labels.append(label)
        if changed_labels:
            _write_channel(local_node, cfg.index, channel)
            result['channels'].append(f'ch{cfg.index}:{"/".join(changed_labels)}')
    return result


def build_config_diff(before: dict[str, Any] | None, after: dict[str, Any] | None) -> list[str]:
    before = before or {}
    after = after or {}
    lines: list[str] = []
    for section in ('mqtt', 'network', 'lora'):
        left = before.get(section, {}) or {}
        right = after.get(section, {}) or {}
        keys = sorted(set(left) | set(right))
        for key in keys:
            if left.get(key) != right.get(key):
                lines.append(f'{section}.{key}: {left.get(key)!r} -> {right.get(key)!r}')

    left_channels = {int(item.get('index', 0)): item for item in (before.get('channels') or [])}
    right_channels = {int(item.get('index', 0)): item for item in (after.get('channels') or [])}
    for index in sorted(set(left_channels) | set(right_channels)):
        left = left_channels.get(index, {})
        right = right_channels.get(index, {})
        for key in sorted(set(left) | set(right)):
            if left.get(key) != right.get(key):
                lines.append(f'channels[{index}].{key}: {left.get(key)!r} -> {right.get(key)!r}')
    return lines
