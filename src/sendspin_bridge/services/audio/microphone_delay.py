"""Measure delay from a speaker's Pulse monitor to sound at a host microphone."""

from __future__ import annotations

import logging
import subprocess
import tempfile
import time

from sendspin_bridge.services.audio.latency_calibration import (
    RelativeDelayEstimate,
    build_calibration_pcm,
    build_subsonic_carrier_pcm,
    estimate_relative_delay_ms,
)

logger = logging.getLogger(__name__)
_SAMPLE_RATE = 8000
_PLAY_RATE = 48000
_RECORD_SECONDS = 7
_MAX_DELAY_MS = 1800


class MeasurementError(RuntimeError):
    """There was no trustworthy measurement."""


def build_probe() -> bytes:
    """Repeated chirps at unequal intervals keep a 400 ms delay unambiguous."""
    pcm = bytearray(build_subsonic_carrier_pcm(4 * _PLAY_RATE, sample_rate=_PLAY_RATE))
    chirp = build_calibration_pcm(sample_rate=_PLAY_RATE, duration_seconds=2)
    chirp = chirp[int(0.75 * _PLAY_RATE) * 4 : int(1.10 * _PLAY_RATE) * 4]
    for seconds in (0.6, 1.41, 2.52, 3.16):
        offset = round(seconds * _PLAY_RATE) * 4
        pcm[offset : offset + len(chirp)] = chirp
    return bytes(pcm)


def measure_delay(sink: str, monitor: str, microphone: str) -> RelativeDelayEstimate:
    """Capture both Pulse sources on one clock. Retain no recordings."""
    try:
        from sendspin_bridge.services.audio.player.gst_support import Gst
    except (ImportError, RuntimeError, ValueError) as exc:
        raise MeasurementError("The host audio recording backend is unavailable.") from exc

    branches = [
        f"pulsesrc name={name} provide-clock=false latency-time=10000 ! audioconvert ! audioresample "
        f"! audio/x-raw,format=F32LE,channels=1,rate={_SAMPLE_RATE} "
        f"! appsink name={name}_capture sync=false max-buffers=64 drop=true"
        for name in ("reference", "microphone")
    ]
    try:
        pipeline = Gst.parse_launch(" ".join(branches))
        pipeline.use_clock(Gst.SystemClock.obtain())
        pipeline.get_by_name("reference").set_property("device", monitor)
        pipeline.get_by_name("microphone").set_property("device", microphone)
        captures = [pipeline.get_by_name(name) for name in ("reference_capture", "microphone_capture")]
    except Exception as exc:
        logger.debug("Could not construct microphone capture", exc_info=True)
        raise MeasurementError("The host audio recording backend is unavailable.") from exc

    player = None
    try:
        with tempfile.TemporaryFile() as probe:
            probe.write(build_probe())
            probe.seek(0)
            if pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
                raise MeasurementError("The audio server could not open the recording inputs.")
            signals = [[0.0] * (_SAMPLE_RATE * _RECORD_SECONDS) for _ in captures]
            end_frames = [0, 0]
            bus = pipeline.get_bus()
            start = time.monotonic()
            while time.monotonic() - start < _RECORD_SECONDS:
                error = bus.pop_filtered(Gst.MessageType.ERROR)
                if error is not None:
                    logger.warning("Microphone capture error: %s", error.parse_error()[0])
                    raise MeasurementError("The audio server could not record from the microphone and speaker.")
                for index, capture in enumerate(captures):
                    sample = capture.emit("try-pull-sample", 20 * Gst.MSECOND)
                    if sample is not None:
                        end_frames[index] = max(end_frames[index], _store_sample(Gst, sample, signals[index]))
                if player is None and min(end_frames) >= _SAMPLE_RATE // 5:
                    player = subprocess.Popen(
                        [
                            "paplay",
                            f"--device={sink}",
                            "--raw",
                            "--format=s16le",
                            f"--rate={_PLAY_RATE}",
                            "--channels=2",
                            "--volume=32768",
                        ],
                        stdin=probe,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                if player is not None and player.poll() not in (None, 0):
                    raise MeasurementError("The speaker could not play the test clicks.")
            if player is None or min(end_frames) < (_RECORD_SECONDS - 1) * _SAMPLE_RATE:
                raise MeasurementError("The microphone or speaker monitor stopped sending audio.")
    except OSError as exc:
        raise MeasurementError("The speaker could not play the test clicks.") from exc
    finally:
        if player is not None and player.poll() is None:
            player.kill()
            player.wait()
        pipeline.set_state(Gst.State.NULL)

    return estimate_fixed_delay(signals[0], signals[1])


def _store_sample(gst, sample, signal: list[float]) -> int:
    import struct

    buffer = sample.get_buffer()
    if buffer.pts == gst.CLOCK_TIME_NONE:
        return 0
    timestamp = sample.get_segment().to_running_time(gst.Format.TIME, buffer.pts)
    if timestamp == gst.CLOCK_TIME_NONE:
        return 0
    start = round(timestamp * _SAMPLE_RATE / gst.SECOND)
    count = max(0, min(buffer.get_size() // 4, len(signal) - start))
    if count:
        pcm = buffer.extract_dup(0, count * 4)
        signal[start : start + count] = struct.unpack(f"<{count}f", pcm)
    return start + count if count else 0


def estimate_fixed_delay(reference: list[float], microphone: list[float]) -> RelativeDelayEstimate:
    estimate = estimate_relative_delay_ms(reference, microphone, sample_rate=_SAMPLE_RATE, max_lag_ms=_MAX_DELAY_MS)
    delay = estimate.delay_ms
    if delay is None or not -5 <= delay < _MAX_DELAY_MS - 5 or estimate.confidence < 0.60:
        raise MeasurementError("The test clicks did not line up reliably. Move the microphone closer and try again.")
    return RelativeDelayEstimate(max(0.0, delay), estimate.confidence, True)
