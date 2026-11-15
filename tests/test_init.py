"""Setup, entities, old servers, auth failures, the watched event, diagnostics."""

from __future__ import annotations

import copy
from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed
from pytest_homeassistant_custom_component.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.yt_mcp.const import DOMAIN, EVENT_VIDEO_WATCHED, STATS_PATH, STATUS_PATH

from .conftest import TOKEN, URL


def _state(hass: HomeAssistant, unique_suffix: str, platform: str = "sensor") -> str:
    reg = er.async_get(hass)
    entry = next(e for e in reg.entities.values() if e.unique_id.endswith(f"_{unique_suffix}") and e.domain == platform)
    st = hass.states.get(entry.entity_id)
    assert st is not None, entry.entity_id
    return st


async def _setup(hass: HomeAssistant, config_entry) -> None:
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_creates_entities(hass: HomeAssistant, mock_server, config_entry) -> None:
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED

    assert _state(hass, "problem", "binary_sensor").state == "off"
    assert _state(hass, "google_token", "binary_sensor").state == "off"
    assert _state(hass, "quota_used").state == "1240"
    assert _state(hass, "backup_age").state == "5.2"
    assert _state(hass, "last_poll").state == "2026-10-16T15:23:00+00:00"

    assert _state(hass, "watched_today").state == "1"
    assert _state(hass, "watched_7d").state == "4"
    assert _state(hass, "backlog_items").state == "9"
    assert _state(hass, "days_to_empty").state == "90.0"
    lw = _state(hass, "last_watched")
    assert lw.state == "War update" and lw.attributes["channel"] == "DW News"
    assert lw.attributes["theme"] == "World Politics"
    assert _state(hass, "stalest_wait").state == "46"
    assert _state(hass, "quota_remaining").state == "8995"

    # per playlist and per theme
    nv = _state(hass, "playlist_items_PLnew")
    assert nv.state == "8" and nv.name == "yt-mcp New Videos backlog"
    assert _state(hass, "playlist_watched_7d_PLnew").state == "4"
    assert _state(hass, "playlist_days_to_empty_PLlong").state == "unknown"
    wp = _state(hass, "theme_world_politics")
    assert wp.state == "3" and wp.attributes["status"] == "shrinking"
    assert wp.name == "yt-mcp World Politics backlog"
    assert hass.states.get("sensor.yt_mcp_economy_money_backlog") is not None

    dev = next(iter(er.async_get(hass).entities.values())).device_id
    assert dev is not None
    # a server before 3.2.0 has no curation fields: no curation entities
    assert not [e for e in er.async_get(hass).entities.values() if "_auto_" in e.unique_id or "curation" in e.unique_id]


async def test_token_never_lands_in_state_or_diagnostics(
    hass: HomeAssistant, hass_client, mock_server, config_entry
) -> None:
    await _setup(hass, config_entry)
    for st in hass.states.async_all():
        assert TOKEN not in str(st.attributes) and TOKEN not in st.state
    diag = await get_diagnostics_for_config_entry(hass, hass_client, config_entry)
    assert diag["entry"]["data"]["token"] == "**REDACTED**"
    assert diag["stats"]["data"]["schema"] == 1


async def test_old_server_gets_health_only_and_a_repair(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status_json, config_entry
) -> None:
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=status_json)
    aioclient_mock.get(f"{URL}{STATS_PATH}", status=404)
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    assert config_entry.runtime_data.stats is None
    assert _state(hass, "problem", "binary_sensor").state == "off"
    assert not [e for e in er.async_get(hass).entities.values() if e.unique_id.endswith("_watched_today")]
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"stats_unsupported_{config_entry.entry_id}")


async def test_refused_token_starts_reauth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry
) -> None:
    aioclient_mock.get(f"{URL}{STATUS_PATH}", status=401)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


async def test_unreachable_server_retries(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry
) -> None:
    aioclient_mock.get(f"{URL}{STATUS_PATH}", status=502)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_problem_turns_on_with_reasons(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status_json, stats_json, config_entry
) -> None:
    bad = {
        **status_json,
        "ok": False,
        "google_token_usable": False,
        "problems": ["google token not usable: re-authorise YouTube on /admin"],
    }
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=bad)
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=stats_json)
    await _setup(hass, config_entry)
    p = _state(hass, "problem", "binary_sensor")
    assert p.state == "on" and p.attributes["problems"] == bad["problems"]
    assert _state(hass, "google_token", "binary_sensor").state == "on"


