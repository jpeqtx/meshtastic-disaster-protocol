from __future__ import annotations

from datetime import datetime
import json
import zipfile
from pathlib import Path
from typing import Any, Callable, List, Optional
import traceback

from PySide6.QtCore import QObject, Signal

from app.backend.destination_resolver import resolve_destination_id
from app.backend.device_config_mapper import _message_to_dict, apply_device_config_state, build_config_diff, read_device_config_state
from app.backend.node_mapper import extract_node_id, normalize_node
from app.backend.text_utils import normalize_text


class ServiceSignals(QObject):
    connection_changed = Signal(dict)
    packet_received = Signal(dict)
    ack_received = Signal(dict)
    node_updated = Signal(dict)
    nodes_loaded = Signal(list)
    log_line = Signal(str)
    error = Signal(str)


class MeshtasticService:
    def __init__(self) -> None:
        self.signals = ServiceSignals()
        self.iface: Any = None
        self.connection_kind: Optional[str] = None
        self.connection_target: Optional[str] = None
        self._subscriptions: List[tuple[Callable[..., None], str]] = []

    def _log(self, message: str) -> None:
        self.signals.log_line.emit(normalize_text(message))

    def _emit_error(self, exc: Exception | str) -> None:
        msg = normalize_text(exc)
        self.signals.error.emit(msg)
        self._log(f"[ERROR] {msg}")

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y/%m/%d %H:%M:%S")

    def _require_iface(self) -> None:
        if self.iface is None:
            raise RuntimeError("Meshtastic not connected")

    def _require_local_node(self) -> Any:
        self._require_iface()
        local_node = getattr(self.iface, 'localNode', None)
        if local_node is None:
            raise RuntimeError('localNode unavailable')
        return local_node

    def _iter_nodes(self) -> list[tuple[str, dict]]:
        if self.iface is None:
            return []
        return list((getattr(self.iface, 'nodes', {}) or {}).items())


    @staticmethod
    def _json_safe(value: Any) -> Any:
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, dict):
            return {str(k): MeshtasticService._json_safe(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [MeshtasticService._json_safe(v) for v in value]
        try:
            if hasattr(value, 'ListFields') or hasattr(value, 'DESCRIPTOR'):
                return MeshtasticService._json_safe(_message_to_dict(value))
        except Exception:
            pass
        if hasattr(value, '__dict__'):
            safe = {}
            for k, v in vars(value).items():
                if str(k).startswith('_'):
                    continue
                safe[str(k)] = MeshtasticService._json_safe(v)
            if safe:
                return safe
        return normalize_text(value)

    def _local_node_summary(self) -> dict[str, Any] | None:
        try:
            self._require_iface()
            local_node = getattr(self.iface, 'localNode', None)
            if local_node is None:
                return None
            local_num = getattr(local_node, 'nodeNum', None)
            nodes_by_num = getattr(self.iface, 'nodesByNum', {}) or {}
            candidate = nodes_by_num.get(local_num) if local_num in nodes_by_num else None
            if candidate is None:
                for node_id, node_data in self._iter_nodes():
                    if isinstance(node_data, dict) and node_data.get('num') == local_num:
                        candidate = node_data
                        if not local_num:
                            local_num = node_id
                        break
            if candidate is None:
                return None
            return normalize_node(node_id=str(local_num or 'local'), node=candidate, normalize=normalize_text)
        except Exception:
            return None

    def export_device_backup(self, path: Path) -> dict[str, Any]:
        self._require_iface()
        local_node = self._require_local_node()
        config_state = read_device_config_state(local_node)
        local_summary = self._local_node_summary() or {}
        payload = {
            'schema': 1,
            'created_at': self._now(),
            'connection_kind': self.connection_kind,
            'connection_target': self.connection_target,
            'device_config': config_state,
            'local_node_summary': local_summary,
            'local_node_internal': {
                'node_num': getattr(local_node, 'nodeNum', None),
                'localConfig': self._json_safe(getattr(local_node, 'localConfig', None)),
                'moduleConfig': self._json_safe(getattr(local_node, 'moduleConfig', None)),
                'channels': self._json_safe(getattr(local_node, 'channels', None)),
            },
            'nodes': self._load_current_nodes(),
            'nodes_raw': self._json_safe(getattr(self.iface, 'nodes', {}) or {}),
            'nodes_by_num_raw': self._json_safe(getattr(self.iface, 'nodesByNum', {}) or {}),
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('device_backup.json', json.dumps(payload, ensure_ascii=False, indent=2))
        self._log(f'[CFG] device backup exported {path}')
        return {
            'path': str(path),
            'node_count': len(payload['nodes']),
            'has_local_summary': bool(local_summary),
        }

    def restore_device_backup(self, path: Path) -> dict[str, Any]:
        self._require_iface()
        with zipfile.ZipFile(path, 'r') as zf:
            payload = json.loads(zf.read('device_backup.json').decode('utf-8'))
        restored_owner = False
        restored_config = False
        summary = payload.get('local_node_summary') or {}
        long_name = normalize_text(summary.get('long_name', ''))
        short_name = normalize_text(summary.get('short_name', ''))
        if long_name or short_name:
            try:
                self._require_local_node().setOwner(long_name=long_name, short_name=short_name)
                restored_owner = True
            except Exception:
                restored_owner = False
        cfg = payload.get('device_config')
        if isinstance(cfg, dict):
            after = self.apply_device_settings(cfg)
            restored_config = after is not None
        self._log(f'[CFG] device backup restored {path}')
        return {
            'path': str(path),
            'restored_owner': restored_owner,
            'restored_config': restored_config,
            'snapshot_nodes': len(payload.get('nodes') or []),
            'includes_internal': bool(payload.get('local_node_internal')),
        }

    def list_serial_ports(self) -> list[str]:
        try:
            import meshtastic.util as mt_util
            ports = mt_util.findPorts(True)
            return list(ports) if ports else []
        except Exception as exc:
            self._emit_error(exc)
            return []

    def list_ble_devices(self) -> list[str]:
        try:
            import meshtastic.ble_interface
            devices = meshtastic.ble_interface.BLEInterface.scan()
            result: list[str] = []
            for dev in devices:
                name = normalize_text(getattr(dev, 'name', '') or '')
                address = normalize_text(getattr(dev, 'address', '') or '')
                if name and address:
                    result.append(f"{name} | {address}")
                elif address:
                    result.append(address)
                elif name:
                    result.append(name)
            return result
        except Exception as exc:
            self._emit_error(exc)
            return []


    def _normalize_ble_target(self, target: Optional[str]) -> Optional[str]:
        clean = normalize_text(target).strip() if target is not None else ''
        if clean.lower() == 'none':
            clean = ''
        if clean and ' | ' in clean:
            clean = clean.split(' | ', 1)[1].strip()
        return clean or None

    def _resolve_ble_target(self, target: Optional[str]) -> str:
        clean = self._normalize_ble_target(target)
        if clean:
            return clean
        try:
            import meshtastic.ble_interface
            devices = meshtastic.ble_interface.BLEInterface.scan()
        except Exception as exc:
            raise RuntimeError(f'BLE scan failed: {exc}') from exc
        if not devices:
            raise RuntimeError('No Meshtastic BLE peripheral found. Run BLE scan and pair the device first.')
        picked = devices[0]
        address = normalize_text(getattr(picked, 'address', '') or '')
        name = normalize_text(getattr(picked, 'name', '') or '')
        chosen = address or name
        if not chosen:
            raise RuntimeError('BLE scan returned a device without name/address')
        if len(devices) > 1:
            self._log(f'[WARN] BLE target empty, using first scanned device: {name or chosen}')
        else:
            self._log(f'[INFO] BLE auto selected: {name or chosen}')
        return chosen

    def send_heartbeat(self) -> bool:
        try:
            self._require_iface()
            sender = getattr(self.iface, 'sendHeartbeat', None)
            if not callable(sender):
                return False
            sender()
            self._log('[WATCHDOG] heartbeat sent')
            return True
        except Exception as exc:
            self._log(f'[WARN] heartbeat failed: {normalize_text(exc)}')
            try:
                self.disconnect()
            except Exception:
                pass
            return False

    def connect_serial(self, port: Optional[str] = None) -> None:
        try:
            import meshtastic.serial_interface
            self.disconnect()
            self._register_pubsub()
            self.iface = meshtastic.serial_interface.SerialInterface(devPath=port)
            self.connection_kind = 'serial'
            self.connection_target = port or 'auto'
            self._log(f"[INFO] serial connect request: {self.connection_target}")
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())

    def connect_tcp(self, host: str, port: int = 4403) -> None:
        try:
            import meshtastic.tcp_interface
            self.disconnect()
            self._register_pubsub()
            self.iface = meshtastic.tcp_interface.TCPInterface(hostname=host, portNumber=port)
            self.connection_kind = 'tcp'
            self.connection_target = f"{host}:{port}"
            self._log(f"[INFO] tcp connect request: {self.connection_target}")
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())

    def connect_ble(self, address_or_name: Optional[str] = None) -> None:
        try:
            import meshtastic.ble_interface
            self.disconnect()
            self._register_pubsub()
            target = self._resolve_ble_target(address_or_name)
            self.iface = meshtastic.ble_interface.BLEInterface(target)
            self.connection_kind = 'ble'
            self.connection_target = target
            self._log(f"[INFO] ble connect request: {self.connection_target}")
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())

    def disconnect(self) -> None:
        try:
            if self.iface is not None:
                try:
                    self.iface.close()
                except Exception:
                    pass
            self.iface = None
            self.connection_kind = None
            self.connection_target = None
            self._unregister_pubsub()
            self.signals.connection_changed.emit({
                'connected': False,
                'kind': None,
                'target': None,
                'status_text': 'disconnected',
            })
            self._log('[INFO] disconnected')
        except Exception as exc:
            self._emit_error(exc)

    def send_text(self, text: str, channel_index: int = 0, destination_id: str = '^all') -> bool:
        try:
            self._require_iface()
            clean_text = normalize_text(text)
            resolved = resolve_destination_id(destination_id, self._iter_nodes(), normalize_text)
            target = '^all' if resolved is None else str(resolved)
            if resolved is None:
                self.iface.sendText(text=clean_text, channelIndex=channel_index)
                self._log(f"[TX] ch={channel_index} to=broadcast text={clean_text}")
            else:
                self.iface.sendText(text=clean_text, destinationId=resolved, channelIndex=channel_index)
                self._log(f"[TX] ch={channel_index} to={resolved} text={clean_text}")
            self.signals.ack_received.emit({'destination_id': target, 'channel': int(channel_index), 'ack_state': '送信受理', 'text': clean_text})
            return True
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())
            return False

    def send_waypoint(self, *, name: str, description: str, expire_unix: int, latitude: float, longitude: float,
                      channel_index: int = 0, destination_id: str = '^all') -> bool:
        try:
            self._require_iface()
            resolved = resolve_destination_id(destination_id, self._iter_nodes(), normalize_text)
            kwargs = dict(
                name=normalize_text(name),
                description=normalize_text(description),
                expire=expire_unix,
                latitude=latitude,
                longitude=longitude,
                channelIndex=channel_index,
            )
            if resolved is not None:
                kwargs['destinationId'] = resolved
            self.iface.sendWaypoint(**kwargs)
            self._log(f"[TX] waypoint name={kwargs['name']} to={resolved if resolved is not None else 'broadcast'}")
            return True
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())
            return False

    def set_owner(self, long_name: str = '', short_name: str = '') -> None:
        try:
            self._require_iface()
            self.iface.localNode.setOwner(long_name=normalize_text(long_name), short_name=normalize_text(short_name))
            self._log(f"[CFG] owner long={long_name} short={short_name}")
        except Exception as exc:
            self._emit_error(exc)

    def set_url(self, url: str, add_only: bool = False) -> None:
        try:
            self._require_iface()
            self.iface.localNode.setURL(url, addOnly=add_only)
            self._log('[CFG] setURL updated')
        except Exception as exc:
            self._emit_error(exc)

    def write_config(self, config_name: str) -> None:
        try:
            self._require_iface()
            self.iface.localNode.writeConfig(config_name)
            self._log(f"[CFG] writeConfig {config_name}")
        except Exception as exc:
            self._emit_error(exc)

    def read_device_settings(self) -> dict[str, Any] | None:
        try:
            state = read_device_config_state(self._require_local_node())
            self._log('[CFG] device settings loaded')
            return state
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())
            return None

    def apply_device_settings(self, state: dict[str, Any]) -> dict[str, Any] | None:
        try:
            local_node = self._require_local_node()
            before = read_device_config_state(local_node)
            changed = apply_device_config_state(local_node, state)
            if changed['lora']:
                local_node.writeConfig('lora')
                self._log(f"[CFG] writeConfig lora fields={','.join(changed['lora'])}")
            if changed['mqtt']:
                local_node.writeConfig('mqtt')
                self._log(f"[CFG] writeConfig mqtt fields={','.join(changed['mqtt'])}")
            if changed['network']:
                local_node.writeConfig('network')
                self._log(f"[CFG] writeConfig network fields={','.join(changed['network'])}")
            if changed['channels']:
                self._log(f"[CFG] writeChannel fields={','.join(changed['channels'])}")
            after = read_device_config_state(local_node)
            diff_lines = build_config_diff(before, after)
            if diff_lines:
                self._log(f"[CFG] applied diff count={len(diff_lines)}")
            else:
                self._log('[CFG] no device setting change')
            return after
        except Exception as exc:
            self._emit_error(exc)
            self._log(traceback.format_exc())
            return None


    def get_local_node_summary(self) -> dict[str, Any] | None:
        return self._local_node_summary()


    def get_local_map_position(self) -> dict[str, Any] | None:
        try:
            self._require_iface()
            local_node = getattr(self.iface, 'localNode', None)
            if local_node is None:
                return None
            local_num = getattr(local_node, 'nodeNum', None)
            nodes_by_num = getattr(self.iface, 'nodesByNum', {}) or {}
            candidate = None
            if local_num in nodes_by_num:
                candidate = nodes_by_num.get(local_num)
            if candidate is None:
                for node_data in (getattr(self.iface, 'nodes', {}) or {}).values():
                    if isinstance(node_data, dict) and node_data.get('num') == local_num:
                        candidate = node_data
                        break
            if candidate is not None:
                normalized = normalize_node(node_id=str(local_num or 'local'), node=candidate, normalize=normalize_text)
                if normalized.get('latitude') is not None and normalized.get('longitude') is not None:
                    return {
                        'latitude': normalized.get('latitude'),
                        'longitude': normalized.get('longitude'),
                        'label': normalized.get('long_name') or normalized.get('short_name') or 'Local device',
                    }
            position = getattr(getattr(local_node, 'localConfig', None), 'position', None)
            if position is not None:
                latitude = getattr(position, 'latitude', None)
                longitude = getattr(position, 'longitude', None)
                if latitude in (None, 0) and getattr(position, 'latitude_i', None) is not None:
                    try:
                        latitude = float(getattr(position, 'latitude_i')) / 1e7
                    except Exception:
                        latitude = None
                if longitude in (None, 0) and getattr(position, 'longitude_i', None) is not None:
                    try:
                        longitude = float(getattr(position, 'longitude_i')) / 1e7
                    except Exception:
                        longitude = None
                if latitude is not None and longitude is not None:
                    return {'latitude': float(latitude), 'longitude': float(longitude), 'label': 'Local device'}
            return None
        except Exception:
            return None

    def _register_pubsub(self) -> None:
        self._unregister_pubsub()
        from pubsub import pub
        self._subscribe(pub, self._on_connection_established, 'meshtastic.connection.established')
        self._subscribe(pub, self._on_connection_lost, 'meshtastic.connection.lost')
        self._subscribe(pub, self._on_receive, 'meshtastic.receive')
        self._subscribe(pub, self._on_node_updated, 'meshtastic.node.updated')
        self._subscribe(pub, self._on_log_line, 'meshtastic.log.line')

    def _unregister_pubsub(self) -> None:
        if not self._subscriptions:
            return
        try:
            from pubsub import pub
            for fn, topic in self._subscriptions:
                try:
                    pub.unsubscribe(fn, topic)
                except Exception:
                    pass
        finally:
            self._subscriptions.clear()

    def _subscribe(self, pub: Any, fn: Callable[..., None], topic: str) -> None:
        pub.subscribe(fn, topic)
        self._subscriptions.append((fn, topic))

    def _connection_payload(self, connected: bool, status_text: str) -> dict:
        return {
            'connected': connected,
            'kind': self.connection_kind,
            'target': self.connection_target,
            'status_text': status_text,
        }

    def _load_current_nodes(self) -> list[dict]:
        result: list[dict] = []
        for node_id, node_data in self._iter_nodes():
            result.append(normalize_node(node_id=node_id, node=node_data, normalize=normalize_text))
        return result

    def _on_connection_established(self, interface=None, topic=None) -> None:
        self._log(f"[INFO] connected: {self.connection_kind} {self.connection_target}")
        self.signals.connection_changed.emit(self._connection_payload(True, 'connected'))
        self.signals.nodes_loaded.emit(self._load_current_nodes())

    def _on_connection_lost(self, interface=None, topic=None) -> None:
        self._log('[WARN] link lost')
        self.signals.connection_changed.emit(self._connection_payload(False, 'link lost'))

    def _on_receive(self, packet=None, interface=None, topic=None) -> None:
        packet = packet or {}
        decoded = packet.get('decoded', {}) if isinstance(packet, dict) else {}
        data_block = decoded.get('data', {}) if isinstance(decoded, dict) else {}
        text = normalize_text(decoded.get('text') or data_block.get('text') or '')
        payload = {
            'rx_time': self._now(),
            'from_id': normalize_text(packet.get('fromId') or packet.get('from') or ''),
            'to_id': normalize_text(packet.get('toId') or packet.get('to') or ''),
            'channel': int(packet.get('channel') or 0),
            'text': text,
            'raw': packet,
        }
        self.signals.packet_received.emit(payload)
        self._log(f"[RX] from={payload['from_id']} text={text}")

    def _on_node_updated(self, node=None, interface=None, topic=None) -> None:
        if node is None:
            return
        node_id = extract_node_id(node)
        normalized = normalize_node(node_id=node_id, node=node, normalize=normalize_text)
        self.signals.node_updated.emit(normalized)
        self._log(f"[NODE] update {normalized.get('node_id', '')}")

    def _on_log_line(self, line=None, interface=None, topic=None) -> None:
        if line:
            self._log(normalize_text(line))
