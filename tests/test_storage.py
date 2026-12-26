from argus_assistant.storage import get_setting, set_setting

def test_settings_persist(tmp_path):
    path = tmp_path / 'nested' / 'settings.db'
    assert get_setting(path, 'theme', 'dark') == 'dark'
    set_setting(path, 'theme', 'light')
    assert get_setting(path, 'theme') == 'light'
    set_setting(path, 'theme', 'dark')
    assert get_setting(path, 'theme') == 'dark'

def test_keys_are_parameterized(tmp_path):
    path = tmp_path / 'settings.db'
    key = "'; DROP TABLE settings; --"
    set_setting(path, key, 'value')
    assert get_setting(path, key) == 'value'
