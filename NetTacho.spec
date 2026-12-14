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
# PyInstaller nimmt automatisch Qt-Teile mit, die NetTacho nie benutzt
# (Software-OpenGL, Qt Quick/QML, PDF, Bildschirmtastatur). Weglassen
# verkleinert die exe von ca. 46 auf ca. 31 MB.
UNNOETIG = ("opengl32sw", "Qt6Quick", "Qt6Qml", "Qt6Pdf", "qpdf", "qtvirtualkeyboard", "Qt6VirtualKeyboard")
a.binaries = [b for b in a.binaries if not any(teil.lower() in b[0].lower() for teil in UNNOETIG)]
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
