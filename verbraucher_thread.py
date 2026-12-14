"""
QThread-Wrapper um netzwerk.finde_datenverbraucher(), damit die
mehrsekündige Messung (sleep zwischen zwei I/O-Stichproben) die GUI
nicht einfriert - gleiches Muster wie speedtest_thread.py.
"""

from PySide6.QtCore import QThread, Signal

from netzwerk import finde_datenverbraucher


class VerbraucherThread(QThread):
    ergebnis_bereit = Signal(object)

    def run(self):
        self.ergebnis_bereit.emit(finde_datenverbraucher())
