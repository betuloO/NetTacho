"""
Packs the built exe and the license files into dist/NetTacho-<version>.zip,
the file that is attached to a GitHub release.

The license files must ship with the exe because it bundles Qt (LGPL) and
psutil (BSD), see THIRD_PARTY_NOTICES.md.

Usage (after "pyinstaller NetTacho.spec --noconfirm"):
    python tools/package_release.py
"""

import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nettacho import __version__  # noqa: E402 - needs the sys.path entry above


def main():
    exe = ROOT / "dist" / "NetTacho.exe"
    if not exe.exists():
        sys.exit(f"{exe} not found - build it first: pyinstaller NetTacho.spec --noconfirm")

    files = {
        exe: "NetTacho.exe",
        ROOT / "LICENSE": "LICENSE",
        ROOT / "THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md",
    }
    for license_file in sorted((ROOT / "licenses").iterdir()):
        files[license_file] = f"licenses/{license_file.name}"

    target = ROOT / "dist" / f"NetTacho-{__version__}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for source, name in files.items():
            archive.write(source, name)
    print(f"Created {target}")


if __name__ == "__main__":
    main()
