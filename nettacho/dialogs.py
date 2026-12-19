"""
The settings dialogs opened from the tray menu.

Each function shows a modal dialog, writes the chosen values into the given
settings dict and returns True if the user confirmed. Saving the settings and
reacting to the change is up to the caller (app.py).
"""

from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QRadioButton,
    QSlider,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)

from nettacho import i18n
from nettacho.i18n import t
from nettacho.network import list_adapters

# Order of the choices in the "Icon color" dialog (keys of tray_icon.FIXED_COLORS)
COLOR_KEYS = ["white", "green", "orange", "red"]


def _button_box(dialog, ok_button=QDialogButtonBox.StandardButton.Ok):
    """Standard button row (OK or Save + Cancel)."""
    buttons = QDialogButtonBox(ok_button | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


def _hint(text):
    """Gray, word-wrapped explanation text."""
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: gray;")
    return label


class _DecimalSpinBox(QDoubleSpinBox):
    """Number field that accepts both comma AND point as decimal separator:
    the numeric keypad of German keyboards always produces a comma, even when
    the program runs in English - otherwise "0,5" would be read as 5. Group
    separators are disabled in exchange (values up to 1000)."""

    def _normalize(self, text):
        separator = self.locale().decimalPoint()
        return text.replace(",", separator).replace(".", separator)

    def validate(self, text, position):
        return super().validate(self._normalize(text), position)

    def valueFromText(self, text):
        return super().valueFromText(self._normalize(text))


def choose_adapter(settings):
    """Network adapter dialog. Returns True if a different adapter was chosen."""
    dialog = QDialog()
    dialog.setWindowTitle(t("adapter.title"))
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel(t("adapter.question")))

    choice = QComboBox()
    # Data None = automatic choice (default)
    choice.addItem(t("adapter.automatic"), None)
    adapters = list_adapters()
    current = settings["adapter_name"]
    if current is not None and current not in adapters:
        # e.g. a saved adapter that doesn't exist right now
        adapters.insert(0, current)
    for name in adapters:
        choice.addItem(name, name)
    choice.setCurrentIndex(max(choice.findData(current), 0))
    layout.addWidget(choice)
    layout.addWidget(_hint(t("adapter.hint")))
    layout.addWidget(_button_box(dialog))

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    new_name = choice.currentData()
    if new_name == current:
        return False
    settings["adapter_name"] = new_name
    return True


def customize_overlay(settings, overlay):
    """Opacity/font size dialog with live preview on the overlay window.
    Cancelling restores the previous style."""
    old_opacity = settings["overlay_opacity_percent"]
    old_font_size = settings["overlay_font_size"]

    dialog = QDialog()
    dialog.setWindowTitle(t("window.title"))
    layout = QVBoxLayout(dialog)

    opacity_label = QLabel()
    layout.addWidget(opacity_label)
    opacity_slider = QSlider(Qt.Orientation.Horizontal)
    opacity_slider.setRange(30, 100)
    opacity_slider.setValue(old_opacity)
    layout.addWidget(opacity_slider)

    layout.addWidget(QLabel(t("window.font_size")))
    font_size_field = QSpinBox()
    font_size_field.setRange(7, 16)
    font_size_field.setSuffix(" pt")
    font_size_field.setValue(old_font_size)
    layout.addWidget(font_size_field)
    layout.addWidget(_hint(t("window.hint")))

    def preview():
        opacity_label.setText(t("window.opacity", value=opacity_slider.value()))
        overlay.set_style(opacity_slider.value(), font_size_field.value())

    opacity_slider.valueChanged.connect(preview)
    font_size_field.valueChanged.connect(preview)
    preview()
    layout.addWidget(_button_box(dialog))

    if dialog.exec() == QDialog.DialogCode.Accepted:
        settings["overlay_opacity_percent"] = opacity_slider.value()
        settings["overlay_font_size"] = font_size_field.value()
        return True
    overlay.set_style(old_opacity, old_font_size)
    return False


def _threshold_field():
    # Decimal numbers with an "adaptive" step: below 1 MB/s in steps of 0.1
    # (slow lines, e.g. 6 Mbit DSL = approx. 0.7 MB/s), above in whole or
    # larger steps.
    # The unit is deliberately NOT inside the field (setSuffix): clicking
    # behind the number would otherwise put the cursor into the protected
    # " MB/s" and backspace/typing would seem not to work.
    field = _DecimalSpinBox()
    field.setDecimals(1)
    field.setRange(0.1, 1000)
    field.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
    # Set a too small/large input to the nearest allowed value (e.g. green
    # typed below orange -> orange value) instead of jumping back
    field.setCorrectionMode(QAbstractSpinBox.CorrectionMode.CorrectToNearestValue)
    # Number format by program language, not by Windows setting (otherwise
    # the English UI would show "15,0")
    language = QLocale.Language.German if i18n.current_language() == "de" else QLocale.Language.English
    locale = QLocale(language)
    locale.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
    field.setLocale(locale)
    return field


