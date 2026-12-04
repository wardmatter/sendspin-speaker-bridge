from __future__ import annotations

import asyncio
import importlib
from types import SimpleNamespace

import pytest

from tests.support.api_client import wait_for_job


@pytest.fixture()
def config_client(tmp_path, monkeypatch):
    import sendspin_bridge.application.config as api_config
    import sendspin_bridge.config as config

    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(api_config, "CONFIG_FILE", tmp_path / "config.json")
    (tmp_path / "config.json").write_text("{}")

    from tests.support.api_client import make_client

    return make_client()


def test_start_upgrade_job_passes_release_tag(monkeypatch):
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    calls = []

    def fake_run(cmd, capture_output, text, timeout):
        calls.append(cmd)
        if cmd[:2] == ["systemctl", "show"]:
            return SimpleNamespace(returncode=0, stdout="inactive\n", stderr="")
        if cmd[:2] == ["systemctl", "reset-failed"]:
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return SimpleNamespace(returncode=0, stdout="queued\n", stderr="")

    monkeypatch.setattr(update_checker, "_resolve_upgrade_script", lambda: "/opt/sendspin-client/lxc/upgrade.sh")
    monkeypatch.setattr(update_checker.subprocess, "run", fake_run)

    result = update_checker._start_upgrade_job("2.32.0")

    assert result["success"] is True
    assert result["started"] is True
    assert result["target_ref"] == "v2.32.0"
    assert calls[2][-2:] == ["--branch", "v2.32.0"]


def test_start_upgrade_job_returns_running_state(monkeypatch):
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    def fake_run(cmd, capture_output, text, timeout):
        assert cmd[:2] == ["systemctl", "show"]
        return SimpleNamespace(returncode=0, stdout="active\n", stderr="")

    monkeypatch.setattr(update_checker, "_resolve_upgrade_script", lambda: "/opt/sendspin-client/lxc/upgrade.sh")
    monkeypatch.setattr(update_checker.subprocess, "run", fake_run)

    result = update_checker._start_upgrade_job("v2.32.0")

    assert result == {
        "success": True,
        "started": False,
        "already_running": True,
        "unit": "sendspin-upgrade.service",
    }


def test_parse_version_orders_beta_rc_and_stable():
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    assert update_checker._parse_version("v2.41.0-beta.2") < update_checker._parse_version("v2.41.0-rc.1")
    assert update_checker._parse_version("v2.41.0-rc.1") < update_checker._parse_version("v2.41.0")


def test_select_latest_release_filters_by_channel():
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    releases = [
        {"tag_name": "v2.41.0-beta.2", "prerelease": True, "draft": False},
        {"tag_name": "v2.41.0-rc.1", "prerelease": True, "draft": False},
        {"tag_name": "v2.40.9", "prerelease": False, "draft": False},
        {"tag_name": "v2.41.0", "prerelease": False, "draft": False},
    ]

    assert update_checker._select_latest_release(releases, "beta")["tag_name"] == "v2.41.0-beta.2"
    assert update_checker._select_latest_release(releases, "rc")["tag_name"] == "v2.41.0-rc.1"
    assert update_checker._select_latest_release(releases, "stable")["tag_name"] == "v2.41.0"


def test_select_latest_tag_filters_by_channel():
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    tags = [
        {"name": "v2.41.0-beta.2"},
        {"name": "v2.41.0-rc.1"},
        {"name": "v2.40.9"},
        {"name": "invalid-tag"},
    ]

    assert update_checker._select_latest_tag(tags, "beta")["name"] == "v2.41.0-beta.2"
    assert update_checker._select_latest_tag(tags, "rc")["name"] == "v2.41.0-rc.1"
    assert update_checker._select_latest_tag(tags, "stable")["name"] == "v2.40.9"


def test_check_latest_version_uses_releases_for_stable(monkeypatch):
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    update_checker = importlib.reload(update_checker)

    async def fake_fetch_releases():
        return [
            {
                "tag_name": "v2.41.0",
                "html_url": "https://example.invalid/releases/v2.41.0",
                "published_at": "2026-03-19T00:00:00Z",
                "body": "Stable notes",
                "prerelease": False,
                "draft": False,
            }
        ]

    async def fake_fetch_tags():
        raise AssertionError("stable update checks must not query tag-only prerelease metadata")

    monkeypatch.setattr(update_checker, "_fetch_releases", fake_fetch_releases)
    monkeypatch.setattr(update_checker, "_fetch_tags", fake_fetch_tags)

    latest = asyncio.run(update_checker.check_latest_version("stable"))

    assert latest == {
        "version": "2.41.0",
        "tag": "v2.41.0",
        "url": "https://example.invalid/releases/v2.41.0",
        "published_at": "2026-03-19T00:00:00Z",
        "body": "Stable notes",
        "channel": "stable",
        "target_ref": "v2.41.0",
        "prerelease": False,
    }


