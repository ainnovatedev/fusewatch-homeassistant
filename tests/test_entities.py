"""Tests for the entities and their values."""

from datetime import timedelta

import pytest
from homeassistant.components.recorder import DATA_INSTANCE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from .conftest import NOON_TS, URL

EXPECTED = {
    "sensor.fusewatch_battery_soc": "64",
    "sensor.fusewatch_grid_power": "350",
    "sensor.fusewatch_house_power": "900",
    "sensor.fusewatch_solar_power": "1750",
    "sensor.fusewatch_battery_power": "-1200",
    "sensor.fusewatch_battery_temperature": "31.0",
    "sensor.fusewatch_battery_energy": "21.1",
    "sensor.fusewatch_solar_today": "17.2",
    "sensor.fusewatch_house_today": "6.4",
    "sensor.fusewatch_grid_import_today": "32.9",
    "sensor.fusewatch_grid_export_today": "28.7",
    "sensor.fusewatch_battery_charge_today": "30.0",
    "sensor.fusewatch_battery_discharge_today": "15.0",
    "sensor.fusewatch_battery_gain_today": "0.79",
    "sensor.fusewatch_battery_gain_month": "-21.5",
    "sensor.fusewatch_battery_gain_year": "304.25",
    "sensor.fusewatch_mode": "charge",
    "sensor.fusewatch_updated": "2026-12-20T10:59:30+00:00",
    "sensor.fusewatch_best_moment_text": "Now is a good moment",
    "sensor.fusewatch_best_moment_start": "2026-12-20T11:00:00+00:00",
    "sensor.fusewatch_best_moment_end": "2026-12-20T13:00:00+00:00",
    "sensor.fusewatch_minutes_until_best_moment": "0",
    "sensor.fusewatch_car_charging_text": "Charge from 13:00",
    "sensor.fusewatch_car_charging_start": "2026-12-20T12:00:00+00:00",
    "sensor.fusewatch_minutes_until_car_charging": "60",
    "sensor.fusewatch_car_charging_energy": "12.5",
    "sensor.fusewatch_price_now": "0.2",
    "sensor.fusewatch_cheapest_start": "2026-12-20T11:00:00+00:00",
    "sensor.fusewatch_cheapest_end": "2026-12-20T11:15:00+00:00",
    "sensor.fusewatch_cheapest_price": "0.2",
    "binary_sensor.fusewatch_good_moment": "on",
    "binary_sensor.fusewatch_good_moment_car_charging": "off",
    "binary_sensor.fusewatch_agent_online": "on",
}


