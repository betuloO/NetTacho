# Contributing to NetTacho

Thanks for your interest! Bug reports, ideas and pull requests are welcome.

## Reporting bugs and ideas

Open a [GitHub issue](https://github.com/betuloO/NetTacho/issues). For bugs, please include
your Windows version, the NetTacho version (shown in "Help & info"), what you did, what you
expected and what happened instead.

## Setting up

Follow "Running from source" in the [README](README.md#running-from-source-for-developers).
In short: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -e ".[dev]"`,
`python -m nettacho`.

## Making a change

1. Create a branch for your change.
2. Keep it focused: one fix or feature per pull request.
3. Before opening the pull request, run:
   ```
   ruff check .
   pytest
   ```
   CI runs the same checks and builds the exe for every pull request.
4. Add an entry to the "Unreleased" section of [CHANGELOG.md](CHANGELOG.md) if users will
   notice the change.

## Guidelines

- **English** for code, comments and commit messages.
- **UI texts** never go directly into the code. Add them to `nettacho/i18n.py` with an
  English (`"en"`) and a German (`"de"`) entry and use `t("key")`. A test checks that every
  text exists in all languages with the same placeholders. If you don't speak German, add
  the English text for both and mention it in the pull request.
- **Keep it small and simple.** NetTacho deliberately does one thing. Larger features are
  best discussed in an issue first.
- **No GUI code** in `network.py`, `speedtest.py`, `settings.py` and `i18n.py`, so they stay
  testable without a display. Logic changes there should come with a test in `tests/`.
- **Settings:** new keys go into `DEFAULT_SETTINGS` in `nettacho/settings.py`. Existing
  settings files keep working because saved values are merged over the defaults.
- **Never contact a server unless the user asked for it.** NetTacho only connects to the
  internet for a speed test with an address the user entered.

## Tests and your real system

The tests redirect `%APPDATA%` to a temporary folder and block changes to the
"Start with Windows" registry entry (see `tests/conftest.py`). If you write manual test
scripts, do the same: `autostart.set_enabled()` writes your real `HKCU\...\Run` key.

## Releasing (maintainers)

1. Bump `__version__` in `nettacho/__init__.py` and move the "Unreleased" changelog entries
   under the new version. Merge this into `main` via a pull request.
2. On the updated `main`, build the exe and the release zip:
   ```
   pyinstaller NetTacho.spec --noconfirm
   python tools/package_release.py
   ```
   This creates `dist\NetTacho-X.Y.Z.zip` with the exe and the license files that must ship
   with it (Qt is LGPL-licensed).
3. Create a GitHub release with the tag `vX.Y.Z` on `main`, paste the changelog entries as
   release notes and attach the zip.
