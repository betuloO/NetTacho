"""
Laden/Speichern der Einstellungen als EINE JSON-Datei unter
%APPDATA%\\NetTacho\\einstellungen.json - ersetzt die vier einzelnen
LanTray*.txt-Dateien des alten PowerShell-Programms.
"""

import json

from pfade import speicher_pfad

DATEINAME = "einstellungen.json"

STANDARD_EINSTELLUNGEN = {
    # Bewusst keine voreingestellte Speedtest-Adresse: Der Speedtest lädt
    # Daten von einem fremden Server - das soll nur passieren, wenn der
    # Nutzer selbst eine Adresse einträgt.
    "urls": [],
    "autotest_aktiv": False,
    "autotest_intervall_minuten": 0,
    # None = Adapter automatisch wählen (siehe netzwerk.waehle_adapter_automatisch)
    "adapter_name": None,
    "farbmodus": "fest",
    "feste_farbe": "gruen",
    "schwelle_gruen_mbps": 15,
    "schwelle_orange_mbps": 8,
    "overlay_x": None,
    "overlay_y": None,
    "overlay_sichtbar": True,
    "overlay_deckkraft_prozent": 85,
    "overlay_schriftgroesse": 8,
    # Höchste je gesehene Verbindungsgeschwindigkeit je Adapter (Mbit/s), z. B.
    # {"Ethernet": 1000} - Grundlage für die Warnung "Verbindung langsamer".
    "link_hoechstwerte": {},
    # Sprache der Oberfläche: "en" (Standard) oder "de", siehe texte.SPRACHEN
    "sprache": "en",
    # Einmaliger Begrüßungshinweis beim allerersten Start
    "willkommen_gezeigt": False,
}


def lade_einstellungen():
    pfad = speicher_pfad(DATEINAME)
    daten = dict(STANDARD_EINSTELLUNGEN)
    try:
        with open(pfad, "r", encoding="utf-8") as datei:
            gespeichert = json.load(datei)
        for schluessel in daten:
            if schluessel in gespeichert:
                daten[schluessel] = gespeichert[schluessel]
    except (OSError, json.JSONDecodeError):
        pass
    return daten


def speichere_einstellungen(daten):
    pfad = speicher_pfad(DATEINAME)
    with open(pfad, "w", encoding="utf-8") as datei:
        json.dump(daten, datei, indent=2, ensure_ascii=False)
