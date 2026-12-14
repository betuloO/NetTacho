# -*- mode: python ; coding: utf-8 -*-
import os

import PySide6

# Deutsche Qt-Übersetzung ("Abbrechen" statt "Cancel") ausdrücklich
# mitliefern - main.py lädt sie aus uebersetzungen/.
QT_UEBERSETZUNG = os.path.join(os.path.dirname(PySide6.__file__), "translations", "qtbase_de.qm")

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), (QT_UEBERSETZUNG, 'uebersetzungen')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='NetTacho',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # UPX-Kompression aus: UPX-gepackte exe-Dateien werden von Virenscannern
    # deutlich häufiger fälschlich als Schadsoftware gemeldet.
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/icon.ico'],
)
