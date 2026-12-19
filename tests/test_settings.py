import json
import os

from nettacho import settings
from nettacho.settings import DEFAULT_SETTINGS, load_settings, save_settings


def _settings_dir():
    return os.path.join(os.environ["APPDATA"], "NetTacho")


def _write(file_name, data):
    os.makedirs(_settings_dir(), exist_ok=True)
    with open(os.path.join(_settings_dir(), file_name), "w", encoding="utf-8") as file:
        json.dump(data, file)


def test_defaults_without_a_file():
    assert load_settings() == DEFAULT_SETTINGS


def test_save_and_load_roundtrip():
    data = load_settings()
    data["language"] = "de"
    data["max_link_speeds"]["Ethernet"] = 1000
    save_settings(data)
    assert load_settings() == data


def test_saved_values_are_merged_over_defaults():
    _write(settings.FILE_NAME, {"overlay_font_size": 12, "unknown_key": 1})
    loaded = load_settings()
    assert loaded["overlay_font_size"] == 12
    assert "unknown_key" not in loaded
    assert loaded["language"] == DEFAULT_SETTINGS["language"]


def test_changing_loaded_settings_does_not_change_defaults():
    loaded = load_settings()
    loaded["max_link_speeds"]["Ethernet"] = 1000
    loaded["speedtest_urls"].append("https://example.com")
    assert DEFAULT_SETTINGS["max_link_speeds"] == {}
    assert DEFAULT_SETTINGS["speedtest_urls"] == []


def test_corrupt_file_gives_defaults():
    os.makedirs(_settings_dir(), exist_ok=True)
    with open(os.path.join(_settings_dir(), settings.FILE_NAME), "w", encoding="utf-8") as file:
        file.write("{not json")
    assert load_settings() == DEFAULT_SETTINGS


def test_migrates_settings_of_version_1_0_0():
    _write(settings.LEGACY_FILE_NAME, {
        "urls": ["https://example.com/file.zip"],
        "farbmodus": "speedtest",
        "feste_farbe": "weiss",
        "overlay_sichtbar": False,
        "link_hoechstwerte": {"Ethernet": 1000},
        "sprache": "de",
        "willkommen_gezeigt": True,
    })
    loaded = load_settings()
    assert loaded["speedtest_urls"] == ["https://example.com/file.zip"]
    assert loaded["color_mode"] == "speedtest"
    assert loaded["fixed_color"] == "white"
    assert loaded["overlay_visible"] is False
    assert loaded["max_link_speeds"] == {"Ethernet": 1000}
    assert loaded["language"] == "de"
    assert loaded["welcome_shown"] is True
    # The migrated settings are written to the new file right away
    assert os.path.exists(os.path.join(_settings_dir(), settings.FILE_NAME))


def test_new_file_wins_over_legacy_file():
    _write(settings.LEGACY_FILE_NAME, {"sprache": "de"})
    _write(settings.FILE_NAME, {"language": "en"})
    assert load_settings()["language"] == "en"
