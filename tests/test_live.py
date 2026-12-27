"""Tests for what the Live page of the portal shows on top of the reading."""

import logging
import re
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from .conftest import NOON_TS, URL

SOC = "sensor.fusewatch_battery_soc"
TEMPERATURE = "sensor.fusewatch_battery_temperature"
ENERGY = "sensor.fusewatch_battery_energy"
EMPTY = {"received_ts": None, "live": None}


@pytest.fixture(autouse=True)
def noon(freezer) -> None:
    freezer.move_to("2026-12-20T11:00:10+00:00")


@pytest.fixture
def before_midnight(noon, freezer) -> None:
    """Set the clock before the websocket client gets its token."""
    freezer.move_to("2026-12-20T22:58:30+00:00")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _minutes(hass: HomeAssistant, freezer, count: int) -> None:
    for _ in range(count):
        freezer.tick(timedelta(seconds=60))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)


def _answer(aioclient_mock, **response: Any) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **response)


def _asked(aioclient_mock, part: str = "live") -> list[bool]:
    """Return for each request whether it asked for this part."""
    return [call[1].query.get(part) == "1" for call in aioclient_mock.mock_calls]


async def _ask(hass_ws_client, entry_id: str) -> dict[str, Any]:
    client = await hass_ws_client()
    await client.send_json_auto_id({"type": "fusewatch/live", "entry_id": entry_id})
    return await client.receive_json()


