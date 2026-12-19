"""
"Start with Windows" via the registry Run key (HKCU) - standard library only.

Since NetTacho starts without a console window, a plain registry entry pointing
to the exe is enough (no startup-folder shortcut or VBS wrapper needed).
"""

import os
import sys
import winreg

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "NetTacho"


def _start_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    # Running from source: use pythonw.exe so no console window opens, and
    # start nettacho/__main__.py directly (the Run key has no working
    # directory, so "python -m nettacho" would not find the package).
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pythonw):
        pythonw = sys.executable
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "__main__.py")
    return f'"{pythonw}" "{script}"'


def is_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH) as key:
            winreg.QueryValueEx(key, VALUE_NAME)
        return True
    except FileNotFoundError:
        return False


def set_enabled(enabled):
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
    ) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, _start_command())
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