def _with_unit(field):
    row = QHBoxLayout()
    row.addWidget(field)
    row.addWidget(QLabel("MB/s"))
    row.addStretch()
    return row


def edit_icon_color(settings):
    """Icon color dialog: fixed color, or color by speed test thresholds."""
    dialog = QDialog()
    dialog.setWindowTitle(t("color.title"))
    layout = QVBoxLayout(dialog)

    radio_fixed = QRadioButton(t("color.fixed"))
    layout.addWidget(radio_fixed)
    color_choice = QComboBox()
    for key in COLOR_KEYS:
        color_choice.addItem(t(f"color.{key}"), key)
    color_choice.setCurrentIndex(max(color_choice.findData(settings["fixed_color"]), 0))
    layout.addWidget(color_choice)

    radio_speedtest = QRadioButton(t("color.speedtest"))
    layout.addWidget(radio_speedtest)

    form = QFormLayout()
    green_field = _threshold_field()
    orange_field = _threshold_field()
    orange_field.setValue(settings["threshold_orange_mbps"])
    green_field.setValue(max(settings["threshold_green_mbps"], orange_field.value()))
    # Green must never drop below orange - the minimum follows along
    green_field.setMinimum(orange_field.value())
    orange_field.valueChanged.connect(green_field.setMinimum)
    form.addRow(t("color.green_above"), _with_unit(green_field))
    form.addRow(t("color.orange_from"), _with_unit(orange_field))
    form.addRow(QLabel(t("color.below")))
    layout.addLayout(form)
    if not settings["speedtest_urls"]:
        layout.addWidget(_hint(t("color.hint_no_address")))
    layout.addWidget(_hint(t("color.hint_gray")))

    def update_enabled():
        by_speedtest = radio_speedtest.isChecked()
        green_field.setEnabled(by_speedtest)
        orange_field.setEnabled(by_speedtest)
        color_choice.setEnabled(not by_speedtest)

    radio_speedtest.toggled.connect(update_enabled)
    if settings["color_mode"] == "fixed":
        radio_fixed.setChecked(True)
    else:
        radio_speedtest.setChecked(True)
    update_enabled()
    layout.addWidget(_button_box(dialog))

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    settings["color_mode"] = "fixed" if radio_fixed.isChecked() else "speedtest"
    settings["fixed_color"] = color_choice.currentData()
    settings["threshold_green_mbps"] = green_field.value()
    settings["threshold_orange_mbps"] = orange_field.value()
    return True


def edit_speedtest(settings):
    """One dialog for everything about the speed test: addresses, test at
    program start and automatic repetition."""
    dialog = QDialog()
    dialog.setWindowTitle(t("speedtest_dialog.title"))
    dialog.resize(480, 440)
    layout = QVBoxLayout(dialog)
    layout.addWidget(_hint(t("speedtest_dialog.explanation")))
    layout.addWidget(QLabel(t("speedtest_dialog.address")))
    text_field = QTextEdit()
    text_field.setAcceptRichText(False)
    text_field.setPlaceholderText(t("speedtest_dialog.placeholder"))
    text_field.setPlainText("\n".join(settings["speedtest_urls"]))
    layout.addWidget(text_field)

    on_start_box = QCheckBox(t("speedtest_dialog.on_start"))
    on_start_box.setChecked(settings["speedtest_on_start"])
    layout.addWidget(on_start_box)

    form = QFormLayout()
    interval_field = QSpinBox()
    interval_field.setRange(0, 240)
    interval_field.setSuffix(t("speedtest_dialog.minutes"))
    interval_field.setSpecialValueText(t("speedtest_dialog.never"))
    interval_field.setValue(settings["speedtest_interval_minutes"])
    form.addRow(t("speedtest_dialog.repeat"), interval_field)
    layout.addLayout(form)
    layout.addWidget(_hint(t("speedtest_dialog.data_usage")))

    def update_enabled():
        has_address = bool(text_field.toPlainText().strip())
        on_start_box.setEnabled(has_address)
        interval_field.setEnabled(has_address)

    text_field.textChanged.connect(update_enabled)
    update_enabled()
    layout.addWidget(_button_box(dialog, QDialogButtonBox.StandardButton.Save))

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    lines = [line.strip() for line in text_field.toPlainText().splitlines() if line.strip()]
    settings["speedtest_urls"] = lines
    settings["speedtest_on_start"] = on_start_box.isChecked()
    settings["speedtest_interval_minutes"] = interval_field.value()
    return True


def show_help(html):
    box = QMessageBox(QMessageBox.Icon.Information, t("help.title"), "")
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setText(html)
    box.exec()
