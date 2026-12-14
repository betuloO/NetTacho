"""
Erzeugt das Tray-Icon zur Laufzeit: der Download-Wert (MB/s) wird
jede Sekunde neu, groß und zentriert auf ein Pixmap gezeichnet. Das
ist die gewünschte Verbesserung gegenüber dem PowerShell-Original,
das nur zwei feste Pfeile zeichnete und die Werte lediglich per
Tooltip zeigte.

Nur der Download-Wert steht im Icon (bei echten 16px Icon-Größe -
100% Windows-Skalierung - ist selbst das schon eng; zwei Werte
gleichzeitig waren in Tests ab zweistelligen MB/s nicht mehr lesbar).
Der Upload-Wert bleibt wie gehabt im Tooltip und im Overlay-Fenster
sichtbar. Der Download wird möglichst schmal formatiert (siehe
formatiere_mbps: unter 1 nur ".3", ab 1 ganze Zahlen), damit die Ziffern
bei der einheitlichen Skalierung so groß wie möglich bleiben.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPixmap

CANVAS_GROESSE = 64

FARBE_UNBEKANNT = QColor("dimgray")
FARBE_SCHNELL = QColor("limegreen")
FARBE_MITTEL = QColor("orange")
FARBE_LANGSAM = QColor("red")

STANDARD_SCHWELLE_GRUEN = 15
STANDARD_SCHWELLE_ORANGE = 8

# Auswahl für den Modus "immer feste Farbe" (Einstellung "feste_farbe");
# die Schlüssel landen in der Einstellungsdatei.
FESTE_FARBEN = {
    "weiss": QColor("white"),
    "gruen": FARBE_SCHNELL,
    "orange": FARBE_MITTEL,
    "rot": FARBE_LANGSAM,
}


def formatiere_mbps(wert_mb):
    """Formatiert den Wert für das Tray-Icon möglichst schmal, damit die
    Ziffern groß gezeichnet werden können:

    - unter 1 MB/s nur die Nachkommastelle ohne führende Null (".3", ".9"),
      da die 0 vor dem Komma dort keine Information trägt;
    - ab 1 MB/s ganze Zahlen ("1", "12"), Nachkommastellen bringen bei
      höheren Werten wenig und kosten nur Platz;
    - ab 100 MB/s "99+".

    Fast alle realen Werte sind so nur ein bis zwei Zeichen breit; nur
    "99+" (jenseits von ~800 Mbit) ist drei Zeichen."""
    if wert_mb < 0.95:
        zehntel = round(wert_mb * 10)
        # ".0" vermeiden: Leerlauf/sehr wenig zeigt schlicht "0".
        return f".{zehntel}" if zehntel else "0"
    ganz = round(wert_mb)
    if ganz > 99:
        return "99+"
    return str(ganz)


def klassifiziere_farbe(
    letztes_speedtest_ergebnis,
    schwelle_gruen=STANDARD_SCHWELLE_GRUEN,
    schwelle_orange=STANDARD_SCHWELLE_ORANGE,
):
    """Farbe richtet sich nach dem letzten Speedtest-Ergebnis (wie beim
    PowerShell-Original Get-SpeedtestColor), die Schwellen sind seit der
    Einstellbarkeit über den Dialog "Icon-Farbe" Parameter."""
    if letztes_speedtest_ergebnis is None:
        return FARBE_UNBEKANNT
    if letztes_speedtest_ergebnis > schwelle_gruen:
        return FARBE_SCHNELL
    if letztes_speedtest_ergebnis >= schwelle_orange:
        return FARBE_MITTEL
    return FARBE_LANGSAM


RAND = 0.06
# Referenz für die einheitliche Größe: der breiteste NORMAL vorkommende
# Wert sind zwei Ziffern ("88"). Aus ihm wird EINE feste Skala berechnet,
# die für jeden Wert gilt - so haben "1", ".3" und "12" dieselbe
# Ziffernhöhe, statt dass jede Zahl ihre eigene Größe füllt und das Icon
# von Sekunde zu Sekunde springt. Der seltene 3-Zeichen-Fall "99+" wird
# in _zeichne_wert einzeln kleiner skaliert, damit die Skala im Alltag
# nicht unnötig klein ausfällt.
_REFERENZ_BREIT = "88"


def _tray_schrift():
    # Segoe UI Black: kräftige, gut lesbare Ziffern, und die proportionale
    # (nicht-Monospace) Breite lässt mehrstellige Werte höher skalieren als
    # eine Monospace-Schrift - getestet gegen Consolas/Bahnschrift bei 16px.
    # Die Gewichtung zusätzlich explizit, falls die Familie mal fehlt und
    # Qt auf normales "Segoe UI" ausweicht.
    schrift = QFont("Segoe UI Black")
    schrift.setWeight(QFont.Weight.Black)
    schrift.setPixelSize(CANVAS_GROESSE)
    return schrift


def _einheitliche_skala(schrift):
    """Feste Skala + vertikale Ziffernmitte aus dem breitesten normal
    vorkommenden Wert ("88"). Über die Ziffernmitte (statt der jeweiligen
    String-Mitte) sitzen die Ziffern immer auf gleicher Höhe, auch wenn
    ".3" unten einen Punkt trägt."""
    verfuegbar = CANVAS_GROESSE * (1 - 2 * RAND)
    referenz = QPainterPath()
    referenz.addText(0, 0, schrift, _REFERENZ_BREIT)
    ziffer = QPainterPath()
    ziffer.addText(0, 0, schrift, "8")
    bb_ziffer = ziffer.boundingRect()
    skala = min(verfuegbar / referenz.boundingRect().width(), verfuegbar / bb_ziffer.height())
    return skala, bb_ziffer.center().y()


def _zeichne_wert(maler, text, farbe):
    """Zeichnet text mit der einheitlichen Skala, waagerecht mittig und
    senkrecht an der festen Ziffernmitte ausgerichtet. Ein breiterer Wert
    als die Referenz (nur "99+") wird so weit verkleinert, dass er gerade
    noch hineinpasst - alle übrigen Werte teilen sich exakt eine Größe."""
    schrift = _tray_schrift()
    skala, ziffer_mitte_y = _einheitliche_skala(schrift)
    pfad = QPainterPath()
    pfad.addText(0, 0, schrift, text)
    bb = pfad.boundingRect()
    if bb.isEmpty():
        return
    verfuegbar = CANVAS_GROESSE * (1 - 2 * RAND)
    skala = min(skala, verfuegbar / bb.width())
    maler.translate(CANVAS_GROESSE / 2, CANVAS_GROESSE / 2)
    maler.scale(skala, skala)
    maler.translate(-bb.center().x(), -ziffer_mitte_y)
    maler.fillPath(pfad, farbe)


def erzeuge_tray_icon(
    runter_mb,
    letztes_speedtest_ergebnis,
    verbunden,
    schwelle_gruen=STANDARD_SCHWELLE_GRUEN,
    schwelle_orange=STANDARD_SCHWELLE_ORANGE,
    feste_farbe=None,
):
    """feste_farbe (QColor oder None): wenn gesetzt, wird bei Aktivität
    immer diese Farbe gezeichnet statt der Speedtest-Bewertung; grau bei
    Leerlauf/getrennt bleibt in beiden Modi erhalten."""
    pixmap = QPixmap(CANVAS_GROESSE, CANVAS_GROESSE)
    pixmap.fill(Qt.GlobalColor.transparent)

    if not verbunden:
        text = "--"
        farbe = FARBE_UNBEKANNT
    else:
        text = formatiere_mbps(runter_mb)
        runter_aktiv = runter_mb > 0.01
        if not runter_aktiv:
            farbe = FARBE_UNBEKANNT
        elif feste_farbe is not None:
            farbe = feste_farbe
        else:
            farbe = klassifiziere_farbe(letztes_speedtest_ergebnis, schwelle_gruen, schwelle_orange)

    maler = QPainter(pixmap)
    maler.setRenderHint(QPainter.RenderHint.Antialiasing)
    _zeichne_wert(maler, text, farbe)
    maler.end()
    return QIcon(pixmap)
