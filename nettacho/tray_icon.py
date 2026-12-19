"""
Draws the tray icon at runtime: the download rate (MB/s) is drawn large and
centered onto a pixmap every second.

Only the download value is in the icon: at the real 16 px icon size (100 %
Windows scaling) even that is tight; two values at once were unreadable in
tests from two-digit MB/s on. The upload value stays visible in the tooltip and
the display window. The download is formatted as narrow as possible (see
format_rate: below 1 just ".3", from 1 on whole numbers), so the digits stay as
large as possible with the uniform scaling.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPixmap

CANVAS_SIZE = 64

COLOR_UNKNOWN = QColor("dimgray")
COLOR_FAST = QColor("limegreen")
COLOR_MEDIUM = QColor("orange")
COLOR_SLOW = QColor("red")

DEFAULT_THRESHOLD_GREEN = 15
DEFAULT_THRESHOLD_ORANGE = 8

# Choices for the "always the same color" mode (setting "fixed_color"); the
# keys are stored in the settings file and double as i18n keys ("color.<key>").
FIXED_COLORS = {
    "white": QColor("white"),
    "green": COLOR_FAST,
    "orange": COLOR_MEDIUM,
    "red": COLOR_SLOW,
}


def format_rate(rate_mb):
    """Formats the value for the tray icon as narrow as possible, so the
    digits can be drawn large:

    - below 1 MB/s only the decimal without a leading zero (".3", ".9"),
      since the 0 before the point carries no information there;
    - from 1 MB/s on whole numbers ("1", "12"), decimals add little at
      higher values and only take up space;
    - from 100 MB/s on "99+".

    Almost all real values are only one or two characters wide this way; only
    "99+" (beyond ~800 Mbit/s) has three."""
    if rate_mb < 0.95:
        tenths = round(rate_mb * 10)
        # Avoid ".0": idle/very little shows simply "0".
        return f".{tenths}" if tenths else "0"
    whole = round(rate_mb)
    if whole > 99:
        return "99+"
    return str(whole)


def classify_color(
    last_speedtest_result,
    threshold_green=DEFAULT_THRESHOLD_GREEN,
    threshold_orange=DEFAULT_THRESHOLD_ORANGE,
):
    """Color based on the last speed test result (thresholds are set in the
    "Icon color" dialog); gray if there was no speed test yet."""
    if last_speedtest_result is None:
        return COLOR_UNKNOWN
    if last_speedtest_result > threshold_green:
        return COLOR_FAST
    if last_speedtest_result >= threshold_orange:
        return COLOR_MEDIUM
    return COLOR_SLOW


MARGIN = 0.06
# Reference for the uniform size: the widest value that NORMALLY occurs is two
# digits ("88"). ONE fixed scale is computed from it and used for every value -
# so "1", ".3" and "12" share the same digit height, instead of each number
# filling the icon on its own and the icon jumping from second to second. The
# rare 3-character case "99+" is scaled down individually in _draw_text, so the
# everyday scale doesn't have to be smaller than necessary.
_REFERENCE_TEXT = "88"


def _tray_font():
    # Segoe UI Black: bold, readable digits, and the proportional
    # (non-monospace) width lets multi-digit values scale higher than a
    # monospace font - tested against Consolas/Bahnschrift at 16 px.
    # The weight is set explicitly as well, in case the family is missing and
    # Qt falls back to regular "Segoe UI".
    font = QFont("Segoe UI Black")
    font.setWeight(QFont.Weight.Black)
    font.setPixelSize(CANVAS_SIZE)
    return font


def _uniform_scale(font):
    """Fixed scale + vertical digit center from the widest normally occurring
    value ("88"). Aligning on the digit center (instead of the center of each
    string) keeps the digits at the same height, even when ".3" carries a dot
    at the bottom."""
    available = CANVAS_SIZE * (1 - 2 * MARGIN)
    reference = QPainterPath()
    reference.addText(0, 0, font, _REFERENCE_TEXT)
    digit = QPainterPath()
    digit.addText(0, 0, font, "8")
    digit_box = digit.boundingRect()
    scale = min(available / reference.boundingRect().width(), available / digit_box.height())
    return scale, digit_box.center().y()


def _draw_text(painter, text, color):
    """Draws text with the uniform scale, horizontally centered and vertically
    aligned on the fixed digit center. A value wider than the reference (only
    "99+") is shrunk just enough to fit - all other values share exactly one
    size."""
    font = _tray_font()
    scale, digit_center_y = _uniform_scale(font)
    path = QPainterPath()
    path.addText(0, 0, font, text)
    box = path.boundingRect()
    if box.isEmpty():
        return
    available = CANVAS_SIZE * (1 - 2 * MARGIN)
    scale = min(scale, available / box.width())
    painter.translate(CANVAS_SIZE / 2, CANVAS_SIZE / 2)
    painter.scale(scale, scale)
    painter.translate(-box.center().x(), -digit_center_y)
    painter.fillPath(path, color)


def create_tray_icon(
    down_mb,
    last_speedtest_result,
    connected,
    threshold_green=DEFAULT_THRESHOLD_GREEN,
    threshold_orange=DEFAULT_THRESHOLD_ORANGE,
    fixed_color=None,
):
    """fixed_color (QColor or None): if set, this color is always drawn while
    there is traffic, instead of the speed test classification; gray for
    idle/disconnected applies in both modes."""
    pixmap = QPixmap(CANVAS_SIZE, CANVAS_SIZE)
    pixmap.fill(Qt.GlobalColor.transparent)

    if not connected:
        text = "--"
        color = COLOR_UNKNOWN
    else:
        text = format_rate(down_mb)
        if down_mb <= 0.01:
            color = COLOR_UNKNOWN
        elif fixed_color is not None:
            color = fixed_color
        else:
            color = classify_color(last_speedtest_result, threshold_green, threshold_orange)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    _draw_text(painter, text, color)
    painter.end()
    return QIcon(pixmap)
