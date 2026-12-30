"""Tests for the figures of the page as sensors: day totals, gain, cheapest hours."""

from datetime import timedelta

import pytest
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
    do_adhoc_statistics,
)

from .conftest import NOON_TS, URL

SOLAR = "sensor.fusewatch_solar_today"
GAIN = "sensor.fusewatch_battery_gain_{}"
CHEAPEST = "sensor.fusewatch_cheapest_{}"
MIDNIGHT_TS = NOON_TS - 12 * 3600


@pytest.fixture(autouse=True)
def noon(freezer) -> None:
    freezer.move_to("2026-12-20T11:00:10+00:00")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _go(hass: HomeAssistant, freezer, moment: str) -> None:
    freezer.move_to(moment)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _hourly(from_ts: int, cents: list[float]) -> list[dict]:
    return [
        {"start_ts": from_ts + hour * 3600 + i * 900, "buy_eur_kwh": cent / 100}
        for hour, cent in enumerate(cents)
        for i in range(4)
    ]


def _cheapest(hass: HomeAssistant) -> list[str]:
    """Return start and end on the local clock, and the price."""
    states = [hass.states.get(CHEAPEST.format(p)).state for p in ("start", "end")]
    clock = [
        state
        if state == "unknown"
        else f"{dt_util.as_local(dt_util.parse_datetime(state)):%d %H:%M}"
        for state in states
    ]
    return [*clock, hass.states.get(CHEAPEST.format("price")).state]


async def test_totals_count_from_the_start_of_their_period(
    hass: HomeAssistant, aioclient_mock, payload, entry, caplog
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    for entity_id, device_class, unit, last_reset in (
        (SOLAR, "energy", "kWh", "2026-12-20T00:00:00+01:00"),
        (GAIN.format("today"), "monetary", "EUR", "2026-12-20T00:00:00+01:00"),
        (GAIN.format("month"), "monetary", "EUR", "2026-12-01T00:00:00+01:00"),
        (GAIN.format("year"), "monetary", "EUR", "2026-01-01T00:00:00+01:00"),
    ):
        attributes = hass.states.get(entity_id).attributes
        assert attributes["device_class"] == device_class
        assert attributes["state_class"] == "total"
        assert attributes["unit_of_measurement"] == unit
        assert attributes["last_reset"] == last_reset
    assert "impossible" not in caplog.text


async def test_older_portal_has_no_gain_per_month_and_year(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    del payload["live"]["battery_gain_month_eur"]
    del payload["live"]["battery_gain_year_eur"]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    states = [hass.states.get(GAIN.format(p)).state for p in ("today", "month", "year")]
    assert states == ["0.79", "unavailable", "unavailable"]


async def test_yesterday_is_never_shown_as_today(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    freezer.move_to("2026-12-20T22:59:30+00:00")
    payload["live"]["history"] = [{"start_ts": MIDNIGHT_TS + 86400 - 300}]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get(SOLAR).state == "17.2"

    # At midnight itself, before any new answer.
    await _go(hass, freezer, "2026-12-20T23:00:00+00:00")
    assert aioclient_mock.call_count == 1
    assert hass.states.get(SOLAR).state == "unavailable"
    assert hass.states.get(GAIN.format("month")).state == "unavailable"

    # The portal still answers with yesterday.
    await _go(hass, freezer, "2026-12-20T23:04:40+00:00")
    assert aioclient_mock.call_count == 2
    assert hass.states.get(SOLAR).state == "unavailable"

    payload["live"] |= {"history": [], "solar_today_kwh": 0}
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    await _go(hass, freezer, "2026-12-20T23:09:50+00:00")
    solar = hass.states.get(SOLAR)
    assert solar.state == "0"
    assert solar.attributes["last_reset"] == "2026-12-21T00:00:00+01:00"


async def test_statistics_add_up_over_midnight(
    recorder_mock, hass: HomeAssistant, aioclient_mock, payload, entry, freezer, caplog
) -> None:
    """The new day is counted in full, also when it is already above yesterday."""
    freezer.move_to("2026-12-20T22:50:10+00:00")
    payload["live"] |= {"history": [], "solar_today_kwh": 1.0}
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    for moment, total in (
        ("2026-12-20T22:55:20+00:00", 1.5),
        ("2026-12-20T23:00:30+00:00", 2.0),
        ("2026-12-20T23:05:40+00:00", 1.9),
    ):
        payload["live"]["solar_today_kwh"] = total
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, json=payload)
        await _go(hass, freezer, moment)
        assert hass.states.get(SOLAR).state == str(total)
    await async_wait_recording_done(hass)
    start = dt_util.parse_datetime("2026-12-20T22:50:00+00:00")
    for i in range(4):
        do_adhoc_statistics(hass, start=start + i * timedelta(minutes=5))
    await async_wait_recording_done(hass)
    rows = await recorder_mock.async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        None,
        {SOLAR},
        "5minute",
        None,
        {"sum"},
    )
    assert [row["sum"] for row in rows[SOLAR]] == pytest.approx([0, 0.5, 2.5, 2.4])
    assert "not strictly increasing" not in caplog.text


async def test_cheapest_follows_the_rule_of_the_page(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    """The same prices as in panel.test.mjs: 13:00-15:00, not the night or tomorrow."""
    today = [5, 5, *[20] * 5, 45, 45, *[20] * 4, 12, 12.4, 20, 20, 31, 32, *[20] * 5]
    payload["prices"] = _hourly(MIDNIGHT_TS, [*today, *[1] * 24])[::-1]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert _cheapest(hass) == ["20 13:00", "20 15:00", "0.12"]
    attributes = hass.states.get(CHEAPEST.format("price")).attributes
    assert attributes["unit_of_measurement"] == "EUR/kWh"
    assert attributes["state_class"] == "measurement"
    for part in ("start", "end"):
        attributes = hass.states.get(CHEAPEST.format(part)).attributes
        assert attributes["device_class"] == "timestamp"


async def test_cheapest_stops_at_a_gap(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    payload["prices"] = _hourly(NOON_TS, [10, 10, 30])
    del payload["prices"][2]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert _cheapest(hass) == ["20 12:00", "20 12:30", "0.1"]


async def test_cheapest_changes_on_the_quarter_without_a_poll(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    freezer.move_to("2026-12-20T11:59:30+00:00")
    payload["prices"] = _hourly(NOON_TS, [10, 20, 15])
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert _cheapest(hass) == ["20 12:45", "20 13:00", "0.1"]
    await _go(hass, freezer, "2026-12-20T12:00:00+00:00")
    assert _cheapest(hass) == ["20 14:00", "20 15:00", "0.15"]
    assert aioclient_mock.call_count == 1


@pytest.mark.parametrize(
    "prices",
    [
        None,
        [],
        _hourly(NOON_TS, [20, 20]),
        _hourly(NOON_TS, [20.01, 20.04]),  # Both are 20.0 ct on the page.
        _hourly(NOON_TS - 7200, [10, 20]),
        _hourly(MIDNIGHT_TS + 86400, [10, 20]),
        [None, 5, {}, {"start_ts": "x", "buy_eur_kwh": 1}, {"start_ts": NOON_TS}],
    ],
)
async def test_without_a_cheapest_hour_there_is_no_value(
    hass: HomeAssistant, aioclient_mock, payload, entry, caplog, prices
) -> None:
    payload["prices"] = prices
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert _cheapest(hass) == ["unknown"] * 3
    assert "Traceback" not in caplog.text
