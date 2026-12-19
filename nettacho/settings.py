"""
Loading/saving the settings as a single JSON file at
``%APPDATA%\\NetTacho\\settings.json``.

``DEFAULT_SETTINGS`` is the schema: values from the file are merged over it key
by key, so older settings files keep working when new keys are added.
"""

import copy
import json
import os

from nettacho.paths import data_path

FILE_NAME = "settings.json"

DEFAULT_SETTINGS = {
    # Deliberately no preset speed test address: the speed test downloads data
    # from someone else's server - that should only happen once the user has
    # entered an address themselves.
    "speedtest_urls": [],
    "speedtest_on_start": False,
    "speedtest_interval_minutes": 0,
    # None = pick the adapter automatically (see network.pick_adapter_automatically)
    "adapter_name": None,
    # "fixed" (always fixed_color) or "speedtest" (color by last speed test result)
    "color_mode": "fixed",
    # A key of tray_icon.FIXED_COLORS
    "fixed_color": "green",
    "threshold_green_mbps": 15,
    "threshold_orange_mbps": 8,
    "overlay_x": None,
    "overlay_y": None,
    "overlay_visible": True,
    "overlay_opacity_percent": 85,
    "overlay_font_size": 8,
    # Highest link speed ever seen per adapter (Mbit/s), e.g. {"Ethernet": 1000}
    # - the basis for the "slower connection" warning.
    "max_link_speeds": {},
    # UI language: "en" (default) or "de", see i18n.LANGUAGES
    "language": "en",
    # One-time welcome hint on the very first start
    "welcome_shown": False,
}

# ---------------------------------------------------------------------------
# Migration from version 1.0.0, which stored German keys in einstellungen.json
# ---------------------------------------------------------------------------

LEGACY_FILE_NAME = "einstellungen.json"

LEGACY_KEYS = {
    "urls": "speedtest_urls",
    "autotest_aktiv": "speedtest_on_start",
    "autotest_intervall_minuten": "speedtest_interval_minutes",
    "adapter_name": "adapter_name",
    "farbmodus": "color_mode",
    "feste_farbe": "fixed_color",
    "schwelle_gruen_mbps": "threshold_green_mbps",
    "schwelle_orange_mbps": "threshold_orange_mbps",
    "overlay_x": "overlay_x",
    "overlay_y": "overlay_y",
    "overlay_sichtbar": "overlay_visible",
    "overlay_deckkraft_prozent": "overlay_opacity_percent",
    "overlay_schriftgroesse": "overlay_font_size",
    "link_hoechstwerte": "max_link_speeds",
    "sprache": "language",
    "willkommen_gezeigt": "welcome_shown",
}

LEGACY_VALUES = {
    "color_mode": {"fest": "fixed", "speedtest": "speedtest"},
    "fixed_color": {"weiss": "white", "gruen": "green", "orange": "orange", "rot": "red"},
}


def _convert_legacy(old):
    new = {}
    for old_key, value in old.items():
        key = LEGACY_KEYS.get(old_key)
        if key is None:
            continue
        if key in LEGACY_VALUES:
            value = LEGACY_VALUES[key].get(value, value)
        new[key] = value
    return new


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _read_saved():
    saved = _read_json(data_path(FILE_NAME))
    if saved is not None:
        return saved
    legacy = _read_json(data_path(LEGACY_FILE_NAME))
    if legacy is None:
        return {}
    # The old file is left in place (harmless, and lets a downgrade keep working).
    migrated = _convert_legacy(legacy)
    save_settings({**copy.deepcopy(DEFAULT_SETTINGS), **migrated})
    return migrated


def load_settings():
    settings = copy.deepcopy(DEFAULT_SETTINGS)
    saved = _read_saved()
    for key in settings:
        if key in saved:
            settings[key] = saved[key]
    return settings


def save_settings(settings):
    path = data_path(FILE_NAME)
    # Write to a temporary file first, so a crash mid-write can't leave a
    # half-written (unreadable) settings file behind.
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2, ensure_ascii=False)
    os.replace(temp_path, path)
