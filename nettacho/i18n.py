"""
All user-interface texts in English (default) and German.

Has no Qt dependency, so non-GUI modules (network.py, speedtest.py) can use it
for error messages and adapter names as well.

Usage: ``t("key")`` or ``t("key", value=...)`` for texts with placeholders
(``{value}`` is filled in via ``str.format``). If a translation is missing, the
English text is used.

Adding a language: add its code to ``LANGUAGES`` and an entry for that code to
every text below (``tests/test_i18n.py`` checks that nothing is missing).
"""

LANGUAGES = {"en": "English", "de": "Deutsch"}
DEFAULT_LANGUAGE = "en"

_current = DEFAULT_LANGUAGE


def set_language(code):
    global _current
    _current = code if code in LANGUAGES else DEFAULT_LANGUAGE


def current_language():
    return _current


def t(key, **values):
    entry = TEXTS[key]
    text = entry.get(_current) or entry[DEFAULT_LANGUAGE]
    return text.format(**values) if values else text


TEXTS = {
    # ---------- Menu ----------
    "menu.top_apps": {"en": "Which app is downloading? …", "de": "Wer lädt gerade? …"},
    "menu.run_speedtest": {"en": "Run speed test", "de": "Speedtest starten"},
    "menu.speedtest_running": {"en": "Speed test running …", "de": "Speedtest läuft …"},
    "menu.speedtest_running_value": {
        "en": "Speed test running … {value} MB/s",
        "de": "Speedtest läuft … {value} MB/s",
    },
    "menu.hide_window": {"en": "Hide display window", "de": "Anzeigefenster ausblenden"},
    "menu.show_window": {"en": "Show display window", "de": "Anzeigefenster einblenden"},
    "menu.settings": {"en": "Settings", "de": "Einstellungen"},
    "menu.customize_window": {"en": "Customize display window …", "de": "Anzeigefenster anpassen …"},
    "menu.reset_window_position": {
        "en": "Move display window to default position",
        "de": "Anzeigefenster an Standardposition",
    },
    "menu.icon_color": {"en": "Icon color …", "de": "Icon-Farbe …"},
    "menu.adapter": {"en": "Network adapter …", "de": "Netzwerkadapter …"},
    "menu.speedtest": {"en": "Speed test …", "de": "Speedtest …"},
    "menu.autostart": {"en": "Start with Windows", "de": "Mit Windows starten"},
    # Deliberately in both languages, so everyone can find it
    "menu.language": {"en": "Language / Sprache"},
    # "&&" = a visible "&" (a single one would mark a keyboard shortcut)
    "menu.help": {"en": "Help && info …", "de": "Hilfe && Info …"},
    "menu.quit": {"en": "Quit", "de": "Beenden"},

    # ---------- First start / tooltip ----------
    "welcome.title": {"en": "NetTacho is running", "de": "NetTacho läuft"},
    "welcome.text": {
        "en": "The number in the notification area shows the download speed in MB/s. "
              "Can't see the icon? Click the ^ arrow next to the clock and drag the icon "
              "onto the taskbar. Right-click opens the menu.",
        "de": "Die Zahl im Infobereich zeigt den Download in MB/s. Icon nicht zu sehen? "
              "Pfeil ^ neben der Uhr anklicken und das Icon in die Taskleiste ziehen. "
              "Rechtsklick öffnet das Menü.",
    },
    "tooltip.disconnected": {
        "en": "NetTacho – no connection ({adapter})",
        "de": "NetTacho – keine Verbindung ({adapter})",
    },
    "tooltip.speedtest": {"en": "Last speed test: {value} MB/s", "de": "Letzter Speedtest: {value} MB/s"},
    "tooltip.speedtest_running": {
        "en": "Speed test running: {value} MB/s",
        "de": "Speedtest läuft: {value} MB/s",
    },
    "tooltip.link": {"en": "Link: {value} Mbit/s", "de": "Verbindung: {value} Mbit/s"},
    "tooltip.link_reduced": {
        "en": "Link: {value} Mbit/s (usually {usual})",
        "de": "Verbindung: {value} Mbit/s (sonst {usual})",
    },

    # ---------- Warning: link speed dropped ----------
    "link.dropped_title": {"en": "Slower network connection", "de": "Langsamere Netzwerkverbindung"},
    "link.dropped_text": {
        "en": "Link speed dropped from {old} to {new} Mbit/s ({adapter}). "
              "Check cable, switch or router.",
        "de": "Die Verbindungsgeschwindigkeit ist von {old} auf {new} Mbit/s gefallen "
              "({adapter}). Kabel, Switch oder Router prüfen.",
    },
    "link.restored_title": {
        "en": "Network connection back to normal",
        "de": "Netzwerkverbindung wieder normal",
    },
    "link.restored_text": {
        "en": "Link speed is back at {new} Mbit/s ({adapter}).",
        "de": "Die Verbindungsgeschwindigkeit ist wieder bei {new} Mbit/s ({adapter}).",
    },

    # ---------- Speed test notifications ----------
    "speedtest.title": {"en": "Speed test", "de": "Speedtest"},
    "speedtest.result": {
        "en": "{mbs} MB/s (approx. {mbit} Mbit/s)",
        "de": "{mbs} MB/s (ca. {mbit} Mbit/s)",
    },
    "speedtest.failed": {"en": "Speed test failed", "de": "Speedtest fehlgeschlagen"},
    "speedtest.error_hint": {
        "en": "{error}\nCheck the address under Settings → Speed test.",
        "de": "{error}\nAdresse prüfen unter Einstellungen → Speedtest.",
    },
    "speedtest.nothing_reachable": {"en": "No address reachable.", "de": "Keine Adresse erreichbar."},

    # ---------- Speed test errors (speedtest.py) ----------
    "error.no_address": {
        "en": "No speed test address entered.",
        "de": "Keine Speedtest-Adresse eingetragen.",
    },
    "error.cancelled": {"en": "Cancelled.", "de": "Abgebrochen."},
    "error.no_data": {"en": "no data received", "de": "keine Daten empfangen"},
    "error.http": {"en": "the server reports error {code}", "de": "der Server meldet Fehler {code}"},
    "error.invalid": {
        "en": "invalid address (it must start with https:// or \\\\)",
        "de": "ungültige Adresse (sie muss mit https:// oder \\\\ beginnen)",
    },
    "error.not_found": {"en": "file not found", "de": "Datei nicht gefunden"},
    "error.access_denied": {"en": "no access to the file", "de": "kein Zugriff auf die Datei"},
    "error.server_unreachable": {"en": "server not reachable", "de": "Server nicht erreichbar"},
    "error.no_response": {
        "en": "no response – check your internet connection",
        "de": "keine Antwort – Internetverbindung prüfen",
    },
    "error.unreachable": {"en": "not reachable", "de": "nicht erreichbar"},
    "error.aborted": {"en": "download aborted", "de": "Download abgebrochen"},

    # ---------- Adapter name (network.py) ----------
    "adapter.display_auto": {"en": "{name} (automatic)", "de": "{name} (automatisch)"},
    "adapter.none": {"en": "no adapter found", "de": "kein Adapter gefunden"},

    # ---------- "Which app is downloading?" ----------
    "top_apps.title": {"en": "Which app is downloading?", "de": "Wer lädt gerade?"},
    "top_apps.measuring": {
        "en": "Measuring for 3 seconds which programs are using data …",
        "de": "Messe 3 Sekunden lang, welche Programme gerade Daten laden …",
    },
    "top_apps.nothing": {
        "en": "No program is using a noticeable amount of data right now.\n\n"
              "Tip: Run it again while the download is in progress.",
        "de": "Gerade lädt kein Programm nennenswert Daten.\n\n"
              "Tipp: Erneut ausführen, während der Download läuft.",
    },
    "top_apps.header": {
        "en": "These programs are using the most data right now:",
        "de": "Diese Programme laden gerade am meisten:",
    },
    "top_apps.footer": {
        "en": "Estimate over 3 seconds. Disk access of these programs is counted as well – "
              "the Windows Resource Monitor shows exact values.",
        "de": "Schätzwert über 3 Sekunden. Mitgezählt werden auch Festplattenzugriffe dieser "
              "Programme – genaue Werte zeigt der Ressourcenmonitor von Windows.",
    },

    # ---------- Dialog: network adapter ----------
    "adapter.title": {"en": "Network adapter", "de": "Netzwerkadapter"},
    "adapter.question": {
        "en": "Which connection should be shown?",
        "de": "Welche Verbindung soll angezeigt werden?",
    },
    "adapter.automatic": {"en": "Automatic (recommended)", "de": "Automatisch (empfohlen)"},
    "adapter.hint": {
        "en": "“Automatic” uses the active connection (Ethernet or Wi-Fi) and switches by "
              "itself when it is disconnected. Connected adapters are listed first.",
        "de": "„Automatisch“ nimmt die aktive Verbindung (LAN oder WLAN) und wechselt selbst, "
              "wenn sie getrennt wird. Verbundene Adapter stehen oben.",
    },

    # ---------- Dialog: display window ----------
    "window.title": {"en": "Customize display window", "de": "Anzeigefenster anpassen"},
    "window.opacity": {
        "en": "Background opacity: {value} %",
        "de": "Deckkraft des Hintergrunds: {value} %",
    },
    "window.font_size": {"en": "Font size:", "de": "Schriftgröße:"},
    "window.hint": {
        "en": "Changes are visible immediately on the display window.",
        "de": "Änderungen sind sofort am Anzeigefenster zu sehen.",
    },

    # ---------- Dialog: icon color ----------
    "color.title": {"en": "Icon color", "de": "Icon-Farbe"},
    "color.fixed": {"en": "Always the same color:", "de": "Immer dieselbe Farbe:"},
    "color.speedtest": {
        "en": "Color based on the last speed test result:",
        "de": "Farbe nach dem letzten Speedtest-Ergebnis:",
    },
    "color.green_above": {"en": "Green above:", "de": "Grün über:"},
    "color.orange_from": {"en": "Orange from:", "de": "Orange ab:"},
    "color.below": {"en": "Below that: red.", "de": "Darunter rot."},
    "color.hint_no_address": {
        "en": "Note: This requires a speed test address under Settings → Speed test. "
              "The icon stays gray until the first test.",
        "de": "Hinweis: Dafür muss unter Einstellungen → Speedtest eine Adresse eingetragen "
              "sein. Bis zum ersten Test bleibt das Icon grau.",
    },
    "color.hint_gray": {
        "en": "In both cases, gray means: no data traffic right now.",
        "de": "Grau bedeutet in beiden Fällen: gerade kein Datenverkehr.",
    },
    "color.white": {"en": "White", "de": "Weiß"},
    "color.green": {"en": "Green", "de": "Grün"},
    "color.orange": {"en": "Orange", "de": "Orange"},
    "color.red": {"en": "Red", "de": "Rot"},

    # ---------- Dialog: speed test ----------
    "speedtest_dialog.title": {"en": "Speed test", "de": "Speedtest"},
    "speedtest_dialog.explanation": {
        "en": "The speed test downloads a file (max. 10 seconds or 250 MB) and measures the "
              "speed. Without an address, no speed test takes place. Best use a file of at "
              "least 100 MB – with smaller files, fast connections are measured too low.",
        "de": "Der Speedtest lädt eine Datei herunter (höchstens 10 Sekunden bzw. 250 MB) und "
              "misst dabei die Geschwindigkeit. Ohne Adresse findet kein Speedtest statt. "
              "Am besten eine Datei mit mindestens 100 MB verwenden – bei kleineren Dateien "
              "werden schnelle Leitungen zu langsam gemessen.",
    },
    "speedtest_dialog.data_usage": {
        "en": "Note: every test uses data – on fast connections up to 250 MB. Repeating it "
              "every 30 minutes can add up to 12 GB a day. With a limited data plan (e.g. "
              "mobile hotspot), better leave automatic tests off.",
        "de": "Hinweis: Jeder Test verbraucht Datenvolumen – bei schnellen Leitungen bis zu "
              "250 MB. Alle 30 Minuten wiederholt, können das bis zu 12 GB am Tag sein. Bei "
              "begrenztem Datenvolumen (z. B. mobiler Hotspot) automatische Tests besser "
              "ausgeschaltet lassen.",
    },
    "speedtest_dialog.address": {
        "en": "Address of the test file (one per line, the first reachable one is used):",
        "de": "Adresse der Testdatei (eine pro Zeile, die erste erreichbare zählt):",
    },
    "speedtest_dialog.placeholder": {
        "en": "e.g. https://example.com/testfile.zip\nor \\\\computer\\share\\large-file.iso",
        "de": "z. B. https://beispiel.de/testdatei.zip\noder \\\\Rechner\\Freigabe\\große-Datei.iso",
    },
    "speedtest_dialog.on_start": {"en": "Test at program start", "de": "Beim Programmstart testen"},
    "speedtest_dialog.repeat": {
        "en": "Repeat automatically every:",
        "de": "Automatisch wiederholen alle:",
    },
    "speedtest_dialog.minutes": {"en": " minutes", "de": " Minuten"},
    "speedtest_dialog.never": {"en": "never", "de": "nie"},

    # ---------- Help & info ----------
    "help.title": {"en": "Help & info", "de": "Hilfe & Info"},
    "help.link": {
        "en": "{value} Mbit/s to the router/switch (shows 100 instead of the usual 1000? "
              "Then check cable, switch or router)",
        "de": "{value} Mbit/s zum Router/Switch (zeigt es 100 statt der üblichen 1000, "
              "Kabel, Switch oder Router prüfen)",
    },
    "help.no_link": {"en": "no connection", "de": "keine Verbindung"},
    "help.color_fixed": {"en": "always {color}", "de": "immer {color}"},
    "help.color_speedtest": {
        "en": "by speed test: green above {green} MB/s, orange from {orange} MB/s, otherwise red",
        "de": "nach Speedtest: grün über {green} MB/s, orange ab {orange} MB/s, sonst rot",
    },
    "help.speedtest_not_set_up": {"en": "not set up", "de": "nicht eingerichtet"},
    "help.speedtest_not_yet": {"en": "not measured yet", "de": "noch nicht gemessen"},
    "help.text": {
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
              "Connection: {connection}<br>"
              "Icon color: {color}<br>"
              "Last speed test: {speedtest}</p>"
              "<p>Detailed help, questions and bug reports:<br>"
              "<a href='{url}'>{url}</a></p>"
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
              "Verbindung: {connection}<br>"
              "Icon-Farbe: {color}<br>"
              "Letzter Speedtest: {speedtest}</p>"
              "<p>Ausführliche Hilfe, Fragen und Fehler melden:<br>"
              "<a href='{url}'>{url}</a></p>"
              "<p>Kostenlos und quelloffen (MIT-Lizenz).</p>",
    },
}