@pytest.fixture(autouse=True)
def noon(freezer) -> None:
    freezer.move_to("2026-12-20T11:00:10+00:00")


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_ids_and_values(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert {s.entity_id: s.state for s in hass.states.async_all()} == EXPECTED
    assert len(dr.async_get(hass).devices) == 1
    price = hass.states.get("sensor.fusewatch_price_now")
    assert price.attributes["unit_of_measurement"] == "EUR/kWh"
    assert price.attributes["prices"] == payload["prices"]


async def test_mode_has_the_plan_per_quarter(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert aioclient_mock.mock_calls[0][1].query["quarters"] == "1"
    mode = hass.states.get("sensor.fusewatch_mode")
    assert mode.attributes["quarters"] == [
        {"start_ts": NOON_TS + i * 900, "mode": "charge" if i < 4 else "normal"}
        for i in range(8)
    ]


async def test_dutch_names(hass: HomeAssistant, aioclient_mock, payload, entry) -> None:
    hass.config.language = "nl"
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert aioclient_mock.mock_calls[0][1].query["lang"] == "nl"
    names = {e.original_name for e in er.async_get(hass).entities.values()}
    assert {
        "Goed moment",
        "Prijs nu",
        "Acculading",
        "Accutemperatuur",
        "Energie in de accu",
        "Zon vandaag",
        "Accuwinst vandaag",
        "Goedkoopst vanaf nu: begin",
    } <= names


async def test_price_changes_on_the_quarter_without_a_poll(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    freezer.move_to("2026-12-20T11:14:30+00:00")
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get("sensor.fusewatch_price_now").state == "0.2"
    freezer.move_to("2026-12-20T11:15:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.fusewatch_price_now").state == "0.21"
    assert aioclient_mock.call_count == 1


async def test_everything_empty(
    hass: HomeAssistant, aioclient_mock, payload, entry, caplog
) -> None:
    aioclient_mock.get(
        URL,
        json=dict.fromkeys(payload)
        | {"agent_id": "agent-a", "online": False, "prices": []},
    )
    await _setup(hass, entry)
    states = {s.entity_id: s.state for s in hass.states.async_all()}
    assert states.keys() == EXPECTED.keys()
    known = {k: v for k, v in states.items() if v != "unknown"}
    assert known == {
        "sensor.fusewatch_battery_temperature": "unavailable",
        "sensor.fusewatch_battery_energy": "unavailable",
        "sensor.fusewatch_solar_today": "unavailable",
        "sensor.fusewatch_house_today": "unavailable",
        "sensor.fusewatch_grid_import_today": "unavailable",
        "sensor.fusewatch_grid_export_today": "unavailable",
        "sensor.fusewatch_battery_charge_today": "unavailable",
        "sensor.fusewatch_battery_discharge_today": "unavailable",
        "sensor.fusewatch_battery_gain_today": "unavailable",
        "sensor.fusewatch_battery_gain_month": "unavailable",
        "sensor.fusewatch_battery_gain_year": "unavailable",
        "sensor.fusewatch_mode": "none",
        "binary_sensor.fusewatch_good_moment": "off",
        "binary_sensor.fusewatch_good_moment_car_charging": "off",
        "binary_sensor.fusewatch_agent_online": "off",
    }
    assert "Traceback" not in caplog.text


@pytest.mark.parametrize(
    "changes",
    [
        None,
        {
            "battery_soc": "full",
            "mode": "new-mode",
            "updated": "yesterday",
            "online": None,
            "best_moment": {"start": "2026-12-20T12:00:00", "end": 5, "text": 5},
            "car_charging": "soon",
            "prices": [None, {}, {"start_ts": NOON_TS, "buy_eur_kwh": None}],
            "quarters": [None, {}, {"start_ts": NOON_TS, "mode": 5}],
        },
    ],
)
async def test_missing_or_unexpected_fields(
    hass: HomeAssistant, aioclient_mock, payload, entry, caplog, changes
) -> None:
    body = {"agent_id": "agent-a"} if changes is None else payload | changes
    aioclient_mock.get(URL, json=body)
    await _setup(hass, entry)
    states = {s.entity_id: s.state for s in hass.states.async_all()}
    assert states.keys() == EXPECTED.keys()
    for key in ("battery_soc", "mode", "updated", "best_moment_start", "price_now"):
        assert states[f"sensor.fusewatch_{key}"] == "unknown"
    assert states["binary_sensor.fusewatch_good_moment"] == "unknown"
    assert "Traceback" not in caplog.text


async def test_negative_and_zero_prices(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    payload["prices"] = [
        {"start_ts": NOON_TS, "buy_eur_kwh": 0, "sell_eur_kwh": None},
        {"start_ts": NOON_TS + 900, "buy_eur_kwh": -0.05, "sell_eur_kwh": None},
    ]
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get("sensor.fusewatch_price_now").state == "0"
    freezer.tick(timedelta(minutes=15))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.fusewatch_price_now").state == "-0.05"


async def test_long_text_is_shortened(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    payload["best_moment"]["text"] = "x" * 300
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get("sensor.fusewatch_best_moment_text").state == "x" * 255


async def test_prices_and_plan_are_not_recorded(
    recorder_mock, hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await async_wait_recording_done(hass)

    def stored_attributes() -> list[str]:
        from homeassistant.components.recorder.db_schema import StateAttributes
        from homeassistant.helpers.recorder import session_scope

        with session_scope(hass=hass, read_only=True) as session:
            return [row.shared_attrs for row in session.query(StateAttributes)]

    stored = await hass.data[DATA_INSTANCE].async_add_executor_job(stored_attributes)
    assert any("EUR/kWh" in attributes for attributes in stored)
    assert not any("buy_eur_kwh" in attributes for attributes in stored)
    assert not any("start_ts" in attributes for attributes in stored)
    assert not any("headline" in attributes for attributes in stored)
