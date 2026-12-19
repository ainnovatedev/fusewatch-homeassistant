"""Tests for the meter readings at midnight and how they reach the portal."""

import asyncio
import json
import logging
from datetime import UTC, datetime

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.fusewatch import api, meter_readings

from .conftest import AGENT_ID, KEY, NOON_TS, URL

METER_KEY = "fwm_not-a-real_key"
POST_URL = "https://app.fusewatch.com/api/v1/meterstand"
MIDNIGHT = NOON_TS + 12 * 3600  # 2026-12-21 00:00 in Amsterdam
DAY = 86400
SEND_AFTER = 14861  # 04:07:41, the fixed moment of AGENT_ID
LOW, HIGH, OUT = "sensor.p1_in_1", "sensor.p1_in_2", "sensor.p1_out"
EXTRA_1, EXTRA_2 = "sensor.extra_1", "sensor.extra_2"
POWER = "sensor.p1_power"
OPTIONS = {
    "usage_sensors": [LOW, HIGH],
    "feed_in_sensors": [OUT],
    "meter_key": METER_KEY,
}


@pytest.fixture
def p1_meter(hass: HomeAssistant) -> None:
    """Register one device with three counters and a power sensor."""
    owner = MockConfigEntry(domain="dsmr")
    owner.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("dsmr", "meter")}
    )
    for entity_id in (LOW, HIGH, OUT, POWER):
        name = entity_id.removeprefix("sensor.")
        er.async_get(hass).async_get_or_create(
            "sensor", "dsmr", name, suggested_object_id=name, device_id=device.id
        )


def _entry(options: dict = OPTIONS) -> MockConfigEntry:
    return MockConfigEntry(
        domain="fusewatch",
        title="Dorpsstraat 1",
        unique_id=AGENT_ID,
        data={"api_key": KEY},
        options=options,
    )


def _portal(aioclient_mock, payload, **answer) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    aioclient_mock.post(POST_URL, **(answer or {"status": 204}))


def _sent(aioclient_mock) -> list[dict]:
    return [call[2] for call in aioclient_mock.mock_calls if call[0] == "POST"]


def _days(aioclient_mock) -> list[str]:
    return [reading["dag"] for reading in _sent(aioclient_mock)]


async def _setup(hass: HomeAssistant, freezer, entry, ts: float) -> None:
    freezer.move_to(datetime.fromtimestamp(ts, UTC))
    if hass.config_entries.async_get_entry(entry.entry_id) is None:
        entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _at(hass: HomeAssistant, freezer, ts: float) -> None:
    freezer.move_to(datetime.fromtimestamp(ts, UTC))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _counters(hass: HomeAssistant, low: str = "12345.678") -> None:
    kwh = {"unit_of_measurement": "kWh", "device_class": "energy"}
    hass.states.async_set(LOW, low, kwh)
    hass.states.async_set(HIGH, "23456789", kwh | {"unit_of_measurement": "Wh"})
    hass.states.async_set(OUT, "3.4567", kwh | {"unit_of_measurement": "MWh"})


def _power(hass: HomeAssistant, watts: str = "350") -> None:
    hass.states.async_set(POWER, watts, {"unit_of_measurement": "W"}, force_update=True)


async def _midnight(hass: HomeAssistant, freezer, midnight: float = MIDNIGHT) -> None:
    """Let the meter report just before midnight, and pass midnight."""
    freezer.move_to(datetime.fromtimestamp(midnight - 5, UTC))
    _counters(hass)
    _power(hass)
    await _at(hass, freezer, midnight)


async def test_reading_at_midnight_is_sent_at_a_fixed_moment(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    _counters(hass)
    await _setup(hass, freezer, _entry(), NOON_TS)
    await _midnight(hass, freezer)
    _counters(hass, "12346")
    await _at(hass, freezer, MIDNIGHT + 10)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER - 1)
    assert _sent(aioclient_mock) == []

    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    (reading,) = _sent(aioclient_mock)
    assert len(reading.pop("meter_ref")) >= 16
    assert reading == {
        "dag": "2026-12-21",
        "gemeten_op": MIDNIGHT,
        "import_wh": [12345678, 23456789],
        "export_wh": [3456700],
    }
    assert all(type(wh) is int for wh in reading["import_wh"] + reading["export_wh"])
    headers = next(c[3] for c in aioclient_mock.mock_calls if c[0] == "POST")
    assert headers["Authorization"] == f"Bearer {METER_KEY}"

    await _at(hass, freezer, MIDNIGHT + 20 * 3600)
    assert len(_sent(aioclient_mock)) == 1


