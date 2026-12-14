"""
NetTacho - Einstiegspunkt. Baut Tray-Icon, Overlay-Fenster ("Anzeigefenster")
und Kontextmenü zusammen und steuert den 1-Sekunden-Takt, der Netzwerk-
werte misst, das Tray-Icon neu zeichnet und das Overlay aktualisiert.

Alle sichtbaren Texte kommen aus texte.py (Englisch Standard, Deutsch
wählbar unter Settings → Language / Sprache).
"""

import sys
import time
from html import escape

from PySide6.QtCore import QLibraryInfo, QLocale, QPoint, Qt, QTimer, QTranslator
from PySide6.QtGui import QAction, QActionGroup, QIcon
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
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
import texte
from einstellungen import lade_einstellungen, speichere_einstellungen
from netzwerk import Netzwerkueberwachung, verfuegbare_adapter
from overlay_widget import OverlayFenster
from pfade import ressourcen_pfad
from speedtest_thread import SpeedtestThread
from symbol_icon import FESTE_FARBEN, erzeuge_tray_icon
from texte import t
from verbraucher_thread import VerbraucherThread

VERSION = "1.0.0"
PROJEKTSEITE = "https://github.com/betuloO/NetTacho"

# Reihenfolge der Auswahl im Dialog "Icon-Farbe" (Schlüssel aus FESTE_FARBEN)
FARB_SCHLUESSEL = ["weiss", "gruen", "orange", "rot"]

# Übliche Stufen kabelgebundener Verbindungen (Mbit/s). Nur bei diesen Werten
# wird vor einem Abfall gewarnt: WLAN-Raten schwanken ständig (z. B. 866,
# 585, 1201) und würden sonst dauernd Meldungen auslösen.
LAN_STUFEN = {10, 100, 1000, 2500, 5000, 10000}

_qt_uebersetzer = None


def wende_qt_uebersetzung_an(app, sprache):
    """Übersetzung der Qt-eigenen Texte (z. B. "Abbrechen" statt "Cancel").
    Englisch braucht keine. In der .exe liegt die Datei unter uebersetzungen/
    (siehe NetTacho.spec), beim Start aus dem Quellcode im Übersetzungsordner
    von PySide6."""
    global _qt_uebersetzer
    if _qt_uebersetzer is not None:
        app.removeTranslator(_qt_uebersetzer)
        _qt_uebersetzer = None
    if sprache == "en":
        return
    for ordner in (
        ressourcen_pfad("uebersetzungen"),
        QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
    ):
        uebersetzer = QTranslator(app)
        if uebersetzer.load(f"qtbase_{sprache}", ordner):
            app.installTranslator(uebersetzer)
            _qt_uebersetzer = uebersetzer
            return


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


class _Dezimalfeld(QDoubleSpinBox):
    """Zahlenfeld, das Komma UND Punkt als Dezimaltrenner annimmt: Der
    Ziffernblock deutscher Tastaturen liefert immer ein Komma, auch wenn
    das Programm auf Englisch läuft - sonst würde "0,5" als 5 gelesen.
    Tausendertrennzeichen sind dafür abgeschaltet (Werte bis 1000)."""

    def _vereinheitliche(self, text):
        trenner = self.locale().decimalPoint()
        return text.replace(",", trenner).replace(".", trenner)

    def validate(self, text, position):
        return super().validate(self._vereinheitliche(text), position)

    def valueFromText(self, text):
        return super().valueFromText(self._vereinheitliche(text))


