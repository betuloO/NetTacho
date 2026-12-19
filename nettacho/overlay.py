"""
The "display window": a frameless, always-on-top overlay showing live
upload/download rates. It can be dragged with the mouse; after a move the new
position is reported via a signal (app.py stores it in the settings).

Important on Windows: with WA_TranslucentBackground, all pixels with alpha 0
are NOT clickable - mouse clicks fall through to the window below. The
background is therefore painted manually in paintEvent() (stylesheet
backgrounds did not render on this widget in practice, which left only the
text pixels grabbable and made dragging seem to work at random).
"""

import time

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

DEFAULT_OPACITY_PERCENT = 85
DEFAULT_FONT_SIZE = 8


class OverlayWindow(QWidget):
    position_changed = Signal(int, int)
    # Right-click on the window: app.py shows the same menu as on the tray
    # icon (handy when Windows hides the tray icon in the overflow area).
    menu_requested = Signal(QPoint)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._background_alpha = round(255 * DEFAULT_OPACITY_PERCENT / 100)

        self.label_up = QLabel("↑  0.00 MB/s", self)
        self.label_up.setStyleSheet("color: limegreen; background: transparent;")

        self.label_down = QLabel("↓  0.00 MB/s", self)
        self.label_down.setStyleSheet("color: dodgerblue; background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(2)
        layout.addWidget(self.label_up)
        layout.addWidget(self.label_down)

        self.set_style(DEFAULT_OPACITY_PERCENT, DEFAULT_FONT_SIZE)

        # Fallback state for manual dragging (only used if the native
        # startSystemMove() is not available).
        self._dragging = False
        self._drag_offset = None

        self._last_move = 0.0
        # Reports the final position once no moveEvent came for ~0.5 s - the
        # native move loop delivers no release event to us, so this is the
        # only reliable way to detect the end of a drag.
        self._report_timer = QTimer(self)
        self._report_timer.setSingleShot(True)
        self._report_timer.setInterval(500)
        self._report_timer.timeout.connect(
            lambda: self.position_changed.emit(self.x(), self.y())
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(30, 30, 30, self._background_alpha))
        painter.drawRoundedRect(self.rect(), 4, 4)

    def set_style(self, opacity_percent, font_size):
        """Applies background opacity (30-100 %) and font size and adapts the
        window size to the font. The width is fixed based on the widest
        expected text, so the window doesn't jitter as the values change every
        second."""
        self._background_alpha = round(255 * opacity_percent / 100)
        font = QFont("Consolas", font_size)
        self.label_up.setFont(font)
        self.label_down.setFont(font)
        metrics = QFontMetrics(font)
        width = metrics.horizontalAdvance("↑ 999.99 MB/s") + 12
        height = 2 * metrics.height() + 8
        self.setFixedSize(width, height)
        self.update()

    def show_rates(self, up_mb, down_mb, connected):
        if not connected:
            self.label_up.setText("↑  --")
            self.label_down.setText("↓  --")
            return
        # Width 6, right-aligned, so the numbers line up
        self.label_up.setText(f"↑ {up_mb:6.2f} MB/s")
        self.label_down.setText(f"↓ {down_mb:6.2f} MB/s")

    def contextMenuEvent(self, event):
        self.menu_requested.emit(event.globalPos())

    def clamped_position(self, point):
        """Keeps the given point within the screen bounds (including the
        taskbar - the window is actively kept on top via raise_() every tick,
        so it may sit there too), so it never ends up completely off-screen."""
        screen = QApplication.screenAt(point) or self.screen() or QApplication.primaryScreen()
        geometry = screen.geometry()
        x = min(max(point.x(), geometry.left()), geometry.right() - self.width() + 1)
        y = min(max(point.y(), geometry.top()), geometry.bottom() - self.height() + 1)
        return QPoint(x, y)

    def is_being_moved(self):
        """True while the window is being dragged (natively or manually) -
        app.py pauses its per-second raise_() meanwhile so it can't interfere
        with the move."""
        return time.monotonic() - self._last_move < 1.0

    def moveEvent(self, event):
        self._last_move = time.monotonic()
        self._report_timer.start()
        super().moveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        # Native window dragging by the OS (like on a title bar) - more
        # reliable than tracking the mouse position manually. Falls back to
        # manual dragging if not supported.
        window = self.windowHandle()
        if window is not None and window.startSystemMove():
            return
        self._dragging = True
        self._drag_offset = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self._dragging:
            new_position = event.globalPosition().toPoint() - self._drag_offset
            self.move(self.clamped_position(new_position))

    def mouseReleaseEvent(self, event):
        if self._dragging:
            self._dragging = False
            self.position_changed.emit(self.x(), self.y())
