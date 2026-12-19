"""File locations for bundled resources and user data."""

import os
import sys

APP_NAME = "NetTacho"


def resource_path(relative_path):
    """
    Absolute path of a bundled file (e.g. ``assets/icon.ico``).

    Works both from source and in the PyInstaller exe (``sys._MEIPASS``).
    Deliberately relative to the package folder rather than the current
    working directory: when started via autostart or from another folder, the
    working directory is some unrelated folder.
    """
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


def data_path(file_name):
    """
    Path for user data (settings), ALWAYS under ``%APPDATA%\\NetTacho``,
    regardless of where the exe lives. This matters because an autostart
    program often sits in a folder without write access (e.g. "Program Files").
    """
    base = os.path.join(os.environ["APPDATA"], APP_NAME)
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, file_name)
