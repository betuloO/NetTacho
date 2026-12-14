"""
Alle Texte der Benutzeroberfläche in Englisch (Standard) und Deutsch.
Ohne Qt-Abhängigkeit, damit auch netzwerk.py (Fehlertexte, Adaptername)
sie nutzen kann.

Benutzung: t("schluessel") bzw. t("schluessel", wert=...) für Texte mit
Platzhaltern ({wert} wird per str.format ersetzt). Fehlt eine Übersetzung,
wird der englische Text verwendet.
"""

SPRACHEN = {"en": "English", "de": "Deutsch"}
STANDARD_SPRACHE = "en"

_aktuell = STANDARD_SPRACHE


def setze_sprache(code):
    global _aktuell
    _aktuell = code if code in SPRACHEN else STANDARD_SPRACHE


def aktuelle_sprache():
    return _aktuell


def t(schluessel, **werte):
    eintrag = TEXTE[schluessel]
    text = eintrag.get(_aktuell) or eintrag[STANDARD_SPRACHE]
    return text.format(**werte) if werte else text


TEXTE = {
    # ---------- Menü ----------
    "menue.wer_laedt": {"en": "Which app is downloading? …", "de": "Wer lädt gerade? …"},
    "menue.speedtest_starten": {"en": "Run speed test", "de": "Speedtest starten"},
    "menue.speedtest_laeuft": {"en": "Speed test running …", "de": "Speedtest läuft …"},
    "menue.speedtest_laeuft_wert": {
        "en": "Speed test running … {wert} MB/s",
        "de": "Speedtest läuft … {wert} MB/s",
    },
    "menue.fenster_aus": {"en": "Hide display window", "de": "Anzeigefenster ausblenden"},
    "menue.fenster_ein": {"en": "Show display window", "de": "Anzeigefenster einblenden"},
    "menue.einstellungen": {"en": "Settings", "de": "Einstellungen"},
    "menue.fenster_anpassen": {"en": "Customize display window …", "de": "Anzeigefenster anpassen …"},
    "menue.fenster_standardposition": {
        "en": "Move display window to default position",
        "de": "Anzeigefenster an Standardposition",
    },
    "menue.icon_farbe": {"en": "Icon color …", "de": "Icon-Farbe …"},
    "menue.adapter": {"en": "Network adapter …", "de": "Netzwerkadapter …"},
    "menue.speedtest": {"en": "Speed test …", "de": "Speedtest …"},
    "menue.autostart": {"en": "Start with Windows", "de": "Mit Windows starten"},
    # Absichtlich in beiden Sprachen, damit jeder den Punkt findet
    "menue.sprache": {"en": "Language / Sprache"},
    # "&&" = ein sichtbares "&" (ein einzelnes wäre ein Tastenkürzel-Zeichen)
    "menue.hilfe": {"en": "Help && info …", "de": "Hilfe && Info …"},
    "menue.beenden": {"en": "Quit", "de": "Beenden"},

    # ---------- Erster Start / Tooltip ----------
    "willkommen.titel": {"en": "NetTacho is running", "de": "NetTacho läuft"},
    "willkommen.text": {
        "en": "The number in the notification area shows the download speed in MB/s. "
              "Can't see the icon? Click the ^ arrow next to the clock and drag the icon "
              "onto the taskbar. Right-click opens the menu.",
        "de": "Die Zahl im Infobereich zeigt den Download in MB/s. Icon nicht zu sehen? "
              "Pfeil ^ neben der Uhr anklicken und das Icon in die Taskleiste ziehen. "
              "Rechtsklick öffnet das Menü.",
    },
    "tooltip.getrennt": {
        "en": "NetTacho – no connection ({adapter})",
        "de": "NetTacho – keine Verbindung ({adapter})",
    },
    "tooltip.speedtest": {"en": "Last speed test: {wert} MB/s", "de": "Letzter Speedtest: {wert} MB/s"},
    "tooltip.speedtest_laeuft": {"en": "Speed test running: {wert} MB/s", "de": "Speedtest läuft: {wert} MB/s"},
    "tooltip.link": {"en": "Link: {wert} Mbit/s", "de": "Verbindung: {wert} Mbit/s"},
    "tooltip.link_reduziert": {
        "en": "Link: {wert} Mbit/s (usually {ueblich})",
        "de": "Verbindung: {wert} Mbit/s (sonst {ueblich})",
    },

    # ---------- Warnung: Verbindungsgeschwindigkeit gefallen ----------
    "link.gefallen_titel": {"en": "Slower network connection", "de": "Langsamere Netzwerkverbindung"},
    "link.gefallen_text": {
        "en": "Link speed dropped from {alt} to {neu} Mbit/s ({adapter}). "
              "Check cable, switch or router.",
        "de": "Die Verbindungsgeschwindigkeit ist von {alt} auf {neu} Mbit/s gefallen "
              "({adapter}). Kabel, Switch oder Router prüfen.",
    },
    "link.normal_titel": {"en": "Network connection back to normal", "de": "Netzwerkverbindung wieder normal"},
    "link.normal_text": {
        "en": "Link speed is back at {neu} Mbit/s ({adapter}).",
        "de": "Die Verbindungsgeschwindigkeit ist wieder bei {neu} Mbit/s ({adapter}).",
    },

    # ---------- Speedtest-Meldungen ----------
    "speedtest.titel": {"en": "Speed test", "de": "Speedtest"},
    "speedtest.ergebnis": {
        "en": "{mbs} MB/s (approx. {mbit} Mbit/s)",
        "de": "{mbs} MB/s (ca. {mbit} Mbit/s)",
    },
    "speedtest.fehlgeschlagen": {"en": "Speed test failed", "de": "Speedtest fehlgeschlagen"},
    "speedtest.fehler_hinweis": {
        "en": "{fehler}\nCheck the address under Settings → Speed test.",
        "de": "{fehler}\nAdresse prüfen unter Einstellungen → Speedtest.",
    },
    "speedtest.nichts_erreichbar": {"en": "No address reachable.", "de": "Keine Adresse erreichbar."},

    # ---------- Fehlertexte aus netzwerk.py ----------
    "fehler.keine_adresse": {
        "en": "No speed test address entered.",
        "de": "Keine Speedtest-Adresse eingetragen.",
    },
    "fehler.abgebrochen_nutzer": {"en": "Cancelled.", "de": "Abgebrochen."},
    "fehler.keine_daten": {"en": "no data received", "de": "keine Daten empfangen"},
    "fehler.http": {"en": "the server reports error {code}", "de": "der Server meldet Fehler {code}"},
    "fehler.ungueltig": {
        "en": "invalid address (it must start with https:// or \\\\)",
        "de": "ungültige Adresse (sie muss mit https:// oder \\\\ beginnen)",
    },
    "fehler.nicht_gefunden": {"en": "file not found", "de": "Datei nicht gefunden"},
    "fehler.kein_zugriff": {"en": "no access to the file", "de": "kein Zugriff auf die Datei"},
    "fehler.server_nicht_erreichbar": {"en": "server not reachable", "de": "Server nicht erreichbar"},
    "fehler.keine_antwort": {
        "en": "no response – check your internet connection",
        "de": "keine Antwort – Internetverbindung prüfen",
    },
    "fehler.nicht_erreichbar": {"en": "not reachable", "de": "nicht erreichbar"},
    "fehler.abgebrochen": {"en": "download aborted", "de": "Download abgebrochen"},

    # ---------- Adaptername (netzwerk.py) ----------
    "adapter.anzeige_auto": {"en": "{name} (automatic)", "de": "{name} (automatisch)"},
    "adapter.keiner": {"en": "no adapter found", "de": "kein Adapter gefunden"},

    # ---------- "Wer lädt gerade?" ----------
    "verbraucher.titel": {"en": "Which app is downloading?", "de": "Wer lädt gerade?"},
    "verbraucher.messe": {
        "en": "Measuring for 3 seconds which programs are using data …",
        "de": "Messe 3 Sekunden lang, welche Programme gerade Daten laden …",
    },
    "verbraucher.nichts": {
        "en": "No program is using a noticeable amount of data right now.\n\n"
              "Tip: Run it again while the download is in progress.",
        "de": "Gerade lädt kein Programm nennenswert Daten.\n\n"
              "Tipp: Erneut ausführen, während der Download läuft.",
    },
    "verbraucher.kopf": {
        "en": "These programs are using the most data right now:",
        "de": "Diese Programme laden gerade am meisten:",
    },
    "verbraucher.fuss": {
        "en": "Estimate over 3 seconds. Disk access of these programs is counted as well – "
              "the Windows Resource Monitor shows exact values.",
        "de": "Schätzwert über 3 Sekunden. Mitgezählt werden auch Festplattenzugriffe dieser "
              "Programme – genaue Werte zeigt der Ressourcenmonitor von Windows.",
    },

    # ---------- Dialog Netzwerkadapter ----------
    "adapter.titel": {"en": "Network adapter", "de": "Netzwerkadapter"},
    "adapter.frage": {
        "en": "Which connection should be shown?",
        "de": "Welche Verbindung soll angezeigt werden?",
    },
    "adapter.automatisch": {"en": "Automatic (recommended)", "de": "Automatisch (empfohlen)"},
    "adapter.hinweis": {
        "en": "“Automatic” uses the active connection (Ethernet or Wi-Fi) and switches by "
              "itself when it is disconnected. Connected adapters are listed first.",
        "de": "„Automatisch“ nimmt die aktive Verbindung (LAN oder WLAN) und wechselt selbst, "
              "wenn sie getrennt wird. Verbundene Adapter stehen oben.",
    },

    # ---------- Dialog Anzeigefenster ----------
    "fenster.titel": {"en": "Customize display window", "de": "Anzeigefenster anpassen"},
    "fenster.deckkraft": {
        "en": "Background opacity: {wert} %",
        "de": "Deckkraft des Hintergrunds: {wert} %",
    },
    "fenster.schrift": {"en": "Font size:", "de": "Schriftgröße:"},
    "fenster.hinweis": {
        "en": "Changes are visible immediately on the display window.",
        "de": "Änderungen sind sofort am Anzeigefenster zu sehen.",
    },

    # ---------- Dialog Icon-Farbe ----------
    "farbe.titel": {"en": "Icon color", "de": "Icon-Farbe"},
    "farbe.fest": {"en": "Always the same color:", "de": "Immer dieselbe Farbe:"},
    "farbe.speedtest": {
        "en": "Color based on the last speed test result:",
        "de": "Farbe nach dem letzten Speedtest-Ergebnis:",
    },
    "farbe.gruen_ueber": {"en": "Green above:", "de": "Grün über:"},
    "farbe.orange_ab": {"en": "Orange from:", "de": "Orange ab:"},
    "farbe.darunter": {"en": "Below that: red.", "de": "Darunter rot."},
    "farbe.hinweis_keine_adresse": {
        "en": "Note: This requires a speed test address under Settings → Speed test. "
              "The icon stays gray until the first test.",
        "de": "Hinweis: Dafür muss unter Einstellungen → Speedtest eine Adresse eingetragen "
              "sein. Bis zum ersten Test bleibt das Icon grau.",
    },
    "farbe.hinweis_grau": {
        "en": "In both cases, gray means: no data traffic right now.",
        "de": "Grau bedeutet in beiden Fällen: gerade kein Datenverkehr.",
    },
    "farbe.weiss": {"en": "White", "de": "Weiß"},
    "farbe.gruen": {"en": "Green", "de": "Grün"},
    "farbe.orange": {"en": "Orange", "de": "Orange"},
    "farbe.rot": {"en": "Red", "de": "Rot"},

    # ---------- Dialog Speedtest ----------
    "speedtest_dialog.titel": {"en": "Speed test", "de": "Speedtest"},
    "speedtest_dialog.erklaerung": {
        "en": "The speed test downloads a file (max. 10 seconds or 250 MB) and measures the "
              "speed. Without an address, no speed test takes place. Best use a file of at "
              "least 100 MB – with smaller files, fast connections are measured too low.",
        "de": "Der Speedtest lädt eine Datei herunter (höchstens 10 Sekunden bzw. 250 MB) und "
              "misst dabei die Geschwindigkeit. Ohne Adresse findet kein Speedtest statt. "
              "Am besten eine Datei mit mindestens 100 MB verwenden – bei kleineren Dateien "
              "werden schnelle Leitungen zu langsam gemessen.",
    },
    "speedtest_dialog.datenverbrauch": {
        "en": "Note: every test uses data – on fast connections up to 250 MB. Repeating it "
              "every 30 minutes can add up to 12 GB a day. With a limited data plan (e.g. "
              "mobile hotspot), better leave automatic tests off.",
        "de": "Hinweis: Jeder Test verbraucht Datenvolumen – bei schnellen Leitungen bis zu "
              "250 MB. Alle 30 Minuten wiederholt, können das bis zu 12 GB am Tag sein. Bei "
              "begrenztem Datenvolumen (z. B. mobiler Hotspot) automatische Tests besser "
              "ausgeschaltet lassen.",
    },
    "speedtest_dialog.adresse": {
        "en": "Address of the test file (one per line, the first reachable one is used):",
        "de": "Adresse der Testdatei (eine pro Zeile, die erste erreichbare zählt):",
    },
    "speedtest_dialog.platzhalter": {
        "en": "e.g. https://example.com/testfile.zip\nor \\\\computer\\share\\large-file.iso",
        "de": "z. B. https://beispiel.de/testdatei.zip\noder \\\\Rechner\\Freigabe\\große-Datei.iso",
    },
    "speedtest_dialog.beim_start": {"en": "Test at program start", "de": "Beim Programmstart testen"},
    "speedtest_dialog.wiederholen": {
        "en": "Repeat automatically every:",
        "de": "Automatisch wiederholen alle:",
    },
    "speedtest_dialog.minuten": {"en": " minutes", "de": " Minuten"},
    "speedtest_dialog.nie": {"en": "never", "de": "nie"},

    # ---------- Hilfe & Info ----------
    "hilfe.titel": {"en": "Help & info", "de": "Hilfe & Info"},
    "hilfe.verbindung": {
        "en": "{wert} Mbit/s to the router/switch (shows 100 instead of the usual 1000? "
              "Then check cable, switch or router)",
        "de": "{wert} Mbit/s zum Router/Switch (zeigt es 100 statt der üblichen 1000, "
              "Kabel, Switch oder Router prüfen)",
    },
    "hilfe.keine_verbindung": {"en": "no connection", "de": "keine Verbindung"},
    "hilfe.farbe_fest": {"en": "always {farbe}", "de": "immer {farbe}"},
    "hilfe.farbe_speedtest": {
        "en": "by speed test: green above {gruen} MB/s, orange from {orange} MB/s, otherwise red",
        "de": "nach Speedtest: grün über {gruen} MB/s, orange ab {orange} MB/s, sonst rot",
    },
    "hilfe.speedtest_nicht_eingerichtet": {"en": "not set up", "de": "nicht eingerichtet"},
    "hilfe.speedtest_noch_nicht": {"en": "not measured yet", "de": "noch nicht gemessen"},
    "hilfe.text": {
        "en": "<p><b>NetTacho {version}</b> – shows your current network speed in the taskbar.</p>"
              "<p><b>How it works</b></p><ul>"
              "<li>The number in the icon is the current download speed in MB/s (megabytes "
              "per second; 1 MB/s ≈ 8 Mbit/s). Gray = no data traffic right now, "
              "“--” = no connection.</li>"
              "<li><b>Left-click</b> the icon to show/hide the display window.</li>"
              "<li><b>Right-click</b> the icon or the display window to open the menu.</li>"
              "<li>Drag the display window with the mouse. Lost it? Settings → "
              "“Move display window to default position”.</li>"
              "<li>Can't see the icon? Click the ^ arrow next to the clock and drag the icon "
              "onto the taskbar.</li></ul>"
              "<p><b>Current status</b><br>"
              "Network adapter: {adapter}<br>"
              "Connection: {verbindung}<br>"
              "Icon color: {farbe}<br>"
              "Last speed test: {speedtest}</p>"
              "<p>Detailed help, questions and bug reports:<br>"
              "<a href='{link}'>{link}</a></p>"
              "<p>Free and open source (MIT license).</p>",
        "de": "<p><b>NetTacho {version}</b> – zeigt die aktuelle Netzwerkgeschwindigkeit in der "
              "Taskleiste.</p>"
              "<p><b>So funktioniert's</b></p><ul>"
              "<li>Die Zahl im Icon ist der aktuelle Download in MB/s (Megabyte pro Sekunde; "
              "1 MB/s ≈ 8 Mbit/s). Grau = gerade kein Datenverkehr, „--“ = keine Verbindung.</li>"
              "<li><b>Linksklick</b> auf das Icon blendet das Anzeigefenster ein/aus.</li>"
              "<li><b>Rechtsklick</b> auf Icon oder Anzeigefenster öffnet das Menü.</li>"
              "<li>Das Anzeigefenster lässt sich mit der Maus verschieben. Nicht mehr "
              "auffindbar? Einstellungen → „Anzeigefenster an Standardposition“.</li>"
              "<li>Icon nicht zu sehen? Pfeil ^ neben der Uhr anklicken und das Icon in die "
              "Taskleiste ziehen.</li></ul>"
              "<p><b>Aktueller Stand</b><br>"
              "Netzwerkadapter: {adapter}<br>"
              "Verbindung: {verbindung}<br>"
              "Icon-Farbe: {farbe}<br>"
              "Letzter Speedtest: {speedtest}</p>"
              "<p>Ausführliche Hilfe, Fragen und Fehler melden:<br>"
              "<a href='{link}'>{link}</a></p>"
              "<p>Kostenlos und quelloffen (MIT-Lizenz).</p>",
    },
}
