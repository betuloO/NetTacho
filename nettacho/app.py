"""
Composition root: builds the tray icon, the display window (overlay) and the
context menu, and drives the 1-second tick that measures the network, redraws
the tray icon and updates the overlay.

All visible texts come from i18n.py (English by default, German selectable
under Settings -> Language / Sprache).
"""

import sys
import time
from html import escape

from PySide6.QtCore import QLibraryInfo, QPoint, Qt, QTimer, QTranslator
from PySide6.QtGui import QAction, QActionGroup, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from nettacho import __version__, autostart, dialogs, i18n
from nettacho.i18n import t
from nettacho.network import NetworkMonitor
from nettacho.overlay import OverlayWindow
from nettacho.paths import resource_path
from nettacho.settings import load_settings, save_settings
from nettacho.tray_icon import FIXED_COLORS, create_tray_icon
from nettacho.workers import SpeedtestWorker, TopAppsWorker

PROJECT_URL = "https://github.com/betuloO/NetTacho"
ICON_PATH = "assets/icon.ico"

# Common wired link speeds (Mbit/s). Drops are only reported for these: Wi-Fi
# rates fluctuate constantly (e.g. 866, 585, 1201) and would otherwise trigger
# notifications all the time.
WIRED_LINK_SPEEDS = {10, 100, 1000, 2500, 5000, 10000}

# 1 MiB/s = 8.39 Mbit/s - internet providers advertise in Mbit/s
MBIT_PER_MB = 8.39

_qt_translator = None


