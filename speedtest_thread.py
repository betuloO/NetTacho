"""
QThread-Wrapper um netzwerk.fuehre_speedtest_aus(), damit der
blockierende Download-Test die GUI nicht einfriert. Meldet das
Ergebnis per Signal zurück: (MB/s oder None, Fehlertext oder None);
zwischenstand liefert währenddessen laufend Zwischenwerte für die Anzeige.
"""

import threading

from PySide6.QtCore import QThread, Signal

from netzwerk import fuehre_speedtest_aus


class SpeedtestThread(QThread):
    ergebnis_bereit = Signal(object, object)
    zwischenstand = Signal(float)

    def __init__(self, urls, eltern=None):
        super().__init__(eltern)
        self.urls = list(urls)
        self._abbruch = threading.Event()

    def abbrechen(self):
        """Bittet den laufenden Test, so bald wie möglich aufzuhören
        (spätestens nach dem nächsten empfangenen Datenblock bzw. dem
        Verbindungs-Timeout)."""
        self._abbruch.set()

    def run(self):
        ergebnis, fehler = fuehre_speedtest_aus(
            self.urls, self._abbruch, fortschritt=self.zwischenstand.emit
        )
        self.ergebnis_bereit.emit(ergebnis, fehler)
