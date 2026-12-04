"""Check the option contract for the single add-on published by this fork."""

from __future__ import annotations

import re
from pathlib import Path

ADDON_CONFIG = Path(__file__).resolve().parents[2] / "speaker-bridge" / "config.yaml"


def _read_section_keys(yaml_path: Path, section: str) -> set[str]:
    """Return the top-level keys nested under ``section:`` in *yaml_path*.

    Hand-rolled scanner because the runtime venv doesn't ship PyYAML.
    Recognises only what the addon configs use today: a top-level
    ``section:`` line followed by 2-space-indented ``key: value`` or
    ``key:`` (list/dict opener) lines.  Stops as soon as it hits the
    next top-level (column-0) non-blank, non-comment line.
    """
    text = yaml_path.read_text()
    keys: set[str] = set()
    in_section = False
    section_re = re.compile(rf"^{re.escape(section)}\s*:\s*$")
    nested_re = re.compile(r"^  ([A-Za-z_][A-Za-z0-9_]*)\s*:")
    for raw in text.splitlines():
        if section_re.match(raw):
            in_section = True
            continue
        if not in_section:
            continue
        # End of section: any non-blank, non-comment line at column 0.
        stripped = raw.rstrip()
        if stripped and not stripped.startswith(" ") and not stripped.startswith("#"):
            break
        m = nested_re.match(raw)
        if m:
            keys.add(m.group(1))
    return keys


def test_addon_defaults_have_a_supervisor_schema():
    defaults = _read_section_keys(ADDON_CONFIG, "options")
    assert defaults <= _read_section_keys(ADDON_CONFIG, "schema")


def test_speaker_bridge_settings_have_supervisor_defaults():
    synced_settings = {"bridge_name", "sendspin_server", "sendspin_port", "base_listen_port"}
    assert synced_settings <= _read_section_keys(ADDON_CONFIG, "options")


def test_pairing_and_authentication_settings_stay_out_of_the_supervisor_form():
    managed_in_bridge = {"auth_enabled", "bluetooth_adapters", "bluetooth_devices"}
    assert managed_in_bridge.isdisjoint(_read_section_keys(ADDON_CONFIG, "schema"))