@pytest.mark.parametrize(
    ("back_after", "days"), [(30, ["2026-12-21"]), (61, []), (6 * 3600, [])]
)
async def test_restart_around_midnight(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, back_after, days
) -> None:
    _portal(aioclient_mock, payload)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await hass.config_entries.async_unload(entry.entry_id)
    await _midnight(hass, freezer)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT + back_after, UTC))
    _power(hass)
    await _setup(hass, freezer, entry, MIDNIGHT + back_after)
    await _at(hass, freezer, MIDNIGHT + 12 * 3600)
    assert _days(aioclient_mock) == days
    if days:
        assert _sent(aioclient_mock)[0]["gemeten_op"] == MIDNIGHT + back_after


async def test_meter_that_returns_within_the_minute(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    """Right after a restart the meter's own integration may still be starting."""
    _portal(aioclient_mock, payload)
    _counters(hass, "unavailable")
    _power(hass)
    await _setup(hass, freezer, _entry(), MIDNIGHT + 5)
    _counters(hass)
    _power(hass)
    await _at(hass, freezer, MIDNIGHT + 20)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert [r["gemeten_op"] for r in _sent(aioclient_mock)] == [MIDNIGHT + 20]


def _home_assistant_started(hass: HomeAssistant) -> None:
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)


@pytest.mark.parametrize("reports_again", [True, False])
async def test_restored_counter_is_not_recorded(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, reports_again
) -> None:
    """A state restored during startup looks new, but is from before the restart."""
    _portal(aioclient_mock, payload)
    hass.set_state(CoreState.starting)
    await _setup(hass, freezer, _entry(), MIDNIGHT - 5)
    _counters(hass)
    _power(hass)
    await _at(hass, freezer, MIDNIGHT)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT + 5, UTC))
    _home_assistant_started(hass)
    await _at(hass, freezer, MIDNIGHT + 10)
    _power(hass)
    await _at(hass, freezer, MIDNIGHT + 20)
    if reports_again:
        _counters(hass, "12346")
    await _at(hass, freezer, MIDNIGHT + 30)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert [(r["gemeten_op"], r["import_wh"][0]) for r in _sent(aioclient_mock)] == (
        [(MIDNIGHT + 30, 12346000)] if reports_again else []
    )


async def test_counter_that_stands_still_since_startup(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    hass.set_state(CoreState.starting)
    await _setup(hass, freezer, _entry(), NOON_TS)
    _counters(hass)
    freezer.move_to(datetime.fromtimestamp(NOON_TS + 5, UTC))
    _home_assistant_started(hass)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 5, UTC))
    _power(hass)
    await _at(hass, freezer, MIDNIGHT)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert [r["gemeten_op"] for r in _sent(aioclient_mock)] == [MIDNIGHT]


async def test_unload_during_startup_leaves_no_listener(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    hass.set_state(CoreState.starting)
    entry = _entry()
    before = hass.bus.async_listeners().get(EVENT_HOMEASSISTANT_STARTED, 0)
    await _setup(hass, freezer, entry, NOON_TS)
    await hass.config_entries.async_unload(entry.entry_id)
    assert hass.bus.async_listeners().get(EVENT_HOMEASSISTANT_STARTED, 0) == before


async def test_queue_survives_a_restart(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await hass.config_entries.async_unload(entry.entry_id)
    await _setup(hass, freezer, entry, MIDNIGHT + 12 * 3600)
    await _at(hass, freezer, MIDNIGHT + 12 * 3600 + 1)
    assert _days(aioclient_mock) == ["2026-12-21"]


@pytest.mark.parametrize("value", ["unavailable", "unknown", "nan", "broken"])
async def test_counter_without_a_number_is_not_recorded(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, value
) -> None:
    _portal(aioclient_mock, payload)
    await _setup(hass, freezer, _entry(), NOON_TS)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 5, UTC))
    _counters(hass, value)
    _power(hass)
    await _at(hass, freezer, MIDNIGHT)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == []


