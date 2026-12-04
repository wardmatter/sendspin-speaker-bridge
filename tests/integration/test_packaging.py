import tomllib
from pathlib import Path


def test_entrypoint_sets_ha_config_dir_before_config_diagnostics():
    entrypoint = (Path(__file__).resolve().parents[2] / "entrypoint.sh").read_text()

    assert entrypoint.index("export CONFIG_DIR=/data") < entrypoint.rindex("_refresh_config_diagnostics")


def test_entrypoint_reports_audio_uid_mismatch_diagnostics():
    entrypoint = (Path(__file__).resolve().parents[2] / "entrypoint.sh").read_text()

    assert "RUNTIME_UID=$(id -u" in entrypoint
    assert 'APP_RUNTIME_SPEC="${APP_RUNTIME_UID}:${APP_RUNTIME_GID}"' in entrypoint
    assert "gosu" in entrypoint
    assert "AUDIO_PROBE_STATUS" in entrypoint
    assert "User-scoped audio socket targets UID" in entrypoint
    assert "App UID:" in entrypoint


def test_entrypoint_waits_for_cold_boot_dependencies_before_launch():
    entrypoint = (Path(__file__).resolve().parents[2] / "entrypoint.sh").read_text()

    assert "STARTUP_DEPENDENCY_WAIT_ATTEMPTS" in entrypoint
    assert "STARTUP_DEPENDENCY_WAIT_DELAY_SECONDS" in entrypoint
    assert "Waiting for startup dependencies before launching bridge" in entrypoint
    assert "Startup Wait:" in entrypoint
    assert "_configured_devices_present" in entrypoint


def test_entrypoint_reports_component_versions_in_diagnostics_banner():
    entrypoint = (Path(__file__).resolve().parents[2] / "entrypoint.sh").read_text()

    # Component versions must be captured.
    assert "bluetoothctl --version" in entrypoint
    assert "uname -r" in entrypoint
    assert "python3 --version" in entrypoint
    assert "Server Name:" in entrypoint
    assert "Server Version:" in entrypoint

    # And rendered in the diagnostics banner.
    for label in ("Kernel:", "Python:", "BlueZ:", "Audio Srv:"):
        assert label in entrypoint, f"missing {label!r} in diagnostics banner"


def test_wheel_ships_the_sync_core():
    pyproject = tomllib.loads((Path(__file__).resolve().parents[2] / "pyproject.toml").read_text())
    assert pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == [
        "src/sendspin_bridge",
        "src/sendspin_sync",
    ]
