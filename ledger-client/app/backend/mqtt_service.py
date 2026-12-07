from __future__ import annotations

from datetime import datetime
import json
from typing import Optional

from PySide6.QtCore import QObject, Signal

from app.config_models import MqttConfig


class MqttSignals(QObject):
    connection_changed = Signal(bool, str)
    packet_received = Signal(dict)
    ack_received = Signal(dict)
    log_line = Signal(str)
    error = Signal(str)


class MqttService:
    def __init__(self) -> None:
        self.signals = MqttSignals()
        self.config = MqttConfig()
        self._client = None
        self._connected = False

    def _now(self) -> str:
        return datetime.now().strftime('%Y/%m/%d %H:%M:%S')

    def _log(self, msg: str) -> None:
        self.signals.log_line.emit(msg)

    def configure(self, config: MqttConfig) -> None:
        self.config = config
        self._log(f"[MQTT] config set host={config.broker_host} port={config.broker_port}")

    def connect(self) -> None:
        try:
            import paho.mqtt.client as mqtt
        except Exception as exc:
            self.signals.error.emit(f"paho-mqtt import failed: {exc}")
            return

        if not self.config.broker_host:
            self.signals.error.emit('MQTT broker host is empty')
            return

        if self._client is not None:
            try:
                self.disconnect()
            except Exception:
                pass

        client = mqtt.Client(protocol=mqtt.MQTTv311)
        if self.config.username:
            client.username_pw_set(self.config.username, self.config.password)
        if self.config.tls_enabled:
            client.tls_set()

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.on_subscribe = self._on_subscribe
        client.on_publish = self._on_publish
        client.on_log = self._on_log

        self._client = client
        client.connect(self.config.broker_host, int(self.config.broker_port), keepalive=60)
        client.loop_start()
        self._log(f"[MQTT] connect request {self.config.broker_host}:{self.config.broker_port}")

    def disconnect(self) -> None:
        if self._client is None:
            return
        try:
            self._client.loop_stop()
            self._client.disconnect()
        finally:
            self._client = None
            self._connected = False
            self.signals.connection_changed.emit(False, 'mqtt disconnected')
            self._log('[MQTT] disconnected')

    def subscribe(self, topic: Optional[str] = None) -> None:
        if self._client is None:
            self.signals.error.emit('MQTT not connected')
            return
        sub = topic or self.config.subscribe_topic
        if not sub:
            self.signals.error.emit('MQTT subscribe topic is empty')
            return
        self._client.subscribe(sub)
        self._log(f"[MQTT] subscribe request {sub}")

    def publish_text(self, topic: Optional[str], text: str) -> None:
        if self._client is None:
            self.signals.error.emit('MQTT not connected')
            return
        pub_topic = topic or self.config.publish_topic
        if not pub_topic:
            self.signals.error.emit('MQTT publish topic is empty')
            return
        self._client.publish(pub_topic, payload=text.encode('utf-8'))
        self.signals.ack_received.emit({'destination_id': pub_topic, 'channel': 0, 'ack_state': '送信受理', 'text': text})
        self._log(f"[MQTT] publish request {pub_topic}")

    # callbacks
    def _on_connect(self, client, userdata, flags, rc):
        self._connected = (rc == 0)
        status = 'mqtt connected' if rc == 0 else f'mqtt connect failed rc={rc}'
        self.signals.connection_changed.emit(self._connected, status)
        self._log(f"[MQTT] {status}")
        if rc == 0 and self.config.subscribe_topic:
            try:
                client.subscribe(self.config.subscribe_topic)
                self._log(f"[MQTT] auto subscribe {self.config.subscribe_topic}")
            except Exception as exc:
                self.signals.error.emit(str(exc))

    def _on_disconnect(self, client, userdata, rc):
        self._connected = False
        status = f'mqtt disconnected rc={rc}'
        self.signals.connection_changed.emit(False, status)
        self._log(f"[MQTT] {status}")


    def _decode_message_payload(self, payload_text: str, topic: str) -> dict:
        data = None
        try:
            data = json.loads(payload_text)
        except Exception:
            data = None
        if not isinstance(data, dict):
            return {
                'from_id': 'MQTT',
                'to_id': topic,
                'channel': 0,
                'text': payload_text,
                'raw': {'topic': topic},
            }
        def first(*keys, default=''):
            for key in keys:
                if key in data and data.get(key) is not None:
                    return data.get(key)
            return default
        text_value = first('text', 'message', 'body', 'body_text', 'raw_text', 'payload', default=payload_text)
        try:
            channel = int(first('channel', 'channel_index', 'channelIndex', default=0) or 0)
        except Exception:
            channel = 0
        return {
            'from_id': str(first('from_id', 'fromId', 'from', 'sender', 'senderId', 'node', default='MQTT') or 'MQTT'),
            'to_id': str(first('to_id', 'toId', 'to', 'destination', 'destination_id', default=topic) or topic),
            'channel': channel,
            'text': str(text_value),
            'raw': {'topic': topic, 'decoded_json': data},
        }

    def _on_message(self, client, userdata, msg):
        try:
            payload_text = msg.payload.decode('utf-8', errors='replace')
        except Exception:
            payload_text = repr(msg.payload)
        decoded = self._decode_message_payload(payload_text, msg.topic) if self.config.json_enabled or payload_text.lstrip().startswith('{') else {
            'from_id': 'MQTT',
            'to_id': msg.topic,
            'channel': 0,
            'text': payload_text,
            'raw': {'topic': msg.topic},
        }
        raw = dict(decoded.get('raw') or {})
        raw.update({'topic': msg.topic, 'qos': msg.qos, 'retain': msg.retain})
        self.signals.packet_received.emit({
            'rx_time': self._now(),
            'from_id': decoded.get('from_id', 'MQTT'),
            'to_id': decoded.get('to_id', msg.topic),
            'channel': int(decoded.get('channel', 0) or 0),
            'text': str(decoded.get('text', payload_text)),
            'raw': raw,
        })
        self._log(f"[MQTT RX] topic={msg.topic} text={str(decoded.get('text', payload_text))}")

    def _on_subscribe(self, client, userdata, mid, granted_qos):
        self._log(f"[MQTT] subscribed mid={mid}")

    def _on_publish(self, client, userdata, mid):
        self._log(f"[MQTT] published mid={mid}")

    def _on_log(self, client, userdata, level, buf):
        if buf:
            self._log(f"[MQTT LOG] {buf}")
