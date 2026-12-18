# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build file. Usage: pyinstaller NetTacho.spec --noconfirm
# Result: dist\NetTacho.exe (a single file, no installer).
import os

import PySide6

# Ship Qt's German translation explicitly ("Abbrechen" instead of "Cancel") -
# nettacho/app.py loads it from translations/.
QT_TRANSLATION = os.path.join(os.path.dirname(PySide6.__file__), "translations", "qtbase_de.qm")

a = Analysis(
    ['nettacho/__main__.py'],
    # SPECPATH = the repository root, so "import nettacho" is found
    pathex=[SPECPATH],
    binaries=[],
    datas=[('nettacho/assets', 'assets'), (QT_TRANSLATION, 'translations')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
# PyInstaller automatically includes Qt parts NetTacho never uses (software
# OpenGL, Qt Quick/QML, PDF, virtual keyboard). Leaving them out shrinks the
# exe from about 46 to about 35 MB. If a future feature needs one of them,
# remove it from this list.
UNUSED = ("opengl32sw", "Qt6Quick", "Qt6Qml", "Qt6Pdf", "qpdf", "qtvirtualkeyboard", "Qt6VirtualKeyboard")
a.binaries = [b for b in a.binaries if not any(part.lower() in b[0].lower() for part in UNUSED)]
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
    # UPX compression off: UPX-packed exe files are flagged as malware by
    # virus scanners much more often (false positives).
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['nettacho/assets/icon.ico'],
)