@pytest.mark.parametrize("power", [None, "350", "unavailable"])
async def test_meter_that_hangs_is_not_recorded(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, power
) -> None:
    """The counters keep their last value; only silence or a lost sensor shows it."""
    _portal(aioclient_mock, payload)
    await _setup(hass, freezer, _entry(), NOON_TS)
    _counters(hass)
    _power(hass)
    if power == "unavailable":
        freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 5, UTC))
        _power(hass, power)
    elif power:
        freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 600, UTC))
        _power(hass, power)
    await _at(hass, freezer, MIDNIGHT)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == []


async def test_counter_that_stands_still_is_exact(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    await _setup(hass, freezer, _entry(), NOON_TS)
    _counters(hass)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 5, UTC))
    _power(hass)
    await _at(hass, freezer, MIDNIGHT)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    (reading,) = _sent(aioclient_mock)
    assert reading["gemeten_op"] == MIDNIGHT


@pytest.mark.parametrize(("reports", "count"), [(True, 1), (False, 0)])
async def test_sensors_without_a_device_vouch_for_each_other(
    hass: HomeAssistant, aioclient_mock, payload, freezer, reports, count
) -> None:
    _portal(aioclient_mock, payload)
    await _setup(hass, freezer, _entry(), NOON_TS)
    _counters(hass)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 5, UTC))
    if reports:
        _counters(hass, "12346")
    _power(hass)
    await _at(hass, freezer, MIDNIGHT)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert len(_sent(aioclient_mock)) == count


@pytest.mark.parametrize(
    "answer",
    [
        {"status": 429},
        {"status": 503},
        {"status": 500},
        {"status": 200},
        {"exc": aiohttp.ClientConnectionError()},
    ],
)
async def test_portal_away_for_a_day(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, answer
) -> None:
    _portal(aioclient_mock, payload, **answer)
    await _setup(hass, freezer, _entry(), NOON_TS)
    await _midnight(hass, freezer)
    for ts in range(MIDNIGHT + SEND_AFTER + 1, MIDNIGHT + DAY - 60, 300):
        await _at(hass, freezer, ts)
    assert 4 <= len(_sent(aioclient_mock)) <= 10
    assert set(_days(aioclient_mock)) == {"2026-12-21"}

    await _midnight(hass, freezer, MIDNIGHT + DAY)
    _portal(aioclient_mock, payload)
    for hour in range(5, 12):
        await _at(hass, freezer, MIDNIGHT + DAY + hour * 3600)
    assert _days(aioclient_mock) == ["2026-12-21", "2026-12-22"]


async def test_midnight_passes_while_an_older_reading_is_being_sent(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    started, answer = asyncio.Event(), asyncio.Event()

    async def slow(method, url, data):
        started.set()
        await answer.wait()
        return AiohttpClientMockResponse(method, url, status=204)

    _portal(aioclient_mock, payload, side_effect=slow)
    await _setup(hass, freezer, _entry(), NOON_TS)
    await _midnight(hass, freezer)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT + DAY - 5, UTC))
    _counters(hass)
    _power(hass)
    async_fire_time_changed(hass)
    await started.wait()
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT + DAY, UTC))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    answer.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _days(aioclient_mock) == ["2026-12-21"]
    await _at(hass, freezer, MIDNIGHT + DAY + DAY / 2)
    assert _days(aioclient_mock) == ["2026-12-21", "2026-12-22"]


async def test_reading_expires_after_seven_days(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload, status=503)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await _midnight(hass, freezer, MIDNIGHT + DAY)
    await hass.config_entries.async_unload(entry.entry_id)

    _portal(aioclient_mock, payload)
    later = MIDNIGHT + 8 * DAY + DAY / 2
    await _setup(hass, freezer, entry, later)
    await _at(hass, freezer, later + 1)
    assert _days(aioclient_mock) == ["2026-12-22"]


