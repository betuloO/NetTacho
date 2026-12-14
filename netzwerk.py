"""
Reine Netzwerk-Logik ohne GUI: Adapterstatus/Durchsatz (psutil) und
Speedtest (Download über HTTP oder UNC-Datei). Ersetzt die PowerShell-
Cmdlets Get-NetAdapter/Get-NetAdapterStatistics sowie den curl.exe-
Aufruf aus lanspeed-test.ps1 - komplett ohne externen Prozess.
"""

import time
import urllib.error
import urllib.request
from dataclasses import dataclass

import psutil

from texte import t

PUFFER_GROESSE = 64 * 1024
SPEEDTEST_ZEITLIMIT_S = 10.0
SPEEDTEST_MAX_BYTES = 100 * 1024 * 1024
# Die erste halbe Sekunde zählt nicht mit: Eine TCP-Verbindung beginnt
# langsam und steigert sich erst, das würde den Wert nach unten verfälschen.
SPEEDTEST_AUFWAERMZEIT_S = 0.5


@dataclass
class Netzwerkwerte:
    verbunden: bool
    linkspeed_mbit: int | None
    hoch_mb: float
    runter_mb: float


class Netzwerkueberwachung:
    """
    Hält sich merkende Zustände zwischen zwei Messungen (letzte
    Byte-Zähler, letzter Messzeitpunkt, ob gerade erst (wieder)
    verbunden wurde), damit aktualisiere() bei jedem Aufruf ein
    sauberes Delta liefert.

    Wichtig ggü. dem alten PowerShell-Skript: Dort wurde die
    Byte-Differenz seit der letzten Messung direkt als "MB/s"
    behandelt - das setzt stillschweigend voraus, dass der 1-Sekunden-
    Timer auch wirklich exakt jede Sekunde tickt. Nach einem Ruhemodus
    stimmt das nicht: Windows pausiert den Timer während des Schlafs,
    der nächste Tick kommt nach Stunden statt nach 1 Sekunde, und die
    komplette Schlaf-Datenmenge würde fälschlich als "in 1 Sekunde"
    passiert gezeigt (riesiger Fantasiewert). Deshalb wird hier die
    TATSÄCHLICH vergangene Zeit (time.monotonic()) gemessen und die
    Rate darauf bezogen - das ist unabhängig davon, ob der Timer exakt,
    verzögert oder nach einer Standby-Pause tickt. Zusätzlich schützt
    ein Check gegen zurückgesetzte Zähler (mancher Netzwerktreiber
    setzt sie nach dem Aufwachen auf 0 zurück, ohne den Adapter
    zwischenzeitlich als "getrennt" zu melden - ohne den Check gäbe das
    eine negative, unsinnige Differenz).
    """

    def __init__(self, adaptername=None):
        """adaptername None = automatisch: Es wird der aktive Adapter mit
        dem meisten Datenverkehr überwacht, und sobald dieser getrennt
        wird, wird neu gewählt (z. B. Laptop wechselt von LAN zu WLAN)."""
        self.automatisch = adaptername is None
        self.adaptername = adaptername
        self._letzter_gesendet = 0
        self._letzter_empfangen = 0
        self._letzte_zeit = None
        self._erster_lauf = True
        self._war_getrennt = False

    @property
    def anzeigename(self):
        name = self.adaptername or t("adapter.keiner")
        return t("adapter.anzeige_auto", name=name) if self.automatisch else name

    def _waehle_neu_falls_noetig(self):
        if not self.automatisch:
            return
        aktuell = psutil.net_if_stats().get(self.adaptername) if self.adaptername else None
        if aktuell and aktuell.isup:
            return
        neu = waehle_adapter_automatisch()
        if neu != self.adaptername:
            self.adaptername = neu
            self._erster_lauf = True

    def aktualisiere(self) -> Netzwerkwerte:
        self._waehle_neu_falls_noetig()
        stats = psutil.net_if_stats().get(self.adaptername) if self.adaptername else None
        verbunden = bool(stats and stats.isup)

        if not verbunden:
            self._erster_lauf = True
            self._war_getrennt = True
            return Netzwerkwerte(False, None, 0.0, 0.0)

        if self._war_getrennt:
            self._war_getrennt = False
            self._erster_lauf = True

        zaehler = psutil.net_io_counters(pernic=True).get(self.adaptername)
        gesendet = zaehler.bytes_sent if zaehler else 0
        empfangen = zaehler.bytes_recv if zaehler else 0
        jetzt = time.monotonic()

        zaehler_zurueckgesetzt = (
            gesendet < self._letzter_gesendet or empfangen < self._letzter_empfangen
        )
        if self._erster_lauf or zaehler_zurueckgesetzt:
            self._letzter_gesendet = gesendet
            self._letzter_empfangen = empfangen
            self._letzte_zeit = jetzt
            self._erster_lauf = False
            return Netzwerkwerte(True, stats.speed, 0.0, 0.0)

        vergangene_sekunden = max(jetzt - self._letzte_zeit, 0.001)
        hoch_mb = round((gesendet - self._letzter_gesendet) / 1_048_576 / vergangene_sekunden, 2)
        runter_mb = round((empfangen - self._letzter_empfangen) / 1_048_576 / vergangene_sekunden, 2)
        self._letzter_gesendet = gesendet
        self._letzter_empfangen = empfangen
        self._letzte_zeit = jetzt
        return Netzwerkwerte(True, stats.speed, hoch_mb, runter_mb)

    def linkspeed_mbit(self):
        """Ausgehandelte Verbindungsgeschwindigkeit des Adapters (z. B. 1000
        Mbit/s zum Router) oder None, wenn nicht verbunden/unbekannt. Das ist
        NICHT die Internetgeschwindigkeit - für "Hilfe & Info"."""
        self._waehle_neu_falls_noetig()
        stats = psutil.net_if_stats().get(self.adaptername) if self.adaptername else None
        if stats and stats.isup and stats.speed:
            return stats.speed
        return None


