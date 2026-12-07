import pytest
pytest.importorskip('PySide6')

from app.services.morse_alert_service import MorseAlertService
from app.ui.tabs.admin_tab import AdminTab


def test_alert_defaults_apply_enabled_state():
    svc = MorseAlertService()
    svc.apply_alert_settings({'master_enabled': True, 'sos_enabled': True, 'emg_enabled': True, 'alr_enabled': True})
    assert svc.is_enabled_for('SOS') is True
    assert svc.is_enabled_for('EMG') is True
    assert svc.is_enabled_for('ALR') is True


def test_admin_tab_state_roundtrip(qtbot):
    state = {'operator_id': 'OPS01', 'admin_pin_hash': 'abc'}
    saved = {}

    def getter():
        return state

    def saver(operator_id, admin_pin):
        saved['operator_id'] = operator_id
        saved['admin_pin'] = admin_pin
        state['operator_id'] = operator_id
        state['admin_pin_hash'] = 'set' if admin_pin else ''

    tab = AdminTab(state_getter=getter, save_callback=saver)
    qtbot.addWidget(tab)
    assert '設定済み' in tab.status_label.text()
    tab.operator_id.setText('NET01')
    tab.admin_pin.setText('1234')
    tab._save()
    assert saved == {'operator_id': 'NET01', 'admin_pin': '1234'}