async def test_same_reading_twice_is_fine(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, caplog
) -> None:
    """The portal stored it but the answer got lost: the same again, and done."""
    _portal(aioclient_mock, payload, exc=TimeoutError())
    await _setup(hass, freezer, _entry(), NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    (first,) = _sent(aioclient_mock)
    _portal(aioclient_mock, payload)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 600)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == [first]
    assert "WARNING" not in [
        r.levelname for r in caplog.records if "meter_readings" in r.name
    ]


@pytest.mark.parametrize("status", [409, 400, 413, 422])
async def test_refused_reading_is_dropped_with_a_warning(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, caplog, status
) -> None:
    _portal(aioclient_mock, payload, status=status)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    (warning,) = [
        r
        for r in caplog.records
        if "meter_readings" in r.name and r.levelname == "WARNING"
    ]
    assert "2026-12-21" in warning.getMessage()
    await hass.config_entries.async_reload(entry.entry_id)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert len(_sent(aioclient_mock)) == 1


@pytest.mark.parametrize("status", [403, 408])
async def test_refusal_by_something_before_the_portal_is_tried_again(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, status
) -> None:
    _portal(aioclient_mock, payload, status=status)
    await _setup(hass, freezer, _entry(), NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    (first,) = _sent(aioclient_mock)
    _portal(aioclient_mock, payload)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 600)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == [first]


async def test_refused_key_stops_until_reload(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload, status=401)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    await _midnight(hass, freezer, MIDNIGHT + DAY)
    await _at(hass, freezer, MIDNIGHT + DAY + DAY / 2)
    assert _days(aioclient_mock) == ["2026-12-21"]

    _portal(aioclient_mock, payload)
    await hass.config_entries.async_reload(entry.entry_id)
    await _at(hass, freezer, MIDNIGHT + DAY + DAY / 2 + 1)
    assert _days(aioclient_mock) == ["2026-12-21", "2026-12-22"]


def _issues(hass: HomeAssistant) -> list[str]:
    return [
        issue.translation_key
        for issue in ir.async_get(hass).issues.values()
        if issue.domain == "fusewatch"
    ]


async def _refuse_key(hass, aioclient_mock, payload, freezer) -> MockConfigEntry:
    _portal(aioclient_mock, payload, status=401)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    assert _issues(hass) == []
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    assert _issues(hass) == ["meter_key_refused"]
    return entry


@pytest.fixture
def recorders(monkeypatch) -> list[object]:
    """Return what listens for midnight at this moment."""
    active = []
    track = meter_readings.async_track_utc_time_change

    def counted(*args, **kwargs):
        stop, recorder = track(*args, **kwargs), object()
        active.append(recorder)

        def stop_counted() -> None:
            active.remove(recorder)
            stop()

        return stop_counted

    monkeypatch.setattr(meter_readings, "async_track_utc_time_change", counted)
    return active


NO_READING = pytest.mark.parametrize(
    ("read", "state"),
    [
        ({"exc": aiohttp.ClientConnectionError()}, ConfigEntryState.SETUP_RETRY),
        ({"status": 401}, ConfigEntryState.SETUP_ERROR),
    ],
    ids=["offline", "read key revoked"],
)


def _no_reading(aioclient_mock, read, **answer) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **read)
    aioclient_mock.post(POST_URL, **(answer or {"status": 204}))


async def _setup_fails(hass: HomeAssistant, freezer, read, state) -> MockConfigEntry:
    """Start five minutes before midnight; whatever tries again does so twice."""
    entry = _entry()
    entry.add_to_hass(hass)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT - 300, UTC))
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await _at(hass, freezer, MIDNIGHT - 200)
    await _at(hass, freezer, MIDNIGHT - 100)
    assert entry.state is state
    return entry


