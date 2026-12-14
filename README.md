# NetTacho

A small Windows tray tool that shows your current network download speed right in the
taskbar, plus a tiny always-on-top window with live upload/download values.

The interface is in English; German can be selected under Settings → Language / Sprache.
*Deutsche Kurzfassung weiter unten.*

<p>
  <img src="docs/tray-icons.png" alt="Tray icon examples" width="240">&nbsp;&nbsp;
  <img src="docs/overlay.png" alt="Display window" width="150">&nbsp;&nbsp;
  <img src="docs/menue.png" alt="Tray menu" width="170">
</p>

## Why NetTacho?

Sometimes the network suddenly feels slow or stuck, and you have no idea why. Often a
program – or Windows itself – is quietly downloading something in the background. But the
cause can also be hardware (cable, switch, router) or a problem at your internet provider.
NetTacho answers the question *"what is my network doing right now?"* at a glance and helps
you narrow down the cause:

- **Is something downloading?** The live number in the taskbar shows it immediately.
- **Who is it?** "Which app is downloading?" lists the programs currently using the most data.
- **Is the connection itself OK?** NetTacho shows the link speed of your network adapter
  (tooltip and "Help & info") and **warns you when it drops**, e.g. from 1000 to 100 Mbit/s.
  That happens when a cable, switch or router negotiates a slower connection – a common
  cause of slow networks that is otherwise hard to spot.
- **Or is it the internet connection?** If nothing is downloading and the link speed is
  fine, the problem is probably outside your PC – e.g. at the router or your internet
  provider. The optional speed test (with a download address you enter yourself) shows what
  actually arrives; compare it with the speed you pay for (MB/s × 8 = Mbit/s).

NetTacho deliberately stays small and simple. If you are looking for more – CPU and memory
usage, skins, plugins or historical traffic statistics – a more comprehensive tool such as
[TrafficMonitor](https://github.com/zhongyang219/TrafficMonitor) may suit you better.

## Features

- **Tray icon** shows the live download rate in MB/s as a number (e.g. `12`, `.4`).
  Gray means idle or disconnected (`--`).
- **Display window** with live upload ↑ and download ↓, always on top, drag it anywhere
  (even over the taskbar). Opacity and font size are adjustable. Left-click the tray icon
  to show/hide it, right-click it for the menu.
- **Link speed warning**: a notification when the adapter's link speed falls below the
  highest value seen before (e.g. 1000 → 100 Mbit/s), and when it is back to normal.
- **Automatic network adapter selection** (Ethernet, Wi-Fi, ...), or pick one manually.
- **"Which app is downloading?"**: measures for 3 seconds and estimates which program is
  currently using the most data (approximation, see the note in the dialog).
- **Optional speed test**: downloads a file from an address *you* enter (max. 10 seconds /
  250 MB) and shows the result. No address is preset, so the program never contacts a
  server unless you set one up. The tray icon color can optionally reflect the result
  (green/orange/red, thresholds adjustable).
- **Start with Windows** (optional, via the menu).
- **English and German** interface.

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

Right-click the tray icon for all options: settings are under "Settings", a short help
under "Help & info".

## Privacy

NetTacho does not collect or send any data. It only connects to the internet when you
run a speed test with an address you entered yourself. Settings are stored locally in
`%APPDATA%\NetTacho\einstellungen.json`.

## Uninstall

1. In the tray menu, open "Settings" and uncheck "Start with Windows", then click "Quit".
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

**Wozu?** Wenn das Netz plötzlich lahmt, weiß man oft nicht, woran es hängt: Häufig lädt
ein Programm oder Windows selbst im Hintergrund etwas herunter – es kann aber auch an der
Hardware (Kabel, Switch, Router) oder am Internetanbieter liegen. NetTacho hilft, das
einzugrenzen: Es zeigt auf einen Blick, *ob* gerade etwas lädt, *welches Programm* es ist
(„Wer lädt gerade?“) und ob die Verbindung selbst in Ordnung ist: Fällt die
Verbindungsgeschwindigkeit z. B. von 1000 auf 100 Mbit/s, weil Kabel, Switch oder Router
eine langsamere Verbindung ausgehandelt haben, meldet NetTacho das. Lädt nichts und die
Verbindung stimmt, liegt das Problem eher außerhalb des PCs, etwa am Router oder beim
Anbieter. Der optionale Speedtest (mit einer selbst eingetragenen Download-Adresse) zeigt,
was tatsächlich ankommt – zum Vergleich mit der gebuchten Geschwindigkeit: MB/s × 8 =
Mbit/s. Das Programm bleibt dabei bewusst klein und übersichtlich.

- **Sprache:** Die Oberfläche startet auf Englisch. Auf Deutsch umstellen: Rechtsklick
  auf das Icon → Settings → Language / Sprache → Deutsch.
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
  „Beenden“ wählen. Danach die .exe und den Ordner `%APPDATA%\NetTacho` löschen.
- **Fehler oder Wünsche:** gerne über [GitHub Issues](../../issues).
