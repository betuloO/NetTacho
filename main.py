"""
NetTacho - Einstiegspunkt. Baut Tray-Icon, Overlay-Fenster ("Anzeigefenster")
und Kontextmenü zusammen und steuert den 1-Sekunden-Takt, der Netzwerk-
werte misst, das Tray-Icon neu zeichnet und das Overlay aktualisiert.
"""

import sys
import time
from html import escape

from PySide6.QtCore import QLibraryInfo, QPoint, Qt, QTimer, QTranslator
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QRadioButton,
    QSlider,
    QSpinBox,
    QSystemTrayIcon,
    QTextEdit,
    QVBoxLayout,
)

import autostart
from einstellungen import lade_einstellungen, speichere_einstellungen
from netzwerk import Netzwerkueberwachung, verfuegbare_adapter
from overlay_widget import OverlayFenster
from pfade import ressourcen_pfad
from speedtest_thread import SpeedtestThread
from symbol_icon import FESTE_FARBEN, erzeuge_tray_icon
from verbraucher_thread import VerbraucherThread

VERSION = "1.0.0"
PROJEKTSEITE = "https://github.com/betuloO/NetTacho"

FARBNAMEN = {"weiss": "Weiß", "gruen": "Grün", "orange": "Orange", "rot": "Rot"}


def _knoepfe(dialog, ok_knopf=QDialogButtonBox.StandardButton.Ok):
    """Standard-Knopfzeile (OK bzw. Speichern + Abbrechen) für die Dialoge."""
    knoepfe = QDialogButtonBox(ok_knopf | QDialogButtonBox.StandardButton.Cancel)
    knoepfe.accepted.connect(dialog.accept)
    knoepfe.rejected.connect(dialog.reject)
    return knoepfe


def _hinweis(text):
    """Grauer, umbrechender Erklärtext für Dialoge."""
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: gray;")
    return label


