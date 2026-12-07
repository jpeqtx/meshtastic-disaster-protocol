from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QLayout,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QTabWidget,
)

from app.backend.device_config_mapper import build_config_diff
from app.build_flags import DEFAULT_DICTIONARY_SET
from app.config_models import ChannelConfig, LoraConfig, MqttConfig, NetworkConfig
from app.ui.widgets import NoWheelComboBox, NoWheelSpinBox
from app.version import APP_VERSION


class SettingsTab(QWidget):
    def __init__(
        self,
        mqtt_service,
        save_callback: Callable[[], None],
        device_read_callback: Callable[[], dict | None],
        device_apply_callback: Callable[[dict], dict | None],
        device_set_owner_callback: Callable[[str, str], None] | None = None,
        device_set_url_callback: Callable[[str, bool], None] | None = None,
        device_write_config_callback: Callable[[str], None] | None = None,
        alert_state_changed_callback: Callable[[dict], None] | None = None,
        play_alert_test_callback: Callable[[str], None] | None = None,
        backup_app_callback: Callable[[], None] | None = None,
        restore_app_callback: Callable[[], None] | None = None,
        backup_device_callback: Callable[[], None] | None = None,
        restore_device_callback: Callable[[], None] | None = None,
        prune_history_callback: Callable[[int], None] | None = None,
        mode_changed_callback: Callable[[str], None] | None = None,
        accessibility_changed_callback: Callable[[dict], None] | None = None,
        schema_version_getter: Callable[[], int] | None = None,
        offline_check_callback: Callable[[], str] | None = None,
        deployment_pack_callback: Callable[[], None] | None = None,
        deployment_pack_import_callback: Callable[[], None] | None = None,
        db_health_check_callback: Callable[[], str] | None = None,
        db_optimize_callback: Callable[[], str] | None = None,
        readiness_report_callback: Callable[[], None] | None = None,
        reload_bundled_seeds_callback: Callable[[], None] | None = None,
        audit_bundle_callback: Callable[[], None] | None = None,
        self_check_callback: Callable[[], str] | None = None,
        diagnostics_report_callback: Callable[[], None] | None = None,
        migration_report_callback: Callable[[], None] | None = None,
        config_profile_choices: list[tuple[str, str]] | None = None,
        apply_profile_callback: Callable[[str], None] | None = None,
        apply_config_seed_callback: Callable[[], None] | None = None,
        build_flags_getter: Callable[[], dict] | None = None,
    ) -> None:
        super().__init__()
        self.mqtt_service = mqtt_service
        self.save_callback = save_callback
        self.device_read_callback = device_read_callback
        self.device_apply_callback = device_apply_callback
        self.device_set_owner_callback = device_set_owner_callback
        self.device_set_url_callback = device_set_url_callback
        self.device_write_config_callback = device_write_config_callback
        self.alert_state_changed_callback = alert_state_changed_callback
        self.play_alert_test_callback = play_alert_test_callback
        self.backup_app_callback = backup_app_callback
        self.restore_app_callback = restore_app_callback
        self.backup_device_callback = backup_device_callback
        self.restore_device_callback = restore_device_callback
        self.prune_history_callback = prune_history_callback
        self.mode_changed_callback = mode_changed_callback
        self.accessibility_changed_callback = accessibility_changed_callback
        self.schema_version_getter = schema_version_getter
        self.offline_check_callback = offline_check_callback
        self.deployment_pack_callback = deployment_pack_callback
        self.deployment_pack_import_callback = deployment_pack_import_callback
        self.db_health_check_callback = db_health_check_callback
        self.db_optimize_callback = db_optimize_callback
        self.readiness_report_callback = readiness_report_callback
        self.reload_bundled_seeds_callback = reload_bundled_seeds_callback
        self.audit_bundle_callback = audit_bundle_callback
        self.self_check_callback = self_check_callback
        self.diagnostics_report_callback = diagnostics_report_callback
        self.migration_report_callback = migration_report_callback
        self.config_profile_choices = list(config_profile_choices or [])
        self.apply_profile_callback = apply_profile_callback
        self.apply_config_seed_callback = apply_config_seed_callback
        self.build_flags_getter = build_flags_getter
        self.last_device_state: dict | None = None
        self._channels: list[dict] = [ChannelConfig(index=0).to_dict()]
        self._channel_loading = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        outer.addWidget(self.scroll)

        container = QWidget()
        self.scroll.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        self.sections = QTabWidget()
        root.addWidget(self.sections, 1)

        ops_page = QWidget()
        ops_layout = QVBoxLayout(ops_page)
        ops_layout.setContentsMargins(12, 12, 12, 12)
        ops_layout.setSpacing(14)
        self.sections.addTab(ops_page, '運用')

        device_page = QWidget()
        device_layout = QVBoxLayout(device_page)
        device_layout.setContentsMargins(12, 12, 12, 12)
        device_layout.setSpacing(14)
        self.sections.addTab(device_page, '端末/通信')

        maintain_page = QWidget()
        maintain_layout = QVBoxLayout(maintain_page)
        maintain_layout.setContentsMargins(12, 12, 12, 12)
        maintain_layout.setSpacing(14)
        self.sections.addTab(maintain_page, '保全/配備')

        sync_box = QGroupBox('端末設定同期')
        sync_layout = QVBoxLayout(sync_box)
        sync_layout.setSpacing(10)
        self.device_read_btn = QPushButton('端末から読込')
        self.device_read_btn.clicked.connect(self._load_from_device)
        self.diff_btn = QPushButton('差分表示')
        self.diff_btn.clicked.connect(self._show_diff)
        self.device_apply_btn = QPushButton('端末へ適用')
        self.device_apply_btn.clicked.connect(self._apply_to_device)
        sync_buttons = QHBoxLayout()
        sync_buttons.addStretch(1)
        for btn in [self.device_read_btn, self.diff_btn, self.device_apply_btn]:
            btn.setMinimumWidth(150)
            btn.setMaximumWidth(210)
            sync_buttons.addWidget(btn)
        sync_buttons.addStretch(1)
        sync_layout.addLayout(sync_buttons)
        self.device_status = QLabel('端末設定は未読込です。')
        self.device_status.setWordWrap(True)
        sync_layout.addWidget(self.device_status)
        device_backup_row = QHBoxLayout()
        self.device_backup_btn = QPushButton('端末バックアップ')
        self.device_backup_btn.clicked.connect(self._backup_device)
        self.device_restore_btn = QPushButton('端末復元')
        self.device_restore_btn.clicked.connect(self._restore_device)
        device_backup_row.addWidget(self.device_backup_btn)
        device_backup_row.addWidget(self.device_restore_btn)
        device_backup_row.addStretch(1)
        sync_layout.addLayout(device_backup_row)
        self.diff_view = QTextEdit()
        self.diff_view.setReadOnly(True)
        self.diff_view.setPlaceholderText('差分はここに表示されます。')
        self.diff_view.setMinimumHeight(120)
        sync_layout.addWidget(self.diff_view)
        self.device_summary_view = QTextEdit()
        self.device_summary_view.setReadOnly(True)
        self.device_summary_view.setPlaceholderText('端末設定要約はここに表示されます。')
        self.device_summary_view.setMinimumHeight(110)
        sync_layout.addWidget(self.device_summary_view)
        self.device_last_sync_label = QLabel('最終同期: -')
        sync_layout.addWidget(self.device_last_sync_label)
        ops_layout.addWidget(sync_box)

        alert_box = QGroupBox('警告音')
        alert_layout = QVBoxLayout(alert_box)
        alert_layout.setSpacing(10)
        self.alert_master_enabled = QCheckBox('警告音を有効化')
        self.alert_master_enabled.setChecked(True)
        self.alert_sos_enabled = QCheckBox('SOS通知音')
        self.alert_sos_enabled.setChecked(True)
        self.alert_emg_enabled = QCheckBox('EMG通知音')
        self.alert_emg_enabled.setChecked(True)
        self.alert_alr_enabled = QCheckBox('ALERT通知音')
        self.alert_alr_enabled.setChecked(True)
        for widget in [
            self.alert_master_enabled,
            self.alert_sos_enabled,
            self.alert_emg_enabled,
            self.alert_alr_enabled,
        ]:
            widget.toggled.connect(self._on_alert_toggle_changed)
            alert_layout.addWidget(widget)
        alert_hint = QLabel('SOS=短い上昇スウィープ2回 / EMG=ストレート音2回 / ALERT=下降スウィープ2回')
        alert_hint.setWordWrap(True)
        alert_layout.addWidget(alert_hint)
        self.alert_sound_status = QLabel('警告音: 有効')
        alert_layout.addWidget(self.alert_sound_status)
        alert_test_buttons = QHBoxLayout()
        self.alert_test_sos = QPushButton('SOS試験音')
        self.alert_test_emg = QPushButton('EMG試験音')
        self.alert_test_alr = QPushButton('ALERT試験音')
        self.alert_test_sos.clicked.connect(lambda: self._play_alert_test('SOS'))
        self.alert_test_emg.clicked.connect(lambda: self._play_alert_test('EMG'))
        self.alert_test_alr.clicked.connect(lambda: self._play_alert_test('ALR'))
        for button in [self.alert_test_sos, self.alert_test_emg, self.alert_test_alr]:
            button.setMinimumWidth(120)
            alert_test_buttons.addWidget(button)
        alert_test_buttons.addStretch(1)
        alert_layout.addLayout(alert_test_buttons)
        ops_layout.addWidget(alert_box)

        mqtt_box = QGroupBox('MQTT設定')
        mqtt_layout = QVBoxLayout(mqtt_box)
        mqtt_layout.setSpacing(10)
        self.mqtt_enabled = QCheckBox('MQTT enabled')
        mqtt_layout.addWidget(self.mqtt_enabled)
        self.mqtt_host = QLineEdit()
        self.mqtt_port = NoWheelSpinBox()
        self.mqtt_port.setRange(1, 65535)
        self.mqtt_port.setValue(1883)
        self.mqtt_user = QLineEdit()
        self.mqtt_password = QLineEdit()
        self.mqtt_password.setEchoMode(QLineEdit.Password)
        self.mqtt_tls = QCheckBox('TLS')
        self.mqtt_encryption = QCheckBox('Encryption')
        self.mqtt_json = QCheckBox('JSON')
        self.mqtt_client_proxy = QCheckBox('Client Proxy')
        self.mqtt_map_reporting = QCheckBox('Map Reporting')
        self.mqtt_root_topic = QLineEdit('msh/JP')
        self.mqtt_sub_topic = QLineEdit('msh/#')
        self.mqtt_pub_topic = QLineEdit('msh/test')
        self.mqtt_test_payload = QTextEdit()
        self.mqtt_test_payload.setPlaceholderText('MQTT試験送信本文')
        self.mqtt_test_payload.setMinimumHeight(80)

        for label_text, widget in [
            ('Broker host', self.mqtt_host),
            ('Broker port', self.mqtt_port),
            ('Username', self.mqtt_user),
            ('Password', self.mqtt_password),
        ]:
            mqtt_layout.addLayout(self._stacked_row(label_text, widget))

        mqtt_flags = QHBoxLayout()
        mqtt_flags.setSpacing(14)
        for widget in [self.mqtt_tls, self.mqtt_encryption, self.mqtt_json, self.mqtt_client_proxy, self.mqtt_map_reporting]:
            mqtt_flags.addWidget(widget)
        mqtt_flags.addStretch(1)
        mqtt_layout.addLayout(mqtt_flags)

        for label_text, widget in [
            ('Root topic', self.mqtt_root_topic),
            ('Subscribe topic', self.mqtt_sub_topic),
            ('Publish topic', self.mqtt_pub_topic),
            ('Publish payload', self.mqtt_test_payload),
        ]:
            mqtt_layout.addLayout(self._stacked_row(label_text, widget))

        mqtt_buttons = QHBoxLayout()
        self.mqtt_apply = QPushButton('保存して適用')
        self.mqtt_apply.clicked.connect(self._save_and_apply)
        self.mqtt_connect = QPushButton('MQTT接続')
        self.mqtt_connect.clicked.connect(self._connect_mqtt)
        self.mqtt_disconnect = QPushButton('MQTT切断')
        self.mqtt_disconnect.clicked.connect(self.mqtt_service.disconnect)
        self.mqtt_subscribe = QPushButton('Subscribe')
        self.mqtt_subscribe.clicked.connect(self._subscribe)
        self.mqtt_publish = QPushButton('Publish test')
        self.mqtt_publish.clicked.connect(self._publish_test)
        for button in [self.mqtt_apply, self.mqtt_connect, self.mqtt_disconnect, self.mqtt_subscribe, self.mqtt_publish]:
            button.setMinimumWidth(110)
            button.setMaximumWidth(170)
            mqtt_buttons.addWidget(button)
        mqtt_buttons.addStretch(1)
        mqtt_layout.addLayout(mqtt_buttons)
        device_layout.addWidget(mqtt_box)

        network_box = QGroupBox('ネットワーク')
        network_layout = QVBoxLayout(network_box)
        network_layout.setSpacing(10)
        self.network_wifi_enabled = QCheckBox('WiFi enabled')
        self.network_ethernet_enabled = QCheckBox('Ethernet enabled')
        network_flags = QHBoxLayout()
        network_flags.setSpacing(14)
        network_flags.addWidget(self.network_wifi_enabled)
        network_flags.addWidget(self.network_ethernet_enabled)
        network_flags.addStretch(1)
        network_layout.addLayout(network_flags)
        self.network_ntp_server = QLineEdit()
        self.network_wifi_ssid = QLineEdit()
        self.network_wifi_psk = QLineEdit()
        self.network_wifi_psk.setEchoMode(QLineEdit.Password)
        self.network_ipv4_mode = NoWheelComboBox()
        self.network_ipv4_mode.addItems(['DHCP', 'STATIC', 'AUTO', 'UNKNOWN'])
        self.network_static_ip = QLineEdit()
        self.network_gateway = QLineEdit()
        self.network_subnet = QLineEdit()
        self.network_dns = QLineEdit()
        self.network_rsyslog_server = QLineEdit()
        for label_text, widget in [
            ('NTP server', self.network_ntp_server),
            ('WiFi SSID', self.network_wifi_ssid),
            ('WiFi PSK', self.network_wifi_psk),
            ('IPv4 mode', self.network_ipv4_mode),
            ('Static IP', self.network_static_ip),
            ('Gateway', self.network_gateway),
            ('Subnet', self.network_subnet),
            ('DNS', self.network_dns),
            ('Rsyslog server', self.network_rsyslog_server),
        ]:
            network_layout.addLayout(self._stacked_row(label_text, widget))
        device_layout.addWidget(network_box)

        channels_box = QGroupBox('チャネル')
        channels_layout = QVBoxLayout(channels_box)
        channels_layout.setSpacing(10)
        self.channel_index = NoWheelComboBox()
        self.channel_index.currentIndexChanged.connect(self._on_channel_index_changed)
        self.channel_name = QLineEdit()
        self.channel_uplink = QCheckBox('Uplink enabled')
        self.channel_downlink = QCheckBox('Downlink enabled')
        self.channel_mute = QCheckBox('Mute')
        channels_layout.addLayout(self._stacked_row('Channel index', self.channel_index))
        channels_layout.addLayout(self._stacked_row('Channel name', self.channel_name))
        channel_flags = QHBoxLayout()
        channel_flags.setSpacing(14)
        channel_flags.addWidget(self.channel_uplink)
        channel_flags.addWidget(self.channel_downlink)
        channel_flags.addWidget(self.channel_mute)
        channel_flags.addStretch(1)
        channels_layout.addLayout(channel_flags)
        channel_note = QLabel('Uplink / Downlink は選択中チャネルだけを編集します。')
        channel_note.setWordWrap(True)
        channels_layout.addWidget(channel_note)
        device_layout.addWidget(channels_box)

        lora_box = QGroupBox('LoRa設定')
        lora_layout = QVBoxLayout(lora_box)
        lora_layout.setSpacing(10)
        self.lora_region = NoWheelComboBox()
        self.lora_region.addItems(['UNSET', 'JP', 'EU_868', 'US', 'AU'])
        self.lora_preset = NoWheelComboBox()
        self.lora_preset.addItems(['LONG_FAST', 'LONG_SLOW', 'SHORT_FAST', 'MEDIUM_FAST'])
        self.lora_freq = QLineEdit()
        self.lora_bw = QLineEdit('125')
        self.lora_sf = QLineEdit('12')
        self.lora_cr = QLineEdit('4/5')
        self.lora_tx = QLineEdit('17')
        self.lora_hop = QLineEdit('3')
        for label_text, widget in [
            ('Region', self.lora_region),
            ('Preset', self.lora_preset),
            ('Frequency (MHz)', self.lora_freq),
            ('Bandwidth', self.lora_bw),
            ('Spreading factor', self.lora_sf),
            ('Coding rate', self.lora_cr),
            ('TX power', self.lora_tx),
            ('Hop limit', self.lora_hop),
        ]:
            lora_layout.addLayout(self._stacked_row(label_text, widget))
        self.lora_note = QLabel('原則は端末設定を読込してから編集し、差分確認後に適用します。')
        self.lora_note.setWordWrap(True)
        lora_layout.addWidget(self.lora_note)
        device_layout.addWidget(lora_box)

        offline_box = QGroupBox('オフライン健全性')
        offline_layout = QVBoxLayout(offline_box)
        self.offline_check_btn = QPushButton('オフライン確認')
        self.offline_check_btn.clicked.connect(self._run_offline_check)
        self.offline_status = QTextEdit()
        self.offline_status.setReadOnly(True)
        self.offline_status.setMinimumHeight(110)
        offline_layout.addWidget(self.offline_check_btn)
        offline_layout.addWidget(self.offline_status)
        maintain_layout.addWidget(offline_box)

        release_box = QGroupBox('配備・更新')
        release_layout = QVBoxLayout(release_box)
        deployment_buttons = QHBoxLayout()
        self.deployment_pack_btn = QPushButton('配備パック出力')
        self.deployment_pack_btn.clicked.connect(self._export_deployment_pack)
        self.deployment_pack_import_btn = QPushButton('配備パック読込')
        self.deployment_pack_import_btn.clicked.connect(self._import_deployment_pack)
        self.reload_bundled_seeds_btn = QPushButton('基準seed再投入')
        self.reload_bundled_seeds_btn.clicked.connect(self._reload_bundled_seeds)
        self.update_notes = QTextEdit()
        self.update_notes.setReadOnly(True)
        self.update_notes.setMinimumHeight(100)
        self.update_notes.setPlainText('更新時は、まず台帳バックアップを作成してから適用してください。\n配備パックには runtime settings / dictionary bundle / drill scenarios / manifest を同梱します。\n基準seed再投入で辞書・コードブック・訓練seedを基準状態へ戻せます。')
        deployment_buttons.addWidget(self.deployment_pack_btn)
        deployment_buttons.addWidget(self.deployment_pack_import_btn)
        deployment_buttons.addWidget(self.reload_bundled_seeds_btn)
        deployment_buttons.addStretch(1)
        release_layout.addLayout(deployment_buttons)
        release_layout.addWidget(self.update_notes)
        maintain_layout.addWidget(release_box)

        db_box = QGroupBox('DB保全')
        db_layout = QVBoxLayout(db_box)
        db_buttons = QHBoxLayout()
        self.db_health_btn = QPushButton('DB健全性確認')
        self.db_health_btn.clicked.connect(self._run_db_health_check)
        self.db_optimize_btn = QPushButton('DB最適化')
        self.db_optimize_btn.clicked.connect(self._run_db_optimize)
        self.readiness_report_btn = QPushButton('運用前点検レポート')
        self.readiness_report_btn.clicked.connect(self._export_readiness_report)
        db_buttons.addWidget(self.db_health_btn)
        self.audit_bundle_btn = QPushButton('監査パック出力')
        self.audit_bundle_btn.clicked.connect(self._export_audit_bundle)
        self.self_check_btn = QPushButton('自己診断')
        self.self_check_btn.clicked.connect(self._run_self_check)
        self.diagnostics_report_btn = QPushButton('運用統計レポート')
        self.diagnostics_report_btn.clicked.connect(self._export_diagnostics_report)
        self.migration_report_btn = QPushButton('migrationレポート')
        self.migration_report_btn.clicked.connect(self._export_migration_report)
        db_buttons.addWidget(self.db_optimize_btn)
        db_buttons.addWidget(self.readiness_report_btn)
        db_buttons.addWidget(self.audit_bundle_btn)
        db_buttons.addWidget(self.self_check_btn)
        db_buttons.addWidget(self.diagnostics_report_btn)
        db_buttons.addWidget(self.migration_report_btn)
        db_buttons.addStretch(1)
        self.db_status = QTextEdit()
        self.db_status.setReadOnly(True)
        self.db_status.setMinimumHeight(110)
        db_layout.addLayout(db_buttons)
        db_layout.addWidget(self.db_status)
        maintain_layout.addWidget(db_box)

        access_box = QGroupBox('表示・アクセシビリティ')
        access_layout = QVBoxLayout(access_box)
        access_layout.setSpacing(10)
        self.high_contrast_enabled = QCheckBox('高コントラスト表示')
        self.high_contrast_enabled.toggled.connect(self._on_accessibility_changed)
        self.font_scale = NoWheelComboBox()
        self.font_scale.addItems(['100%', '110%', '120%', '130%'])
        self.font_scale.currentTextChanged.connect(self._on_accessibility_changed)
        schema_text = str(self.schema_version_getter() if self.schema_version_getter is not None else '-')
        self.schema_version_label = QLabel(f'Version: {APP_VERSION} / DB schema: {schema_text}')
        self.build_flags_view = QTextEdit()
        self.build_flags_view.setReadOnly(True)
        self.build_flags_view.setMinimumHeight(90)
        access_layout.addWidget(self.high_contrast_enabled)
        access_layout.addLayout(self._stacked_row('文字サイズ', self.font_scale))
        access_layout.addWidget(self.schema_version_label)
        access_layout.addWidget(QLabel('Build Flags'))
        access_layout.addWidget(self.build_flags_view)
        maintain_layout.addWidget(access_box)

        ops_box = QGroupBox('運用・保全')
        ops_layout = QVBoxLayout(ops_box)
        ops_layout.setSpacing(10)
        self.operator_mode = NoWheelComboBox()
        self.operator_mode.addItems(['管理', '運用', '簡易'])
        self.operator_mode.currentTextChanged.connect(self._on_mode_changed)
        self.operator_id = QLineEdit()
        self.operator_id.setPlaceholderText('例: OPS01')
        self.admin_pin = QLineEdit()
        self.admin_pin.setEchoMode(QLineEdit.Password)
        self.admin_pin.setPlaceholderText('変更時のみ入力')
        self._stored_admin_pin_hash = ''
        self.current_dictionary_set_id = QLineEdit(DEFAULT_DICTIONARY_SET)
        self.current_theme_combo = NoWheelComboBox()
        self.current_theme_combo.addItems(['標準', '高コントラスト'])
        self.map_cache_limit_mb = NoWheelSpinBox()
        self.map_cache_limit_mb.setRange(16, 4096)
        self.map_cache_limit_mb.setValue(256)
        self.export_default_mode = NoWheelComboBox()
        self.export_default_mode.addItems(['plain', 'external', 'handoff', 'raw'])
        self.default_position_export_policy = NoWheelComboBox()
        self.default_position_export_policy.addItems(['exact', 'coarse', 'area-only', 'hidden', 'unknown'])
        self.training_guard_enabled = QCheckBox('訓練投入前に確認を求める')
        self.training_guard_enabled.setChecked(True)
        self.last_transport_type_label = QLabel('-')
        self.last_connected_node_label = QLabel('-')
        self.alert_visual_enabled = QCheckBox('警告時に視覚バナーも表示')
        self.alert_visual_enabled.toggled.connect(self._on_alert_toggle_changed)
        self.config_profile_combo = NoWheelComboBox()
        for profile_id, label in self.config_profile_choices:
            self.config_profile_combo.addItem(label, profile_id)
        self.apply_profile_btn = QPushButton('プロファイル適用')
        self.apply_profile_btn.clicked.connect(self._apply_profile)
        ops_layout.addLayout(self._stacked_row('運用モード', self.operator_mode))
        admin_box = QGroupBox('管理者権限')
        admin_layout = QVBoxLayout(admin_box)
        admin_layout.setSpacing(8)
        admin_layout.addLayout(self._stacked_row('運用者ID', self.operator_id))
        admin_layout.addLayout(self._stacked_row('管理PIN', self.admin_pin))
        admin_button_row = QHBoxLayout()
        self.admin_register_btn = QPushButton('管理者設定を保存')
        self.admin_register_btn.clicked.connect(self._register_admin_access)
        admin_button_row.addWidget(self.admin_register_btn)
        admin_button_row.addStretch(1)
        admin_layout.addLayout(admin_button_row)
        self.admin_status_label = QLabel('管理者権限: 未登録')
        admin_layout.addWidget(self.admin_status_label)
        admin_box.setVisible(False)
        ops_layout.addWidget(admin_box)
        if self.config_profile_choices:
            profile_row = QHBoxLayout()
            profile_row.addWidget(self.config_profile_combo, 1)
            profile_row.addWidget(self.apply_profile_btn)
            ops_layout.addLayout(self._stacked_row('設定プロファイル', profile_row))
        ops_layout.addLayout(self._stacked_row('辞書セットID', self.current_dictionary_set_id))
        ops_layout.addLayout(self._stacked_row('テーマ', self.current_theme_combo))
        ops_layout.addLayout(self._stacked_row('地図キャッシュ上限(MB)', self.map_cache_limit_mb))
        ops_layout.addLayout(self._stacked_row('既定出力', self.export_default_mode))
        ops_layout.addLayout(self._stacked_row('既定位置公開', self.default_position_export_policy))
        ops_layout.addLayout(self._stacked_row('最終接続方式', self.last_transport_type_label))
        ops_layout.addLayout(self._stacked_row('最終接続先', self.last_connected_node_label))
        ops_layout.addWidget(self.training_guard_enabled)
        ops_layout.addWidget(self.alert_visual_enabled)
        retention_row = QHBoxLayout()
        self.retention_days = NoWheelSpinBox()
        self.retention_days.setRange(7, 3650)
        self.retention_days.setValue(180)
        self.prune_btn = QPushButton('古い監査を整理')
        self.prune_btn.clicked.connect(self._prune_history)
        retention_row.addWidget(QLabel('保持日数'))
        retention_row.addWidget(self.retention_days)
        retention_row.addWidget(self.prune_btn)
        retention_row.addStretch(1)
        ops_layout.addLayout(retention_row)
        app_backup_row = QHBoxLayout()
        self.app_backup_btn = QPushButton('台帳バックアップ')
        self.app_restore_btn = QPushButton('台帳復元')
        self.app_backup_btn.clicked.connect(self._backup_application)
        self.app_restore_btn.clicked.connect(self._restore_application)
        app_backup_row.addWidget(self.app_backup_btn)
        app_backup_row.addWidget(self.app_restore_btn)
        app_backup_row.addStretch(1)
        ops_layout.addLayout(app_backup_row)
        maintain_layout.addWidget(ops_box)

        misc_buttons = QHBoxLayout()
        self.backup_btn = QPushButton('設定バックアップ')
        self.backup_btn.clicked.connect(self._backup_json)
        self.restore_btn = QPushButton('設定読込')
        self.restore_btn.clicked.connect(self._restore_json)
        misc_buttons.addStretch(1)
        for btn in [self.backup_btn, self.restore_btn]:
            btn.setMinimumWidth(150)
            btn.setMaximumWidth(220)
            misc_buttons.addWidget(btn)
        misc_buttons.addStretch(1)
        root.addLayout(misc_buttons)

        self._apply_input_heights()
        self._rebuild_channel_selector()
        ops_layout.addStretch(1)
        device_layout.addStretch(1)
        maintain_layout.addStretch(1)

    def _refresh_build_flags(self) -> None:
        flags = self.build_flags_getter() if self.build_flags_getter is not None else {}
        lines = [
            f"app_flavor: {flags.get('app_flavor', '-')}",
            f"default_dictionary_set: {flags.get('default_dictionary_set', '-')}",
            f"enable_training_mode: {flags.get('enable_training_mode', '-')}",
            f"enable_mock_transport: {flags.get('enable_mock_transport', '-')}",
            f"enable_verbose_log: {flags.get('enable_verbose_log', '-')}",
        ]
        self.build_flags_view.setPlainText('\n'.join(lines))

    def _stacked_row(self, label_text: str, widget: QWidget | QLayout) -> QVBoxLayout:
        layout = QVBoxLayout()
        layout.setSpacing(4)
        label = QLabel(label_text)
        label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout.addWidget(label)
        if isinstance(widget, QLayout):
            layout.addLayout(widget)
        else:
            layout.addWidget(widget)
        return layout

    def _apply_input_heights(self) -> None:
        widgets = [
            self.mqtt_host,
            self.mqtt_port,
            self.mqtt_user,
            self.mqtt_password,
            self.mqtt_root_topic,
            self.mqtt_sub_topic,
            self.mqtt_pub_topic,
            self.network_ntp_server,
            self.network_wifi_ssid,
            self.network_wifi_psk,
            self.network_ipv4_mode,
            self.network_static_ip,
            self.network_gateway,
            self.network_subnet,
            self.network_dns,
            self.network_rsyslog_server,
            self.operator_id,
            self.admin_pin,
            self.channel_index,
            self.channel_name,
            self.lora_region,
            self.lora_preset,
            self.lora_bw,
            self.lora_sf,
            self.lora_cr,
            self.lora_tx,
            self.lora_hop,
        ]
        for widget in widgets:
            widget.setMinimumHeight(38)
            widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def _ensure_combo_value(self, combo: QComboBox, value: str) -> None:
        text = str(value or '').strip()
        if not text:
            if combo.count() > 0:
                combo.setCurrentIndex(0)
            return
        index = combo.findText(text)
        if index < 0:
            combo.addItem(text)
            index = combo.findText(text)
        combo.setCurrentIndex(index)

    def _current_channel_row(self) -> int:
        data = self.channel_index.currentData()
        if data is None:
            return 0
        try:
            return int(data)
        except Exception:
            return 0

    def _save_selected_channel_to_model(self) -> None:
        if self._channel_loading or not self._channels:
            return
        row = self._current_channel_row()
        if row < 0 or row >= len(self._channels):
            return
        channel = dict(self._channels[row])
        channel['name'] = self.channel_name.text().strip()
        channel['uplink_enabled'] = self.channel_uplink.isChecked()
        channel['downlink_enabled'] = self.channel_downlink.isChecked()
        channel['mute'] = self.channel_mute.isChecked()
        self._channels[row] = channel

    def _load_channel_row(self, row: int) -> None:
        if row < 0 or row >= len(self._channels):
            return
        self._channel_loading = True
        try:
            channel = ChannelConfig.from_dict(self._channels[row])
            self.channel_name.setText(channel.name)
            self.channel_uplink.setChecked(channel.uplink_enabled)
            self.channel_downlink.setChecked(channel.downlink_enabled)
            self.channel_mute.setChecked(channel.mute)
        finally:
            self._channel_loading = False

    def _rebuild_channel_selector(self) -> None:
        current_index = self._current_channel_row()
        self.channel_index.blockSignals(True)
        self.channel_index.clear()
        if not self._channels:
            self._channels = [ChannelConfig(index=0).to_dict()]
        for row, item in enumerate(sorted(self._channels, key=lambda ch: int(ch.get('index', 0)))):
            idx = int(item.get('index', row))
            name = str(item.get('name', '')).strip() or f'Channel {idx}'
            self.channel_index.addItem(f'{idx}: {name}', row)
        if current_index < self.channel_index.count():
            self.channel_index.setCurrentIndex(current_index)
        else:
            self.channel_index.setCurrentIndex(0)
        self.channel_index.blockSignals(False)
        self._load_channel_row(self._current_channel_row())

    def _on_channel_index_changed(self, _index: int) -> None:
        self._save_selected_channel_to_model()
        self._load_channel_row(self._current_channel_row())

    def get_config_state(self) -> dict:
        self._save_selected_channel_to_model()
        mqtt = MqttConfig(
            enabled=self.mqtt_enabled.isChecked(),
            broker_host=self.mqtt_host.text().strip(),
            broker_port=int(self.mqtt_port.value()),
            username=self.mqtt_user.text().strip(),
            password=self.mqtt_password.text(),
            tls_enabled=self.mqtt_tls.isChecked(),
            encryption_enabled=self.mqtt_encryption.isChecked(),
            json_enabled=self.mqtt_json.isChecked(),
            client_proxy_enabled=self.mqtt_client_proxy.isChecked(),
            map_reporting_enabled=self.mqtt_map_reporting.isChecked(),
            root_topic=self.mqtt_root_topic.text().strip(),
            subscribe_topic=self.mqtt_sub_topic.text().strip(),
            publish_topic=self.mqtt_pub_topic.text().strip(),
        )
        network = NetworkConfig(
            ntp_server=self.network_ntp_server.text().strip(),
            wifi_enabled=self.network_wifi_enabled.isChecked(),
            wifi_ssid=self.network_wifi_ssid.text().strip(),
            wifi_psk=self.network_wifi_psk.text(),
            ethernet_enabled=self.network_ethernet_enabled.isChecked(),
            ipv4_mode=self.network_ipv4_mode.currentText().strip(),
            static_ip=self.network_static_ip.text().strip(),
            gateway=self.network_gateway.text().strip(),
            subnet=self.network_subnet.text().strip(),
            dns=self.network_dns.text().strip(),
            rsyslog_server=self.network_rsyslog_server.text().strip(),
        )
        lora = LoraConfig(
            region=self.lora_region.currentText(),
            modem_preset=self.lora_preset.currentText(),
            frequency_mhz=self.lora_freq.text().strip(),
            bandwidth=self.lora_bw.text().strip(),
            spreading_factor=self.lora_sf.text().strip(),
            coding_rate=self.lora_cr.text().strip(),
            tx_power=self.lora_tx.text().strip(),
            hop_limit=self.lora_hop.text().strip(),
        )
        channels = [ChannelConfig.from_dict(item).to_dict() for item in self._channels]
        return {'mqtt': mqtt.to_dict(), 'network': network.to_dict(), 'channels': channels, 'lora': lora.to_dict()}

    def apply_config_state(self, state: dict) -> None:
        mqtt = MqttConfig.from_dict((state or {}).get('mqtt'))
        network = NetworkConfig.from_dict((state or {}).get('network'))
        lora = LoraConfig.from_dict((state or {}).get('lora'))
        channels = [ChannelConfig.from_dict(item).to_dict() for item in ((state or {}).get('channels') or [ChannelConfig(index=0).to_dict()])]
        self.mqtt_enabled.setChecked(mqtt.enabled)
        self.mqtt_host.setText(mqtt.broker_host)
        self.mqtt_port.setValue(mqtt.broker_port)
        self.mqtt_user.setText(mqtt.username)
        self.mqtt_password.setText(mqtt.password)
        self.mqtt_tls.setChecked(mqtt.tls_enabled)
        self.mqtt_encryption.setChecked(mqtt.encryption_enabled)
        self.mqtt_json.setChecked(mqtt.json_enabled)
        self.mqtt_client_proxy.setChecked(mqtt.client_proxy_enabled)
        self.mqtt_map_reporting.setChecked(mqtt.map_reporting_enabled)
        self.mqtt_root_topic.setText(mqtt.root_topic)
        self.mqtt_sub_topic.setText(mqtt.subscribe_topic)
        self.mqtt_pub_topic.setText(mqtt.publish_topic)

        self.network_ntp_server.setText(network.ntp_server)
        self.network_wifi_enabled.setChecked(network.wifi_enabled)
        self.network_wifi_ssid.setText(network.wifi_ssid)
        self.network_wifi_psk.setText(network.wifi_psk)
        self.network_ethernet_enabled.setChecked(network.ethernet_enabled)
        self._ensure_combo_value(self.network_ipv4_mode, network.ipv4_mode if network.ipv4_mode else 'DHCP')
        self.network_static_ip.setText(network.static_ip)
        self.network_gateway.setText(network.gateway)
        self.network_subnet.setText(network.subnet)
        self.network_dns.setText(network.dns)
        self.network_rsyslog_server.setText(network.rsyslog_server)

        self._channels = channels
        self._rebuild_channel_selector()

        self._ensure_combo_value(self.lora_region, lora.region)
        self._ensure_combo_value(self.lora_preset, lora.modem_preset)
        self.lora_freq.setText(lora.frequency_mhz)
        self.lora_bw.setText(lora.bandwidth)
        self.lora_sf.setText(lora.spreading_factor)
        self.lora_cr.setText(lora.coding_rate)
        self.lora_tx.setText(lora.tx_power)
        self.lora_hop.setText(lora.hop_limit)
        self.mqtt_service.configure(mqtt)

    def _refresh_admin_status(self) -> None:
        operator_id = self.operator_id.text().strip()
        has_pin = bool(self.admin_pin.text().strip() or self._stored_admin_pin_hash)
        if operator_id and has_pin:
            text = f'管理者権限: 設定済み ({operator_id})'
        elif operator_id:
            text = f'管理者権限: PIN未設定 ({operator_id})'
        else:
            text = '管理者権限: 未登録'
        if hasattr(self, 'admin_status_label'):
            self.admin_status_label.setText(text)

    def _register_admin_access(self) -> None:
        self.save_callback()
        self._refresh_admin_status()

    def get_alert_state(self) -> dict:
        return {
            'master_enabled': self.alert_master_enabled.isChecked(),
            'sos_enabled': self.alert_sos_enabled.isChecked(),
            'emg_enabled': self.alert_emg_enabled.isChecked(),
            'alr_enabled': self.alert_alr_enabled.isChecked(),
            'visual_enabled': self.alert_visual_enabled.isChecked(),
        }

    def apply_alert_state(self, state: dict | None) -> None:
        state = state or {}
        self.alert_master_enabled.setChecked(bool(state.get('master_enabled', True)))
        self.alert_sos_enabled.setChecked(bool(state.get('sos_enabled', True)))
        self.alert_emg_enabled.setChecked(bool(state.get('emg_enabled', True)))
        self.alert_alr_enabled.setChecked(bool(state.get('alr_enabled', True)))
        self.alert_visual_enabled.setChecked(bool(state.get('visual_enabled', True)))
        self._on_alert_toggle_changed()

    def _on_alert_toggle_changed(self) -> None:
        if hasattr(self, 'alert_sound_status'):
            state = self.get_alert_state()
            enabled = state.get('master_enabled', True)
            tags = []
            if state.get('sos_enabled', True):
                tags.append('SOS')
            if state.get('emg_enabled', True):
                tags.append('EMG')
            if state.get('alr_enabled', True):
                tags.append('ALERT')
            self.alert_sound_status.setText('警告音: ' + ('有効' if enabled else '無効') + (f" / {', '.join(tags)}" if enabled and tags else ''))
        if self.alert_state_changed_callback is not None:
            self.alert_state_changed_callback(self.get_alert_state())

    def _play_alert_test(self, tag: str) -> None:
        if self.play_alert_test_callback is not None:
            self.play_alert_test_callback(tag)

    def _render_device_summary(self, state: dict | None) -> None:
        if not state:
            self.device_summary_view.setPlainText('端末設定要約なし')
            return
        mqtt = state.get('mqtt') or {}
        network = state.get('network') or {}
        lora = state.get('lora') or {}
        channels = state.get('channels') or []
        lines = [
            '[端末設定要約]',
            f"MQTT Host      : {mqtt.get('broker_host', '')}",
            f"MQTT Port      : {mqtt.get('broker_port', '')}",
            f"WiFi           : {'ON' if network.get('wifi_enabled') else 'OFF'}",
            f"SSID           : {network.get('wifi_ssid', '')}",
            f"NTP            : {network.get('ntp_server', '')}",
            f"LoRa Region    : {lora.get('region', '')}",
            f"LoRa Preset    : {lora.get('modem_preset', '')}",
            f"LoRa Freq      : {lora.get('frequency_mhz', '')}",
            f"Channels       : {len(channels)}",
        ]
        self.device_summary_view.setPlainText('\n'.join(lines))

    def load_device_state(self, state: dict, status_text: str = '端末設定を読込してUIへ反映しました。') -> None:
        self.last_device_state = state
        self.apply_config_state(state)
        self.save_callback()
        self._render_device_summary(state)
        self.device_last_sync_label.setText(f'最終同期: {datetime.now():%Y/%m/%d %H:%M:%S}')
        self.device_status.setText(status_text)
        self._render_diff()

    def _save_and_apply(self) -> None:
        self.save_callback()
        self.mqtt_service.configure(MqttConfig.from_dict(self.get_config_state()['mqtt']))

    def _connect_mqtt(self) -> None:
        self._save_and_apply()
        self.mqtt_service.connect()

    def _subscribe(self) -> None:
        self._save_and_apply()
        self.mqtt_service.subscribe(self.mqtt_sub_topic.text().strip())

    def _publish_test(self) -> None:
        self._save_and_apply()
        self.mqtt_service.publish_text(self.mqtt_pub_topic.text().strip(), self.mqtt_test_payload.toPlainText())


    def _render_device_summary(self, state: dict | None) -> None:
        if not state:
            self.device_summary_view.setPlainText('端末設定要約なし')
            return
        mqtt = state.get('mqtt') or {}
        network = state.get('network') or {}
        lora = state.get('lora') or {}
        channels = state.get('channels') or []
        lines = [
            '[端末設定要約]',
            f"MQTT Host      : {mqtt.get('broker_host', '')}",
            f"MQTT Port      : {mqtt.get('broker_port', '')}",
            f"WiFi           : {'ON' if network.get('wifi_enabled') else 'OFF'}",
            f"SSID           : {network.get('wifi_ssid', '')}",
            f"NTP            : {network.get('ntp_server', '')}",
            f"LoRa Region    : {lora.get('region', '')}",
            f"LoRa Preset    : {lora.get('modem_preset', '')}",
            f"LoRa Freq      : {lora.get('frequency_mhz', '')}",
            f"Channels       : {len(channels)}",
        ]
        self.device_summary_view.setPlainText('\n'.join(lines))

    def _apply_owner(self) -> None:
        if self.device_set_owner_callback is not None:
            self.device_set_owner_callback(self.owner_long_name.text().strip(), self.owner_short_name.text().strip())
            self.device_status.setText('端末所有者を更新しました。')

    def _apply_device_url(self) -> None:
        if self.device_set_url_callback is not None:
            self.device_set_url_callback(self.device_url.text().strip(), self.device_url_add_only.isChecked())
            self.device_status.setText('端末URLを更新しました。')

    def _write_device_config(self) -> None:
        if self.device_write_config_callback is not None:
            self.device_write_config_callback(self.write_config_target.currentText())
            self.device_status.setText('端末へ設定書込を実行しました。')

    def _load_from_device(self) -> None:
        state = self.device_read_callback()
        if not state:
            self.device_status.setText('端末設定の読込に失敗しました。')
            self.device_last_sync_label.setText('最終同期: 失敗')
            self._render_device_summary(None)
            return
        self.load_device_state(state)

    def _apply_to_device(self) -> None:
        self._save_and_apply()
        current = self.get_config_state()
        state = self.device_apply_callback(current)
        if not state:
            self.device_status.setText('端末設定の適用に失敗しました。')
            self.device_last_sync_label.setText('最終同期: 失敗')
            self._render_device_summary(None)
            return
        self.load_device_state(state, status_text='端末へ適用し、再読込で確認しました。')

    def _show_diff(self) -> None:
        self._render_diff(force_message=True)

    def _render_diff(self, force_message: bool = False) -> None:
        if self.last_device_state is None:
            if force_message:
                self.diff_view.setPlainText('比較元の端末設定がありません。先に「端末から読込」を実行してください。')
            return
        lines = build_config_diff(self.last_device_state, self.get_config_state())
        if not lines:
            self.diff_view.setPlainText('差分なし')
        else:
            self.diff_view.setPlainText('\n'.join(lines))

    def _apply_profile(self) -> None:
        profile_id = str(self.config_profile_combo.currentData() or '')
        if profile_id and self.apply_profile_callback is not None:
            self.apply_profile_callback(profile_id)

    def _apply_config_seed(self) -> None:
        if self.apply_config_seed_callback is not None:
            self.apply_config_seed_callback()

    def _backup_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, '設定バックアップ', 'meshtastic_settings.json', 'JSON Files (*.json)')
        if not path:
            return
        Path(path).write_text(json.dumps(self.get_config_state(), ensure_ascii=False, indent=2), encoding='utf-8')

    def _restore_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, '設定読込', '', 'JSON Files (*.json)')
        if not path:
            return
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        self.apply_config_state(data)
        self.save_callback()
        self._render_diff()

    def get_ui_preferences(self) -> dict:
        current_theme = self.current_theme_combo.currentText().strip() or ('高コントラスト' if self.high_contrast_enabled.isChecked() else '標準')
        return {
            'operator_mode': self.operator_mode.currentText(),
            'operator_id': self.operator_id.text().strip(),
            'retention_days': int(self.retention_days.value()),
            'high_contrast_enabled': self.high_contrast_enabled.isChecked(),
            'font_scale': self.font_scale.currentText(),
            'admin_pin_hash': hashlib.sha256(self.admin_pin.text().encode('utf-8')).hexdigest() if self.admin_pin.text() else self._stored_admin_pin_hash,
            'current_dictionary_set_id': self.current_dictionary_set_id.text().strip() or DEFAULT_DICTIONARY_SET,
            'current_theme': current_theme,
            'map_cache_limit_mb': int(self.map_cache_limit_mb.value()),
            'export_default_mode': self.export_default_mode.currentText().strip() or 'plain',
            'default_position_export_policy': self.default_position_export_policy.currentText().strip() or 'unknown',
            'training_guard_enabled': self.training_guard_enabled.isChecked(),
            'last_transport_type': self.last_transport_type_label.text().strip(),
            'last_connected_node': self.last_connected_node_label.text().strip(),
        }

    def apply_ui_preferences(self, state: dict | None) -> None:
        state = state or {}
        text = str(state.get('operator_mode', '管理'))
        index = self.operator_mode.findText(text)
        if index >= 0:
            self.operator_mode.setCurrentIndex(index)
        self.operator_id.setText(str(state.get('operator_id', '') or ''))
        self._stored_admin_pin_hash = str(state.get('admin_pin_hash', '') or '')
        self.admin_pin.clear()
        self._refresh_admin_status()
        self.retention_days.setValue(int(state.get('retention_days', 180) or 180))
        self.high_contrast_enabled.setChecked(bool(state.get('high_contrast_enabled', False)))
        text = str(state.get('font_scale', '100%'))
        idx = self.font_scale.findText(text)
        if idx >= 0:
            self.font_scale.setCurrentIndex(idx)
        self.current_dictionary_set_id.setText(str(state.get('current_dictionary_set_id', DEFAULT_DICTIONARY_SET) or DEFAULT_DICTIONARY_SET))
        theme_text = str(state.get('current_theme', '高コントラスト' if state.get('high_contrast_enabled', False) else '標準'))
        theme_idx = self.current_theme_combo.findText(theme_text)
        if theme_idx >= 0:
            self.current_theme_combo.setCurrentIndex(theme_idx)
        self.map_cache_limit_mb.setValue(int(state.get('map_cache_limit_mb', 256) or 256))
        export_mode = str(state.get('export_default_mode', 'plain') or 'plain')
        export_idx = self.export_default_mode.findText(export_mode)
        if export_idx >= 0:
            self.export_default_mode.setCurrentIndex(export_idx)
        pos_policy = str(state.get('default_position_export_policy', 'unknown') or 'unknown')
        pos_idx = self.default_position_export_policy.findText(pos_policy)
        if pos_idx >= 0:
            self.default_position_export_policy.setCurrentIndex(pos_idx)
        self.training_guard_enabled.setChecked(bool(state.get('training_guard_enabled', True)))
        self.last_transport_type_label.setText(str(state.get('last_transport_type', '-') or '-'))
        self.last_connected_node_label.setText(str(state.get('last_connected_node', '-') or '-'))
        self._on_accessibility_changed()


    def set_last_transport(self, transport_type: str | None, target: str | None) -> None:
        self.last_transport_type_label.setText(str(transport_type or '-'))
        self.last_connected_node_label.setText(str(target or '-'))

    def _on_mode_changed(self, text: str) -> None:
        if self.mode_changed_callback is not None:
            self.mode_changed_callback(text)

    def set_admin_capabilities(self, enabled: bool) -> None:
        widgets = [
            self.device_apply_btn,
            self.owner_apply_btn,
            self.url_apply_btn,
            self.write_config_btn,
            self.device_backup_btn,
            self.device_restore_btn,
            self.app_backup_btn,
            self.app_restore_btn,
            self.prune_btn,
            self.deployment_pack_btn,
            self.deployment_pack_import_btn,
            self.reload_bundled_seeds_btn,
            self.db_optimize_btn,
            self.audit_bundle_btn,
            self.diagnostics_report_btn,
            self.migration_report_btn,
        ]
        for widget in widgets:
            widget.setEnabled(enabled)
            widget.setToolTip('管理モードで利用できます。' if not enabled else '')

    def _backup_device(self) -> None:
        if self.backup_device_callback is not None:
            self.backup_device_callback()

    def _restore_device(self) -> None:
        if self.restore_device_callback is not None:
            self.restore_device_callback()

    def _backup_application(self) -> None:
        if self.backup_app_callback is not None:
            self.backup_app_callback()

    def _restore_application(self) -> None:
        if self.restore_app_callback is not None:
            self.restore_app_callback()

    def _prune_history(self) -> None:
        if self.prune_history_callback is not None:
            self.prune_history_callback(int(self.retention_days.value()))


    def _on_accessibility_changed(self, *args) -> None:
        if self.accessibility_changed_callback is not None:
            self.accessibility_changed_callback({
                'high_contrast_enabled': self.high_contrast_enabled.isChecked(),
                'font_scale': self.font_scale.currentText(),
            })


    def _run_offline_check(self) -> None:
        if self.offline_check_callback is not None:
            self.offline_status.setPlainText(self.offline_check_callback())


    def _export_deployment_pack(self) -> None:
        if self.deployment_pack_callback is not None:
            self.deployment_pack_callback()

    def _import_deployment_pack(self) -> None:
        if self.deployment_pack_import_callback is not None:
            self.deployment_pack_import_callback()

    def _run_db_health_check(self) -> None:
        if self.db_health_check_callback is not None:
            self.db_status.setPlainText(self.db_health_check_callback())

    def _run_db_optimize(self) -> None:
        if self.db_optimize_callback is not None:
            self.db_status.setPlainText(self.db_optimize_callback())

    def _export_readiness_report(self) -> None:
        if self.readiness_report_callback is not None:
            self.readiness_report_callback()

    def _run_self_check(self) -> None:
        if self.self_check_callback is not None:
            self.db_status.setPlainText(self.self_check_callback())

    def _reload_bundled_seeds(self) -> None:
        if self.reload_bundled_seeds_callback is not None:
            self.reload_bundled_seeds_callback()

    def _export_migration_report(self) -> None:
        if self.migration_report_callback is not None:
            self.migration_report_callback()

    def _export_diagnostics_report(self) -> None:
        if self.diagnostics_report_callback is not None:
            self.diagnostics_report_callback()

    def _export_audit_bundle(self) -> None:
        if self.audit_bundle_callback is not None:
            self.audit_bundle_callback()
