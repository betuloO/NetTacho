# NetTacho

[![CI](https://github.com/betuloO/NetTacho/actions/workflows/ci.yml/badge.svg)](https://github.com/betuloO/NetTacho/actions/workflows/ci.yml)

A small Windows tray tool that shows your current network download speed right in the
taskbar, plus a tiny always-on-top window with live upload/download values.

The interface is in English; German can be selected under Settings → Language / Sprache.

<p>
  <img src="docs/tray-icons.png" alt="Tray icon examples" width="240">&nbsp;&nbsp;
  <img src="docs/overlay.png" alt="Display window" width="150">&nbsp;&nbsp;
  <img src="docs/menu.png" alt="Tray menu" width="170">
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

Windows 10 or 11. Nothing else is needed for the prebuilt `.exe`.

## Download and installation

1. Download `NetTacho-x.y.z.zip` from the [latest release](../../releases/latest).
2. Unzip it into a folder of your choice, e.g. `C:\Users\<you>\Apps\NetTacho`.
3. Run `NetTacho.exe`. There is no installer; the program appears in the tray
   (notification area). If you don't see it, click the small arrow `^` next to the clock
   and drag the icon onto the taskbar so it stays visible.

**Windows SmartScreen** may warn about an "unknown publisher" because the file is not
code-signed. Click "More info" → "Run anyway" if you trust the download.

Right-click the tray icon for all options: settings are under "Settings", a short help
under "Help & info".

**Updating:** quit NetTacho (right-click → "Quit"), replace `NetTacho.exe` with the new one
and start it again. Your settings are kept.

## Privacy

NetTacho does not collect or send any data. It only connects to the internet when you
run a speed test with an address you entered yourself. Settings are stored locally in the
folder `%APPDATA%\NetTacho`.

## Uninstall

1. In the tray menu, open "Settings" and uncheck "Start with Windows", then click "Quit".
2. Delete `NetTacho.exe` and the folder `%APPDATA%\NetTacho`.

## Running from source (for developers)

You need **Windows 10/11**, **[Python](https://www.python.org/downloads/) 3.10 or newer**
(during installation, tick "Add python.exe to PATH") and **[Git](https://git-scm.com/)**.
Check with `python --version` and `git --version` in a terminal.

```powershell
git clone https://github.com/betuloO/NetTacho.git
cd NetTacho
python -m venv .venv               # create an isolated environment
.venv\Scripts\activate             # activate it (see note below)
pip install -e ".[dev]"            # install NetTacho + dev tools
python -m nettacho                 # start the app
```

The app starts in the tray (notification area), not as a window.

> **"Running scripts is disabled on this system"** when activating in PowerShell?
> Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activation and
> call the environment's Python directly: `.venv\Scripts\python -m nettacho`.

Other useful commands (with the environment activated):

| Command | What it does |
|---|---|
| `pytest` | Runs the tests |
| `ruff check .` | Checks code style |
| `pyinstaller NetTacho.spec --noconfirm` | Builds the single-file `dist\NetTacho.exe` |
| `python tools/make_icon.py` | Regenerates the app icon (only after changing its design) |

### Project structure

```
nettacho/
├── __main__.py    entry point (python -m nettacho)
├── app.py         tray icon, menu, 1-second tick, speed test control
├── dialogs.py     the settings dialogs
├── overlay.py     the always-on-top display window
├── tray_icon.py   draws the number in the tray icon
├── network.py     adapter status, up/down rates, "which app is downloading?"
├── speedtest.py   the optional download speed test
├── workers.py     background threads for the blocking operations
├── settings.py    settings file (%APPDATA%\NetTacho\settings.json)
├── autostart.py   "Start with Windows" (registry Run key)
├── i18n.py        all UI texts in English and German
├── paths.py       locations of bundled files and user data
└── assets/        app icon
tests/             pytest tests for the non-GUI logic
tools/             developer scripts (icon generator, release zip)
NetTacho.spec      PyInstaller build configuration
```

`network.py`, `speedtest.py`, `settings.py` and `i18n.py` contain no GUI code, which keeps
them easy to test.

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](CONTRIBUTING.md). Changes between
versions are listed in [CHANGELOG.md](CHANGELOG.md).

## Feedback

Bug reports and suggestions are welcome via [GitHub Issues](../../issues).

## License

MIT, see [LICENSE](LICENSE). Third-party components of the `.exe`:
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Developed with the help of an AI assistant (Claude).
