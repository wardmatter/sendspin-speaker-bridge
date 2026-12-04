import pytest

from sendspin_bridge.config.speaker_presets import apply_speaker_delay_preset, find_speaker_delay_preset


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("IKEA KULGLASS Dark Green", 403),
        ("VAPPEBY 20 gen3", 200),
        ("VAPPEBY_20_GEN.3", 200),
        ("vappeby20GEN3", 200),
        ("VAPPEBY 20\N{MULTIPLICATION SIGN}20 cm", 200),
        ('VAPPEBY 8x8" black', 200),
        ("VAPPEBY 20", 200),
        ("VAPPEBY generation 3", 200),
        ("VAPPEBY 20 3rd Gen", 200),
        ("IKEA E2036", 200),
        ("VAPPEBY", None),
        ("VAPPEBY 20 Gen 2", None),
        ("VAPPEBY 20 2nd generation", None),
        ("VAPPEBY Gen 3 30 cm", None),
        ("VAPPEBY Gen 3 12x12 in", None),
        ("VAPPEBY waterproof portable", None),
        ("VAPPEBY speaker lamp outdoor", None),
        ("ENEBY 20 Gen 2", None),
        ("OTHER VAPPEBYSTYLE 20", None),
    ],
)
def test_model_and_partial_label_matching(name, value):
    assert find_speaker_delay_preset(name) == value


def test_advertised_variant_takes_precedence():
    assert find_speaker_delay_preset("VAPPEBY", "VAPPEBY 20 Gen 3") == 200
    assert find_speaker_delay_preset("VAPPEBY Outdoor Lamp", "VAPPEBY 20 Gen 3") is None
    assert find_speaker_delay_preset("VAPPEBY 20 Gen 2", "VAPPEBY 20 Gen 3") is None


def test_explicit_variant_disambiguates_a_family_only_bluetooth_name():
    assert find_speaker_delay_preset("VAPPEBY", artwork_variant="vappeby-gen3-black") == 200
    assert find_speaker_delay_preset("VAPPEBY", artwork_variant="vappeby-lamp-gray") is None
    assert find_speaker_delay_preset("VAPPEBY Outdoor Lamp", artwork_variant="vappeby-gen3-black") is None


@pytest.mark.parametrize(
    "source", ["manual", "manual_calibration", "microphone_calibration", "recommendation", "legacy", None]
)
def test_a_saved_explicit_offset_is_preserved(source):
    device = {"name": "VAPPEBY 20 Gen 3", "static_delay_ms": 0, "static_delay_source": source}
    assert not apply_speaker_delay_preset(device)
    assert device["static_delay_ms"] == 0


@pytest.mark.parametrize("source", ["auto_pending", "bluez_delay_report", "codec_fallback"])
def test_a_measured_preset_replaces_an_automatic_estimate(source):
    device = {"advertised_name": "VAPPEBY20 GEN3", "static_delay_ms": 125, "static_delay_source": source}
    assert apply_speaker_delay_preset(device)
    assert device["static_delay_ms"] == 200
    assert device["static_delay_source"] == "preset"


@pytest.mark.parametrize(("delay", "source"), [(0, "default"), (None, None), (None, "legacy")])
def test_default_or_unset_timing_accepts_a_model_preset(delay, source):
    device = {"advertised_name": "KULGLASS", "static_delay_ms": delay, "static_delay_source": source}
    assert apply_speaker_delay_preset(device)
    assert (device["static_delay_ms"], device["static_delay_source"]) == (403, "preset")
