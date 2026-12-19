from types import SimpleNamespace

import pytest

from nettacho import network
from nettacho.network import BYTES_PER_MB, NetworkMonitor


class FakeSystem:
    """Stands in for psutil and the clock, so rates can be tested exactly."""

    def __init__(self):
        self.now = 1000.0
        self.up = True
        self.sent = 0
        self.received = 0

    def net_if_stats(self):
        return {"Ethernet": SimpleNamespace(isup=self.up, speed=1000)}

    def net_io_counters(self, pernic=False):
        return {"Ethernet": SimpleNamespace(bytes_sent=self.sent, bytes_recv=self.received)}


@pytest.fixture
def fake(monkeypatch):
    system = FakeSystem()
    monkeypatch.setattr(network.psutil, "net_if_stats", system.net_if_stats)
    monkeypatch.setattr(network.psutil, "net_io_counters", system.net_io_counters)
    monkeypatch.setattr(network.time, "monotonic", lambda: system.now)
    return system


def test_first_measurement_reports_zero(fake):
    sample = NetworkMonitor("Ethernet").update()
    assert sample.connected
    assert sample.link_speed_mbit == 1000
    assert (sample.up_mb, sample.down_mb) == (0.0, 0.0)


def test_rate_per_second(fake):
    monitor = NetworkMonitor("Ethernet")
    monitor.update()
    fake.now += 1
    fake.received += 5 * BYTES_PER_MB
    fake.sent += BYTES_PER_MB // 2
    sample = monitor.update()
    assert sample.down_mb == 5.0
    assert sample.up_mb == 0.5


def test_rate_uses_real_elapsed_time_after_sleep(fake):
    # After standby, the next tick comes hours later: the data of that whole
    # time must not be shown as "per second".
    monitor = NetworkMonitor("Ethernet")
    monitor.update()
    fake.now += 3600
    fake.received += 3600 * BYTES_PER_MB
    assert monitor.update().down_mb == 1.0


def test_counter_reset_does_not_give_negative_rates(fake):
    monitor = NetworkMonitor("Ethernet")
    fake.received = 500 * BYTES_PER_MB
    monitor.update()
    fake.now += 1
    fake.received = 0
    assert monitor.update().down_mb == 0.0


def test_disconnected_adapter(fake):
    fake.up = False
    sample = NetworkMonitor("Ethernet").update()
    assert not sample.connected
    assert sample.link_speed_mbit is None


def test_reconnect_starts_a_fresh_measurement(fake):
    monitor = NetworkMonitor("Ethernet")
    monitor.update()
    fake.up = False
    monitor.update()
    fake.up = True
    fake.now += 1
    fake.received += 100 * BYTES_PER_MB
    assert monitor.update().down_mb == 0.0
