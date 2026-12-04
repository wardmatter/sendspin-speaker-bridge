"""Identify speaker models and apply their community-contributed delay presets."""

from __future__ import annotations

import json
import re
import unicodedata
from functools import cache
from pathlib import Path
from typing import NotRequired, TypedDict

_GENERATION = re.compile(r"\b(?:gen(?:eration)? (\d+)|(\d+) (?:st|nd|rd|th) gen(?:eration)?)\b")
_DIMENSIONS = re.compile(r"\b(\d{1,3})(?: (?:in|inch|inches|cm))? x \1(?: (in|inch|inches|cm))?\b")
_WIDTH = re.compile(r"\b(\d{1,3}) (in|inch|inches|cm)\b")
_BARE_WIDTH = re.compile(r"\d{1,3}")
_AUTOMATIC_SOURCES = ("auto_pending", "bluez_delay_report", "codec_fallback")


class SpeakerPreset(TypedDict):
    model: str
    family: str
    delay_ms: int
    source: str
    generation: NotRequired[int]
    size_cm: NotRequired[int]
    aliases: NotRequired[list[str]]
    artwork_variants: NotRequired[list[str]]
    exclude_words: NotRequired[list[str]]
    model_reference: NotRequired[str]


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("\N{MULTIPLICATION SIGN}", "x")
    value = re.sub(r'(?<=\d)["″]', " inch", value)
    value = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", value)
    return " ".join(re.findall(r"[a-z0-9]+", value))


@cache
def _presets() -> tuple[SpeakerPreset, ...]:
    return tuple(json.loads(Path(__file__).with_name("speaker-delay-presets.json").read_text(encoding="utf-8")))


def _size_cm(label: str, family: str) -> int | None:
    match = _DIMENSIONS.search(label) or _WIDTH.search(label)
    if match:
        number, unit = match.groups()
        if unit == "cm" or (unit is None and int(number) >= 15):
            return int(number)
        return round(int(number) * 2.54)
    # Bluetooth names often drop the unit, e.g. VAPPEBY 20 gen3 or VAPPEBY 8.
    suffix = f" {label} ".partition(f" {family} ")[2].split()
    if suffix and _BARE_WIDTH.fullmatch(suffix[0]):
        number = int(suffix[0])
        return number if number >= 15 else round(number * 2.54)
    return None


def _match_label(label: str) -> tuple[int | None, bool]:
    """Return the unique best delay and whether this label identified a variant."""
    generation_match = _GENERATION.search(label)
    generation = int(generation_match[1] or generation_match[2]) if generation_match else None
    without_generation = " ".join(_GENERATION.sub("", label).split())
    candidates: list[tuple[int, int]] = []
    has_model_evidence = False
    for preset in _presets():
        if any(f" {_normalize(alias)} " in f" {label} " for alias in preset.get("aliases", [])):
            candidates.append((3, preset["delay_ms"]))
            has_model_evidence = True
            continue
        family = _normalize(preset["family"])
        if f" {family} " not in f" {label} ":
            continue
        expected = (preset.get("generation"), preset.get("size_cm"))
        excluded = any(f" {_normalize(word)} " in f" {label} " for word in preset.get("exclude_words", []))
        if excluded:
            has_model_evidence = True
            continue
        if expected == (None, None):
            candidates.append((0, preset["delay_ms"]))
            continue
        actual = (generation, _size_cm(without_generation, family))
        if actual == (None, None):
            continue
        has_model_evidence = True
        if any(
            wanted is not None and got is not None and wanted != got
            for wanted, got in zip(expected, actual, strict=False)
        ):
            continue
        score = sum(wanted is not None and wanted == got for wanted, got in zip(expected, actual, strict=False))
        if score:
            candidates.append((score, preset["delay_ms"]))
    if not candidates:
        return None, has_model_evidence
    best = max(score for score, _ in candidates)
    delays = {delay for score, delay in candidates if score == best}
    return (next(iter(delays)) if len(delays) == 1 else None), True


def find_speaker_delay_preset(
    advertised_name: str = "", display_name: str = "", *, artwork_variant: str = ""
) -> int | None:
    """Use the advertised model, a selected model, or the editable title in that order."""
    delay, identified = _match_label(_normalize(advertised_name))
    if identified:
        return delay
    if artwork_variant:
        for preset in _presets():
            if artwork_variant in preset.get("artwork_variants", []):
                return preset["delay_ms"]
    return _match_label(_normalize(display_name))[0]


def apply_speaker_delay_preset(device: dict) -> bool:
    """Replace an automatic estimate with a model preset, preserving explicit offsets."""
    source = device.get("static_delay_source")
    offset = device.get("static_delay_ms")
    missing = offset is None and source in (None, "", "default", "legacy")
    default_zero = offset == 0 and source == "default"
    if not (missing or default_zero or source in _AUTOMATIC_SOURCES):
        return False
    delay = find_speaker_delay_preset(
        str(device.get("advertised_name") or ""),
        str(device.get("name") or device.get("player_name") or ""),
        artwork_variant=str(device.get("artwork_variant") or ""),
    )
    if delay is None:
        return False
    device["static_delay_ms"] = delay
    device["static_delay_source"] = "preset"
    device.pop("static_delay_calibrated_at", None)
    device.pop("static_delay_codec", None)
    return True