class NetTacho:
    def __init__(self):
        self.einstellungen = lade_einstellungen()
        autostart.uebernimm_alten_eintrag()
        self.netzwerk = Netzwerkueberwachung(self.einstellungen["adapter_name"])

        self.letztes_speedtest_ergebnis = None
        self.speedtest_laeuft = False
        self.speedtest_manuell = False
        self.wird_beendet = False
        self.speedtest_thread = None
        self.verbraucher_thread = None
        self.verbraucher_box = None
        # Ab Programmstart zählen, nicht ab dem ersten Test: sonst würde die
        # automatische Wiederholung nie anlaufen, solange kein einziger
        # Speedtest gelaufen ist.
        self.letzter_speedtest_zeitpunkt = time.monotonic()

        self.overlay = OverlayFenster()
        self.overlay.position_geaendert.connect(self._on_overlay_verschoben)
        self.overlay.setze_stil(
            self.einstellungen["overlay_deckkraft_prozent"],
            self.einstellungen["overlay_schriftgroesse"],
        )
        self._setze_overlay_position()
        if self.einstellungen["overlay_sichtbar"]:
            self.overlay.show()

        self.tray = QSystemTrayIcon()
        self.tray.setIcon(QIcon(ressourcen_pfad("assets/icon.ico")))
        self.tray.setToolTip("NetTacho")
        self.tray.activated.connect(self._on_tray_aktiviert)
        self.tray.setVisible(True)

        self.menu = QMenu()
        self._baue_menu()
        self.tray.setContextMenu(self.menu)
        self.overlay.menue_angefordert.connect(self.menu.popup)

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._takt)
        self.timer.start()

        if self.einstellungen["autotest_aktiv"]:
            QTimer.singleShot(5000, self._starte_speedtest)
        if not self.einstellungen["willkommen_gezeigt"]:
            QTimer.singleShot(1500, self._zeige_willkommen)

    # ---------------- Menü ----------------

    def _baue_menu(self):
        # Oben: was man im Alltag braucht
        self.eintrag_verbraucher = self.menu.addAction("Wer lädt gerade? …")
        self.eintrag_verbraucher.triggered.connect(self._on_verbraucher_anzeigen)

        # Nur sichtbar, wenn eine Speedtest-Adresse eingetragen ist (siehe
        # _vor_menue_anzeige) - sonst wäre es ein Eintrag, der nichts tut.
        self.eintrag_speedtest = self.menu.addAction("Speedtest starten")
        self.eintrag_speedtest.triggered.connect(lambda: self._starte_speedtest(manuell=True))

        self.menu.addSeparator()

        self.eintrag_overlay = self.menu.addAction("Anzeigefenster ausblenden")
        self.eintrag_overlay.triggered.connect(self._on_overlay_umschalten)

        self.menu.addSeparator()

        # Alles, was man einmal einstellt und dann vergisst
        einstellungen = self.menu.addMenu("Einstellungen")
        self.menu_einstellungen = einstellungen
        einstellungen.addAction("Anzeigefenster anpassen …").triggered.connect(
            self._on_overlay_anpassen
        )
        einstellungen.addAction("Anzeigefenster an Standardposition").triggered.connect(
            self._on_position_zuruecksetzen
        )
        einstellungen.addSeparator()
        einstellungen.addAction("Icon-Farbe …").triggered.connect(self._on_farben_einstellen)
        einstellungen.addAction("Netzwerkadapter …").triggered.connect(self._on_adapter_waehlen)
        einstellungen.addAction("Speedtest …").triggered.connect(self._on_speedtest_einstellungen)
        einstellungen.addSeparator()
        self.eintrag_autostart = QAction("Mit Windows starten", einstellungen)
        self.eintrag_autostart.setCheckable(True)
        self.eintrag_autostart.triggered.connect(self._on_autostart_umschalten)
        einstellungen.addAction(self.eintrag_autostart)

        # "&&" = ein sichtbares "&" (ein einzelnes wäre ein Tastenkürzel-Zeichen)
        self.menu.addAction("Hilfe && Info …").triggered.connect(self._on_hilfe_anzeigen)
        self.menu.addAction("Beenden").triggered.connect(self._on_beenden)

        self.menu.aboutToShow.connect(self._vor_menue_anzeige)
        self._aktualisiere_overlay_menutext()

    def _vor_menue_anzeige(self):
        self.eintrag_autostart.setChecked(autostart.ist_aktiv())
        self.eintrag_speedtest.setVisible(bool(self.einstellungen["urls"]))

    def _aktualisiere_overlay_menutext(self):
        if self.overlay.isVisible():
            self.eintrag_overlay.setText("Anzeigefenster ausblenden")
        else:
            self.eintrag_overlay.setText("Anzeigefenster einblenden")

    def _zeige_willkommen(self):
        # Windows 11 legt neue Tray-Icons zunächst in den Überlaufbereich (^) -
        # ohne diesen Hinweis wäre die Hauptanzeige für Neulinge unsichtbar.
        self.tray.showMessage(
            "NetTacho läuft",
            "Die Zahl im Infobereich zeigt den Download in MB/s. Icon nicht zu sehen? "
            "Pfeil ^ neben der Uhr anklicken und das Icon in die Taskleiste ziehen. "
            "Rechtsklick öffnet das Menü.",
            QSystemTrayIcon.MessageIcon.Information,
            15000,
        )
        self.einstellungen["willkommen_gezeigt"] = True
        speichere_einstellungen(self.einstellungen)

    # ---------------- Takt (1x pro Sekunde) ----------------

    def _takt(self):
        werte = self.netzwerk.aktualisiere()

        self.overlay.zeige_werte(werte.hoch_mb, werte.runter_mb, werte.verbunden)
        if self.overlay.isVisible() and not self.overlay.wird_gerade_bewegt():
            self.overlay.raise_()

        feste_farbe = None
        if self.einstellungen["farbmodus"] == "fest":
            feste_farbe = FESTE_FARBEN.get(self.einstellungen["feste_farbe"])
        icon = erzeuge_tray_icon(
            werte.runter_mb,
            self.letztes_speedtest_ergebnis,
            werte.verbunden,
            self.einstellungen["schwelle_gruen_mbps"],
            self.einstellungen["schwelle_orange_mbps"],
            feste_farbe,
        )
        self.tray.setIcon(icon)

        if not werte.verbunden:
            self.tray.setToolTip(f"NetTacho – keine Verbindung ({self.netzwerk.anzeigename})")
        else:
            zeilen = ["NetTacho"]
            zeilen.append(f"↓ {werte.runter_mb:.2f}   ↑ {werte.hoch_mb:.2f} MB/s")
            if self.letztes_speedtest_ergebnis is not None:
                zeilen.append(f"Letzter Speedtest: {self.letztes_speedtest_ergebnis} MB/s")
            self.tray.setToolTip("\n".join(zeilen))

        self._pruefe_automatische_wiederholung()

    def _pruefe_automatische_wiederholung(self):
        minuten = self.einstellungen["autotest_intervall_minuten"]
        if minuten <= 0 or self.speedtest_laeuft or not self.einstellungen["urls"]:
            return
        if time.monotonic() - self.letzter_speedtest_zeitpunkt >= minuten * 60:
            self._starte_speedtest()

    # ---------------- Speedtest ----------------

    def _starte_speedtest(self, manuell=False):
        if self.speedtest_laeuft:
            return
        if not self.einstellungen["urls"]:
            # Automatische Tests ohne Adresse still überspringen; beim
            # manuellen Start direkt zum Einrichten führen.
            if manuell:
                self._on_speedtest_einstellungen()
            return
        self.speedtest_laeuft = True
        self.speedtest_manuell = manuell
        self.eintrag_speedtest.setEnabled(False)
        self.eintrag_speedtest.setText("Speedtest läuft …")
        self.speedtest_thread = SpeedtestThread(self.einstellungen["urls"])
        self.speedtest_thread.ergebnis_bereit.connect(self._on_speedtest_fertig)
        self.speedtest_thread.start()

    def _on_speedtest_fertig(self, ergebnis, fehler):
        if ergebnis is not None:
            self.letztes_speedtest_ergebnis = ergebnis
        self.letzter_speedtest_zeitpunkt = time.monotonic()
        self.speedtest_laeuft = False
        self.eintrag_speedtest.setEnabled(True)
        self.eintrag_speedtest.setText("Speedtest starten")
        # Meldung nur beim manuellen Test - automatische Wiederholungen
        # sollen nicht alle paar Minuten eine Benachrichtigung auslösen.
        if not self.speedtest_manuell or self.wird_beendet:
            return
        if ergebnis is not None:
            # 1 MB/s (MiB/s) = 8,39 Mbit/s - Anbieter werben in Mbit/s
            self.tray.showMessage(
                "Speedtest",
                f"{ergebnis} MB/s (ca. {round(ergebnis * 8.39, 1)} Mbit/s)",
                QSystemTrayIcon.MessageIcon.Information,
            )
        else:
            self.tray.showMessage(
                "Speedtest fehlgeschlagen",
                f"{fehler or 'Keine Adresse erreichbar.'}\n"
                "Adresse prüfen unter Einstellungen → Speedtest.",
                QSystemTrayIcon.MessageIcon.Warning,
            )

    # ---------------- Menü-Aktionen ----------------

    def _on_tray_aktiviert(self, grund):
        # Einfacher Linksklick blendet das Overlay ein/aus - Rechtsklick
        # (Kontextmenü) läuft weiterhin über Qt selbst.
        if grund == QSystemTrayIcon.ActivationReason.Trigger:
            self._on_overlay_umschalten()

    def _zeige_verbraucher_box(self, text):
        # Nicht-modales Fenster, das sofort "messe ..." zeigt und nach der
        # Messung denselben Platz mit dem Ergebnis füllt - so sieht der
        # Nutzer in den 3 Sekunden, dass etwas passiert.
        if self.verbraucher_box is None:
            self.verbraucher_box = QMessageBox(
                QMessageBox.Icon.Information, "Wer lädt gerade?", ""
            )
            self.verbraucher_box.setWindowModality(Qt.WindowModality.NonModal)
        self.verbraucher_box.setText(text)
        self.verbraucher_box.show()
        self.verbraucher_box.raise_()
        self.verbraucher_box.activateWindow()

    def _on_verbraucher_anzeigen(self):
        if self.verbraucher_thread is not None and self.verbraucher_thread.isRunning():
            return
        self.eintrag_verbraucher.setEnabled(False)
        self._zeige_verbraucher_box("Messe 3 Sekunden lang, welche Programme gerade Daten laden …")
        self.verbraucher_thread = VerbraucherThread()
        self.verbraucher_thread.ergebnis_bereit.connect(self._on_verbraucher_fertig)
        self.verbraucher_thread.start()

    def _on_verbraucher_fertig(self, eintraege):
        self.eintrag_verbraucher.setEnabled(True)
        if self.wird_beendet:
            return
        if not eintraege:
            text = (
                "Gerade lädt kein Programm nennenswert Daten.\n\n"
                "Tipp: Erneut ausführen, während der Download läuft."
            )
        else:
            zeilen = [f"{name}:   {rate:.2f} MB/s" for name, rate, _ in eintraege]
            text = (
                "Diese Programme laden gerade am meisten:\n\n"
                + "\n".join(zeilen)
                + "\n\nSchätzwert über 3 Sekunden. Mitgezählt werden auch "
                "Festplattenzugriffe dieser Programme – genaue Werte zeigt "
                "der Ressourcenmonitor von Windows."
            )
        self._zeige_verbraucher_box(text)

    def _on_overlay_umschalten(self):
        if self.overlay.isVisible():
            self.overlay.hide()
        else:
            self.overlay.show()
        self._aktualisiere_overlay_menutext()
        self.einstellungen["overlay_sichtbar"] = self.overlay.isVisible()
        speichere_einstellungen(self.einstellungen)

    def _on_position_zuruecksetzen(self):
        self.einstellungen["overlay_x"] = None
        self.einstellungen["overlay_y"] = None
        speichere_einstellungen(self.einstellungen)
        self._setze_overlay_position()
        if not self.overlay.isVisible():
            self._on_overlay_umschalten()

    def _on_adapter_waehlen(self):
        dialog = QDialog()
        dialog.setWindowTitle("Netzwerkadapter")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Welche Verbindung soll angezeigt werden?"))

        auswahl = QComboBox()
        # Daten None = automatische Wahl (Standard)
        auswahl.addItem("Automatisch (empfohlen)", None)
        adapter = verfuegbare_adapter()
        aktuell = self.einstellungen["adapter_name"]
        if aktuell is not None and aktuell not in adapter:
            # z. B. gespeicherter Adapter, der gerade nicht existiert
            adapter.insert(0, aktuell)
        for name in adapter:
            auswahl.addItem(name, name)
        auswahl.setCurrentIndex(max(auswahl.findData(aktuell), 0))
        layout.addWidget(auswahl)
        layout.addWidget(_hinweis(
            "„Automatisch“ nimmt die aktive Verbindung (LAN oder WLAN) und wechselt "
            "selbst, wenn sie getrennt wird. Verbundene Adapter stehen oben."
        ))
        layout.addWidget(_knoepfe(dialog))

        if dialog.exec() == QDialog.DialogCode.Accepted:
            neuer_name = auswahl.currentData()
            if neuer_name != aktuell:
                self.einstellungen["adapter_name"] = neuer_name
                speichere_einstellungen(self.einstellungen)
                self.netzwerk = Netzwerkueberwachung(neuer_name)

    def _on_overlay_anpassen(self):
        alte_deckkraft = self.einstellungen["overlay_deckkraft_prozent"]
        alte_schrift = self.einstellungen["overlay_schriftgroesse"]

        dialog = QDialog()
        dialog.setWindowTitle("Anzeigefenster anpassen")
        layout = QVBoxLayout(dialog)

        beschriftung_deckkraft = QLabel()
        layout.addWidget(beschriftung_deckkraft)
        regler_deckkraft = QSlider(Qt.Orientation.Horizontal)
        regler_deckkraft.setRange(30, 100)
        regler_deckkraft.setValue(alte_deckkraft)
        layout.addWidget(regler_deckkraft)

        layout.addWidget(QLabel("Schriftgröße:"))
        feld_schrift = QSpinBox()
        feld_schrift.setRange(7, 16)
        feld_schrift.setSuffix(" pt")
        feld_schrift.setValue(alte_schrift)
        layout.addWidget(feld_schrift)
        layout.addWidget(_hinweis("Änderungen sind sofort am Anzeigefenster zu sehen."))

        def vorschau():
            beschriftung_deckkraft.setText(f"Deckkraft des Hintergrunds: {regler_deckkraft.value()} %")
            self.overlay.setze_stil(regler_deckkraft.value(), feld_schrift.value())

        regler_deckkraft.valueChanged.connect(vorschau)
        feld_schrift.valueChanged.connect(vorschau)
        vorschau()
        layout.addWidget(_knoepfe(dialog))

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.einstellungen["overlay_deckkraft_prozent"] = regler_deckkraft.value()
            self.einstellungen["overlay_schriftgroesse"] = feld_schrift.value()
            speichere_einstellungen(self.einstellungen)
        else:
            # Abbruch: Live-Vorschau wieder auf die alten Werte zurückdrehen
            self.overlay.setze_stil(alte_deckkraft, alte_schrift)

    def _on_farben_einstellen(self):
        dialog = QDialog()
        dialog.setWindowTitle("Icon-Farbe")
        layout = QVBoxLayout(dialog)

        radio_fest = QRadioButton("Immer dieselbe Farbe:")
        layout.addWidget(radio_fest)
        auswahl_farbe = QComboBox()
        for schluessel, anzeige in FARBNAMEN.items():
            auswahl_farbe.addItem(anzeige, schluessel)
        index = auswahl_farbe.findData(self.einstellungen["feste_farbe"])
        auswahl_farbe.setCurrentIndex(max(index, 0))
        layout.addWidget(auswahl_farbe)

        radio_speedtest = QRadioButton("Farbe nach dem letzten Speedtest-Ergebnis:")
        layout.addWidget(radio_speedtest)

        formular = QFormLayout()
        feld_gruen = QSpinBox()
        feld_gruen.setRange(1, 1000)
        feld_gruen.setSuffix(" MB/s")
        feld_orange = QSpinBox()
        feld_orange.setRange(1, 1000)
        feld_orange.setSuffix(" MB/s")
        feld_orange.setValue(self.einstellungen["schwelle_orange_mbps"])
        feld_gruen.setValue(
            max(self.einstellungen["schwelle_gruen_mbps"], feld_orange.value())
        )
        # Grün darf nie unter Orange rutschen - Minimum läuft mit
        feld_gruen.setMinimum(feld_orange.value())
        feld_orange.valueChanged.connect(feld_gruen.setMinimum)
        formular.addRow("Grün über:", feld_gruen)
        formular.addRow("Orange ab:", feld_orange)
        formular.addRow(QLabel("Darunter rot."))
        layout.addLayout(formular)
        if not self.einstellungen["urls"]:
            layout.addWidget(_hinweis(
                "Hinweis: Dafür muss unter Einstellungen → Speedtest eine Adresse "
                "eingetragen sein. Bis zum ersten Test bleibt das Icon grau."
            ))

        layout.addWidget(_hinweis("Grau bedeutet in beiden Fällen: gerade kein Datenverkehr."))

        def aktualisiere_aktivierung():
            speedtest_gewaehlt = radio_speedtest.isChecked()
            feld_gruen.setEnabled(speedtest_gewaehlt)
            feld_orange.setEnabled(speedtest_gewaehlt)
            auswahl_farbe.setEnabled(not speedtest_gewaehlt)

        radio_speedtest.toggled.connect(aktualisiere_aktivierung)
        if self.einstellungen["farbmodus"] == "fest":
            radio_fest.setChecked(True)
        else:
            radio_speedtest.setChecked(True)
        aktualisiere_aktivierung()
        layout.addWidget(_knoepfe(dialog))

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.einstellungen["farbmodus"] = "fest" if radio_fest.isChecked() else "speedtest"
            self.einstellungen["feste_farbe"] = auswahl_farbe.currentData()
            self.einstellungen["schwelle_gruen_mbps"] = feld_gruen.value()
            self.einstellungen["schwelle_orange_mbps"] = feld_orange.value()
            speichere_einstellungen(self.einstellungen)

    def _on_speedtest_einstellungen(self):
        """Ein Dialog für alles rund um den Speedtest: Adressen, Test beim
        Start und automatische Wiederholung."""
        dialog = QDialog()
        dialog.setWindowTitle("Speedtest")
        dialog.resize(480, 380)
        layout = QVBoxLayout(dialog)
        layout.addWidget(_hinweis(
            "Der Speedtest lädt eine Datei herunter (höchstens 10 Sekunden bzw. 100 MB) "
            "und misst dabei die Geschwindigkeit. Ohne Adresse findet kein Speedtest statt."
        ))
        layout.addWidget(QLabel("Adresse der Testdatei (eine pro Zeile, die erste erreichbare zählt):"))
        textfeld = QTextEdit()
        textfeld.setAcceptRichText(False)
        textfeld.setPlaceholderText(
            "z. B. https://beispiel.de/testdatei.zip\n"
            "oder \\\\Rechner\\Freigabe\\große-Datei.iso"
        )
        textfeld.setPlainText("\n".join(self.einstellungen["urls"]))
        layout.addWidget(textfeld)

        haken_start = QCheckBox("Beim Programmstart testen")
        haken_start.setChecked(self.einstellungen["autotest_aktiv"])
        layout.addWidget(haken_start)

        formular = QFormLayout()
        feld_intervall = QSpinBox()
        feld_intervall.setRange(0, 240)
        feld_intervall.setSuffix(" Minuten")
        feld_intervall.setSpecialValueText("nie")
        feld_intervall.setValue(self.einstellungen["autotest_intervall_minuten"])
        formular.addRow("Automatisch wiederholen alle:", feld_intervall)
        layout.addLayout(formular)

        def aktualisiere_aktivierung():
            hat_adresse = bool(textfeld.toPlainText().strip())
            haken_start.setEnabled(hat_adresse)
            feld_intervall.setEnabled(hat_adresse)

        textfeld.textChanged.connect(aktualisiere_aktivierung)
        aktualisiere_aktivierung()
        layout.addWidget(_knoepfe(dialog, QDialogButtonBox.StandardButton.Save))

        if dialog.exec() == QDialog.DialogCode.Accepted:
            zeilen = [z.strip() for z in textfeld.toPlainText().splitlines() if z.strip()]
            self.einstellungen["urls"] = zeilen
            self.einstellungen["autotest_aktiv"] = haken_start.isChecked()
            self.einstellungen["autotest_intervall_minuten"] = feld_intervall.value()
            speichere_einstellungen(self.einstellungen)

    def _on_overlay_verschoben(self, x, y):
        self.einstellungen["overlay_x"] = x
        self.einstellungen["overlay_y"] = y
        speichere_einstellungen(self.einstellungen)

    def _setze_overlay_position(self):
        x = self.einstellungen["overlay_x"]
        y = self.einstellungen["overlay_y"]
        if x is not None and y is not None:
            self.overlay.move(self.overlay.begrenzte_position(QPoint(x, y)))
            return
        bildschirm = QApplication.primaryScreen().availableGeometry()
        self.overlay.move(
            bildschirm.right() - self.overlay.width() - 4,
            bildschirm.bottom() - self.overlay.height() - 4,
        )

    def _on_autostart_umschalten(self, aktiv):
        autostart.setze_aktiv(aktiv)

    def _on_hilfe_anzeigen(self):
        e = self.einstellungen
        linkspeed = self.netzwerk.linkspeed_mbit()
        verbindung = (
            f"{linkspeed} Mbit/s zum Router – das ist nicht die Internetgeschwindigkeit"
            if linkspeed else "keine Verbindung"
        )
        if e["farbmodus"] == "fest":
            farbe = f"immer {FARBNAMEN.get(e['feste_farbe'], '?')}"
        else:
            farbe = (
                f"nach Speedtest: grün über {e['schwelle_gruen_mbps']} MB/s, "
                f"orange ab {e['schwelle_orange_mbps']} MB/s, sonst rot"
            )
        if not e["urls"]:
            speedtest = "nicht eingerichtet"
        elif self.letztes_speedtest_ergebnis is None:
            speedtest = "noch nicht gemessen"
        else:
            speedtest = f"{self.letztes_speedtest_ergebnis} MB/s"

        text = (
            f"<p><b>NetTacho {VERSION}</b> – zeigt die aktuelle Netzwerkgeschwindigkeit "
            "in der Taskleiste.</p>"
            "<p><b>So funktioniert's</b></p><ul>"
            "<li>Die Zahl im Icon ist der aktuelle Download in MB/s (Megabyte pro "
            "Sekunde; 1 MB/s ≈ 8 Mbit/s). Grau = gerade kein Datenverkehr, "
            "„--“ = keine Verbindung.</li>"
            "<li><b>Linksklick</b> auf das Icon blendet das Anzeigefenster ein/aus.</li>"
            "<li><b>Rechtsklick</b> auf Icon oder Anzeigefenster öffnet das Menü.</li>"
            "<li>Das Anzeigefenster lässt sich mit der Maus verschieben. Nicht mehr "
            "auffindbar? Einstellungen → „Anzeigefenster an Standardposition“.</li>"
            "<li>Icon nicht zu sehen? Pfeil ^ neben der Uhr anklicken und das Icon "
            "in die Taskleiste ziehen.</li></ul>"
            "<p><b>Aktueller Stand</b><br>"
            f"Netzwerkadapter: {escape(self.netzwerk.anzeigename)}<br>"
            f"Verbindung: {verbindung}<br>"
            f"Icon-Farbe: {farbe}<br>"
            f"Letzter Speedtest: {speedtest}</p>"
            f"<p>Ausführliche Hilfe, Fragen und Fehler melden:<br>"
            f"<a href='{PROJEKTSEITE}'>{PROJEKTSEITE}</a></p>"
            "<p>Kostenlos und quelloffen (MIT-Lizenz).</p>"
        )
        box = QMessageBox(QMessageBox.Icon.Information, "Hilfe & Info", "")
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(text)
        box.exec()

    def _laufende_threads(self):
        return [
            thread for thread in (self.speedtest_thread, self.verbraucher_thread)
            if thread is not None and thread.isRunning()
        ]

    def _on_beenden(self):
        # Laufende Hintergrund-Threads (Speedtest, Datenverbraucher) dürfen
        # beim Beenden nicht einfach zerstört werden - Qt bricht das
        # Programm sonst mit "QThread: Destroyed while thread is still
        # running" ab. Deshalb: sofort unsichtbar werden, den Speedtest
        # um Abbruch bitten und erst beenden, wenn alle Threads fertig sind.
        self.wird_beendet = True
        self.timer.stop()
        self.tray.setVisible(False)
        self.overlay.hide()
        if self.verbraucher_box is not None:
            self.verbraucher_box.hide()
        if self.speedtest_thread is not None:
            self.speedtest_thread.abbrechen()
        self._beende_wenn_threads_fertig()

    def _beende_wenn_threads_fertig(self):
        if self._laufende_threads():
            QTimer.singleShot(200, self._beende_wenn_threads_fertig)
            return
        QApplication.quit()


def _lade_qt_uebersetzung(app):
    """Deutsche Texte für Qt-eigene Knöpfe ("Abbrechen" statt "Cancel").
    In der .exe liegt die Datei unter uebersetzungen/ (siehe NetTacho.spec),
    beim Start aus dem Quellcode im Übersetzungsordner von PySide6."""
    for ordner in (
        ressourcen_pfad("uebersetzungen"),
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        uebersetzer = QTranslator(app)
        if uebersetzer.load("qtbase_de", ordner):
            app.installTranslator(uebersetzer)
            return


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(ressourcen_pfad("assets/icon.ico")))
    _lade_qt_uebersetzung(app)
    _ = NetTacho()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