async def test_new_watch_fires_event_and_new_playlist_appears(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status_json, stats_json, config_entry
) -> None:
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=status_json)
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=stats_json)
    await _setup(hass, config_entry)
    events = async_capture_events(hass, EVENT_VIDEO_WATCHED)

    # same data again: no event
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=16))
    await hass.async_block_till_done()
    assert events == []

    newer = copy.deepcopy(stats_json)
    newer["last_watched"] = {
        **newer["last_watched"],
        "title": "Rail in Japan",
        "channel": "Not Just Bikes",
        "at": "2026-10-16T18:00:00+00:00",
    }
    newer["playlists"].append(
        {**newer["playlists"][1], "id": "PLthird", "name": "Discovery Queue", "key": "discovery_queue", "items": 50}
    )
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=status_json)
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=newer)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=32))
    await hass.async_block_till_done()

    assert len(events) == 1 and events[0].data["title"] == "Rail in Japan"
    assert events[0].data["channel"] == "Not Just Bikes"
    assert _state(hass, "last_watched").state == "Rail in Japan"
    assert _state(hass, "playlist_items_PLthird").state == "50"


async def test_unload(hass: HomeAssistant, mock_server, config_entry) -> None:
    await _setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.NOT_LOADED


async def test_edge_403_is_not_a_token_problem(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status_json, stats_json, config_entry
) -> None:
    """A 403 from the server's edge gate makes entities unavailable but does not start a reauth."""
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=status_json)
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=stats_json)
    await _setup(hass, config_entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}{STATUS_PATH}", status=403, text="forbidden")
    aioclient_mock.get(f"{URL}{STATS_PATH}", status=403, text="forbidden")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=16))
    await hass.async_block_till_done()
    assert _state(hass, "problem", "binary_sensor").state == "unavailable"
    assert _state(hass, "backlog_items").state == "unavailable"
    assert not [f for f in hass.config_entries.flow.async_progress() if f["context"]["source"] == "reauth"]
    assert config_entry.state is ConfigEntryState.LOADED


def _status_3_2(status_json: dict, attention: list[str]) -> dict:
    return {
        **status_json,
        "version": "3.2.0",
        "curation_attention": attention,
        "admin_url": f"{URL}/admin/curation",
        "auto_mode": "shadow",
        "auto_sort_mode": "dry",
        "auto_review_open": 2,
        "auto_review_oldest_hours": 30.5,
        "auto_unclassified": 1,
        "auto_channels_to_confirm": 0,
        "auto_last_run_age_min": 10,
        "auto_cost_30d_usd": 0.0071,
        "auto": {
            "paused": False,
            "last_run": {"summary": "shadow: 6 classified (shadow 6)", "error": None},
            "unclassified_by_playlist": {"New Videos": 1},
        },
    }


async def test_curation_entities_on_a_3_2_server(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status_json, stats_json, config_entry
) -> None:
    s32 = _status_3_2(status_json, ["1 video(s) in Unclassified", "the oldest review item has waited 30 h"])
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=s32)
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=stats_json)
    await _setup(hass, config_entry)

    att = _state(hass, "curation_attention", "binary_sensor")
    assert att.state == "on" and att.name == "yt-mcp Curation needs attention"
    assert att.attributes["items"] == s32["curation_attention"]
    assert att.attributes["admin_url"] == f"{URL}/admin/curation"
    # attention is not a server problem
    assert _state(hass, "problem", "binary_sensor").state == "off"

    rev = _state(hass, "auto_review_open")
    assert rev.state == "2" and rev.attributes["oldest_hours"] == 30.5
    unc = _state(hass, "auto_unclassified")
    assert unc.state == "1" and unc.attributes["by_playlist"] == {"New Videos": 1}
    assert _state(hass, "auto_review_oldest").state == "30.5"
    assert _state(hass, "auto_channels_to_confirm").state == "0"
    assert _state(hass, "auto_mode").state == "shadow"
    assert _state(hass, "auto_sort_mode").state == "dry"
    last = _state(hass, "auto_last_run")
    assert last.state == "2026-10-16T15:20:00+00:00" and last.attributes["summary"].startswith("shadow: 6")
    assert _state(hass, "auto_cost_30d").state == "0.0071"

    # once the list is empty the binary sensor turns off
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}{STATUS_PATH}", json=_status_3_2(status_json, []))
    aioclient_mock.get(f"{URL}{STATS_PATH}", json=stats_json)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
    await hass.async_block_till_done()
    att = _state(hass, "curation_attention", "binary_sensor")
    assert att.state == "off" and att.attributes["items"] == []
