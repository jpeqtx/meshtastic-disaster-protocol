from app.build_flags import export_build_flags


def test_export_build_flags_has_spec_keys():
    flags = export_build_flags()
    assert set(flags.keys()) == {
        'app_flavor',
        'default_dictionary_set',
        'enable_training_mode',
        'enable_mock_transport',
        'enable_verbose_log',
    }
