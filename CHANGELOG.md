# Changelog

All notable changes to NetTacho are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.1] - 2026-12-19

### Changed
- The settings file is now `%APPDATA%\NetTacho\settings.json`. Settings from version 1.0.0
  (`einstellungen.json`) are taken over automatically on the first start.
- Source code restructured into a `nettacho` package with English code and comments;
  start from source with `python -m nettacho`.

### Added
- Automated tests, code style checks and an automatic exe build on GitHub (CI).
- Step-by-step setup instructions for developers, `CONTRIBUTING.md` and this changelog.

## [1.0.0] - 2026-12-14

First public release.

- Tray icon showing the live download rate, display window with live upload/download.
- Warning when the network adapter's link speed drops (e.g. 1000 → 100 Mbit/s).
- "Which app is downloading?" estimate.
- Optional speed test with a user-provided address; icon color can reflect the result.
- Automatic or manual network adapter selection, start with Windows.
- English and German interface.

[Unreleased]: https://github.com/betuloO/NetTacho/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/betuloO/NetTacho/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/betuloO/NetTacho/releases/tag/v1.0.0
