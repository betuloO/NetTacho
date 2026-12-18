import pathlib

from nettacho import speedtest
from nettacho.speedtest import _estimate, _round, run_speedtest


def test_estimate_ignores_short_dips_and_single_spikes():
    # Median of the faster half: one dip and one spike don't matter
    windows = [50, 52, 1.8, 51, 49, 200, 50, 51]
    assert _estimate(windows) == 51.5


def test_round_keeps_two_decimals_below_one():
    assert _round(0.044) == 0.04
    assert _round(12.345) == 12.3


def test_no_addresses():
    result, error = run_speedtest([])
    assert result is None
    assert error == "No speed test address entered."


def test_invalid_address():
    result, error = run_speedtest(["not-an-address"])
    assert result is None
    assert "invalid address" in error


def test_measures_a_local_file(tmp_path, monkeypatch):
    # A small file is downloaded repeatedly; keep the test fast
    monkeypatch.setattr(speedtest, "SPEEDTEST_MIN_DURATION_S", 0.0)
    test_file = tmp_path / "test.bin"
    test_file.write_bytes(b"\0" * 1_048_576)
    result, error = run_speedtest([pathlib.Path(test_file).as_uri()])
    assert error is None
    assert result > 0


def test_cancel_before_start():
    class Cancelled:
        def is_set(self):
            return True

    result, error = run_speedtest(["https://example.com/file.zip"], cancel=Cancelled())
    assert result is None
    assert error == "Cancelled."
