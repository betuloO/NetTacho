"""
Speed test: downloads a file via HTTP(S) or from a UNC path and measures the
speed. No GUI code; workers.SpeedtestWorker runs it in a background thread.

The test is capped at SPEEDTEST_TIME_LIMIT_S / SPEEDTEST_MAX_BYTES. Most tests
end earlier, as soon as the estimate is stable (see _Measurement).
"""

import statistics
import threading
import time
import urllib.error
import urllib.request

from nettacho.i18n import t

BYTES_PER_MB = 1_048_576
BUFFER_SIZE = 64 * 1024
SPEEDTEST_TIME_LIMIT_S = 10.0
SPEEDTEST_MAX_BYTES = 250 * 1024 * 1024
# If the test file finishes downloading sooner, it is downloaded again until
# at least this long has been measured (at most SPEEDTEST_MAX_DOWNLOADS times)
# - otherwise fast connections would only be measured for 1-2 seconds.
SPEEDTEST_MIN_DURATION_S = 4.0
SPEEDTEST_MAX_DOWNLOADS = 5
# The download is measured in windows of this length (see _Measurement.result)
SPEEDTEST_WINDOW_S = 0.5
# After the minimum duration, the test ends early once the estimate changed by
# less than this fraction during the last second - most tests take 4-5
# instead of 10 seconds this way and use less data.
SPEEDTEST_STABLE_TOLERANCE = 0.05
# The first half second does not count: a TCP connection starts slowly and
# ramps up, which would skew the result downwards.
SPEEDTEST_WARMUP_S = 0.5
# Maximum time to establish the connection, no matter how many server
# addresses are behind the name: large providers return e.g. 16 addresses, and
# without internet Python would otherwise wait for EACH of them in turn
# (16 x 10 s = almost 3 minutes).
SPEEDTEST_CONNECT_DEADLINE_S = 10.0
# If no data arrives for this long during the download (cable unplugged), the
# test ends with the data measured so far.
SPEEDTEST_READ_TIMEOUT_S = 5.0


class _Measurement:
    """
    Collects the data of one speed test, also across several downloads of
    the same file.

    Instead of a single average, windows of SPEEDTEST_WINDOW_S seconds are
    measured: real connections fluctuate a lot (in testing e.g. 52 -> 1.8 ->
    62 MB/s within one second). A short dip should not drag the result down,
    but a single spike should not inflate it either - so the result is the
    median of the faster half of the windows (see result()).
    """

    def __init__(self, progress=None):
        # progress: optional function that receives the current estimate in
        # MB/s after each window (for the live display)
        self.progress = progress
        self.stable = False
        self.start = time.monotonic()
        self.total_bytes = 0
        self.windows = []  # MB/s per completed window
        self._window_start = self.start
        self._window_bytes = 0

    def elapsed(self):
        return time.monotonic() - self.start

    def limit_reached(self):
        return self.elapsed() >= SPEEDTEST_TIME_LIMIT_S or self.total_bytes >= SPEEDTEST_MAX_BYTES

    def read(self, stream, cancel=None):
        """Reads the stream until it ends or a limit is reached. Returns False
        if cancelled by the user/program exit. read1() returns whatever has
        arrived instead of waiting for a full block - so the time limit holds
        even on very slow connections."""
        read = getattr(stream, "read1", None) or stream.read
        while not self.limit_reached() and not self.stable:
            if cancel is not None and cancel.is_set():
                return False
            chunk = read(BUFFER_SIZE)
            if not chunk:
                return True
            self.total_bytes += len(chunk)
            self._window_bytes += len(chunk)
            now = time.monotonic()
            duration = now - self._window_start
            if duration >= SPEEDTEST_WINDOW_S:
                # Windows that started during the warm-up phase don't count
                if self._window_start - self.start >= SPEEDTEST_WARMUP_S:
                    self.windows.append(self._window_bytes / BYTES_PER_MB / duration)
                    self._check_stable()
                    if self.progress is not None:
                        self.progress(_round(_estimate(self.windows)))
                self._window_start = now
                self._window_bytes = 0
        return True

    def _check_stable(self):
        """Stable = minimum duration reached and the estimate now differs by
        less than SPEEDTEST_STABLE_TOLERANCE from the one a second ago."""
        per_second = round(1 / SPEEDTEST_WINDOW_S)
        if self.elapsed() < SPEEDTEST_MIN_DURATION_S or len(self.windows) <= per_second:
            return
        now = _estimate(self.windows)
        before = _estimate(self.windows[:-per_second])
        if before > 0 and abs(now - before) / before < SPEEDTEST_STABLE_TOLERANCE:
            self.stable = True

    def result(self):
        if self.total_bytes == 0:
            return None
        if self.windows:
            mbps = _estimate(self.windows)
        else:
            # Too short for a single full window: overall average
            mbps = self.total_bytes / BYTES_PER_MB / max(self.elapsed(), 0.001)
        return _round(mbps)


