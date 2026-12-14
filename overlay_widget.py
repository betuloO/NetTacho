"""
Rahmenloses, immer im Vordergrund schwebendes Overlay-Fenster mit
Live-Up/Down-Anzeige - per Maus verschiebbar, Position wird nach dem
Verschieben über ein Signal gemeldet (main.py speichert sie dann in den
Einstellungen). Entspricht dem WinForms-Overlay in lan-speed.ps1.

Wichtig für Windows: Bei WA_TranslucentBackground sind alle Pixel mit
Alpha 0 NICHT klickbar - Mausklicks fallen dort auf das darunterliegende
Fenster durch. Der Hintergrund wird deshalb in paintEvent() selbst
gezeichnet (Stylesheet-Hintergründe wurden hier in der Praxis nicht
gerendert, wodurch nur die Schrift-Pixel greifbar waren und das Ziehen
scheinbar zufällig funktionierte).
"""

import time

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

STANDARD_DECKKRAFT_PROZENT = 85
STANDARD_SCHRIFTGROESSE = 8


class OverlayFenster(QWidget):
    position_geaendert = Signal(int, int)
    # Rechtsklick aufs Fenster: main.py zeigt dasselbe Menü wie am Tray-Icon
    # (praktisch, wenn Windows das Tray-Icon im Überlaufbereich versteckt).
    menue_angefordert = Signal(QPoint)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._hintergrund_alpha = round(255 * STANDARD_DECKKRAFT_PROZENT / 100)

        self.label_hoch = QLabel("↑  0.00 MB/s", self)
        self.label_hoch.setStyleSheet("color: limegreen; background: transparent;")

        self.label_runter = QLabel("↓  0.00 MB/s", self)
        self.label_runter.setStyleSheet("color: dodgerblue; background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(2)
        layout.addWidget(self.label_hoch)
        layout.addWidget(self.label_runter)

        self.setze_stil(STANDARD_DECKKRAFT_PROZENT, STANDARD_SCHRIFTGROESSE)

        # Fallback-Zustand fürs manuelle Ziehen (nur wenn das native
        # startSystemMove() nicht verfügbar ist).
        self._ziehe_aktiv = False
        self._ziehe_start = None

        self._letzte_bewegung = 0.0
        # Meldet die Endposition erst, wenn ~0.5 s lang kein moveEvent mehr
        # kam - beim nativen Verschieben gibt es kein Release-Event bei uns,
        # das Ende ist nur so zuverlässig erkennbar.
        self._melde_timer = QTimer(self)
        self._melde_timer.setSingleShot(True)
        self._melde_timer.setInterval(500)
        self._melde_timer.timeout.connect(
            lambda: self.position_geaendert.emit(self.x(), self.y())
        )

    def paintEvent(self, event):
        maler = QPainter(self)
        maler.setRenderHint(QPainter.RenderHint.Antialiasing)
        maler.setPen(Qt.PenStyle.NoPen)
        maler.setBrush(QColor(30, 30, 30, self._hintergrund_alpha))
        maler.drawRoundedRect(self.rect(), 4, 4)

    def setze_stil(self, deckkraft_prozent, schriftgroesse):
        """Wendet Deckkraft (30-100 %) und Schriftgröße an und passt die
        Fenstergröße an die Schrift an. Feste Breite anhand des breitesten
        erwarteten Textes, damit das Fenster beim sekündlichen Wertewechsel
        nicht hin- und herzittert."""
        self._hintergrund_alpha = round(255 * deckkraft_prozent / 100)
        schrift = QFont("Consolas", schriftgroesse)
        self.label_hoch.setFont(schrift)
        self.label_runter.setFont(schrift)
        metrik = QFontMetrics(schrift)
        breite = metrik.horizontalAdvance("↑ 999.99 MB/s") + 12
        hoehe = 2 * metrik.height() + 8
        self.setFixedSize(breite, hoehe)
        self.update()

    def zeige_werte(self, hoch_mb, runter_mb, verbunden):
        if not verbunden:
            self.label_hoch.setText("↑  --")
            self.label_runter.setText("↓  --")
            return
        # Breite 6 rechtsbündig, damit die Zahlen untereinander stehen
        self.label_hoch.setText(f"↑ {hoch_mb:6.2f} MB/s")
        self.label_runter.setText(f"↓ {runter_mb:6.2f} MB/s")

    def contextMenuEvent(self, event):
        self.menue_angefordert.emit(event.globalPos())

    def begrenzte_position(self, punkt):
        """Hält den übergebenen Punkt innerhalb der Bildschirmgrenzen (inkl.
        Taskleiste - das Fenster wird per raise_() im Takt aktiv im
        Vordergrund gehalten und darf daher auch dort liegen), damit es nie
        komplett außerhalb des Monitors landet."""
        bildschirm = QApplication.screenAt(punkt) or self.screen() or QApplication.primaryScreen()
        gesamt = bildschirm.geometry()
        x = min(max(punkt.x(), gesamt.left()), gesamt.right() - self.width() + 1)
        y = min(max(punkt.y(), gesamt.top()), gesamt.bottom() - self.height() + 1)
        return QPoint(x, y)

    def wird_gerade_bewegt(self):
        """True, solange das Fenster gerade (nativ oder manuell) gezogen
        wird - main.py setzt währenddessen sein sekündliches raise_() aus,
        damit es dem Verschieben nicht dazwischenfunkt."""
        return time.monotonic() - self._letzte_bewegung < 1.0

    def moveEvent(self, event):
        self._letzte_bewegung = time.monotonic()
        self._melde_timer.start()
        super().moveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        # Natives Fensterziehen des Betriebssystems (wie an einer
        # Titelleiste) - zuverlässiger als manuelles Mitrechnen der
        # Mausposition. Fallback auf manuell, falls nicht unterstützt.
        fenster = self.windowHandle()
        if fenster is not None and fenster.startSystemMove():
            return
        self._ziehe_aktiv = True
        self._ziehe_start = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self._ziehe_aktiv:
            neue_position = event.globalPosition().toPoint() - self._ziehe_start
            self.move(self.begrenzte_position(neue_position))

    def mouseReleaseEvent(self, event):
        if self._ziehe_aktiv:
            self._ziehe_aktiv = False
            self.position_geaendert.emit(self.x(), self.y())