async def test_asks_at_once_and_then_every_five_minutes(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await _minutes(hass, freezer, 10)
    assert _asked(aioclient_mock) == [i % 5 == 0 for i in range(11)]
    assert "live" not in entry.runtime_data.data


async def test_asks_again_after_the_rate_limit(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await _minutes(hass, freezer, 4)
    _answer(aioclient_mock, status=429)
    await _minutes(hass, freezer, 1)
    assert _asked(aioclient_mock) == [True]
    _answer(aioclient_mock, json=payload)
    await _minutes(hass, freezer, 2)
    assert _asked(aioclient_mock) == [True, False]


@pytest.mark.parametrize(
    "failure", [{"status": 503}, {"exc": TimeoutError()}, {"text": "<html>"}]
)
async def test_readings_continue_when_only_live_fails(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, failure
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await _minutes(hass, freezer, 4)
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r"[?&]live=1"), **failure)
    aioclient_mock.get(URL, json=payload)
    states = []
    for _ in range(4):
        await _minutes(hass, freezer, 1)
        states.append(hass.states.get(SOC).state)
    assert _asked(aioclient_mock) == [True, False, True, False]
    assert states == ["unavailable", "64", "unavailable", "64"]


async def test_setup_succeeds_when_only_live_fails(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(re.compile(r"[?&]live=1"), status=503)
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    await _minutes(hass, freezer, 1)
    assert entry.state is ConfigEntryState.LOADED
    assert _asked(aioclient_mock) == [True, False]


@pytest.mark.parametrize("live", [{}, {"live": None}, {"live": "soon"}])
async def test_portal_without_live(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, hass_ws_client, live
) -> None:
    del payload["live"]
    aioclient_mock.get(URL, json=payload | live)
    await _setup(hass, entry)
    await _minutes(hass, freezer, 5)
    assert _asked(aioclient_mock) == [True, False, False, False, False, True]
    assert hass.states.get(SOC).state == "64"
    assert hass.states.get(TEMPERATURE).state == "unavailable"
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result == EMPTY | {"fuse": payload["fuse"]}


async def test_reload_keeps_live(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, hass_ws_client
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    expected = {
        "received_ts": NOON_TS + 10,
        "live": payload["live"],
        "fuse": payload["fuse"],
    }
    for seconds in (10, 31):  # Within the limit of the portal, and after it.
        freezer.tick(timedelta(seconds=seconds))
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert (await _ask(hass_ws_client, entry.entry_id))["result"] == expected
        assert hass.states.get(TEMPERATURE).state == "31.0"
    assert _asked(aioclient_mock) == [True, False]


async def test_user_with_read_access_may_ask(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    entry,
    hass_ws_client,
    hass_admin_user,
    hass_read_only_user,
) -> None:
    payload["live"]["solar_measured"] = [
        {"start_ts": NOON_TS - 900, "battery": 0.25, "house": 0.4}
    ]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    hass_admin_user.groups = hass_read_only_user.groups
    answer = await _ask(hass_ws_client, entry.entry_id)
    assert answer["result"]["live"] == payload["live"]


async def test_unknown_or_unloaded_entry_is_an_error(
    hass: HomeAssistant, aioclient_mock, payload, entry, hass_ws_client, caplog
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    foreign = MockConfigEntry(domain="other", state=ConfigEntryState.LOADED)
    foreign.add_to_hass(hass)
    await hass.config_entries.async_unload(entry.entry_id)
    for entry_id in ("nothing", foreign.entry_id, entry.entry_id):
        answer = await _ask(hass_ws_client, entry_id)
        assert not answer["success"]
        assert answer["error"]["code"] == "not_found"
    assert "Traceback" not in caplog.text


async def test_yesterday_is_not_given(
    before_midnight,
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    entry,
    freezer,
    hass_ws_client,
) -> None:
    """The day changes at 23:00 UTC; the battery itself does not change then."""
    payload["live"]["history"] = [{"start_ts": NOON_TS + 39_300}]  # 22:55 local
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await _minutes(hass, freezer, 1)
    answer = await _ask(hass_ws_client, entry.entry_id)
    assert answer["result"]["live"] == payload["live"]
    await _minutes(hass, freezer, 1)
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result == EMPTY | {"fuse": payload["fuse"]}
    assert hass.states.get(TEMPERATURE).state == "31.0"

    # Just after midnight the portal may still answer with yesterday's history.
    await _minutes(hass, freezer, 3)
    assert _asked(aioclient_mock)[-1]
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result == EMPTY | {"fuse": payload["fuse"]}

    payload["live"]["history"] = []
    _answer(aioclient_mock, json=payload)
    await _minutes(hass, freezer, 5)
    answer = await _ask(hass_ws_client, entry.entry_id)
    assert answer["result"]["live"] == payload["live"]


async def test_sensors_for_automations(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    payload["live"]["battery_temp_c"] = None
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get(TEMPERATURE).state == "unavailable"
    energy = hass.states.get(ENERGY)
    assert energy.state == "21.1"
    assert energy.attributes["device_class"] == "energy_storage"
    assert energy.attributes["state_class"] == "measurement"
    assert energy.attributes["unit_of_measurement"] == "kWh"


async def test_sensors_do_not_outlive_live(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    _answer(aioclient_mock, status=503)
    await _minutes(hass, freezer, 14)
    # The portal answers again, but is too busy whenever live is asked for.
    coordinator = entry.runtime_data
    coordinator.async_set_updated_data(payload)
    assert hass.states.get(TEMPERATURE).state == "31.0"
    freezer.tick(timedelta(seconds=61))
    coordinator.async_set_updated_data(payload)
    assert hass.states.get(SOC).state == "64"
    assert hass.states.get(TEMPERATURE).state == "unavailable"
    assert hass.states.get(ENERGY).state == "unavailable"


async def test_fuse_is_fresh_every_minute(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, hass_ws_client
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    for minute in range(1, 4):
        payload["fuse"]["measured_ts"] = NOON_TS + minute * 60
        _answer(aioclient_mock, json=payload)
        await _minutes(hass, freezer, 1)
        assert _asked(aioclient_mock, "fuse") == [True]
        assert _asked(aioclient_mock) == [False]
        result = (await _ask(hass_ws_client, entry.entry_id))["result"]
        assert result["fuse"] == payload["fuse"]
    assert "fuse" not in entry.runtime_data.data


@pytest.mark.parametrize("fuse", [{}, {"fuse": None}, {"fuse": "soon"}])
async def test_portal_without_fuse(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    entry,
    freezer,
    hass_ws_client,
    caplog,
    fuse,
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    del payload["fuse"]
    _answer(aioclient_mock, json=payload | fuse)
    caplog.clear()
    await _minutes(hass, freezer, 2)
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result["fuse"] is None
    assert result["live"] == payload["live"]
    assert hass.states.get(SOC).state == "64"
    assert not [
        record
        for record in caplog.records
        if "fusewatch" in record.name and record.levelno >= logging.WARNING
    ]


async def test_readings_continue_when_only_fuse_fails(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, hass_ws_client
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r"[?&]fuse=1"), status=503)
    aioclient_mock.get(URL, json=payload)
    states = []
    for _ in range(4):
        await _minutes(hass, freezer, 1)
        states.append(hass.states.get(SOC).state)
    assert _asked(aioclient_mock, "fuse") == [True, False, True, False]
    assert states == ["unavailable", "64", "unavailable", "64"]
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result["fuse"] == payload["fuse"]


async def test_fuse_is_dropped_when_it_keeps_failing(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, hass_ws_client
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r"[?&]fuse=1"), status=503)
    aioclient_mock.get(URL, json=payload)
    await _minutes(hass, freezer, 6)
    result = (await _ask(hass_ws_client, entry.entry_id))["result"]
    assert result["fuse"] is None