@NO_READING
async def test_midnight_is_recorded_and_sent_without_a_working_read_address(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    freezer,
    p1_meter,
    recorders,
    read,
    state,
) -> None:
    _no_reading(aioclient_mock, read)
    entry = await _setup_fails(hass, freezer, read, state)
    assert len(recorders) == 1
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert entry.state is state
    assert len(recorders) == 1
    (reading,) = _sent(aioclient_mock)
    assert (reading["dag"], reading["gemeten_op"]) == ("2026-12-21", MIDNIGHT)
    await hass.config_entries.async_unload(entry.entry_id)
    assert recorders == []


@NO_READING
async def test_recovery_sends_the_kept_reading_once(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    freezer,
    p1_meter,
    recorders,
    read,
    state,
) -> None:
    _no_reading(aioclient_mock, read, exc=aiohttp.ClientConnectionError())
    entry = await _setup_fails(hass, freezer, read, state)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    (first,) = _sent(aioclient_mock)

    _portal(aioclient_mock, payload)
    if state is ConfigEntryState.SETUP_ERROR:
        await hass.config_entries.async_reload(entry.entry_id)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1000)
    assert entry.state is ConfigEntryState.LOADED
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == [first]
    assert len(recorders) == 1


@NO_READING
@pytest.mark.parametrize("reload", [True, False])
async def test_changed_options_count_while_setup_fails(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    freezer,
    p1_meter,
    recorders,
    read,
    state,
    reload,
) -> None:
    _no_reading(aioclient_mock, read)
    entry = await _setup_fails(hass, freezer, read, state)
    hass.config_entries.async_update_entry(
        entry, options=OPTIONS | {"usage_sensors": [LOW], "meter_key": "fwm_new"}
    )
    if reload or state is ConfigEntryState.SETUP_ERROR:
        await hass.config_entries.async_reload(entry.entry_id)
    else:
        await _at(hass, freezer, MIDNIGHT - 40)
    assert entry.state is state
    assert len(recorders) == 1
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    ((_, _, reading, headers),) = [
        call for call in aioclient_mock.mock_calls if call[0] == "POST"
    ]
    assert reading["import_wh"] == [12345678]
    assert headers["Authorization"] == "Bearer fwm_new"
    await hass.config_entries.async_unload(entry.entry_id)
    assert recorders == []


@NO_READING
@pytest.mark.parametrize("stop", ["disable", "remove"])
@pytest.mark.parametrize("stop_at", [MIDNIGHT - 60, MIDNIGHT + 60])
async def test_disabled_or_removed_agent_stops_while_setup_fails(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    freezer,
    p1_meter,
    recorders,
    hass_storage,
    read,
    state,
    stop,
    stop_at,
) -> None:
    _no_reading(aioclient_mock, read)
    entry = await _setup_fails(hass, freezer, read, state)
    assert len(recorders) == 1
    if stop_at > MIDNIGHT:
        await _midnight(hass, freezer)
        assert [key for key in hass_storage if "meter_readings" in key]
    await _at(hass, freezer, stop_at)
    if stop == "disable":
        await hass.config_entries.async_set_disabled_by(
            entry.entry_id, ConfigEntryDisabler.USER
        )
    else:
        await hass.config_entries.async_remove(entry.entry_id)
    assert recorders == []
    if stop_at < MIDNIGHT:
        await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == []
    if stop == "remove":
        assert not [key for key in hass_storage if "meter_readings" in key]


async def test_reload_waits_until_the_previous_run_has_saved(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, monkeypatch
) -> None:
    """Otherwise the next run would load, send and save what is already sent."""
    _portal(aioclient_mock, payload)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)

    saving, disk = asyncio.Event(), asyncio.Event()
    save = Store.async_save

    async def slow_save(store, data) -> None:
        if "meter_readings" in store.key:
            saving.set()
            await disk.wait()
        await save(store, data)

    monkeypatch.setattr(Store, "async_save", slow_save)
    freezer.move_to(datetime.fromtimestamp(MIDNIGHT + SEND_AFTER + 1, UTC))
    async_fire_time_changed(hass)
    await saving.wait()
    reload = hass.async_create_task(hass.config_entries.async_reload(entry.entry_id))
    for _ in range(50):
        await asyncio.sleep(0)
    assert not reload.done()
    disk.set()
    assert await reload
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _days(aioclient_mock) == ["2026-12-21"]


