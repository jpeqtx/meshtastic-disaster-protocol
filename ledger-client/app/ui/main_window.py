from __future__ import annotations

import hashlib
import time
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCloseEvent, QShortcut, QKeySequence
from PySide6.QtWidgets import QLabel, QInputDialog, QLineEdit, QMainWindow, QMessageBox, QStatusBar, QTabWidget, QVBoxLayout, QWidget

from app.backend.mqtt_service import MqttService
from app.features.audit.service import AuditService
from app.features.dictionaries.service import DictionaryService
from app.features.ledger.service import LedgerService
from app.features.rfl.service import RflService
from app.features.training.service import TrainingService
from app.features.short_report.parser import parse_short_report
from app.models import ConnectionState, NodeSummary, PacketSummary
from app.services.export_service import ExportService
from app.services.morse_alert_service import MorseAlertService
from app.services.translation_service import TranslationService
from app.services.settings_service import SettingsService
from app.services.backup_service import BackupService
from app.services.offline_readiness_service import OfflineReadinessService
from app.services.deployment_pack_service import DeploymentPackService
from app.services.db_maintenance_service import DatabaseMaintenanceService
from app.services.readiness_report_service import ReadinessReportService
from app.services.audit_bundle_service import AuditBundleService
from app.services.self_check_service import SelfCheckService
from app.services.startup_check_service import StartupCheckService
from app.services.map_package_service import MapPackageService
from app.services.config_profile_service import ConfigProfileService
from app.services.config_seed_service import ConfigSeedService
from app.services.seed_bootstrap_service import SeedBootstrapService
from app.services.region_prefix_service import RegionPrefixService
from app.build_flags import ENABLE_TRAINING_MODE, ENABLE_VERBOSE_LOG, export_build_flags
from app.version import APP_VERSION
from app.store import AppStore
from app.ui.pages.short_report_input_page import ShortReportInputPage
from app.ui.tabs.admin_tab import AdminTab
from app.ui.tabs.audit_tab import AuditTab
from app.ui.tabs.connect_tab import ConnectTab
from app.ui.tabs.dictionary_tab import DictionaryTab
from app.ui.tabs.codebook_tab import CodebookTab
from app.ui.tabs.ledger_tab import LedgerTab
from app.ui.tabs.logs_tab import LogsTab
from app.ui.tabs.map_tab import MapTab
from app.ui.tabs.messages_tab import MessagesTab
from app.ui.tabs.rfl_tab import RflTab
from app.ui.tabs.nodes_tab import NodesTab
from app.ui.tabs.settings_tab import SettingsTab
from app.ui.tabs.training_tab import TrainingTab


