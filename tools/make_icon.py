"""
Generates nettacho/assets/icon.ico (the app icon of the exe and its windows).

Only needs to be run when the icon design changes; the result is committed.
Design: black rounded square with a green up arrow and a blue down arrow. Qt
can write .ico directly, so no extra dependency such as Pillow is needed. A
single high-resolution image is enough - Windows scales it down as needed.

Usage: python tools/make_icon.py
"""

import os

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QImageWriter, QPainter, QPainterPath, QPolygonF
from PySide6.QtWidgets import QApplication

SIZE = 256
TARGET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "nettacho", "assets", "icon.ico"
)


def _arrow(pointing_up: bool) -> QPolygonF:
    """An arrow polygon (shaft + head), centered around (0,0), roughly
    within -40..40 in width/height."""
    if pointing_up:
        return QPolygonF([
            QPointF(-8, 40), QPointF(8, 40), QPointF(8, -5),
            QPointF(20, -5), QPointF(0, -40), QPointF(-20, -5),
            QPointF(-8, -5),
        ])
    return QPolygonF([
        QPointF(-8, -40), QPointF(8, -40), QPointF(8, 5),
        QPointF(20, 5), QPointF(0, 40), QPointF(-20, 5),
        QPointF(-8, 5),
    ])


def create_image(size=SIZE) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    margin = size * 0.04
    background = QPainterPath()
    background.addRoundedRect(
        QRectF(margin, margin, size - 2 * margin, size - 2 * margin),
        size * 0.18, size * 0.18,
    )
    painter.fillPath(background, QBrush(QColor("#0d0d0d")))

    scale = size / 256
    painter.translate(size * 0.32, size * 0.5)
    painter.scale(scale, scale)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor("#4CAF50")))
    painter.drawPolygon(_arrow(pointing_up=True))
    painter.resetTransform()

    painter.translate(size * 0.68, size * 0.5)
    painter.scale(scale, scale)
    painter.setBrush(QBrush(QColor("#4A9EFF")))
    painter.drawPolygon(_arrow(pointing_up=False))
    painter.resetTransform()

    painter.end()
    return image


def main():
    _ = QApplication.instance() or QApplication([])
    writer = QImageWriter(TARGET, b"ico")
    if not writer.write(create_image(SIZE)):
        raise RuntimeError(f"Could not write the icon: {writer.errorString()}")
    print(f"Created {TARGET}")


if __name__ == "__main__":
    main()