def test_check_latest_version_uses_tags_for_prerelease(monkeypatch):
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    update_checker = importlib.reload(update_checker)

    async def fake_fetch_releases():
        raise AssertionError("rc update checks must not depend on GitHub release objects")

    async def fake_fetch_tags():
        return [{"name": "v2.41.0-rc.2"}, {"name": "v2.41.0-rc.1"}]

    async def fake_fetch_changelog_section_for_tag(tag):
        assert tag == "v2.41.0-rc.2"
        return "### Fixed\n- RC tag notes"

    monkeypatch.setattr(update_checker, "_fetch_releases", fake_fetch_releases)
    monkeypatch.setattr(update_checker, "_fetch_tags", fake_fetch_tags)
    monkeypatch.setattr(update_checker, "_fetch_changelog_section_for_tag", fake_fetch_changelog_section_for_tag)

    latest = asyncio.run(update_checker.check_latest_version("rc"))

    assert latest == {
        "version": "2.41.0-rc.2",
        "tag": "v2.41.0-rc.2",
        "url": "https://github.com/trudenboy/sendspin-bt-bridge/tree/v2.41.0-rc.2",
        "published_at": "",
        "body": "### Fixed\n- RC tag notes",
        "channel": "rc",
        "target_ref": "v2.41.0-rc.2",
        "prerelease": True,
    }


def test_api_update_apply_starts_requested_version(config_client, monkeypatch):
    import sendspin_bridge.application.config as api_config

    captured = {}
    monkeypatch.setattr(api_config, "_detect_runtime", lambda: "systemd")

    def fake_start_upgrade_job(target_ref):
        captured["target_ref"] = target_ref
        return {"success": True, "started": True, "already_running": False, "unit": "sendspin-upgrade.service"}

    monkeypatch.setattr(api_config, "_start_upgrade_job", fake_start_upgrade_job)

    resp = config_client.post("/api/v1/updates/apply", json={"ref": "2.32.0"})

    assert resp.status_code == 202
    assert captured["target_ref"] == "2.32.0"
    assert resp.json()["message"] == "Upgrade started."


def test_api_update_check_uses_selected_channel(config_client, monkeypatch, bridge_loop):
    import sendspin_bridge.application.config as api_config

    captured = {}
    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "rc"})

    async def fake_check_latest_version(channel=None):
        captured["channel"] = channel
        return {
            "version": "2.41.0-rc.1",
            "tag": "v2.41.0-rc.1",
            "url": "https://example.invalid/rc",
            "published_at": "",
            "body": "",
            "channel": "rc",
            "target_ref": "v2.41.0-rc.1",
            "prerelease": True,
        }

    monkeypatch.setattr(api_config, "check_latest_version", fake_check_latest_version)

    resp = config_client.post("/api/v1/updates/check")

    assert resp.status_code == 202
    job = wait_for_job(config_client, resp.json())
    assert captured["channel"] == "rc"
    assert job["status"] == "succeeded"
    assert job["result"]["channel"] == "rc"


def test_api_update_check_uses_runtime_version_ref_for_rc_updates(config_client, monkeypatch, bridge_loop):
    import sendspin_bridge.application.config as api_config

    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "rc"})
    monkeypatch.setattr(api_config, "get_runtime_version", lambda: "2.41.0-rc.1")

    async def fake_check_latest_version(channel=None):
        assert channel == "rc"
        return {
            "version": "2.41.0-rc.2",
            "tag": "v2.41.0-rc.2",
            "url": "https://example.invalid/rc",
            "published_at": "",
            "body": "",
            "channel": "rc",
            "target_ref": "v2.41.0-rc.2",
            "prerelease": True,
        }

    monkeypatch.setattr(api_config, "check_latest_version", fake_check_latest_version)

    resp = config_client.post("/api/v1/updates/check")

    assert resp.status_code == 202
    payload = wait_for_job(config_client, resp.json())["result"]
    assert payload["update_available"] is True
    assert payload["current_version"] == "2.41.0-rc.1"
    assert payload["version"] == "2.41.0-rc.2"


def test_api_update_info_reports_beta_channel_warning(config_client, monkeypatch):
    import sendspin_bridge.application.config as api_config
    import sendspin_bridge.bridge.state as state

    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "beta", "AUTO_UPDATE": False})
    monkeypatch.setattr(api_config, "_detect_runtime", lambda: "docker")
    state.set_update_available(
        {
            "version": "2.41.0-beta.1",
            "tag": "v2.41.0-beta.1",
            "channel": "beta",
            "url": "https://example.invalid/beta",
        }
    )

    try:
        resp = config_client.get("/api/v1/updates")
    finally:
        state.set_update_available(None)

    assert resp.status_code == 200
    data = resp.json()
    assert data["channel"] == "beta"
    assert "Beta channel" in data["channel_warning"]
    assert data["command"] == "docker compose pull && docker compose up -d"
    assert data["docker_image"] == "ghcr.io/trudenboy/sendspin-bt-bridge:beta"


