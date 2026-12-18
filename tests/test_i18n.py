import string

import pytest

from nettacho import i18n
from nettacho.i18n import t


def _placeholders(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


@pytest.mark.parametrize("key", sorted(i18n.TEXTS))
def test_every_text_exists_in_every_language(key):
    entry = i18n.TEXTS[key]
    if key == "menu.language":
        # Deliberately the same in all languages ("Language / Sprache")
        assert i18n.DEFAULT_LANGUAGE in entry
        return
    assert set(entry) == set(i18n.LANGUAGES)


@pytest.mark.parametrize("key", sorted(i18n.TEXTS))
def test_translations_use_the_same_placeholders(key):
    entry = i18n.TEXTS[key]
    expected = _placeholders(entry[i18n.DEFAULT_LANGUAGE])
    for language, text in entry.items():
        assert _placeholders(text) == expected, f"{key} [{language}]"


def test_switching_language():
    assert t("menu.quit") == "Quit"
    i18n.set_language("de")
    assert t("menu.quit") == "Beenden"
    assert t("tooltip.link", value=1000) == "Verbindung: 1000 Mbit/s"


def test_unknown_language_falls_back_to_english():
    i18n.set_language("xx")
    assert i18n.current_language() == "en"


def test_missing_translation_falls_back_to_english():
    i18n.set_language("de")
    assert t("menu.language") == "Language / Sprache"
