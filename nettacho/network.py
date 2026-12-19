"""
Network adapter status and throughput (via psutil), no GUI code.

Replaces the PowerShell cmdlets Get-NetAdapter / Get-NetAdapterStatistics of
the original PowerShell tool this program grew out of.
"""

import time
from dataclasses import dataclass

import psutil

from nettacho.i18n import t

BYTES_PER_MB = 1_048_576


@dataclass
class NetworkSample:
    connected: bool
    link_speed_mbit: int | None
    up_mb: float
    down_mb: float


class NetworkMonitor:
    """
    Remembers state between two measurements (last byte counters, last
    measurement time, whether the adapter just (re)connected), so update()
    returns a clean delta on every call.

    Important difference to the old PowerShell script: it treated the byte
    difference since the last measurement directly as "MB/s", silently
    assuming the 1-second timer really fires exactly every second. After sleep
    that is not true: Windows pauses the timer while asleep, the next tick
    comes hours later, and the whole amount of data transferred meanwhile
    would be shown as "in 1 second" (a huge fantasy value). Therefore the
    ACTUAL elapsed time (time.monotonic()) is measured here and the rate is
    based on it - independent of whether the timer fires on time, late or
    after standby. In addition, a check guards against counters that were
    reset (some network drivers reset them to 0 after waking up without
    reporting the adapter as disconnected in between - without the check that
    would give a negative, meaningless difference).
    """

    def __init__(self, adapter_name=None):
        """adapter_name None = automatic: the active adapter with the most
        traffic is monitored, and as soon as it disconnects a new one is
        picked (e.g. a laptop switching from Ethernet to Wi-Fi)."""
        self.automatic = adapter_name is None
        self.adapter_name = adapter_name
        self._last_sent = 0
        self._last_received = 0
        self._last_time = None
        self._first_run = True
        self._was_disconnected = False

    @property
    def display_name(self):
        name = self.adapter_name or t("adapter.none")
        return t("adapter.display_auto", name=name) if self.automatic else name

    def _repick_if_needed(self):
        if not self.automatic:
            return
        current = psutil.net_if_stats().get(self.adapter_name) if self.adapter_name else None
        if current and current.isup:
            return
        new = pick_adapter_automatically()
        if new != self.adapter_name:
            self.adapter_name = new
            self._first_run = True

    def update(self) -> NetworkSample:
        self._repick_if_needed()
        stats = psutil.net_if_stats().get(self.adapter_name) if self.adapter_name else None
        connected = bool(stats and stats.isup)

        if not connected:
            self._first_run = True
            self._was_disconnected = True
            return NetworkSample(False, None, 0.0, 0.0)

        if self._was_disconnected:
            self._was_disconnected = False
            self._first_run = True

        counters = psutil.net_io_counters(pernic=True).get(self.adapter_name)
        sent = counters.bytes_sent if counters else 0
        received = counters.bytes_recv if counters else 0
        now = time.monotonic()

        counters_reset = sent < self._last_sent or received < self._last_received
        if self._first_run or counters_reset:
            self._last_sent = sent
            self._last_received = received
            self._last_time = now
            self._first_run = False
            return NetworkSample(True, stats.speed, 0.0, 0.0)

        elapsed_s = max(now - self._last_time, 0.001)
        up_mb = round((sent - self._last_sent) / BYTES_PER_MB / elapsed_s, 2)
        down_mb = round((received - self._last_received) / BYTES_PER_MB / elapsed_s, 2)
        self._last_sent = sent
        self._last_received = received
        self._last_time = now
        return NetworkSample(True, stats.speed, up_mb, down_mb)

    def link_speed_mbit(self):
        """Negotiated link speed of the adapter (e.g. 1000 Mbit/s to the
        router), or None if not connected/unknown. This is NOT the internet
        speed - shown in "Help & info"."""
        self._repick_if_needed()
        stats = psutil.net_if_stats().get(self.adapter_name) if self.adapter_name else None
        if stats and stats.isup and stats.speed:
            return stats.speed
        return None


def list_adapters():
    """Names of all network adapters, connected ones first - for the
    selection dialog."""
    stats = psutil.net_if_stats()
    return sorted(stats, key=lambda name: (not stats[name].isup, name.lower()))


def _is_loopback(addresses):
    return any(address.address in ("127.0.0.1", "::1") for address in addresses)


def pick_adapter_automatically():
    """Name of the active (non-loopback) adapter with the most bytes received
    so far - in practice that is always the one carrying the internet
    connection. None if no adapter is connected."""
    stats = psutil.net_if_stats()
    addresses = psutil.net_if_addrs()
    counters = psutil.net_io_counters(pernic=True)
    candidates = [
        name for name, s in stats.items()
        if s.isup and name in counters and not _is_loopback(addresses.get(name, []))
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda name: counters[name].bytes_recv)


def find_top_apps(duration_s=3.0, max_entries=5):
    """
    Estimates which processes are moving the most data right now ("who is
    downloading?"). Exact per-process network rates are only available on
    Windows via ETW tracing (that's what Task Manager does), which needs admin
    rights. Instead, a practical approximation:

    1. Read the I/O counters of all processes twice, duration_s apart (on
       Windows these include socket traffic, but also disk access).
    2. Only count processes that have active connections to the network -
       this filters out pure disk workers (backup, indexer).

    Blocks (sleep) - callers should run it in a thread.
    Returns a list of (process_name, mb_per_s, connection_count), sorted by
    rate descending, with processes of the same name (e.g. browser tabs)
    aggregated.
    """
    def read_io():
        values = {}
        for process in psutil.process_iter(["name"]):
            try:
                io = process.io_counters()
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
            values[process.pid] = (process.info["name"] or "?", io.read_bytes + io.write_bytes)
        return values

    start = read_io()
    time.sleep(duration_s)
    end = read_io()

    connections_per_pid = {}
    try:
        for connection in psutil.net_connections(kind="inet"):
            if not connection.pid or not connection.raddr:
                continue
            if connection.raddr.ip.startswith("127.") or connection.raddr.ip == "::1":
                continue
            connections_per_pid[connection.pid] = connections_per_pid.get(connection.pid, 0) + 1
    except psutil.AccessDenied:
        pass

    per_name = {}
    for pid, (name, bytes_end) in end.items():
        if pid not in start or pid not in connections_per_pid:
            continue
        delta = bytes_end - start[pid][1]
        if delta <= 0:
            continue
        rate, connections = per_name.get(name, (0.0, 0))
        per_name[name] = (
            rate + delta / duration_s / BYTES_PER_MB,
            connections + connections_per_pid[pid],
        )

    result = [
        (name, round(rate, 2), connections)
        for name, (rate, connections) in per_name.items()
        if rate >= 0.01
    ]
    result.sort(key=lambda entry: entry[1], reverse=True)
    return result[:max_entries]
