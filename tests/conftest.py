import pytest

from nettacho import i18n


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path, monkeypatch):
    """Every test gets its own %APPDATA% (so the real settings file is never
    touched) and starts with the default UI language."""
    monkeypatch.setenv("APPDATA", str(tmp_path))
    i18n.set_language(i18n.DEFAULT_LANGUAGE)
    yield
    i18n.set_language(i18n.DEFAULT_LANGUAGE)


@pytest.fixture(autouse=True)
def no_autostart_changes(monkeypatch):
    """autostart.set_enabled() writes the user's REAL registry Run key - tests
    must never call it."""
    from nettacho import autostart

    def refuse(*_args, **_kwargs):
        raise AssertionError("tests must not change the real autostart entry")

    monkeypatch.setattr(autostart, "set_enabled", refuse)
