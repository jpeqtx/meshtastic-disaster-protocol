from __future__ import annotations

APP_FLAVOR = 'ops'
DEFAULT_DICTIONARY_SET = 'default'
ENABLE_TRAINING_MODE = True
ENABLE_MOCK_TRANSPORT = True
ENABLE_VERBOSE_LOG = False


def export_build_flags() -> dict[str, object]:
    return {
        'app_flavor': APP_FLAVOR,
        'default_dictionary_set': DEFAULT_DICTIONARY_SET,
        'enable_training_mode': ENABLE_TRAINING_MODE,
        'enable_mock_transport': ENABLE_MOCK_TRANSPORT,
        'enable_verbose_log': ENABLE_VERBOSE_LOG,
    }
