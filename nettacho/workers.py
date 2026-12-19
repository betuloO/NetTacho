"""
QThread wrappers for the two blocking operations, so they never freeze the GUI.
Results are delivered back to the GUI thread via Qt signals.
"""

import threading

from PySide6.QtCore import QThread, Signal

from nettacho.network import find_top_apps
from nettacho.speedtest import run_speedtest


class SpeedtestWorker(QThread):
    """Runs speedtest.run_speedtest().

    ``finished_with_result`` delivers (MB/s or None, error text or None);
    ``progress`` delivers live estimates in MB/s while the test runs.
    """

    finished_with_result = Signal(object, object)
    progress = Signal(float)

    def __init__(self, urls, parent=None):
        super().__init__(parent)
        self.urls = list(urls)
        self._cancel = threading.Event()

    def cancel(self):
        """Asks the running test to stop as soon as possible (at the latest
        after the next received data block or the connection timeout)."""
        self._cancel.set()

    def run(self):
        result, error = run_speedtest(self.urls, self._cancel, progress=self.progress.emit)
        self.finished_with_result.emit(result, error)


class TopAppsWorker(QThread):
    """Runs network.find_top_apps(), which samples for a few seconds."""

    finished_with_result = Signal(object)

    def run(self):
        self.finished_with_result.emit(find_top_apps())
