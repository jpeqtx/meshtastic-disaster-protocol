from app.build_flags import DEFAULT_DICTIONARY_SET, ENABLE_VERBOSE_LOG


def test_default_dictionary_set_defined():
    assert isinstance(DEFAULT_DICTIONARY_SET, str)
    assert DEFAULT_DICTIONARY_SET


def test_verbose_flag_is_bool():
    assert isinstance(ENABLE_VERBOSE_LOG, bool)