class NetTacho:
    def __init__(self):
        self.einstellungen = lade_einstellungen()
        # Eigene Kopie: lade_einstellungen() kopiert nur flach, das Dict käme
        # sonst direkt aus STANDARD_EINSTELLUNGEN und würde dort mitverändert.
        self.einstellungen["link_hoechstwerte"] = dict(self.einstellungen["link_hoechstwerte"])
        # Adapter, für die gerade die Warnung "langsamer" gilt (nur einmal melden)
        self.link_reduziert = set()
        texte.setze_sprache(self.einstellungen["sprache"])
        wende_qt_uebersetzung_an(QApplication.instance(), texte.aktuelle_sprache())
        self.netzwerk = Netzwerkueberwachung(self.einstellungen["adapter_name"])

        self.letztes_speedtest_ergebnis = None
        self.speedtest_laeuft = False
        self.speedtest_manuell = False
        self.speedtest_zwischenwert = None  # Live-Wert während eines Tests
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
        self.menu.aboutToShow.connect(self._vor_menue_anzeige)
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
        """Baut das Menü (neu) auf - auch nach einem Sprachwechsel."""
        self.menu.clear()

        # Oben: was man im Alltag braucht
        self.eintrag_verbraucher = self.menu.addAction(t("menue.wer_laedt"))
        self.eintrag_verbraucher.triggered.connect(self._on_verbraucher_anzeigen)
        self.eintrag_verbraucher.setEnabled(
            self.verbraucher_thread is None or not self.verbraucher_thread.isRunning()
        )

        # Nur sichtbar, wenn eine Speedtest-Adresse eingetragen ist (siehe
        # _vor_menue_anzeige) - sonst wäre es ein Eintrag, der nichts tut.
        self.eintrag_speedtest = self.menu.addAction("")
        self.eintrag_speedtest.triggered.connect(lambda: self._starte_speedtest(manuell=True))
        self._aktualisiere_speedtest_menutext()

        self.menu.addSeparator()

        self.eintrag_overlay = self.menu.addAction("")
        self.eintrag_overlay.triggered.connect(self._on_overlay_umschalten)
        self._aktualisiere_overlay_menutext()

        self.menu.addSeparator()

        # Alles, was man einmal einstellt und dann vergisst
        einstellungen = self.menu.addMenu(t("menue.einstellungen"))
        einstellungen.addAction(t("menue.fenster_anpassen")).triggered.connect(
            self._on_overlay_anpassen
        )
        einstellungen.addAction(t("menue.fenster_standardposition")).triggered.connect(
            self._on_position_zuruecksetzen
        )
        einstellungen.addSeparator()
        einstellungen.addAction(t("menue.icon_farbe")).triggered.connect(self._on_farben_einstellen)
        einstellungen.addAction(t("menue.adapter")).triggered.connect(self._on_adapter_waehlen)
        einstellungen.addAction(t("menue.speedtest")).triggered.connect(self._on_speedtest_einstellungen)
        einstellungen.addSeparator()

        sprachmenue = einstellungen.addMenu(t("menue.sprache"))
        gruppe = QActionGroup(sprachmenue)
        for code, name in texte.SPRACHEN.items():
            aktion = QAction(name, gruppe)
            aktion.setCheckable(True)
            aktion.setChecked(code == texte.aktuelle_sprache())
            # Verzögert: Der Wechsel baut das Menü neu auf - das darf nicht
            # passieren, während Qt noch das Signal dieser Aktion abarbeitet.
            aktion.triggered.connect(
                lambda _=False, c=code: QTimer.singleShot(0, lambda: self._on_sprache_gewaehlt(c))
            )
            sprachmenue.addAction(aktion)

        self.eintrag_autostart = QAction(t("menue.autostart"), einstellungen)
        self.eintrag_autostart.setCheckable(True)
        self.eintrag_autostart.triggered.connect(self._on_autostart_umschalten)
        einstellungen.addAction(self.eintrag_autostart)

        self.menu.addAction(t("menue.hilfe")).triggered.connect(self._on_hilfe_anzeigen)
        self.menu.addAction(t("menue.beenden")).triggered.connect(self._on_beenden)

    def _vor_menue_anzeige(self):
        self.eintrag_autostart.setChecked(autostart.ist_aktiv())
        self.eintrag_speedtest.setVisible(bool(self.einstellungen["urls"]))

    def _aktualisiere_overlay_menutext(self):
        schluessel = "menue.fenster_aus" if self.overlay.isVisible() else "menue.fenster_ein"
        self.eintrag_overlay.setText(t(schluessel))

    def _aktualisiere_speedtest_menutext(self):
        laeuft = self.speedtest_laeuft
        self.eintrag_speedtest.setEnabled(not laeuft)
        if not laeuft:
            text = t("menue.speedtest_starten")
        elif self.speedtest_zwischenwert is None:
            text = t("menue.speedtest_laeuft")
        else:
            text = t("menue.speedtest_laeuft_wert", wert=self.speedtest_zwischenwert)
        self.eintrag_speedtest.setText(text)

    def _on_sprache_gewaehlt(self, code):
        if code == texte.aktuelle_sprache():
            return
        self.einstellungen["sprache"] = code
        speichere_einstellungen(self.einstellungen)
        texte.setze_sprache(code)
        wende_qt_uebersetzung_an(QApplication.instance(), code)
        self._baue_menu()

    def _zeige_willkommen(self):
        # Windows 11 legt neue Tray-Icons zunächst in den Überlaufbereich (^) -
        # ohne diesen Hinweis wäre die Hauptanzeige für Neulinge unsichtbar.
        self.tray.showMessage(
            t("willkommen.titel"),
            t("willkommen.text"),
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
            self.tray.setToolTip(t("tooltip.getrennt", adapter=self.netzwerk.anzeigename))
        else:
            zeilen = ["NetTacho", f"↓ {werte.runter_mb:.2f}   ↑ {werte.hoch_mb:.2f} MB/s"]
            if werte.linkspeed_mbit:
                ueblich = self.einstellungen["link_hoechstwerte"].get(self.netzwerk.adaptername)
                if self.netzwerk.adaptername in self.link_reduziert and ueblich:
                    zeilen.append(t("tooltip.link_reduziert", wert=werte.linkspeed_mbit, ueblich=ueblich))
                else:
                    zeilen.append(t("tooltip.link", wert=werte.linkspeed_mbit))
            if self.speedtest_laeuft and self.speedtest_zwischenwert is not None:
                zeilen.append(t("tooltip.speedtest_laeuft", wert=self.speedtest_zwischenwert))
            elif self.letztes_speedtest_ergebnis is not None:
                zeilen.append(t("tooltip.speedtest", wert=self.letztes_speedtest_ergebnis))
            self.tray.setToolTip("\n".join(zeilen))

        self._pruefe_linkspeed(werte)
        self._pruefe_automatische_wiederholung()

    def _pruefe_linkspeed(self, werte):
        """Warnt, wenn die Verbindungsgeschwindigkeit eines LAN-Adapters unter
        den höchsten bisher gesehenen Wert fällt (z. B. Switch handelt nur
        noch 100 statt 1000 Mbit/s aus), und meldet, wenn sie wieder normal
        ist. Der Höchstwert wird gespeichert, damit die Warnung auch greift,
        wenn die Verbindung schon beim Programmstart langsamer ist."""
        adapter = self.netzwerk.adaptername
        aktuell = werte.linkspeed_mbit
        if not werte.verbunden or not adapter or aktuell not in LAN_STUFEN:
            return
        hoechstwerte = self.einstellungen["link_hoechstwerte"]
        hoechst = hoechstwerte.get(adapter)
        if hoechst is None or aktuell > hoechst:
            hoechstwerte[adapter] = aktuell
            speichere_einstellungen(self.einstellungen)
            hoechst = aktuell
        if aktuell < hoechst and adapter not in self.link_reduziert:
            self.link_reduziert.add(adapter)
            self.tray.showMessage(
                t("link.gefallen_titel"),
                t("link.gefallen_text", alt=hoechst, neu=aktuell, adapter=adapter),
                QSystemTrayIcon.MessageIcon.Warning,
            )
        elif aktuell == hoechst and adapter in self.link_reduziert:
            self.link_reduziert.discard(adapter)
            self.tray.showMessage(
                t("link.normal_titel"),
                t("link.normal_text", neu=aktuell, adapter=adapter),
                QSystemTrayIcon.MessageIcon.Information,
            )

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
        self.speedtest_zwischenwert = None
        self._aktualisiere_speedtest_menutext()
        self.speedtest_thread = SpeedtestThread(self.einstellungen["urls"])
        self.speedtest_thread.ergebnis_bereit.connect(self._on_speedtest_fertig)
        self.speedtest_thread.zwischenstand.connect(self._on_speedtest_zwischenstand)
        self.speedtest_thread.start()

    def _on_speedtest_zwischenstand(self, wert):
        # Live-Anzeige, damit ein 10-Sekunden-Test auf langsamer Leitung
        # nicht wie "hängt" wirkt (Tooltip übernimmt ihn im nächsten Takt)
        if self.speedtest_laeuft:
            self.speedtest_zwischenwert = wert
            self._aktualisiere_speedtest_menutext()

    def _on_speedtest_fertig(self, ergebnis, fehler):
        if ergebnis is not None:
            self.letztes_speedtest_ergebnis = ergebnis
        self.letzter_speedtest_zeitpunkt = time.monotonic()
        self.speedtest_laeuft = False
        self.speedtest_zwischenwert = None
        self._aktualisiere_speedtest_menutext()
        # Meldung nur beim manuellen Test - automatische Wiederholungen
        # sollen nicht alle paar Minuten eine Benachrichtigung auslösen.
        if not self.speedtest_manuell or self.wird_beendet:
            return
        if ergebnis is not None:
            # 1 MB/s (MiB/s) = 8,39 Mbit/s - Anbieter werben in Mbit/s
            self.tray.showMessage(
                t("speedtest.titel"),
                t("speedtest.ergebnis", mbs=ergebnis, mbit=round(ergebnis * 8.39, 1)),
                QSystemTrayIcon.MessageIcon.Information,
            )
        else:
            self.tray.showMessage(
                t("speedtest.fehlgeschlagen"),
                t("speedtest.fehler_hinweis", fehler=fehler or t("speedtest.nichts_erreichbar")),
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
            self.verbraucher_box = QMessageBox()
            self.verbraucher_box.setIcon(QMessageBox.Icon.Information)
            self.verbraucher_box.setWindowModality(Qt.WindowModality.NonModal)
        self.verbraucher_box.setWindowTitle(t("verbraucher.titel"))
        self.verbraucher_box.setText(text)
        self.verbraucher_box.show()
        self.verbraucher_box.raise_()
        self.verbraucher_box.activateWindow()

    def _on_verbraucher_anzeigen(self):
        if self.verbraucher_thread is not None and self.verbraucher_thread.isRunning():
            return
        self.eintrag_verbraucher.setEnabled(False)
        self._zeige_verbraucher_box(t("verbraucher.messe"))
        self.verbraucher_thread = VerbraucherThread()
        self.verbraucher_thread.ergebnis_bereit.connect(self._on_verbraucher_fertig)
        self.verbraucher_thread.start()

    def _on_verbraucher_fertig(self, eintraege):
        self.eintrag_verbraucher.setEnabled(True)
        if self.wird_beendet:
            return
        if not eintraege:
            text = t("verbraucher.nichts")
        else:
            zeilen = [f"{name}:   {rate:.2f} MB/s" for name, rate, _ in eintraege]
            text = (
                t("verbraucher.kopf") + "\n\n" + "\n".join(zeilen)
                + "\n\n" + t("verbraucher.fuss")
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
        dialog.setWindowTitle(t("adapter.titel"))
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(t("adapter.frage")))

        auswahl = QComboBox()
        # Daten None = automatische Wahl (Standard)
        auswahl.addItem(t("adapter.automatisch"), None)
        adapter = verfuegbare_adapter()
        aktuell = self.einstellungen["adapter_name"]
        if aktuell is not None and aktuell not in adapter:
            # z. B. gespeicherter Adapter, der gerade nicht existiert
            adapter.insert(0, aktuell)
        for name in adapter:
            auswahl.addItem(name, name)
        auswahl.setCurrentIndex(max(auswahl.findData(aktuell), 0))
        layout.addWidget(auswahl)
        layout.addWidget(_hinweis(t("adapter.hinweis")))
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
        dialog.setWindowTitle(t("fenster.titel"))
        layout = QVBoxLayout(dialog)

        beschriftung_deckkraft = QLabel()
        layout.addWidget(beschriftung_deckkraft)
        regler_deckkraft = QSlider(Qt.Orientation.Horizontal)
        regler_deckkraft.setRange(30, 100)
        regler_deckkraft.setValue(alte_deckkraft)
        layout.addWidget(regler_deckkraft)

        layout.addWidget(QLabel(t("fenster.schrift")))
        feld_schrift = QSpinBox()
        feld_schrift.setRange(7, 16)
        feld_schrift.setSuffix(" pt")
        feld_schrift.setValue(alte_schrift)
        layout.addWidget(feld_schrift)
        layout.addWidget(_hinweis(t("fenster.hinweis")))

        def vorschau():
            beschriftung_deckkraft.setText(t("fenster.deckkraft", wert=regler_deckkraft.value()))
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
        dialog.setWindowTitle(t("farbe.titel"))
        layout = QVBoxLayout(dialog)

        radio_fest = QRadioButton(t("farbe.fest"))
        layout.addWidget(radio_fest)
        auswahl_farbe = QComboBox()
        for schluessel in FARB_SCHLUESSEL:
            auswahl_farbe.addItem(t(f"farbe.{schluessel}"), schluessel)
        index = auswahl_farbe.findData(self.einstellungen["feste_farbe"])
        auswahl_farbe.setCurrentIndex(max(index, 0))
        layout.addWidget(auswahl_farbe)

        radio_speedtest = QRadioButton(t("farbe.speedtest"))
        layout.addWidget(radio_speedtest)

        formular = QFormLayout()

        def schwellenfeld():
            # Kommazahlen mit "mitwachsender" Schrittweite: unter 1 MB/s in
            # 0,1er-Schritten (langsame Leitungen, z. B. 6-Mbit-DSL ≈ 0,7 MB/s),
            # darüber in ganzen bzw. größeren Schritten.
            # Die Einheit steht bewusst NICHT im Feld (setSuffix): Klickt man
            # hinter die Zahl, landet der Cursor sonst im geschützten " MB/s"
            # und Backspace/Tippen scheinen nicht zu funktionieren.
            feld = _Dezimalfeld()
            feld.setDecimals(1)
            feld.setRange(0.1, 1000)
            feld.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
            # Zu kleine/große Eingabe auf den nächsten erlaubten Wert setzen
            # (z. B. Grün unter Orange getippt -> Orange-Wert) statt zurückspringen
            feld.setCorrectionMode(QAbstractSpinBox.CorrectionMode.CorrectToNearestValue)
            # Zahlenformat nach Programmsprache, nicht nach Windows-Einstellung
            # (sonst stünde in der englischen Oberfläche "15,0")
            sprache = QLocale.Language.German if texte.aktuelle_sprache() == "de" else QLocale.Language.English
            gebietsschema = QLocale(sprache)
            gebietsschema.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
            feld.setLocale(gebietsschema)
            return feld

        def mit_einheit(feld):
            zeile = QHBoxLayout()
            zeile.addWidget(feld)
            zeile.addWidget(QLabel("MB/s"))
            zeile.addStretch()
            return zeile

        feld_gruen = schwellenfeld()
        feld_orange = schwellenfeld()
        feld_orange.setValue(self.einstellungen["schwelle_orange_mbps"])
        feld_gruen.setValue(
            max(self.einstellungen["schwelle_gruen_mbps"], feld_orange.value())
        )
        # Grün darf nie unter Orange rutschen - Minimum läuft mit
        feld_gruen.setMinimum(feld_orange.value())
        feld_orange.valueChanged.connect(feld_gruen.setMinimum)
        formular.addRow(t("farbe.gruen_ueber"), mit_einheit(feld_gruen))
        formular.addRow(t("farbe.orange_ab"), mit_einheit(feld_orange))
        formular.addRow(QLabel(t("farbe.darunter")))
        layout.addLayout(formular)
        if not self.einstellungen["urls"]:
            layout.addWidget(_hinweis(t("farbe.hinweis_keine_adresse")))
        layout.addWidget(_hinweis(t("farbe.hinweis_grau")))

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
        dialog.setWindowTitle(t("speedtest_dialog.titel"))
        dialog.resize(480, 440)
        layout = QVBoxLayout(dialog)
        layout.addWidget(_hinweis(t("speedtest_dialog.erklaerung")))
        layout.addWidget(QLabel(t("speedtest_dialog.adresse")))
        textfeld = QTextEdit()
        textfeld.setAcceptRichText(False)
        textfeld.setPlaceholderText(t("speedtest_dialog.platzhalter"))
        textfeld.setPlainText("\n".join(self.einstellungen["urls"]))
        layout.addWidget(textfeld)

        haken_start = QCheckBox(t("speedtest_dialog.beim_start"))
        haken_start.setChecked(self.einstellungen["autotest_aktiv"])
        layout.addWidget(haken_start)

        formular = QFormLayout()
        feld_intervall = QSpinBox()
        feld_intervall.setRange(0, 240)
        feld_intervall.setSuffix(t("speedtest_dialog.minuten"))
        feld_intervall.setSpecialValueText(t("speedtest_dialog.nie"))
        feld_intervall.setValue(self.einstellungen["autotest_intervall_minuten"])
        formular.addRow(t("speedtest_dialog.wiederholen"), feld_intervall)
        layout.addLayout(formular)
        layout.addWidget(_hinweis(t("speedtest_dialog.datenverbrauch")))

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
            t("hilfe.verbindung", wert=linkspeed) if linkspeed else t("hilfe.keine_verbindung")
        )
        if e["farbmodus"] == "fest":
            farbe = t("hilfe.farbe_fest", farbe=t(f"farbe.{e['feste_farbe']}"))
        else:
            farbe = t(
                "hilfe.farbe_speedtest",
                # :g zeigt 15 statt 15.0, aber 0.5 bleibt 0.5
                gruen=f'{e["schwelle_gruen_mbps"]:g}', orange=f'{e["schwelle_orange_mbps"]:g}',
            )
        if not e["urls"]:
            speedtest = t("hilfe.speedtest_nicht_eingerichtet")
        elif self.letztes_speedtest_ergebnis is None:
            speedtest = t("hilfe.speedtest_noch_nicht")
        else:
            speedtest = f"{self.letztes_speedtest_ergebnis} MB/s"

        text = t(
            "hilfe.text",
            version=VERSION,
            adapter=escape(self.netzwerk.anzeigename),
            verbindung=verbindung,
            farbe=farbe,
            speedtest=speedtest,
            link=PROJEKTSEITE,
        )
        box = QMessageBox(QMessageBox.Icon.Information, t("hilfe.titel"), "")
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


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(ressourcen_pfad("assets/icon.ico")))
    _ = NetTacho()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