def apply_qt_translation(app, language):
    """Translation of Qt's own texts (e.g. "Abbrechen" instead of "Cancel").
    English needs none. In the exe the file is in translations/ (see
    NetTacho.spec); from source it is loaded from PySide6's translations
    folder."""
    global _qt_translator
    if _qt_translator is not None:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    if language == "en":
        return
    for folder in (
        resource_path("translations"),
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        translator = QTranslator(app)
        if translator.load(f"qtbase_{language}", folder):
            app.installTranslator(translator)
            _qt_translator = translator
            return


class NetTachoApp:
    def __init__(self):
        self.settings = load_settings()
        # Adapters the "slower connection" warning is currently active for
        # (so it is only shown once)
        self.reduced_link_adapters = set()
        i18n.set_language(self.settings["language"])
        apply_qt_translation(QApplication.instance(), i18n.current_language())
        self.network = NetworkMonitor(self.settings["adapter_name"])

        self.last_speedtest_result = None
        self.speedtest_running = False
        self.speedtest_manual = False
        self.speedtest_progress = None  # live value while a test runs
        self.quitting = False
        self.speedtest_worker = None
        self.top_apps_worker = None
        self.top_apps_box = None
        # Count from program start, not from the first test: otherwise the
        # automatic repetition would never start as long as no speed test
        # has run at all.
        self.last_speedtest_time = time.monotonic()

        self.overlay = OverlayWindow()
        self.overlay.position_changed.connect(self._on_overlay_moved)
        self.overlay.set_style(
            self.settings["overlay_opacity_percent"],
            self.settings["overlay_font_size"],
        )
        self._place_overlay()
        if self.settings["overlay_visible"]:
            self.overlay.show()

        self.tray = QSystemTrayIcon()
        self.tray.setIcon(QIcon(resource_path(ICON_PATH)))
        self.tray.setToolTip("NetTacho")
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.setVisible(True)

        self.menu = QMenu()
        self.menu.aboutToShow.connect(self._before_menu_shown)
        self._build_menu()
        self.tray.setContextMenu(self.menu)
        self.overlay.menu_requested.connect(self.menu.popup)

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

        if self.settings["speedtest_on_start"]:
            QTimer.singleShot(5000, self._start_speedtest)
        if not self.settings["welcome_shown"]:
            QTimer.singleShot(1500, self._show_welcome)

    def _save(self):
        save_settings(self.settings)

    # ---------------- Menu ----------------

    def _build_menu(self):
        """Builds the menu (again) - also after a language change."""
        self.menu.clear()

        # Top: what you need day to day
        self.top_apps_action = self.menu.addAction(t("menu.top_apps"))
        self.top_apps_action.triggered.connect(self._on_show_top_apps)
        self.top_apps_action.setEnabled(
            self.top_apps_worker is None or not self.top_apps_worker.isRunning()
        )

        # Only visible when a speed test address is set (see
        # _before_menu_shown) - otherwise it would be an entry that does nothing.
        self.speedtest_action = self.menu.addAction("")
        self.speedtest_action.triggered.connect(lambda: self._start_speedtest(manual=True))
        self._update_speedtest_menu_text()

        self.menu.addSeparator()

        self.overlay_action = self.menu.addAction("")
        self.overlay_action.triggered.connect(self._on_toggle_overlay)
        self._update_overlay_menu_text()

        self.menu.addSeparator()

        # Everything you set once and then forget
        settings_menu = self.menu.addMenu(t("menu.settings"))
        settings_menu.addAction(t("menu.customize_window")).triggered.connect(
            self._on_customize_overlay
        )
        settings_menu.addAction(t("menu.reset_window_position")).triggered.connect(
            self._on_reset_overlay_position
        )
        settings_menu.addSeparator()
        settings_menu.addAction(t("menu.icon_color")).triggered.connect(self._on_icon_color)
        settings_menu.addAction(t("menu.adapter")).triggered.connect(self._on_choose_adapter)
        settings_menu.addAction(t("menu.speedtest")).triggered.connect(self._on_speedtest_settings)
        settings_menu.addSeparator()

        language_menu = settings_menu.addMenu(t("menu.language"))
        group = QActionGroup(language_menu)
        for code, name in i18n.LANGUAGES.items():
            action = QAction(name, group)
            action.setCheckable(True)
            action.setChecked(code == i18n.current_language())
            # Deferred: switching rebuilds the menu - that must not happen
            # while Qt is still processing this action's signal.
            action.triggered.connect(
                lambda _=False, c=code: QTimer.singleShot(0, lambda: self._on_language_chosen(c))
            )
            language_menu.addAction(action)

        self.autostart_action = QAction(t("menu.autostart"), settings_menu)
        self.autostart_action.setCheckable(True)
        self.autostart_action.triggered.connect(autostart.set_enabled)
        settings_menu.addAction(self.autostart_action)

        self.menu.addAction(t("menu.help")).triggered.connect(self._on_show_help)
        self.menu.addAction(t("menu.quit")).triggered.connect(self._on_quit)

    def _before_menu_shown(self):
        self.autostart_action.setChecked(autostart.is_enabled())
        self.speedtest_action.setVisible(bool(self.settings["speedtest_urls"]))

    def _update_overlay_menu_text(self):
        key = "menu.hide_window" if self.overlay.isVisible() else "menu.show_window"
        self.overlay_action.setText(t(key))

    def _update_speedtest_menu_text(self):
        running = self.speedtest_running
        self.speedtest_action.setEnabled(not running)
        if not running:
            text = t("menu.run_speedtest")
        elif self.speedtest_progress is None:
            text = t("menu.speedtest_running")
        else:
            text = t("menu.speedtest_running_value", value=self.speedtest_progress)
        self.speedtest_action.setText(text)

    def _on_language_chosen(self, code):
        if code == i18n.current_language():
            return
        self.settings["language"] = code
        self._save()
        i18n.set_language(code)
        apply_qt_translation(QApplication.instance(), code)
        self._build_menu()

    def _show_welcome(self):
        # Windows 11 puts new tray icons into the overflow area (^) first -
        # without this hint the main display would be invisible to newcomers.
        self.tray.showMessage(
            t("welcome.title"),
            t("welcome.text"),
            QSystemTrayIcon.MessageIcon.Information,
            15000,
        )
        self.settings["welcome_shown"] = True
        self._save()

    # ---------------- Tick (once per second) ----------------

    def _tick(self):
        sample = self.network.update()

        self.overlay.show_rates(sample.up_mb, sample.down_mb, sample.connected)
        if self.overlay.isVisible() and not self.overlay.is_being_moved():
            self.overlay.raise_()

        fixed_color = None
        if self.settings["color_mode"] == "fixed":
            fixed_color = FIXED_COLORS.get(self.settings["fixed_color"])
        icon = create_tray_icon(
            sample.down_mb,
            self.last_speedtest_result,
            sample.connected,
            self.settings["threshold_green_mbps"],
            self.settings["threshold_orange_mbps"],
            fixed_color,
        )
        self.tray.setIcon(icon)
        self.tray.setToolTip(self._tooltip(sample))

        self._check_link_speed(sample)
        self._check_automatic_speedtest()

    def _tooltip(self, sample):
        if not sample.connected:
            return t("tooltip.disconnected", adapter=self.network.display_name)
        lines = ["NetTacho", f"↓ {sample.down_mb:.2f}   ↑ {sample.up_mb:.2f} MB/s"]
        if sample.link_speed_mbit:
            usual = self.settings["max_link_speeds"].get(self.network.adapter_name)
            if self.network.adapter_name in self.reduced_link_adapters and usual:
                lines.append(t("tooltip.link_reduced", value=sample.link_speed_mbit, usual=usual))
            else:
                lines.append(t("tooltip.link", value=sample.link_speed_mbit))
        if self.speedtest_running and self.speedtest_progress is not None:
            lines.append(t("tooltip.speedtest_running", value=self.speedtest_progress))
        elif self.last_speedtest_result is not None:
            lines.append(t("tooltip.speedtest", value=self.last_speedtest_result))
        return "\n".join(lines)

    def _check_link_speed(self, sample):
        """Warns when the link speed of a wired adapter drops below the highest
        value seen so far (e.g. a switch negotiates only 100 instead of 1000
        Mbit/s), and reports when it is back to normal. The highest value is
        saved, so the warning also works if the connection is already slower
        at program start."""
        adapter = self.network.adapter_name
        current = sample.link_speed_mbit
        if not sample.connected or not adapter or current not in WIRED_LINK_SPEEDS:
            return
        max_speeds = self.settings["max_link_speeds"]
        highest = max_speeds.get(adapter)
        if highest is None or current > highest:
            max_speeds[adapter] = current
            self._save()
            highest = current
        if current < highest and adapter not in self.reduced_link_adapters:
            self.reduced_link_adapters.add(adapter)
            self.tray.showMessage(
                t("link.dropped_title"),
                t("link.dropped_text", old=highest, new=current, adapter=adapter),
                QSystemTrayIcon.MessageIcon.Warning,
            )
        elif current == highest and adapter in self.reduced_link_adapters:
            self.reduced_link_adapters.discard(adapter)
            self.tray.showMessage(
                t("link.restored_title"),
                t("link.restored_text", new=current, adapter=adapter),
                QSystemTrayIcon.MessageIcon.Information,
            )

    def _check_automatic_speedtest(self):
        minutes = self.settings["speedtest_interval_minutes"]
        if minutes <= 0 or self.speedtest_running or not self.settings["speedtest_urls"]:
            return
        if time.monotonic() - self.last_speedtest_time >= minutes * 60:
            self._start_speedtest()

    # ---------------- Speed test ----------------

    def _start_speedtest(self, manual=False):
        if self.speedtest_running:
            return
        if not self.settings["speedtest_urls"]:
            # Skip automatic tests without an address silently; a manual
            # start leads straight to the setup dialog.
            if manual:
                self._on_speedtest_settings()
            return
        self.speedtest_running = True
        self.speedtest_manual = manual
        self.speedtest_progress = None
        self._update_speedtest_menu_text()
        self.speedtest_worker = SpeedtestWorker(self.settings["speedtest_urls"])
        self.speedtest_worker.finished_with_result.connect(self._on_speedtest_finished)
        self.speedtest_worker.progress.connect(self._on_speedtest_progress)
        self.speedtest_worker.start()

    def _on_speedtest_progress(self, value):
        # Live display, so a 10-second test on a slow line doesn't look
        # "stuck" (the tooltip picks it up on the next tick)
        if self.speedtest_running:
            self.speedtest_progress = value
            self._update_speedtest_menu_text()

    def _on_speedtest_finished(self, result, error):
        if result is not None:
            self.last_speedtest_result = result
        self.last_speedtest_time = time.monotonic()
        self.speedtest_running = False
        self.speedtest_progress = None
        self._update_speedtest_menu_text()
        # Notify only for manual tests - automatic repetitions should not
        # trigger a notification every few minutes.
        if not self.speedtest_manual or self.quitting:
            return
        if result is not None:
            self.tray.showMessage(
                t("speedtest.title"),
                t("speedtest.result", mbs=result, mbit=round(result * MBIT_PER_MB, 1)),
                QSystemTrayIcon.MessageIcon.Information,
            )
        else:
            self.tray.showMessage(
                t("speedtest.failed"),
                t("speedtest.error_hint", error=error or t("speedtest.nothing_reachable")),
                QSystemTrayIcon.MessageIcon.Warning,
            )

    # ---------------- "Which app is downloading?" ----------------

    def _show_top_apps_box(self, text):
        # Non-modal window that immediately shows "measuring ..." and fills
        # the same place with the result after the measurement - so the user
        # sees during the 3 seconds that something is happening.
        if self.top_apps_box is None:
            self.top_apps_box = QMessageBox()
            self.top_apps_box.setIcon(QMessageBox.Icon.Information)
            self.top_apps_box.setWindowModality(Qt.WindowModality.NonModal)
        self.top_apps_box.setWindowTitle(t("top_apps.title"))
        self.top_apps_box.setText(text)
        self.top_apps_box.show()
        self.top_apps_box.raise_()
        self.top_apps_box.activateWindow()

    def _on_show_top_apps(self):
        if self.top_apps_worker is not None and self.top_apps_worker.isRunning():
            return
        self.top_apps_action.setEnabled(False)
        self._show_top_apps_box(t("top_apps.measuring"))
        self.top_apps_worker = TopAppsWorker()
        self.top_apps_worker.finished_with_result.connect(self._on_top_apps_finished)
        self.top_apps_worker.start()

    def _on_top_apps_finished(self, entries):
        self.top_apps_action.setEnabled(True)
        if self.quitting:
            return
        if not entries:
            text = t("top_apps.nothing")
        else:
            lines = [f"{name}:   {rate:.2f} MB/s" for name, rate, _ in entries]
            text = t("top_apps.header") + "\n\n" + "\n".join(lines) + "\n\n" + t("top_apps.footer")
        self._show_top_apps_box(text)

    # ---------------- Display window ----------------

    def _on_tray_activated(self, reason):
        # A plain left click toggles the overlay - right click (context menu)
        # is still handled by Qt itself.
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._on_toggle_overlay()

    def _on_toggle_overlay(self):
        if self.overlay.isVisible():
            self.overlay.hide()
        else:
            self.overlay.show()
        self._update_overlay_menu_text()
        self.settings["overlay_visible"] = self.overlay.isVisible()
        self._save()

    def _on_reset_overlay_position(self):
        self.settings["overlay_x"] = None
        self.settings["overlay_y"] = None
        self._save()
        self._place_overlay()
        if not self.overlay.isVisible():
            self._on_toggle_overlay()

    def _on_overlay_moved(self, x, y):
        self.settings["overlay_x"] = x
        self.settings["overlay_y"] = y
        self._save()

    def _place_overlay(self):
        x = self.settings["overlay_x"]
        y = self.settings["overlay_y"]
        if x is not None and y is not None:
            self.overlay.move(self.overlay.clamped_position(QPoint(x, y)))
            return
        screen = QApplication.primaryScreen().availableGeometry()
        self.overlay.move(
            screen.right() - self.overlay.width() - 4,
            screen.bottom() - self.overlay.height() - 4,
        )

    # ---------------- Settings dialogs ----------------

    def _on_customize_overlay(self):
        if dialogs.customize_overlay(self.settings, self.overlay):
            self._save()

    def _on_icon_color(self):
        if dialogs.edit_icon_color(self.settings):
            self._save()

    def _on_choose_adapter(self):
        if dialogs.choose_adapter(self.settings):
            self._save()
            self.network = NetworkMonitor(self.settings["adapter_name"])

    def _on_speedtest_settings(self):
        if dialogs.edit_speedtest(self.settings):
            self._save()

    def _on_show_help(self):
        s = self.settings
        link_speed = self.network.link_speed_mbit()
        connection = t("help.link", value=link_speed) if link_speed else t("help.no_link")
        if s["color_mode"] == "fixed":
            color = t("help.color_fixed", color=t(f"color.{s['fixed_color']}"))
        else:
            color = t(
                "help.color_speedtest",
                # :g shows 15 instead of 15.0, but 0.5 stays 0.5
                green=f'{s["threshold_green_mbps"]:g}', orange=f'{s["threshold_orange_mbps"]:g}',
            )
        if not s["speedtest_urls"]:
            speedtest = t("help.speedtest_not_set_up")
        elif self.last_speedtest_result is None:
            speedtest = t("help.speedtest_not_yet")
        else:
            speedtest = f"{self.last_speedtest_result} MB/s"

        dialogs.show_help(t(
            "help.text",
            version=__version__,
            adapter=escape(self.network.display_name),
            connection=connection,
            color=color,
            speedtest=speedtest,
            url=PROJECT_URL,
        ))

    # ---------------- Quit ----------------

    def _running_workers(self):
        return [
            worker for worker in (self.speedtest_worker, self.top_apps_worker)
            if worker is not None and worker.isRunning()
        ]

    def _on_quit(self):
        # Running background threads (speed test, top apps) must not simply be
        # destroyed on exit - Qt would otherwise abort the program with
        # "QThread: Destroyed while thread is still running". Therefore:
        # become invisible immediately, ask the speed test to cancel, and
        # only quit once all threads have finished.
        self.quitting = True
        self.timer.stop()
        self.tray.setVisible(False)
        self.overlay.hide()
        if self.top_apps_box is not None:
            self.top_apps_box.hide()
        if self.speedtest_worker is not None:
            self.speedtest_worker.cancel()
        self._quit_when_workers_done()

    def _quit_when_workers_done(self):
        if self._running_workers():
            QTimer.singleShot(200, self._quit_when_workers_done)
            return
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(resource_path(ICON_PATH)))
    _ = NetTachoApp()
    sys.exit(app.exec())
