import struct

import pytest

from sendspin_bridge.services.audio.microphone_delay import MeasurementError, build_probe, estimate_fixed_delay


@pytest.mark.parametrize("delay_ms", [0, 403, 880])
def test_clicks_resolve_delays_beyond_one_normal_metronome_period(delay_ms):
    stereo = list(struct.iter_unpack("<hh", build_probe()))
    probe = [left / 32768 for left, _ in stereo[::6]]
    reference = [0.0] * 1600 + probe + [0.0] * 22400
    shift = delay_ms * 8
    microphone = [0.0] * shift + [0.35 * sample for sample in reference[: len(reference) - shift]]

    assert estimate_fixed_delay(reference, microphone).delay_ms == pytest.approx(delay_ms, abs=3)


def test_silence_does_not_return_an_offset():
    with pytest.raises(MeasurementError):
        estimate_fixed_delay([0.0] * 4000, [0.0] * 4000)
