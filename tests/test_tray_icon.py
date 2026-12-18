import pytest

from nettacho.tray_icon import (
    COLOR_FAST,
    COLOR_MEDIUM,
    COLOR_SLOW,
    COLOR_UNKNOWN,
    classify_color,
    format_rate,
)


@pytest.mark.parametrize(
    ("rate", "text"),
    [
        (0.0, "0"),
        (0.04, "0"),
        (0.3, ".3"),
        (0.94, ".9"),
        (0.96, "1"),
        (12.4, "12"),
        (99.4, "99"),
        (100, "99+"),
    ],
)
def test_format_rate(rate, text):
    assert format_rate(rate) == text


@pytest.mark.parametrize(
    ("result", "color"),
    [
        (None, COLOR_UNKNOWN),
        (20, COLOR_FAST),
        (15, COLOR_MEDIUM),
        (8, COLOR_MEDIUM),
        (7.9, COLOR_SLOW),
    ],
)
def test_classify_color(result, color):
    assert classify_color(result, threshold_green=15, threshold_orange=8) == color
