"""
Autostart über den Registry-Run-Key (HKCU) - reine Python-
Standardbibliothek (winreg), keine zusätzliche Abhängigkeit. Ersetzt
die manuelle Verknüpfung im shell:startup-Ordner aus dem alten
Programm: Da die .exe fensterlos startet, braucht es keinen
VBS-Umweg mehr, ein direkter Registry-Eintrag auf die .exe reicht.
"""

import os
import sys
import winreg

SCHLUESSEL_PFAD = r"Software\Microsoft\Windows\CurrentVersion\Run"
WERT_NAME = "NetTacho"


def _startbefehl():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    # Entwicklungsmodus (python main.py): pythonw.exe, damit kein
    # Konsolenfenster aufgeht, sonst gleiches Verhalten wie in der exe.
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pythonw):
        pythonw = sys.executable
    skript = os.path.abspath(sys.argv[0])
    return f'"{pythonw}" "{skript}"'


def ist_aktiv():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SCHLUESSEL_PFAD) as schluessel:
            winreg.QueryValueEx(schluessel, WERT_NAME)
        return True
    except FileNotFoundError:
        return False


def setze_aktiv(aktiv):
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, SCHLUESSEL_PFAD, 0, winreg.KEY_SET_VALUE
    ) as schluessel:
        if aktiv:
            winreg.SetValueEx(schluessel, WERT_NAME, 0, winreg.REG_SZ, _startbefehl())
        else:
            try:
                winreg.DeleteValue(schluessel, WERT_NAME)
            except FileNotFoundError:
                pass