def _estimate(windows):
    """Median of the faster half of the windows (see _Measurement)."""
    faster_half = sorted(windows, reverse=True)[: max(1, len(windows) // 2)]
    return statistics.median(faster_half)


def _round(mbps):
    # Below 1 MB/s two decimals, otherwise e.g. 0.04 would show as 0.0
    return round(mbps, 2 if mbps < 1 else 1)


def _open(url):
    if url.startswith("\\\\"):
        return open(url, "rb")
    return urllib.request.urlopen(url, timeout=SPEEDTEST_READ_TIMEOUT_S)


def _open_with_deadline(url, cancel=None):
    """
    Opens the address, but waits at most SPEEDTEST_CONNECT_DEADLINE_S seconds
    for it (then TimeoutError) and reacts to cancel meanwhile (then None). The
    actual connection setup runs in a helper thread because it cannot be
    interrupted from outside (name resolution, trying every server address in
    turn). If the helper thread keeps running past the deadline, it closes a
    connection that still comes about late by itself.
    """
    state = {"given_up": False}
    lock = threading.Lock()

    def connect():
        try:
            stream = _open(url)
        except Exception as error:  # noqa: BLE001 - re-raised below
            state["error"] = error
            return
        with lock:
            if state["given_up"]:
                stream.close()
            else:
                state["stream"] = stream

    def give_up():
        with lock:
            state["given_up"] = True
            if "stream" in state:
                state["stream"].close()

    helper = threading.Thread(target=connect, daemon=True)
    helper.start()
    deadline = time.monotonic() + SPEEDTEST_CONNECT_DEADLINE_S
    while helper.is_alive():
        if cancel is not None and cancel.is_set():
            give_up()
            return None
        if time.monotonic() >= deadline:
            give_up()
            raise TimeoutError("connecting takes too long")
        helper.join(0.1)
    if "error" in state:
        raise state["error"]
    return state["stream"]


def run_speedtest(urls, cancel=None, progress=None) -> tuple[float | None, str | None]:
    """
    Tries the URLs/UNC paths in order and returns (MB/s, None) for the first
    reachable one, or (None, error text) if none worked. Blocks - run it in a
    background thread (workers.SpeedtestWorker). cancel (threading.Event,
    optional) ends the test early, e.g. on program exit. progress (optional)
    receives live estimates in MB/s.
    """
    last_error = t("error.no_address")
    for url in urls:
        if cancel is not None and cancel.is_set():
            return None, t("error.cancelled")
        measurement = _Measurement(progress)
        try:
            for _ in range(SPEEDTEST_MAX_DOWNLOADS):
                stream = _open_with_deadline(url, cancel)
                if stream is None:
                    return None, t("error.cancelled")
                with stream:
                    if not measurement.read(stream, cancel):
                        return None, t("error.cancelled")
                if (measurement.total_bytes == 0 or measurement.limit_reached() or measurement.stable
                        or measurement.elapsed() >= SPEEDTEST_MIN_DURATION_S):
                    break
                # File finished sooner than the minimum duration: download again
        except Exception as error:  # noqa: BLE001 - skip any broken address
            # Caught broadly: besides network errors (OSError), urllib raises
            # e.g. ValueError for typos in the address and
            # http.client.IncompleteRead for aborted downloads.
            # If only a repeated download failed, the data so far still counts.
            if measurement.total_bytes == 0:
                last_error = f"{_shorten(url)}: {_readable_error(error)}"
                continue
        # "is not None" instead of truthiness: 0.0 MB/s (extremely slow but
        # reachable source) is a valid result too.
        result = measurement.result()
        if result is not None:
            return result, None
        last_error = f"{_shorten(url)}: {t('error.no_data')}"
    return None, last_error


def _shorten(url, length=50):
    return url if len(url) <= length else url[: length - 1] + "…"


def _readable_error(error):
    """Turns technical errors (e.g. "urlopen error [WinError 10061] ...")
    into a short text for the notification."""
    if isinstance(error, urllib.error.HTTPError):
        return t("error.http", code=error.code)
    # Timeout (own deadline or wrapped by urllib): usually the user's own
    # internet connection is down, not the server
    if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
        return t("error.no_response")
    if isinstance(error, ValueError):
        return t("error.invalid")
    if isinstance(error, FileNotFoundError):
        return t("error.not_found")
    if isinstance(error, PermissionError):
        return t("error.access_denied")
    if isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return t("error.server_unreachable")
    if isinstance(error, OSError):
        return t("error.unreachable")
    return t("error.aborted")
