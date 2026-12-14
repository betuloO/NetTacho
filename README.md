# NetTacho

A small Windows tray tool that shows your current network download speed right in the
taskbar, plus a tiny always-on-top window with live upload/download values.

*Deutsche Kurzfassung weiter unten.* The program's user interface is currently German only.

![Tray icons](docs/tray-icons.png)

![Overlay window](docs/overlay.png) ![Tray menu](docs/menue.png)

## Features

- **Tray icon** shows the live download rate in MB/s as a number (e.g. `12`, `.4`).
  Gray means idle or disconnected (`--`).
- **Display window** ("Anzeigefenster") with live upload ↑ and download ↓, always on top,
  drag it anywhere (even over the taskbar). Opacity and font size are adjustable.
  Left-click the tray icon to show/hide it, right-click it for the menu.
- **Automatic network adapter selection** (Ethernet, Wi-Fi, ...), or pick one manually.
- **"Wer lädt gerade?"** (who is downloading?): measures for 3 seconds and estimates which
  program is currently using the most data (approximation, see the note in the dialog).
- **Optional speed test**: downloads a file from an address *you* enter (max. 10 seconds /
  100 MB) and shows the result. No address is preset, so the program never contacts a
  server unless you set one up. The tray icon color can optionally reflect the result
  (green/orange/red, thresholds adjustable).
- **Start with Windows** (optional, via the menu).

## Requirements

- Windows 10 or 11.
- For running from source: Python 3.10 or newer.

## Download and installation

1. Download `NetTacho.exe` from the [Releases](../../releases) page.
2. Run it. There is no installer; the program appears in the tray (notification area).
   If you don't see it, click the small arrow `^` next to the clock and drag the icon
   onto the taskbar so it stays visible.

**Windows SmartScreen** may warn about an "unknown publisher" because the file is not
code-signed. Click "More info" → "Run anyway" if you trust the download.

Right-click the tray icon for all options; settings are under "Einstellungen", a short
help under "Hilfe & Info".

## Privacy

NetTacho does not collect or send any data. It only connects to the internet when you
run a speed test with an address you entered yourself. Settings are stored locally in
`%APPDATA%\NetTacho\einstellungen.json`.

## Uninstall

1. In the tray menu, open "Einstellungen" and uncheck "Mit Windows starten" (start with
   Windows), then click "Beenden" (quit).
2. Delete `NetTacho.exe` and the folder `%APPDATA%\NetTacho`.

## Build from source

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python main.py                              # run
pyinstaller NetTacho.spec --noconfirm      # build dist\NetTacho.exe
```

## Feedback

Bug reports and suggestions are welcome via [GitHub Issues](../../issues).

## License

MIT, see [LICENSE](LICENSE). Third-party components of the `.exe`:
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Developed with the help of an AI assistant (Claude).

---

## Deutsch (Kurzfassung)

NetTacho ist ein kleines Windows-Tool für den Infobereich der Taskleiste. Es zeigt die
aktuelle Download-Geschwindigkeit als Zahl im Tray-Icon an, dazu ein kleines,
verschiebbares Fenster mit Up- und Download in MB/s.

- **Installation:** `NetTacho.exe` unter [Releases](../../releases) herunterladen und
  starten. Warnt Windows SmartScreen vor einem „unbekannten Herausgeber“: „Weitere
  Informationen“ → „Trotzdem ausführen“.
  Ist das Icon nicht zu sehen: Pfeil ^ neben der Uhr anklicken und das Icon in die
  Taskleiste ziehen.
- **Bedienung:** Rechtsklick auf das Icon oder das Anzeigefenster öffnet das Menü,
  Linksklick auf das Icon blendet das Anzeigefenster ein und aus. Eine Kurzhilfe steht
  unter „Hilfe & Info“.
- **Speedtest (optional):** Unter Einstellungen → Speedtest die Adresse einer großen
  Datei eintragen. Ohne Adresse findet kein Speedtest statt.
- **Datenschutz:** Es werden keine Daten gesammelt oder gesendet. Die Einstellungen
  liegen unter `%APPDATA%\NetTacho`.
- **Deinstallation:** Im Menü unter Einstellungen „Mit Windows starten“ abhaken und
  „Beenden“ wählen. Danach
  die .exe und den Ordner `%APPDATA%\NetTacho` löschen.
- **Fehler oder Wünsche:** gerne über [GitHub Issues](../../issues).
