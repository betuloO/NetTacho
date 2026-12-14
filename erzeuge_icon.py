"""
Einmalig ausführen, um assets/icon.ico zu erzeugen (App-Icon für die
.exe und das Fenster-/Taskleisten-Symbol). Motiv: schwarzes
abgerundetes Quadrat mit grünem Auf- und blauem Ab-Pfeil, passend zum
Netzwerk-Thema. Qt kann .ico direkt schreiben, keine zusätzliche
Abhängigkeit wie Pillow nötig. Ein einzelnes hochauflösendes Bild
reicht - Windows skaliert es bei Bedarf selbst herunter.
"""

import os

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QImageWriter, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QApplication

GROESSE = 256


def _pfeil(spitze_oben: bool) -> QPolygonF:
    """Liefert ein Pfeil-Polygon (Schaft + Kopf), mittig um (0,0),
    Breite/Höhe grob im Bereich -40..40."""
    if spitze_oben:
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


def erzeuge_bild(groesse=GROESSE) -> QImage:
    bild = QImage(groesse, groesse, QImage.Format.Format_ARGB32)
    bild.fill(Qt.GlobalColor.transparent)

    maler = QPainter(bild)
    maler.setRenderHint(QPainter.RenderHint.Antialiasing)

    rand = groesse * 0.04
    hintergrund = QPainterPath()
    hintergrund.addRoundedRect(
        QRectF(rand, rand, groesse - 2 * rand, groesse - 2 * rand),
        groesse * 0.18, groesse * 0.18,
    )
    maler.fillPath(hintergrund, QBrush(QColor("#0d0d0d")))

    massstab = groesse / 256
    maler.translate(groesse * 0.32, groesse * 0.5)
    maler.scale(massstab, massstab)
    maler.setPen(Qt.PenStyle.NoPen)
    maler.setBrush(QBrush(QColor("#4CAF50")))
    maler.drawPolygon(_pfeil(spitze_oben=True))
    maler.resetTransform()

    maler.translate(groesse * 0.68, groesse * 0.5)
    maler.scale(massstab, massstab)
    maler.setBrush(QBrush(QColor("#4A9EFF")))
    maler.drawPolygon(_pfeil(spitze_oben=False))
    maler.resetTransform()

    maler.end()
    return bild


def main():
    app = QApplication.instance() or QApplication([])
    bild = erzeuge_bild(GROESSE)
    ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.ico")
    writer = QImageWriter(ziel, b"ico")
    if not writer.write(bild):
        raise RuntimeError(f"Icon konnte nicht geschrieben werden: {writer.errorString()}")
    print(f"{ziel} erzeugt")


if __name__ == "__main__":
    main()
