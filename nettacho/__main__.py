"""Entry point: ``python -m nettacho`` (and the PyInstaller exe)."""

import os
import sys

if not __package__:
    # Started as a plain script (autostart from source: "pythonw.exe
    # nettacho\__main__.py", or the PyInstaller exe): make the folder that
    # contains the nettacho package importable.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nettacho.app import main  # noqa: E402 - must come after the sys.path setup

if __name__ == "__main__":
    main()