class MainWindow(QMainWindow):
    def __init__(self, store: AppStore, use_mock: bool = False) -> None:
        super().__init__()
        self.store = store
        self.use_mock = use_mock
        self.settings_service = SettingsService()
        self.settings = self.settings_service.load()
        self.mqtt_service = MqttService()
        self.ledger_service = LedgerService()
        from app.services.seed_loader import SeedLoader
        SeedLoader(self.ledger_service.db).load_all()
        self.dictionary_service = DictionaryService(self.ledger_service.db)
        self.training_service = TrainingService(self.ledger_service.db)
        self.translation_service = TranslationService(self.ledger_service.db)
        self.export_service = ExportService(self.ledger_service.db, self.translation_service)
        self.db_maintenance_service = DatabaseMaintenanceService(self.ledger_service.db.path)
        self.audit_service = AuditService(self.ledger_service.db, actor_getter=self._current_actor)
        self.rfl_service = RflService(self.ledger_service.db, actor_getter=self._current_actor)
        if self.ledger_service.db.last_migration:
            mig = self.ledger_service.db.last_migration
            self.audit_service.log_event(event_type='migration_applied', object_type='db', object_id='schema', summary='database migration applied', payload=mig)
        self.morse_alert_service = MorseAlertService()
        self.map_package_service = MapPackageService(Path(__file__).resolve().parents[2] / 'seeds' / 'map_package_seed.json')
        self.config_profile_service = ConfigProfileService(Path(__file__).resolve().parents[2] / 'seeds' / 'config_profiles.json')
        self.config_seed_service = ConfigSeedService(config_path=Path(__file__).resolve().parents[2] / 'seeds' / 'config_seed.json', channel_path=Path(__file__).resolve().parents[2] / 'seeds' / 'channel_seed.json')
        self.seed_bootstrap_service = SeedBootstrapService(Path(__file__).resolve().parents[2] / 'seeds')
        self.region_prefix_service = RegionPrefixService(Path(__file__).resolve().parents[2] / 'seeds' / 'default_region_prefixes.json')
        self._watchdog_timer = QTimer(self)
        self._admin_unlocked = False
        self._session_started_at = time.monotonic()
        self._session_stats = {'rx_packets': 0, 'duplicates': 0, 'alerts': 0, 'training_alerts': 0, 'reconnect_attempts': 0}
        self._watchdog_timer.setInterval(3000)
        self._watchdog_timer.timeout.connect(self._watchdog_tick)
        self._auto_reconnect_armed = False
        self._last_connection_state: dict | None = None
        self._reconnect_backoff = [3.0, 5.0, 10.0, 20.0, 30.0]
        self._reconnect_index = 0
        self._next_reconnect_at = 0.0
        self._last_heartbeat_at = 0.0
        self._heartbeat_interval = 15.0
        self._suppress_error_dialog = False
        self.setWindowTitle(f'Meshtastic Python UI {APP_VERSION}')

        if use_mock:
            from app.backend.mock_service import MockMeshtasticService
            self.service = MockMeshtasticService()
        else:
            from app.backend.meshtastic_service import MeshtasticService
            self.service = MeshtasticService()

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        self.alert_banner = QLabel('')
        self.alert_banner.setVisible(False)
        self.alert_banner.setWordWrap(True)
        self.alert_banner.setStyleSheet('padding:10px 16px; font-weight:700; color:#111827;')
        container_layout.addWidget(self.alert_banner)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(False)
        self.tabs.setUsesScrollButtons(True)
        container_layout.addWidget(self.tabs, 1)
        self.setCentralWidget(container)
        self.connect_tab = ConnectTab(service=self.service, store=self.store)
        self.messages_tab = MessagesTab(service=self.service, store=self.store)
        self.short_report_tab = ShortReportInputPage(service=self.service, store=self.store, ledger_service=self.ledger_service, dictionary_service=self.dictionary_service, translation_service=self.translation_service, export_service=self.export_service, region_prefix_choices=[(row.get('code', ''), row.get('label', '')) for row in self.region_prefix_service.list_prefixes()])
        self.ledger_tab = LedgerTab(ledger_service=self.ledger_service, export_service=self.export_service)
        self.dictionary_tab = DictionaryTab(dictionary_service=self.dictionary_service)
        self.codebook_tab = CodebookTab(dictionary_service=self.dictionary_service, translation_service=self.translation_service)
        self.training_tab = TrainingTab(training_service=self.training_service, ledger_service=self.ledger_service, audit_service=self.audit_service)
        self.audit_tab = AuditTab(audit_service=self.audit_service, device_ref_getter=self._device_ref, admin_guard=self._guard_admin_mode)
        self.rfl_tab = RflTab(rfl_service=self.rfl_service)
        self.nodes_tab = NodesTab(store=self.store, ledger_service=self.ledger_service)
        self.map_tab = MapTab(store=self.store, ledger_service=self.ledger_service, map_package_service=self.map_package_service, send_waypoint_callback=self._send_waypoint, attach_incident_callback=self._attach_incident_to_short_report)
        self.logs_tab = LogsTab(store=self.store)
        self.settings_tab = SettingsTab(
            mqtt_service=self.mqtt_service,
            save_callback=self.save_runtime_settings,
            device_read_callback=self._read_device_settings,
            device_apply_callback=self._apply_device_settings,
            device_set_owner_callback=self._device_set_owner,
            device_set_url_callback=self._device_set_url,
            device_write_config_callback=self._device_write_config,
            alert_state_changed_callback=self._apply_alert_settings,
            play_alert_test_callback=self._play_alert_test,
            backup_app_callback=self._backup_application_state,
            restore_app_callback=self._restore_application_state,
            backup_device_callback=self._backup_device_state,
            restore_device_callback=self._restore_device_state,
            prune_history_callback=self._prune_history,
            mode_changed_callback=self._apply_operator_mode,
            accessibility_changed_callback=self._apply_accessibility,
            schema_version_getter=self.ledger_service.db.schema_version,
            offline_check_callback=self._run_offline_check,
            deployment_pack_callback=self._export_deployment_pack,
            deployment_pack_import_callback=self._import_deployment_pack,
            db_health_check_callback=self._run_db_health_check,
            db_optimize_callback=self._optimize_database,
            readiness_report_callback=self._export_readiness_report,
            reload_bundled_seeds_callback=self._reload_bundled_seeds,
            audit_bundle_callback=self._export_audit_bundle,
            self_check_callback=self._run_self_check,
            diagnostics_report_callback=self._export_diagnostics_report,
            migration_report_callback=self._export_migration_report,
            config_profile_choices=[(row.get('profile_id', ''), row.get('label', row.get('profile_id', ''))) for row in self.config_profile_service.list_profiles()],
            apply_profile_callback=self._apply_config_profile,
            apply_config_seed_callback=self._apply_config_seed_bundle,
            build_flags_getter=export_build_flags,
        )
        self.admin_tab = AdminTab(state_getter=self._get_admin_registration_state, save_callback=self._save_admin_registration)
        # Ledger-first workflow based on the protocol: 事件管理→短報→橋渡し→RFL→訓練→監査
        self.tabs.addTab(self.ledger_tab, '台帳')
        self.tabs.addTab(self.short_report_tab, '短報/橋渡し')
        self.tabs.addTab(self.rfl_tab, 'RFL')
        if ENABLE_TRAINING_MODE:
            self.tabs.addTab(self.training_tab, '訓練')
        self.tabs.addTab(self.audit_tab, '監査')
        self.tabs.addTab(self.map_tab, '地図')
        self.tabs.addTab(self.nodes_tab, 'ノード')
        self.tabs.addTab(self.dictionary_tab, '辞書管理')
        self.tabs.addTab(self.codebook_tab, 'コードブック')
        self.tabs.addTab(self.connect_tab, '接続')
        self.tabs.addTab(self.messages_tab, 'メッセージ')
        self.tabs.addTab(self.logs_tab, 'ログ')
        self.tabs.addTab(self.settings_tab, '設定')
        self.tabs.addTab(self.admin_tab, '管理者')
        self.setMinimumSize(1080, 720)
        self.status = QStatusBar()
        self.status.setSizeGripEnabled(False)
        self.setStatusBar(self.status)
        self.status.showMessage('起動完了')

        self._apply_alert_settings(self.settings_tab.get_alert_state())
        self._bind_service_signals()
        self._bind_store_signals()
        self._bind_mqtt_signals()
        self._install_shortcuts()
        self.connect_tab.connect_requested.connect(self._on_connect_requested)
        self.connect_tab.disconnect_requested.connect(self._on_manual_disconnect)
        self.ledger_service.duplicate_detected.connect(self._on_duplicate_detected)
        self.nodes_tab.dm_requested.connect(self._set_dm_destination)
        self.nodes_tab.node_selected.connect(self.map_tab.set_selected_node)
        self.ledger_tab.incident_selected.connect(self.short_report_tab.select_incident)
        self.ledger_tab.incident_selected.connect(self.map_tab.set_selected_incident)
        self.ledger_tab.message_selected.connect(self.short_report_tab.select_incident)
        self.rfl_tab.incident_selected.connect(self.ledger_tab.focus_incident)
        self.rfl_tab.incident_selected.connect(self.short_report_tab.select_incident)
        self.training_tab.incident_selected.connect(self.ledger_tab.focus_incident)
        self.training_tab.incident_selected.connect(self.short_report_tab.select_incident)
        self.training_tab.incident_selected.connect(self.map_tab.set_selected_incident)
        self.training_service.event_injected.connect(self._on_training_event_injected)
        self._restore_ui_state()
        self._run_startup_checks()
        self._refresh_map_home_position()
        self._watchdog_timer.start()

        if use_mock:
            self.store.add_log('[INFO] mock mode start')
        else:
            self.store.add_log('[INFO] real mode start')

    def _get_admin_registration_state(self) -> dict:
        prefs = self.settings_tab.get_ui_preferences() if hasattr(self, 'settings_tab') else {}
        return {
            'operator_id': str(prefs.get('operator_id', '') or ''),
            'admin_pin_hash': str(prefs.get('admin_pin_hash', '') or ''),
        }

    def _save_admin_registration(self, operator_id: str, admin_pin: str) -> None:
        self.settings_tab.operator_id.setText(operator_id)
        self.settings_tab.admin_pin.setText(admin_pin)
        self.settings_tab._register_admin_access()
        self.settings_tab._refresh_admin_status()

    def _current_actor(self) -> str:
        try:
            prefs = self.settings_tab.get_ui_preferences()
            return str(prefs.get('operator_id', '') or 'ui')
        except Exception:
            return 'ui'


    def _install_shortcuts(self) -> None:
        mapping = [
            ('Ctrl+1', self.ledger_tab, '台帳'),
            ('Ctrl+2', self.short_report_tab, '短報/橋渡し'),
            ('Ctrl+3', self.rfl_tab, 'RFL'),
            ('Ctrl+4', self.training_tab, '訓練'),
            ('Ctrl+5', self.audit_tab, '監査'),
            ('Ctrl+6', self.map_tab, '地図'),
            ('Ctrl+7', self.settings_tab, '設定'),
        ]
        self._shortcuts = []
        for seq, widget, name in mapping:
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(lambda w=widget: self.tabs.setCurrentWidget(w))
            self._shortcuts.append(sc)
            idx = self.tabs.indexOf(widget)
            if idx >= 0:
                self.tabs.setTabToolTip(idx, f'{name} ({seq})')

    def _device_ref(self) -> str:
        conn = self.store.state.connection
        return self.audit_service.device_ref(kind=conn.kind, target=conn.target)

    def _apply_alert_settings(self, state: dict) -> None:
        self.morse_alert_service.apply_alert_settings(state)
        self.store.add_log(
            '[INFO] alert settings: '
            f"master={'on' if state.get('master_enabled', True) else 'off'} "
            f"SOS={'on' if state.get('sos_enabled', True) else 'off'} "
            f"EMG={'on' if state.get('emg_enabled', True) else 'off'} "
            f"ALR={'on' if state.get('alr_enabled', True) else 'off'}"
        )

    def _play_alert_test(self, tag: str) -> None:
        self.morse_alert_service.play_tag(tag, repeat=2)
        self.store.add_log(f'[TEST] alert sound {tag} x2')

    def _show_alert_banner(self, tag: str, text: str, *, training: bool = False) -> None:
        alert_state = self.settings_tab.get_alert_state()
        if not bool(alert_state.get('visual_enabled', True)):
            return
        palette = {
            'SOS': ('#fee2e2', '#991b1b'),
            'EMG': ('#fef3c7', '#92400e'),
            'ALR': ('#dbeafe', '#1d4ed8'),
        }
        bg, fg = palette.get(tag, ('#e5e7eb', '#111827'))
        label = '訓練' if training else '受信'
        self.alert_banner.setStyleSheet(f'padding:10px 16px; font-weight:700; background:{bg}; color:{fg};')
        self.alert_banner.setText(f'{label}警告 {tag}: {text[:140]}')
        self.alert_banner.setVisible(True)
        QTimer.singleShot(9000, lambda: self.alert_banner.setVisible(False))

    def _is_admin_mode(self) -> bool:
        try:
            return self.settings_tab.get_ui_preferences().get('operator_mode', '管理') == '管理'
        except Exception:
            return True

    def _has_operator_identity(self) -> bool:
        actor = (self._current_actor() or '').strip()
        return bool(actor and actor != 'ui')

    def _verify_admin_pin(self) -> bool:
        prefs = self.settings_tab.get_ui_preferences()
        expected = str(prefs.get('admin_pin_hash', '') or '')
        if not expected:
            return True
        if self._admin_unlocked:
            return True
        pin, ok = QInputDialog.getText(self, '管理PIN確認', '管理PINを入力してください。', QLineEdit.EchoMode.Password)
        if not ok:
            return False
        digest = hashlib.sha256(str(pin).encode('utf-8')).hexdigest()
        if digest == expected:
            self._admin_unlocked = True
            return True
        self.audit_service.log_event(event_type='admin_pin_denied', object_type='guard', object_id='admin-pin', summary='admin pin verification failed', payload={})
        QMessageBox.warning(self, 'PIN不一致', '管理PINが一致しません。')
        return False

    def _guard_admin_mode(self, action_label: str) -> bool:
        if not self._has_operator_identity():
            msg = f'{action_label} を実行するには運用者IDの設定が必要です。'
            QMessageBox.warning(self, '運用者ID未設定', msg)
            self.store.add_log(f'[GUARD] {msg}')
            self.audit_service.log_event(event_type='operator_id_required', object_type='guard', object_id=action_label, summary='operator id required', payload={'action': action_label})
            return False
        if self._is_admin_mode():
            if not self._verify_admin_pin():
                return False
            return True
        msg = f'{action_label} は管理モードでのみ実行できます。'
        QMessageBox.warning(self, '権限不足', msg)
        self.store.add_log(f'[GUARD] {msg}')
        self.audit_service.log_event(event_type='admin_guard_denied', object_type='guard', object_id=action_label, summary='admin mode required', payload={'action': action_label})
        return False

    def _apply_operator_mode(self, mode: str) -> None:
        visible = {
            '管理': {'台帳', '短報/橋渡し', 'RFL', '訓練', '監査', '地図', 'ノード', '辞書管理', 'コードブック', '接続', 'メッセージ', 'ログ', '設定'},
            '運用': {'台帳', '短報/橋渡し', 'RFL', '訓練', '監査', '地図', 'ノード', 'コードブック', '設定'},
            '簡易': {'台帳', '短報/橋渡し', 'RFL', '訓練', '監査', 'コードブック', '設定'},
        }.get(mode, set())
        for idx in range(self.tabs.count()):
            title = self.tabs.tabText(idx)
            try:
                self.tabs.setTabVisible(idx, title in visible)
            except Exception:
                pass
        is_admin = mode == '管理'
        self.rfl_tab.set_private_access(is_admin)
        try:
            self.settings_tab.set_admin_capabilities(is_admin)
        except Exception:
            pass
        try:
            self.audit_tab.set_admin_capabilities(is_admin)
        except Exception:
            pass

    def _apply_accessibility(self, prefs: dict) -> None:
        scale_text = str(prefs.get('font_scale', '100%')).replace('%', '')
        try:
            scale = max(1.0, int(scale_text) / 100.0)
        except Exception:
            scale = 1.0
        font_px = int(round(13 * scale))
        high = bool(prefs.get('high_contrast_enabled', False))
        if high:
            style = f"QWidget{{font-size:{font_px}px; background:#000000; color:#f9fafb;}} QLineEdit,QTextEdit,QPlainTextEdit,QListWidget,QTableWidget,QComboBox{{background:#111827; color:#f9fafb; border:1px solid #9ca3af;}} QPushButton{{background:#1f2937; color:#f9fafb; border:1px solid #d1d5db; padding:6px 10px;}} QLabel{{color:#f9fafb;}}"
        else:
            style = f"QWidget{{font-size:{font_px}px;}}"
        self.setStyleSheet(style)

    def _run_offline_check(self) -> str:
        svc = OfflineReadinessService(
            db_path=self.ledger_service.db.path,
            settings_path=self.settings_service.path,
            seed_dir=Path(__file__).resolve().parents[2] / 'seeds',
        )
        result = svc.check()
        lines = [
            f"DB dir ready      : {'OK' if result['db_dir_ready'] else 'NG'}",
            f"Settings dir ready: {'OK' if result['settings_dir_ready'] else 'NG'}",
            f"Seed dir ready    : {'OK' if result['seed_dir_ready'] else 'NG'}",
            f"Offline ready     : {'OK' if result['offline_ready'] else 'NG'}",
        ]
        if result['missing_seeds']:
            lines.append('')
            lines.append('[missing seeds]')
            lines.extend(result['missing_seeds'])
        text = '\n'.join(lines)
        self.store.add_log('[OFFLINE] check executed')
        self.audit_service.log_event(event_type='offline_check', object_type='system', object_id='offline', summary='offline readiness checked', payload=result)
        return text

    def _export_deployment_pack(self) -> None:
        if not self._guard_admin_mode('配備パック出力'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        svc = DeploymentPackService(
            settings_state_getter=self._build_runtime_settings,
            dictionary_service=self.dictionary_service,
            training_service=self.training_service,
            db_schema_version_getter=self.ledger_service.db.schema_version,
            settings_apply_callback=self._apply_runtime_settings_bundle,
        )
        path, _ = QFileDialog.getSaveFileName(self, '配備パック出力', 'meshtastic_deployment_pack.zip', 'ZIP Files (*.zip)')
        if not path:
            return
        svc.create_pack(Path(path))
        self.store.add_log(f'[DEPLOY] pack exported {path}')
        self.audit_service.log_event(event_type='deployment_pack_exported', object_type='deploy', object_id='pack', summary='deployment pack exported', payload={'path': path})
        QMessageBox.information(self, '配備パック出力', '配備パックを出力しました。')

    def _import_deployment_pack(self) -> None:
        if not self._guard_admin_mode('配備パック読込'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, '配備パック読込', '', 'ZIP Files (*.zip)')
        if not path:
            return
        svc = DeploymentPackService(
            settings_state_getter=self._build_runtime_settings,
            dictionary_service=self.dictionary_service,
            training_service=self.training_service,
            db_schema_version_getter=self.ledger_service.db.schema_version,
            settings_apply_callback=self._apply_runtime_settings_bundle,
        )
        manifest = svc.apply_pack(Path(path))
        self.store.add_log(f'[DEPLOY] pack imported {path}')
        self.audit_service.log_event(event_type='deployment_pack_imported', object_type='deploy', object_id='pack', summary='deployment pack imported', payload={'path': path, 'manifest': manifest})
        QMessageBox.information(self, '配備パック読込', '配備パックを読込・適用しました。')

    def _apply_runtime_settings_bundle(self, payload: dict) -> None:
        if not payload:
            return
        self.settings_service.save(payload)
        self.settings_tab.apply_config_state(payload.get('config', {}))
        self.settings_tab.apply_alert_state(payload.get('ui', {}).get('alerts', {}))
        self.settings_tab.apply_ui_preferences(payload.get('ui', {}).get('preferences', {}))
        self.short_report_tab.apply_draft_state(payload.get('ui', {}).get('short_report_draft', {}))
        prefs = self.settings_tab.get_ui_preferences()
        self._apply_operator_mode(prefs.get('operator_mode', '管理'))
        self._apply_accessibility(prefs)
        self._apply_runtime_preferences(prefs)
        self._apply_runtime_preferences(prefs)

    def _apply_runtime_preferences(self, prefs: dict) -> None:
        self.short_report_tab.set_default_position_export_policy(str(prefs.get('default_position_export_policy', 'unknown') or 'unknown'))
        self.training_tab.set_training_guard_enabled(bool(prefs.get('training_guard_enabled', True)))

    def _apply_config_profile(self, profile_id: str) -> None:
        profile = self.config_profile_service.get_profile(profile_id)
        if not profile:
            return
        prefs = self.settings_tab.get_ui_preferences()
        prefs.update({
            'operator_mode': profile.get('operator_mode', prefs.get('operator_mode', '運用')),
            'alert_visual_enabled': bool(profile.get('alert_visual_enabled', True)),
            'font_scale': profile.get('font_scale', prefs.get('font_scale', '100%')),
            'high_contrast_enabled': bool(profile.get('high_contrast_enabled', False)),
        })
        self.settings_tab.apply_ui_preferences(prefs)
        self.settings_tab.apply_alert_state({**self.settings_tab.get_alert_state(), 'visual_enabled': bool(profile.get('alert_visual_enabled', True))})
        self._apply_operator_mode(prefs.get('operator_mode', '運用'))
        self._apply_accessibility(prefs)
        self.save_runtime_settings()
        self.audit_service.log_event(event_type='config_profile_applied', object_type='config', object_id=str(profile_id), summary='config profile applied', payload=profile)

    def _apply_config_seed_bundle(self) -> None:
        state = self.config_seed_service.load()
        self.settings_tab.apply_config_state(state)
        self.save_runtime_settings()
        self.audit_service.log_event(event_type='config_seed_applied', object_type='config', object_id='bundled-config-seed', summary='bundled config seed applied', payload={'channels': len(state.get('channels') or [])})

    def _run_db_health_check(self) -> str:
        result = self.db_maintenance_service.check()
        counts = result.get('counts', {})
        lines = [
            f"DB exists         : {'OK' if result.get('exists') else 'NG'}",
            f"Integrity         : {'OK' if result.get('integrity_ok') else 'NG'}",
            f"File size         : {result.get('file_size_bytes', 0)} bytes",
            f"Incidents         : {counts.get('incidents', 0)}",
            f"Messages          : {counts.get('messages', 0)}",
            f"Audit events      : {counts.get('audit_events', 0)}",
            f"Exports           : {counts.get('export_history', 0)}",
            f"Duplicates        : {counts.get('duplicate_reports', 0)}",
            f"RFL records       : {counts.get('rfl_records', 0)}",
            f"RFL inquiries     : {counts.get('rfl_inquiry_logs', 0)}",
        ]
        self.audit_service.log_event(event_type='db_health_checked', object_type='db', object_id='ledger', summary='database health checked', payload=result)
        return '\n'.join(lines)

    def _optimize_database(self) -> str:
        if not self._guard_admin_mode('DB最適化'):
            return '管理モードでのみ実行できます。'
        result = self.db_maintenance_service.optimize()
        self.audit_service.log_event(event_type='db_optimized', object_type='db', object_id='ledger', summary='database vacuum executed', payload=result)
        return f"DB最適化を実行しました。\nBefore: {result.get('before_bytes', 0)} bytes\nAfter : {result.get('after_bytes', 0)} bytes"


    def _export_readiness_report(self) -> None:
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        offline_svc = OfflineReadinessService(
            db_path=self.ledger_service.db.path,
            settings_path=self.settings_service.path,
            seed_dir=Path(__file__).resolve().parents[2] / 'seeds',
        )
        svc = ReadinessReportService(
            offline_service=offline_svc,
            db_maintenance_service=self.db_maintenance_service,
            app_version=APP_VERSION,
            db_schema_version_getter=self.ledger_service.db.schema_version,
        )
        path, _ = QFileDialog.getSaveFileName(self, '運用前点検レポート出力', 'meshtastic_readiness_report.txt', 'Text Files (*.txt)')
        if not path:
            return
        svc.export_report(Path(path))
        self.store.add_log(f'[READINESS] report exported {path}')
        self.audit_service.log_event(event_type='readiness_report_exported', object_type='system', object_id='readiness', summary='readiness report exported', payload={'path': path})
        QMessageBox.information(self, '運用前点検レポート', '点検レポートを出力しました。')


    def _reload_bundled_seeds(self) -> None:
        if not self._guard_admin_mode('基準seed再投入'):
            return
        from app.services.seed_loader import SeedLoader
        SeedLoader(self.ledger_service.db).load_all()
        before_nodes = len(self.store.state.nodes)
        before_packets = len(self.store.state.packets)
        before_incidents = len(self.ledger_service.list_incidents(limit=1))
        before_messages = len(self.ledger_service.list_messages(limit=1))
        self._bootstrap_seed_state()
        after_nodes = len(self.store.state.nodes)
        after_packets = len(self.store.state.packets)
        result = {
            'nodes_bootstrapped': max(0, after_nodes - before_nodes),
            'packets_bootstrapped': max(0, after_packets - before_packets),
            'ledger_empty_before': (before_incidents == 0 and before_messages == 0),
        }
        self.dictionary_service.changed.emit()
        self.training_service.changed.emit()
        self.audit_service.log_event(event_type='bundled_seeds_reloaded', object_type='seed', object_id='bundled', summary='bundled seeds reloaded', payload=result)
        QMessageBox.information(self, '基準seed再投入', '基準seedを再投入しました。辞書・コードブック・訓練に加え、必要に応じて初期表示seedも反映します。')


    def _export_audit_bundle(self) -> None:
        if not self._guard_admin_mode('監査パック出力'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        offline_svc = OfflineReadinessService(
            db_path=self.ledger_service.db.path,
            settings_path=self.settings_service.path,
            seed_dir=Path(__file__).resolve().parents[2] / 'seeds',
        )
        readiness = ReadinessReportService(
            offline_service=offline_svc,
            db_maintenance_service=self.db_maintenance_service,
            app_version=APP_VERSION,
            db_schema_version_getter=self.ledger_service.db.schema_version,
        )
        svc = AuditBundleService(
            audit_service=self.audit_service,
            readiness_report_service=readiness,
            app_version=APP_VERSION,
            db_schema_version_getter=self.ledger_service.db.schema_version,
        )
        path, _ = QFileDialog.getSaveFileName(self, '監査パック出力', 'meshtastic_audit_bundle.zip', 'ZIP Files (*.zip)')
        if not path:
            return
        svc.create_bundle(Path(path))
        self.store.add_log(f'[AUDIT] bundle exported {path}')
        self.audit_service.log_event(event_type='audit_bundle_exported', object_type='audit', object_id='bundle', summary='audit bundle exported', payload={'path': path})
        QMessageBox.information(self, '監査パック出力', '監査パックを出力しました。')


    def _build_migration_report(self) -> str:
        migrations_dir = self.ledger_service.db.path.parent / 'migrations'
        backups = sorted(migrations_dir.glob('*.sqlite3.bak')) if migrations_dir.exists() else []
        last = self.ledger_service.db.last_migration or {}
        lines = [
            '[migration]',
            f'App Version	{APP_VERSION}',
            f'DB Schema Version	{self.ledger_service.db.schema_version()}',
            f'Last Migration	{last if last else "none"}',
            '',
            '[backup files]',
        ]
        if backups:
            for item in backups[-20:]:
                lines.append(f'{item.name}	{item.stat().st_size}')
        else:
            lines.append('none')
        return '\n'.join(lines)

    def _export_migration_report(self) -> None:
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        if not self._guard_admin_mode('migrationレポート出力'):
            return
        path, _ = QFileDialog.getSaveFileName(self, 'migrationレポート', 'migration_report.txt', 'Text Files (*.txt)')
        if not path:
            return
        Path(path).write_text(self._build_migration_report(), encoding='utf-8')
        self.store.add_log(f'[MIGRATION] report exported {path}')
        self.audit_service.log_event(event_type='migration_report_exported', object_type='migration', object_id='report', summary='migration report exported', payload={'path': path})
        QMessageBox.information(self, 'migrationレポート', 'migrationレポートを出力しました。')

    @staticmethod
    def _incident_freshness(iso_text: str) -> str:
        try:
            dt = datetime.fromisoformat(str(iso_text))
            age_min = max(0, int((datetime.now() - dt).total_seconds() // 60))
        except Exception:
            return '不明'
        if age_min < 30:
            return '最新'
        if age_min < 120:
            return '注意'
        return '陳旧'

    def _pending_ack_count(self) -> int:
        return sum(1 for item in self.store.state.sent_messages if str(getattr(item, 'ack_state', '') or '') == '未確認')

    def _attention_incident_count(self) -> int:
        count = 0
        incidents = self.ledger_service.list_incidents(limit=1000)
        for item in incidents:
            reasons = []
            freshness = self._incident_freshness(item.updated_at)
            if freshness in ('注意', '陳旧'):
                reasons.append(freshness)
            dups = self.ledger_service.list_duplicate_reports_for_incident(item.incident_id, limit=100)
            if any(not str(row.get('decision', '') or '').strip() for row in dups):
                reasons.append('duplicate未処理')
            if str(item.current_status or '').upper() == 'HLD':
                reasons.append('保留中')
            if reasons:
                count += 1
        return count

    def _duplicate_pending_count(self) -> int:
        return sum(1 for item in self.ledger_service.list_duplicate_reports(limit=500) if not str(item.get('decision', '') or '').strip())

    def _build_diagnostics_report(self) -> str:
        uptime_sec = max(0, int(time.monotonic() - self._session_started_at))
        db_health = self.db_maintenance_service.health_check()
        conn = self.store.state.connection
        lines = [
            '[運用統計]',
            f'Uptime Seconds	{uptime_sec}',
            f'Connection	{conn.kind or "-"} / {conn.target or "-"}',
            f'RX Packets	{self._session_stats.get("rx_packets", 0)}',
            f'Duplicate Detects	{self._session_stats.get("duplicates", 0)}',
            f'Alert Count	{self._session_stats.get("alerts", 0)}',
            f'Training Alert Count	{self._session_stats.get("training_alerts", 0)}',
            f'Reconnect Attempts	{self._session_stats.get("reconnect_attempts", 0)}',
            f'Pending ACK	{self._pending_ack_count()}',
            f'Attention Incidents	{self._attention_incident_count()}',
            f'Duplicate Pending	{self._duplicate_pending_count()}',
            '',
            '[DB]',
            f'Integrity	{"OK" if db_health.get("integrity_ok") else "NG"}',
            f'File Size	{db_health.get("file_size", 0)}',
            f'Incidents	{db_health.get("incidents", 0)}',
            f'Messages	{db_health.get("messages", 0)}',
            f'Audit Events	{db_health.get("audit_events", 0)}',
            f'Exports	{db_health.get("exports", 0)}',
            f'Duplicates	{db_health.get("duplicates", 0)}',
            f'RFL Records	{db_health.get("rfl_records", 0)}',
        ]
        return '\n'.join(lines)

    def _export_diagnostics_report(self) -> None:
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, '運用統計レポート', 'ops_diagnostics.txt', 'Text Files (*.txt)')
        if not path:
            return
        Path(path).write_text(self._build_diagnostics_report(), encoding='utf-8')
        self.store.add_log(f'[OPS] diagnostics exported {path}')
        self.audit_service.log_event(event_type='diagnostics_report_exported', object_type='ops', object_id='diagnostics', summary='operations diagnostics exported', payload={'path': path})
        QMessageBox.information(self, '運用統計レポート', '運用統計レポートを出力しました。')

    def _run_self_check(self) -> str:
        offline_svc = OfflineReadinessService(
            db_path=self.ledger_service.db.path,
            settings_path=self.settings_service.path,
            seed_dir=Path(__file__).resolve().parents[2] / 'seeds',
        )
        svc = SelfCheckService(
            audit_service=self.audit_service,
            offline_service=offline_svc,
            db_maintenance_service=self.db_maintenance_service,
            rfl_service=self.rfl_service,
            operator_id_getter=self._current_actor,
            alert_state_getter=self.settings_tab.get_alert_state,
            ui_preferences_getter=self.settings_tab.get_ui_preferences,
            pending_ack_getter=self._pending_ack_count,
            attention_incidents_getter=self._attention_incident_count,
            duplicate_pending_getter=self._duplicate_pending_count,
            reconnect_attempts_getter=lambda: int(self._session_stats.get("reconnect_attempts", 0)),
        )
        result = svc.run()
        self.audit_service.log_event(event_type='self_check_executed', object_type='system', object_id='self-check', summary='self check executed', payload=result)
        return SelfCheckService.format_report(result)

    def _backup_device_state(self) -> None:
        if not self._guard_admin_mode('端末バックアップ'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, '端末バックアップ', 'meshtastic_device_backup.zip', 'ZIP Files (*.zip)')
        if not path:
            return
        result = self.service.export_device_backup(Path(path))
        self.store.add_log(f'[DEVICE] backup exported {path}')
        self.audit_service.log_event(event_type='device_backup_exported', object_type='device', object_id=self._device_ref(), summary='device backup exported', payload=result)
        QMessageBox.information(self, '端末バックアップ', '端末スナップショットを出力しました。\n読取可能な設定・ノード情報・内部情報を退避しています。')

    def _restore_device_state(self) -> None:
        if not self._guard_admin_mode('端末復元'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, '端末復元', '', 'ZIP Files (*.zip)')
        if not path:
            return
        reply = QMessageBox.question(self, '端末復元', '端末バックアップから、書き戻し可能な設定を端末へ復元します。現在の端末設定は上書きされます。続行しますか？', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        result = self.service.restore_device_backup(Path(path))
        self.store.add_log(f'[DEVICE] backup restored {path}')
        self.audit_service.log_event(event_type='device_backup_restored', object_type='device', object_id=self._device_ref(), summary='device backup restored', payload=result)
        after = self._read_device_settings()
        if after is not None:
            self.settings_tab.load_device_state(after, status_text='端末バックアップから復元した設定をUIへ反映しました。')
        QMessageBox.information(self, '端末復元', '端末バックアップから復元しました。\n設定・所有者名など、書き戻し可能な項目を反映しています。')

    def _backup_application_state(self) -> None:
        if not self._guard_admin_mode('台帳バックアップ'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        backup = BackupService(db_path=self.ledger_service.db.path, settings_path=self.settings_service.path)
        path, _ = QFileDialog.getSaveFileName(self, '台帳バックアップ', 'meshtastic_ledger_backup.zip', 'ZIP Files (*.zip)')
        if not path:
            return
        backup.create_backup(Path(path))
        self.store.add_log(f'[BACKUP] created {path}')
        self.audit_service.log_event(event_type='backup_created', object_type='backup', object_id='app', summary='application backup created', payload={'path': path})
        QMessageBox.information(self, 'バックアップ完了', f'バックアップを作成しました。\n{path}')

    def _restore_application_state(self) -> None:
        if not self._guard_admin_mode('台帳復元'):
            return
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, '台帳復元', '', 'ZIP Files (*.zip)')
        if not path:
            return
        reply = QMessageBox.question(self, '台帳復元', '台帳と設定を復元します。現在の状態は上書きされます。続行しますか？', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        backup = BackupService(db_path=self.ledger_service.db.path, settings_path=self.settings_service.path)
        result = backup.restore_backup(Path(path))
        self.store.add_log(f'[BACKUP] restored {path}')
        self.audit_service.log_event(event_type='backup_restored', object_type='backup', object_id='app', summary='application backup restored', payload={'path': path, **result})
        QMessageBox.information(self, '復元完了', '復元しました。アプリを再起動して状態を反映してください。')

    def _prune_history(self, days: int) -> None:
        if not self._guard_admin_mode('監査整理'):
            return
        result = self.audit_service.prune_old_records(days=days)
        self.audit_service.log_event(event_type='history_pruned', object_type='audit', object_id='retention', summary='old audit/export/duplicate records pruned', payload={'days': days, **result})
        QMessageBox.information(self, '整理完了', '監査整理を実行しました。\n' + f"削除: audit={result['events_removed']} export={result['exports_removed']} duplicate={result['duplicates_removed']}")

    def _bind_service_signals(self) -> None:
        self.service.signals.connection_changed.connect(self._on_connection_changed)
        self.service.signals.packet_received.connect(self._on_packet_received)
        self.service.signals.ack_received.connect(self._on_ack_received)
        self.service.signals.node_updated.connect(self._on_node_updated)
        self.service.signals.nodes_loaded.connect(self._on_nodes_loaded)
        self.service.signals.log_line.connect(self._handle_runtime_log_line)
        self.service.signals.error.connect(self.store.set_error)

    def _bind_store_signals(self) -> None:
        self.store.connection_changed.connect(self._refresh_status_bar)
        self.store.error_changed.connect(self._show_error)

    def _bind_mqtt_signals(self) -> None:
        self.mqtt_service.signals.log_line.connect(self._handle_runtime_log_line)
        self.mqtt_service.signals.error.connect(self.store.set_error)
        self.mqtt_service.signals.packet_received.connect(self._on_packet_received)
        self.mqtt_service.signals.ack_received.connect(self._on_ack_received)
        self.mqtt_service.signals.connection_changed.connect(self._on_mqtt_connection_changed)

    def _on_mqtt_connection_changed(self, connected: bool, status: str) -> None:
        self.store.add_log(f'[MQTT STATUS] {status}')

    def _bootstrap_seed_state(self) -> None:
        if not self.store.state.nodes:
            nodes = self.seed_bootstrap_service.load_node_summaries()
            if nodes:
                self.store.set_nodes(nodes)
                self.store.add_log(f'[SEED] nodes bootstrapped {len(nodes)}')
        if not self.store.state.packets:
            packets = self.seed_bootstrap_service.load_packet_summaries()
            for packet in reversed(packets):
                self.store.add_packet(packet)
            if packets:
                self.store.add_log(f'[SEED] messages bootstrapped {len(packets)}')
        result = self.seed_bootstrap_service.bootstrap_ledger(self.ledger_service)
        if result.get('incidents') or result.get('messages'):
            self.store.add_log(f'[SEED] ledger bootstrapped incidents={result.get("incidents", 0)} messages={result.get("messages", 0)}')

    def _restore_ui_state(self) -> None:
        ui = self.settings.get('ui', {})
        window = ui.get('window', {})
        if window.get('width') and window.get('height'):
            self.resize(int(window['width']), int(window['height']))
        else:
            self.resize(1200, 820)
        self.connect_tab.apply_ui_state(ui.get('connect_tab', {}))
        self.messages_tab.apply_ui_state(ui.get('messages_tab', {}))
        self.ledger_tab.apply_ui_state(ui.get('ledger_tab', {}))
        self.rfl_tab.apply_ui_state(ui.get('rfl_tab', {}))
        self.dictionary_tab.apply_ui_state(ui.get('dictionary_tab', {}))
        self.training_tab.apply_ui_state(ui.get('training_tab', {}))
        self.audit_tab.apply_ui_state(ui.get('audit_tab', {}))
        self.nodes_tab.apply_ui_state(ui.get('nodes_tab', {}))
        self.map_tab.apply_ui_state(ui.get('map_tab', {}))
        self.settings_tab.apply_config_state(self.settings.get('config', {}))
        self.settings_tab.apply_alert_state(ui.get('alerts', {}))
        self.settings_tab.apply_ui_preferences(ui.get('preferences', {}))
        self.settings_tab.set_last_transport(ui.get('preferences', {}).get('last_transport_type'), ui.get('preferences', {}).get('last_connected_node'))
        self.short_report_tab.apply_draft_state(ui.get('short_report_draft', {}))
        prefs = self.settings_tab.get_ui_preferences()
        self._apply_operator_mode(prefs.get('operator_mode', '管理'))
        self._apply_accessibility(prefs)
        self._apply_runtime_preferences(prefs)
        # redesign resets the default start page to Ledger
        self.tabs.setCurrentIndex(0)

    def _build_runtime_settings(self) -> dict:
        return {
            'ui': {
                'window': {'width': self.width(), 'height': self.height()},
                'current_tab': self.tabs.currentIndex(),
                'connect_tab': self.connect_tab.get_ui_state(),
                'messages_tab': self.messages_tab.get_ui_state(),
                'ledger_tab': self.ledger_tab.get_ui_state(),
                'rfl_tab': self.rfl_tab.get_ui_state(),
                'dictionary_tab': self.dictionary_tab.get_ui_state(),
                'training_tab': self.training_tab.get_ui_state(),
                'audit_tab': self.audit_tab.get_ui_state(),
                'nodes_tab': self.nodes_tab.get_ui_state(),
                'map_tab': self.map_tab.get_ui_state(),
                'alerts': self.settings_tab.get_alert_state(),
                'preferences': self.settings_tab.get_ui_preferences(),
                'short_report_draft': self.short_report_tab.get_draft_state(),
            },
            'config': self.settings_tab.get_config_state(),
        }

    def save_runtime_settings(self) -> None:
        runtime = self._build_runtime_settings()
        self.settings_service.save(runtime)
        config_state = runtime.get('config', {})
        self.audit_service.save_snapshot(snapshot_kind='intended', device_id=self._device_ref(), payload=config_state, note='ui-save')
        self.audit_service.log_event(event_type='config_intended_saved', object_type='config', object_id=self._device_ref(), summary='intended snapshot saved', payload={'sections': list(config_state.keys())})

    def closeEvent(self, event: QCloseEvent) -> None:
        try:
            self._watchdog_timer.stop()
            self.save_runtime_settings()
            self.mqtt_service.disconnect()
        finally:
            super().closeEvent(event)

    def _refresh_status_bar(self) -> None:
        conn = self.store.state.connection
        if conn.connected:
            self.status.showMessage(f'接続中: {conn.kind} / {conn.target}')
        else:
            self.status.showMessage(conn.status_text)

    def _handle_runtime_log_line(self, message: str) -> None:
        msg = str(message or '')
        if not ENABLE_VERBOSE_LOG:
            noisy_prefixes = ('[MQTT LOG]', '[NODE] update')
            if msg.startswith(noisy_prefixes):
                return
        self.store.add_log(msg)

    def _show_error(self, message: str) -> None:
        if not message:
            return
        if self._suppress_error_dialog:
            self.store.add_log(f'[WATCHDOG] background error: {message}')
            return
        QMessageBox.critical(self, 'エラー', message)


    def _on_connect_requested(self, state: dict) -> None:
        self._last_connection_state = dict(state or {})
        self._auto_reconnect_armed = True
        self._reconnect_index = 0
        self._next_reconnect_at = 0.0
        self.store.add_log('[WATCHDOG] reconnect armed')

    def _on_manual_disconnect(self) -> None:
        self._auto_reconnect_armed = False
        self._next_reconnect_at = 0.0
        self._reconnect_index = 0
        self.store.add_log('[WATCHDOG] reconnect disarmed by user')

    def _schedule_reconnect(self) -> None:
        if not self._auto_reconnect_armed:
            return
        delay = self._reconnect_backoff[min(self._reconnect_index, len(self._reconnect_backoff) - 1)]
        self._reconnect_index += 1
        self._next_reconnect_at = time.monotonic() + delay
        self.store.add_log(f'[WATCHDOG] reconnect scheduled in {int(delay)}s')

    def _attempt_reconnect(self) -> None:
        if not self._auto_reconnect_armed or not self._last_connection_state:
            return
        self._next_reconnect_at = 0.0
        self._suppress_error_dialog = True
        self._session_stats['reconnect_attempts'] += 1
        self.store.add_log('[WATCHDOG] reconnect attempt')
        try:
            self.connect_tab.connect_using_state(self._last_connection_state, background=True)
        finally:
            QTimer.singleShot(1500, self._clear_error_suppression)

    def _clear_error_suppression(self) -> None:
        self._suppress_error_dialog = False

    def _watchdog_tick(self) -> None:
        now = time.monotonic()
        conn = self.store.state.connection
        if conn.connected:
            if now - self._last_heartbeat_at >= self._heartbeat_interval:
                sender = getattr(self.service, 'send_heartbeat', None)
                if callable(sender):
                    sender()
                self._last_heartbeat_at = now
            return
        if self._auto_reconnect_armed and self._next_reconnect_at and now >= self._next_reconnect_at:
            self._attempt_reconnect()

    def _set_dm_destination(self, destination_id: str, label: str) -> None:
        self.messages_tab.set_direct_destination(destination_id, label)
        self.tabs.setCurrentWidget(self.messages_tab)
        self.store.add_log(f'[UI] dm target set: {label} ({destination_id})')

    def _read_device_settings(self) -> dict | None:
        reader = getattr(self.service, 'read_device_settings', None)
        if not callable(reader):
            self.store.set_error('この接続方式では端末設定読込を利用できません。')
            return None
        state = reader()
        if state:
            self.store.add_log('[CFG] device settings loaded into UI')
            self.audit_service.save_snapshot(snapshot_kind='actual', device_id=self._device_ref(), payload=state, note='device-read')
            self.audit_service.save_snapshot(snapshot_kind='standard', device_id=self._device_ref(), payload=self.audit_service.standard_profile(), note='protocol-standard')
            self.audit_service.upsert_device(device_id=self._device_ref(), transport_kind=self.store.state.connection.kind or '', target=self.store.state.connection.target or '', status='read-ok', snapshot=state, mark_verified=False)
            self.audit_service.log_event(event_type='config_read', object_type='config', object_id=self._device_ref(), summary='device config read', payload={'sections': list(state.keys())})
            self._refresh_map_home_position()
        return state

    def _run_startup_checks(self) -> None:
        svc = StartupCheckService(
            audit_service=self.audit_service,
            actor_getter=self._current_actor,
            alert_state_getter=self.settings_tab.get_alert_state,
        )
        result = svc.run()
        if result.get('warnings'):
            self.alert_banner.setStyleSheet('padding:10px 16px; font-weight:700; background:#fef3c7; color:#92400e;')
            self.alert_banner.setText('起動時確認: ' + ' / '.join(result['warnings']))
            self.alert_banner.setVisible(True)
            self.store.add_log('[STARTUP] ' + ' / '.join(result['warnings']))
            self.audit_service.log_event(event_type='startup_check_warning', object_type='system', object_id='startup', summary='startup check warnings', payload=result)

    def _refresh_map_home_position(self) -> None:
        getter = getattr(self.service, 'get_local_map_position', None)
        if callable(getter):
            pos = getter()
            if pos:
                self.map_tab.set_home_position(pos.get('latitude'), pos.get('longitude'), str(pos.get('label', 'Local device')))

    def _device_set_owner(self, long_name: str, short_name: str) -> None:
        self.service.set_owner(long_name=long_name, short_name=short_name)
        self.store.add_log(f'[CFG] owner applied long={long_name} short={short_name}')
        self.audit_service.log_event(event_type='device_owner_updated', object_type='device', object_id=self._device_ref(), summary='device owner updated', payload={'long_name': long_name, 'short_name': short_name})

    def _device_set_url(self, url: str, add_only: bool) -> None:
        self.service.set_url(url, add_only=add_only)
        self.store.add_log(f'[CFG] url applied add_only={add_only}')
        self.audit_service.log_event(event_type='device_url_updated', object_type='device', object_id=self._device_ref(), summary='device URL updated', payload={'url': url, 'add_only': add_only})

    def _send_waypoint(self, *, name: str, description: str, latitude: float, longitude: float, channel_index: int, destination_id: str) -> bool:
        from datetime import datetime, timedelta
        expire_unix = int((datetime.now() + timedelta(hours=12)).timestamp())
        ok = self.service.send_waypoint(name=name, description=description, expire_unix=expire_unix, latitude=latitude, longitude=longitude, channel_index=channel_index, destination_id=destination_id)
        self.store.add_log(f'[WAYPOINT] name={name} to={destination_id} ch={channel_index} ok={ok}')
        self.audit_service.log_event(event_type='waypoint_sent', object_type='message', object_id=name, summary='waypoint sent', payload={'destination_id': destination_id, 'channel': channel_index, 'latitude': latitude, 'longitude': longitude, 'ok': ok})
        return bool(ok)

    def _attach_incident_to_short_report(self, incident_id: str) -> None:
        self.short_report_tab.select_incident(incident_id)
        try:
            self.tabs.setCurrentWidget(self.short_report_tab)
        except Exception:
            pass
        self.store.add_log(f'[MAP] attached incident to short report {incident_id}')

    def _device_write_config(self, config_name: str) -> None:
        self.service.write_config(config_name)
        self.store.add_log(f'[CFG] writeConfig executed target={config_name}')
        self.audit_service.log_event(event_type='device_write_config', object_type='device', object_id=self._device_ref(), summary='device writeConfig executed', payload={'config_name': config_name})

    def _apply_device_settings(self, state: dict) -> dict | None:
        applier = getattr(self.service, 'apply_device_settings', None)
        if not callable(applier):
            self.store.set_error('この接続方式では端末設定適用を利用できません。')
            return None
        result = applier(state)
        if result:
            self.store.add_log('[CFG] device settings applied and verified')
            self.audit_service.save_snapshot(snapshot_kind='actual', device_id=self._device_ref(), payload=result, note='device-apply-verify')
            self.audit_service.save_snapshot(snapshot_kind='standard', device_id=self._device_ref(), payload=self.audit_service.standard_profile(), note='protocol-standard')
            self.audit_service.upsert_device(device_id=self._device_ref(), transport_kind=self.store.state.connection.kind or '', target=self.store.state.connection.target or '', status='verified', snapshot=result, mark_verified=True)
            self.audit_service.log_event(event_type='config_verify', object_type='config', object_id=self._device_ref(), summary='device config applied and verified', payload={'sections': list(result.keys())})
            self._refresh_map_home_position()
        return result

    def _auto_load_device_settings(self) -> None:
        state = self._read_device_settings()
        if not state:
            return
        self.settings_tab.load_device_state(state, status_text='接続直後に端末設定を自動読込しました。')
        self.save_runtime_settings()

    def _on_connection_changed(self, payload: dict) -> None:
        connected = bool(payload.get('connected', False))
        self.store.set_connection(ConnectionState(
            connected=connected,
            kind=payload.get('kind'),
            target=payload.get('target'),
            status_text=payload.get('status_text', 'disconnected'),
        ))
        self.audit_service.upsert_device(device_id=self._device_ref(), transport_kind=str(payload.get('kind') or ''), target=str(payload.get('target') or ''), status=payload.get('status_text', ''), snapshot={})
        if connected:
            self._auto_reconnect_armed = True
            self._reconnect_index = 0
            self._next_reconnect_at = 0.0
            self._last_heartbeat_at = time.monotonic()
            self._last_connection_state = self.connect_tab.get_ui_state()
            self.store.add_log('[WATCHDOG] connected, watchdog healthy')
            QTimer.singleShot(600, self._auto_load_device_settings)
        elif self._auto_reconnect_armed:
            self._schedule_reconnect()

    def _on_packet_received(self, payload: dict) -> None:
        text = str(payload.get('text', ''))
        self._session_stats['rx_packets'] += 1
        parsed = parse_short_report(text)
        parse_state = '短報' if parsed else '一般'
        self.store.add_packet(PacketSummary(
            rx_time=str(payload.get('rx_time', '')),
            from_id=str(payload.get('from_id', '')),
            to_id=str(payload.get('to_id', '')),
            channel=int(payload.get('channel', 0)),
            text=text,
            parse_state=parse_state,
            raw=payload.get('raw', {}) or {},
        ))
        if text.startswith('[[SOS]]'):
            self._session_stats['alerts'] += 1
            self._show_alert_banner('SOS', text, training=False)
            if self.morse_alert_service.play_tag('SOS', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='message', object_id='SOS', summary='alert sound triggered for SOS', payload={'text': text, 'repeat': 2})
        elif text.startswith('[[EMG]]'):
            self._session_stats['alerts'] += 1
            self._show_alert_banner('EMG', text, training=False)
            if self.morse_alert_service.play_tag('EMG', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='message', object_id='EMG', summary='alert sound triggered for EMG', payload={'text': text, 'repeat': 2})
        elif text.startswith('[[ALR]]'):
            self._session_stats['alerts'] += 1
            self._show_alert_banner('ALR', text, training=False)
            if self.morse_alert_service.play_tag('ALR', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='message', object_id='ALR', summary='alert sound triggered for ALR', payload={'text': text, 'repeat': 2})
        self._update_message_ack_state(payload, parsed)
        node = self.store.state.nodes.get(str(payload.get('from_id', '') or ''))
        latitude = getattr(node, 'latitude', None) if node is not None else None
        longitude = getattr(node, 'longitude', None) if node is not None else None
        position_policy = 'exact' if latitude is not None and longitude is not None else 'unknown'
        self.ledger_service.record_incoming_text(payload, latitude=latitude, longitude=longitude, position_policy=position_policy)



    def _on_ack_received(self, payload: dict) -> None:
        destination_id = str(payload.get('destination_id', '') or '')
        channel = int(payload.get('channel', 0) or 0)
        ack_state = str(payload.get('ack_state', '送信受理') or '送信受理')
        if destination_id and self.store.mark_sent_delivery(destination_id=destination_id, channel=channel, state=ack_state):
            self.store.add_log(f'[ACK] delivery state={ack_state} to={destination_id} ch={channel}')

    def _update_message_ack_state(self, payload: dict, parsed: dict | None) -> None:
        from_id = str(payload.get('from_id', '') or '')
        channel = int(payload.get('channel', 0) or 0)
        if parsed:
            ack_code = ''
            if str(parsed.get('status', '')) in {'ACK', 'QSL'}:
                ack_code = str(parsed.get('status', ''))
            elif str(parsed.get('action', '')) in {'ACK', 'QSL'}:
                ack_code = str(parsed.get('action', ''))
            if ack_code and str(parsed.get('incident_id', '')):
                if self.store.mark_sent_ack(incident_id=str(parsed.get('incident_id', '')), ack_state=ack_code, from_id=from_id, channel=channel):
                    self.store.add_log(f'[ACK] incident={parsed.get("incident_id", "")} state={ack_code} from={from_id}')
                    return
        if from_id:
            if self.store.mark_sent_response(destination_id=from_id, channel=channel, state='応答あり'):
                self.store.add_log(f'[ACK] response from={from_id} ch={channel}')

    def _on_duplicate_detected(self, payload: dict) -> None:
        self._session_stats['duplicates'] += 1
        duplicate_id = int(payload.get('duplicate_id', 0) or 0)
        incident_id = str(payload.get('incident_id', '') or '')
        proposed = str(payload.get('proposed_canonical_id', '') or '')
        source_node = str(payload.get('source_node', '') or '')
        msg = ('重複IDを検出しました。\n\n'
               f'受信ID: {incident_id}\n'
               f'SEQ: {payload.get("seq", "")}\n'
               f'発信元ノード: {source_node}\n'
               f'提案canonical: {proposed}\n\n'
               'ID変更を送信しますか？')
        reply = QMessageBox.question(self, '重複ID検出', msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            notice = self.ledger_service.build_duplicate_notice(incident_id, proposed)
            try:
                self.ledger_service.save_short_report(raw_text=notice, channel=0, destination=str(source_node or '^all'), source_mode='system', node='local', direction='outbound')
                self.service.send_text(text=notice, channel_index=0, destination_id=str(source_node or '^all'))
                self.ledger_service.resolve_duplicate_notice(duplicate_id, decision='sent', notice_sent=True, notice_text=notice)
                self.store.add_log(f'[DUP] notice sent incident={incident_id} proposed={proposed} to={source_node}')
            except Exception as exc:
                self.ledger_service.resolve_duplicate_notice(duplicate_id, decision=f'send-failed:{exc}', notice_sent=False, notice_text=notice)
                QMessageBox.critical(self, '重複通知送信失敗', str(exc))
        else:
            self.ledger_service.resolve_duplicate_notice(duplicate_id, decision='declined', notice_sent=False, notice_text='')
            self.store.add_log(f'[DUP] notice declined incident={incident_id} proposed={proposed}')


    def _on_training_event_injected(self, event: dict) -> None:
        raw = str(event.get('raw_text', '') or '')
        if raw.startswith('[[SOS]]'):
            self._session_stats['training_alerts'] += 1
            self._show_alert_banner('SOS', raw, training=True)
            if self.morse_alert_service.play_tag('SOS', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='training', object_id='SOS', summary='alert sound triggered for training SOS', payload={'raw_text': raw, 'repeat': 2})
        elif raw.startswith('[[EMG]]'):
            self._session_stats['training_alerts'] += 1
            self._show_alert_banner('EMG', raw, training=True)
            if self.morse_alert_service.play_tag('EMG', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='training', object_id='EMG', summary='alert sound triggered for training EMG', payload={'raw_text': raw, 'repeat': 2})
        elif raw.startswith('[[ALR]]'):
            self._session_stats['training_alerts'] += 1
            self._show_alert_banner('ALR', raw, training=True)
            if self.morse_alert_service.play_tag('ALR', repeat=2):
                self.audit_service.log_event(event_type='alert_sound_triggered', object_type='training', object_id='ALR', summary='alert sound triggered for training ALR', payload={'raw_text': raw, 'repeat': 2})

    def _to_node_summary(self, item: dict) -> NodeSummary:
        return NodeSummary(
            node_id=str(item.get('node_id', 'unknown')),
            short_name=str(item.get('short_name', '')),
            long_name=str(item.get('long_name', '')),
            last_heard=str(item.get('last_heard', '')),
            battery_level=str(item.get('battery_level', '')),
            rssi=str(item.get('rssi', '')),
            snr=str(item.get('snr', '')),
            latitude=item.get('latitude'),
            longitude=item.get('longitude'),
            altitude=item.get('altitude'),
            raw=item.get('raw', {}) or {},
        )

    def _on_node_updated(self, payload: dict) -> None:
        self.store.upsert_node(self._to_node_summary(payload))

    def _on_nodes_loaded(self, payload: list) -> None:
        self.store.set_nodes([self._to_node_summary(item) for item in payload])
        self._refresh_map_home_position()