def test_api_update_info_reports_matching_ha_addon_delivery_channel(config_client, monkeypatch):
    import sendspin_bridge.application.config as api_config
    import sendspin_bridge.bridge.state as state

    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "rc", "AUTO_UPDATE": False})
    monkeypatch.setattr(api_config, "_detect_runtime", lambda: "ha_addon")
    monkeypatch.setattr(
        api_config,
        "_get_ha_addon_delivery_details",
        lambda: {
            "channel": "rc",
            "slug": "85b1ecde_sendspin_bt_bridge_rc",
            "name": "Sendspin Bluetooth Bridge (RC)",
        },
    )
    state.set_update_available(None)

    resp = config_client.get("/api/v1/updates")

    assert resp.status_code == 200
    data = resp.json()
    assert data["delivery_channel"] == "rc"
    assert data["delivery_slug"] == "85b1ecde_sendspin_bt_bridge_rc"
    assert data["channel_switch_required"] is False
    assert "Sendspin Bluetooth Bridge (RC)" in data["instructions"]


def test_api_update_info_flags_when_selected_channel_differs_from_installed_ha_variant(config_client, monkeypatch):
    import sendspin_bridge.application.config as api_config
    import sendspin_bridge.bridge.state as state

    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "beta", "AUTO_UPDATE": False})
    monkeypatch.setattr(api_config, "_detect_runtime", lambda: "ha_addon")
    monkeypatch.setattr(
        api_config,
        "_get_ha_addon_delivery_details",
        lambda: {
            "channel": "stable",
            "slug": "85b1ecde_sendspin_bt_bridge",
            "name": "Sendspin Bluetooth Bridge",
        },
    )
    state.set_update_available(None)

    resp = config_client.get("/api/v1/updates")

    assert resp.status_code == 200
    data = resp.json()
    assert data["delivery_channel"] == "stable"
    assert data["channel_switch_required"] is True
    assert "Selected update channel is `beta`" in data["instructions"]
    assert "installed Home Assistant addon track is `stable`" in data["instructions"]


def test_api_update_apply_in_ha_addon_returns_matching_variant_guidance(config_client, monkeypatch):
    import sendspin_bridge.application.config as api_config

    monkeypatch.setattr(api_config, "load_config", lambda: {"UPDATE_CHANNEL": "beta"})
    monkeypatch.setattr(api_config, "_detect_runtime", lambda: "ha_addon")
    monkeypatch.setattr(
        api_config,
        "_get_ha_addon_delivery_details",
        lambda: {
            "channel": "stable",
            "slug": "85b1ecde_sendspin_bt_bridge",
            "name": "Sendspin Bluetooth Bridge",
        },
    )

    resp = config_client.post("/api/v1/updates/apply")

    assert resp.status_code == 409
    assert resp.json()["code"] == "manual_update"
    assert "Selected update channel is `beta`" in resp.json()["detail"]


def test_resolve_upgrade_script_prefers_deployment_lxc_path(monkeypatch):
    """Post-2.66 layout installs upgrade.sh under deployment/lxc/. The resolver
    must look there first; the legacy /opt/sendspin-client/lxc/ path is kept as
    a fallback for installs that predate the reorg."""
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    expected = "/opt/sendspin-client/deployment/lxc/upgrade.sh"
    monkeypatch.setattr(update_checker.os.path, "isfile", lambda p: p == expected)

    assert update_checker._resolve_upgrade_script() == expected


def test_resolve_upgrade_script_falls_back_to_legacy_lxc_path(monkeypatch):
    """Operators who installed the bridge before the deployment/ reorg still
    have upgrade.sh under /opt/sendspin-client/lxc/ — the resolver must keep
    finding it so they aren't stranded on the broken update flow."""
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    legacy = "/opt/sendspin-client/lxc/upgrade.sh"
    monkeypatch.setattr(update_checker.os.path, "isfile", lambda p: p == legacy)

    assert update_checker._resolve_upgrade_script() == legacy


def test_resolve_upgrade_script_returns_none_when_no_candidates_exist(monkeypatch):
    import sendspin_bridge.services.diagnostics.update_checker as update_checker

    monkeypatch.setattr(update_checker.os.path, "isfile", lambda p: False)

    assert update_checker._resolve_upgrade_script() is None
