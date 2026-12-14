import os
import sys


def ressourcen_pfad(relativer_pfad):
    """
    Gibt den korrekten Pfad zu einer mitgelieferten Datei zurück
    (Icons) - funktioniert sowohl beim normalen Start mit
    'python main.py' als auch in der fertigen .exe. Bewusst relativ zum
    Programmordner statt zum aktuellen Arbeitsverzeichnis: Beim Autostart
    oder Start aus einem anderen Ordner wäre das sonst ein fremder Ordner.
    """
    basis = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(basis, relativer_pfad)


def speicher_pfad(dateiname):
    """
    Gibt den korrekten Pfad für Einstellungen zurück - diese liegen
    IMMER unter %APPDATA%\\NetTacho, unabhängig davon, wo die .exe
    selbst liegt. Das ist wichtig, weil ein Autostart-Programm oft in
    einem Ordner ohne Schreibrechte liegt (z. B. "Program Files").
    """
    basis = os.path.join(os.environ["APPDATA"], "NetTacho")
    os.makedirs(basis, exist_ok=True)
    return os.path.join(basis, dateiname)