async def test_refused_key_is_reported_until_sending_works(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    entry = await _refuse_key(hass, aioclient_mock, payload, freezer)
    (issue,) = [
        i for i in ir.async_get(hass).issues.values() if i.domain == "fusewatch"
    ]
    assert issue.translation_placeholders == {"name": "Dorpsstraat 1"}

    _portal(aioclient_mock, payload, status=503)
    await hass.config_entries.async_reload(entry.entry_id)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 10)
    assert len(_sent(aioclient_mock)) == 1
    assert _issues(hass) == ["meter_key_refused"]

    _portal(aioclient_mock, payload)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert len(_sent(aioclient_mock)) == 1
    assert _issues(hass) == []


async def test_report_disappears_when_the_key_is_cleared(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    entry = await _refuse_key(hass, aioclient_mock, payload, freezer)
    options = {k: v for k, v in OPTIONS.items() if k != "meter_key"}
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _issues(hass) == []


async def test_report_disappears_with_the_agent(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    entry = await _refuse_key(hass, aioclient_mock, payload, freezer)
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issues(hass) == []


async def test_portal_without_this_feature_is_tried_again_every_night(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, caplog
) -> None:
    caplog.set_level(logging.INFO)
    _portal(aioclient_mock, payload, status=404)
    await _setup(hass, freezer, _entry(), NOON_TS)
    for attempts, midnight in enumerate(
        (MIDNIGHT, MIDNIGHT + DAY, MIDNIGHT + 2 * DAY), start=1
    ):
        await _midnight(hass, freezer, midnight)
        await _at(hass, freezer, midnight + SEND_AFTER - 1)
        assert len(_sent(aioclient_mock)) == attempts - 1
        await _at(hass, freezer, midnight + SEND_AFTER + 1)
        await _at(hass, freezer, midnight + DAY / 2)
        assert _days(aioclient_mock) == ["2026-12-21"] * attempts
    assert _issues(hass) == []

    _portal(aioclient_mock, payload)
    await _at(hass, freezer, MIDNIGHT + 3 * DAY + SEND_AFTER - 1)
    assert _sent(aioclient_mock) == []
    await _at(hass, freezer, MIDNIGHT + 3 * DAY + SEND_AFTER + 1)
    assert _days(aioclient_mock) == ["2026-12-21", "2026-12-22", "2026-12-23"]
    (line,) = [r for r in caplog.records if "meter_readings" in r.name]
    assert (line.levelname, "404" in line.getMessage()) == ("INFO", True)


@pytest.mark.parametrize(
    ("usage", "feed_in", "import_wh", "export_wh"),
    [
        ([LOW, HIGH, OUT], [], [39259167], []),
        ([LOW], [HIGH, OUT], [12345678], [23456789, 3456700]),
        ([LOW, HIGH], [OUT, EXTRA_1, EXTRA_2], [12345678, 23456789], [3459700]),
    ],
)
async def test_more_than_two_counters_are_added_up(
    hass: HomeAssistant,
    aioclient_mock,
    payload,
    freezer,
    usage,
    feed_in,
    import_wh,
    export_wh,
) -> None:
    _portal(aioclient_mock, payload)
    options = OPTIONS | {"usage_sensors": usage, "feed_in_sensors": feed_in}
    await _setup(hass, freezer, _entry(options), NOON_TS)
    for sensor, kwh in ((EXTRA_1, "1"), (EXTRA_2, "2")):
        hass.states.async_set(sensor, kwh, {"unit_of_measurement": "kWh"})
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    (reading,) = _sent(aioclient_mock)
    assert (reading["import_wh"], reading["export_wh"]) == (import_wh, export_wh)


@pytest.mark.parametrize(
    ("day", "midnight"),
    [
        ("2027-03-28", 1806188400),
        ("2027-03-29", 1806271200),
        ("2026-10-25", 1792879200),
        ("2026-10-26", 1792969200),
    ],
)
async def test_midnight_around_a_clock_change(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, day, midnight
) -> None:
    _portal(aioclient_mock, payload)
    await _setup(hass, freezer, _entry(), midnight - 7200)
    await _midnight(hass, freezer, midnight - 3600)
    await _midnight(hass, freezer, midnight)
    await _midnight(hass, freezer, midnight + 3600)
    # 04:07:41 on the clock, also on the days of 23 and 25 hours.
    shift = {"2027-03-28": -3600, "2026-10-25": 3600}.get(day, 0)
    await _at(hass, freezer, midnight + SEND_AFTER + shift - 1)
    assert _sent(aioclient_mock) == []
    await _at(hass, freezer, midnight + SEND_AFTER + shift + 1)
    (reading,) = _sent(aioclient_mock)
    assert (reading["dag"], reading["gemeten_op"]) == (day, midnight)


async def test_other_sensors_get_a_new_reference(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter
) -> None:
    _portal(aioclient_mock, payload)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    for days, options in enumerate(
        (
            OPTIONS,
            OPTIONS | {"grid_operator": 1.25},
            OPTIONS | {"usage_sensors": [LOW]},
        )
    ):
        hass.config_entries.async_update_entry(entry, options=options)
        await hass.config_entries.async_reload(entry.entry_id)
        await _midnight(hass, freezer, MIDNIGHT + days * DAY)
        await _at(hass, freezer, MIDNIGHT + days * DAY + DAY / 2)
    first, same, other = _sent(aioclient_mock)
    assert first["meter_ref"] == same["meter_ref"] != other["meter_ref"]
    assert other["import_wh"] == [12345678]
    assert "p1" not in other["meter_ref"]


async def test_nothing_happens_without_a_key(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, hass_storage
) -> None:
    _portal(aioclient_mock, payload)
    entry = _entry({k: v for k, v in OPTIONS.items() if k != "meter_key"})
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert _sent(aioclient_mock) == []
    assert not [key for key in hass_storage if "meter_readings" in key]


async def test_removed_agent_is_forgotten(
    hass: HomeAssistant, aioclient_mock, payload, freezer, p1_meter, hass_storage
) -> None:
    _portal(aioclient_mock, payload)
    entry = _entry()
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    assert [key for key in hass_storage if "meter_readings" in key]
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not [key for key in hass_storage if "meter_readings" in key]


async def test_meter_key_stays_secret(
    hass: HomeAssistant, hass_client, aioclient_mock, payload, freezer, p1_meter, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    start = datetime.now(UTC)
    entry = _entry()
    _portal(aioclient_mock, payload, exc=aiohttp.ClientError(METER_KEY))
    await _setup(hass, freezer, entry, NOON_TS)
    await _midnight(hass, freezer)
    await _at(hass, freezer, MIDNIGHT + SEND_AFTER + 1)
    _portal(aioclient_mock, payload, status=401, text=METER_KEY)
    await _at(hass, freezer, MIDNIGHT + DAY / 2)
    assert len(_sent(aioclient_mock)) == 1
    freezer.move_to(start)  # The login of the test client is only valid then.
    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert LOW in json.dumps(diagnostics)
    assert METER_KEY not in json.dumps(diagnostics)
    assert METER_KEY not in caplog.text


@pytest.mark.usefixtures("socket_enabled")
async def test_redirect_never_receives_the_meter_key(
    hass: HomeAssistant, monkeypatch
) -> None:
    paths = []

    async def handler(request: web.Request) -> web.Response:
        paths.append(request.path)
        return web.Response(status=307, headers={"Location": "/elsewhere"})

    app = web.Application()
    app.router.add_post("/{path:.*}", handler)
    async with TestServer(app) as server:
        monkeypatch.setattr(api, "METER_URL", str(server.make_url("/meterstand")))
        session = async_get_clientsession(hass)
        assert await api.async_send_meter_reading(session, METER_KEY, {}) == 307
    assert paths == ["/meterstand"]


def test_meter_address_is_https() -> None:
    assert api.METER_URL == POST_URL