def finde_datenverbraucher(dauer_s=3.0, max_eintraege=5):
    """
    Schätzt, welche Prozesse gerade am meisten Daten bewegen ("wer lädt
    da eigentlich?"). Exakte Netzwerk-Raten pro Prozess liefert Windows
    nur über ETW-Tracing (so macht es der Task-Manager) - das braucht
    Admin-Rechte. Stattdessen eine praxistaugliche Näherung:

    1. Zweimal im Abstand von dauer_s die I/O-Zähler aller Prozesse lesen
       (unter Windows zählen die auch Socket-Verkehr mit, allerdings
       ebenso Datenträgerzugriffe).
    2. Nur Prozesse werten, die aktive Verbindungen ins Netz haben -
       das filtert reine Datenträger-Arbeiter (Backup, Indexer) heraus.

    Läuft blockierend (sleep) - vom Aufrufer in einen Thread packen.
    Ergebnis: Liste (prozessname, mb_pro_s, anzahl_verbindungen),
    absteigend nach Rate, Prozesse gleichen Namens (z. B. Browser-Tabs)
    zusammengefasst.
    """
    def lese_io_werte():
        werte = {}
        for prozess in psutil.process_iter(["name"]):
            try:
                io = prozess.io_counters()
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
            werte[prozess.pid] = (prozess.info["name"] or "?", io.read_bytes + io.write_bytes)
        return werte

    start = lese_io_werte()
    time.sleep(dauer_s)
    ende = lese_io_werte()

    verbindungen_je_pid = {}
    try:
        for verbindung in psutil.net_connections(kind="inet"):
            if not verbindung.pid or not verbindung.raddr:
                continue
            if verbindung.raddr.ip.startswith("127.") or verbindung.raddr.ip == "::1":
                continue
            verbindungen_je_pid[verbindung.pid] = verbindungen_je_pid.get(verbindung.pid, 0) + 1
    except psutil.AccessDenied:
        pass

    je_name = {}
    for pid, (name, bytes_ende) in ende.items():
        if pid not in start or pid not in verbindungen_je_pid:
            continue
        delta = bytes_ende - start[pid][1]
        if delta <= 0:
            continue
        rate, verbindungen = je_name.get(name, (0.0, 0))
        je_name[name] = (
            rate + delta / dauer_s / 1_048_576,
            verbindungen + verbindungen_je_pid[pid],
        )

    ergebnis = [
        (name, round(rate, 2), verbindungen)
        for name, (rate, verbindungen) in je_name.items()
        if rate >= 0.01
    ]
    ergebnis.sort(key=lambda eintrag: eintrag[1], reverse=True)
    return ergebnis[:max_eintraege]


def verfuegbare_adapter():
    """Namen aller Netzwerkadapter des Systems, aktive (verbundene)
    zuerst - für den Auswahldialog im Tray-Menü."""
    stats = psutil.net_if_stats()
    return sorted(stats, key=lambda name: (not stats[name].isup, name.lower()))


def _ist_loopback(adressen):
    return any(adresse.address in ("127.0.0.1", "::1") for adresse in adressen)


def waehle_adapter_automatisch():
    """Name des aktiven Adapters (ohne Loopback) mit den meisten bisher
    empfangenen Bytes - das ist praktisch immer der, über den die
    Internetverbindung läuft. None, wenn gerade keiner verbunden ist."""
    stats = psutil.net_if_stats()
    adressen = psutil.net_if_addrs()
    zaehler = psutil.net_io_counters(pernic=True)
    kandidaten = [
        name for name, s in stats.items()
        if s.isup and name in zaehler and not _ist_loopback(adressen.get(name, []))
    ]
    if not kandidaten:
        return None
    return max(kandidaten, key=lambda name: zaehler[name].bytes_recv)


def _miss_datenstrom(
    stream, zeitlimit_s=SPEEDTEST_ZEITLIMIT_S, max_bytes=SPEEDTEST_MAX_BYTES, abbruch=None
) -> float | None:
    """
    Liest aus einem geöffneten Datenstrom (HTTP-Antwort oder Datei) und
    gibt die durchschnittliche Rate in MB/s zurück.

    Hart begrenzt auf zeitlimit_s Sekunden bzw. max_bytes, damit der Test
    auch bei langsamer Leitung schnell fertig ist und nicht unnötig viel
    Datenvolumen verbraucht. read1() liefert, was gerade angekommen ist,
    statt auf einen vollen Block zu warten - so wird das Zeitlimit auch
    bei sehr langsamer Leitung eingehalten. abbruch (threading.Event,
    optional) beendet die Messung vorzeitig, z. B. beim Programmende.
    """
    lies = getattr(stream, "read1", stream.read)
    start = time.monotonic()
    gesamt = 0
    mess_start_zeit = None
    mess_start_bytes = 0

    while True:
        chunk = lies(PUFFER_GROESSE)
        if not chunk:
            break
        gesamt += len(chunk)
        vergangen = time.monotonic() - start
        if mess_start_zeit is None and vergangen >= SPEEDTEST_AUFWAERMZEIT_S:
            mess_start_zeit = vergangen
            mess_start_bytes = gesamt
        if vergangen >= zeitlimit_s or gesamt >= max_bytes:
            break
        if abbruch is not None and abbruch.is_set():
            return None

    gesamtzeit = time.monotonic() - start
    if gesamt == 0 or gesamtzeit <= 0:
        return None
    if mess_start_zeit is not None and gesamtzeit - mess_start_zeit >= 0.5:
        mbps = (gesamt - mess_start_bytes) / 1_048_576 / (gesamtzeit - mess_start_zeit)
    else:
        # Download war schneller fertig als die Aufwärmphase: Gesamtschnitt
        mbps = gesamt / 1_048_576 / gesamtzeit
    # Unter 1 MB/s zwei Nachkommastellen, sonst würde z. B. 0,04 als 0,0 erscheinen
    return round(mbps, 2 if mbps < 1 else 1)


def fuehre_speedtest_aus(urls, abbruch=None) -> tuple[float | None, str | None]:
    """
    Probiert die URLs/UNC-Pfade der Reihe nach durch und gibt
    (MB/s, None) für die erste erreichbare zurück, oder (None,
    Fehlertext), wenn keine funktioniert hat. Läuft blockierend - wird
    von speedtest_thread.py in einem eigenen QThread aufgerufen, damit
    die GUI nicht einfriert.
    """
    letzter_fehler = t("fehler.keine_adresse")
    for url in urls:
        if abbruch is not None and abbruch.is_set():
            return None, t("fehler.abgebrochen_nutzer")
        try:
            if url.startswith("\\\\"):
                with open(url, "rb") as datei:
                    ergebnis = _miss_datenstrom(datei, abbruch=abbruch)
            else:
                with urllib.request.urlopen(url, timeout=10) as antwort:
                    ergebnis = _miss_datenstrom(antwort, abbruch=abbruch)
            # "is not None" statt Truthiness: auch 0.0 MB/s (extrem langsame,
            # aber erreichbare Quelle) ist ein gültiges Messergebnis.
            if ergebnis is not None:
                return ergebnis, None
            letzter_fehler = f"{_kurz(url)}: {t('fehler.keine_daten')}"
        except Exception as fehler:  # noqa: BLE001 - jede kaputte Adresse überspringen
            # Breit abgefangen: neben Netzwerkfehlern (OSError) wirft urllib
            # z. B. ValueError bei Tippfehlern in der Adresse und
            # http.client.IncompleteRead bei abgebrochenen Downloads.
            letzter_fehler = f"{_kurz(url)}: {_verstaendlicher_fehler(fehler)}"
    return None, letzter_fehler


def _kurz(url, laenge=50):
    return url if len(url) <= laenge else url[: laenge - 1] + "…"


def _verstaendlicher_fehler(fehler):
    """Übersetzt technische Fehler (z. B. "urlopen error [WinError
    10061] ...") in einen kurzen Text für die Benachrichtigung."""
    if isinstance(fehler, urllib.error.HTTPError):
        return t("fehler.http", code=fehler.code)
    if isinstance(fehler, ValueError):
        return t("fehler.ungueltig")
    if isinstance(fehler, FileNotFoundError):
        return t("fehler.nicht_gefunden")
    if isinstance(fehler, PermissionError):
        return t("fehler.kein_zugriff")
    if isinstance(fehler, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return t("fehler.server_nicht_erreichbar")
    if isinstance(fehler, OSError):
        return t("fehler.nicht_erreichbar")
    return t("fehler.abgebrochen")
