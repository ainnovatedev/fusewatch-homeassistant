"""Tests for the cost sensors and what they remember."""

from datetime import UTC, datetime

import pytest
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from .conftest import AGENT_ID, KEY, NOON_TS, URL

KWH = {"unit_of_measurement": "kWh", "device_class": "energy"}
WH = KWH | {"unit_of_measurement": "Wh"}
M3 = {"unit_of_measurement": "m³", "device_class": "gas"}
POWER_OPTIONS = {
    "usage_sensors": ["sensor.p1_in_1", "sensor.p1_in_2"],
    "feed_in_sensors": ["sensor.p1_out"],
    "grid_operator": 1.25,
    "fixed_costs": 0.2,
    "tax_reduction": -1.7,
}
GAS_OPTIONS = {"gas_sensor": "sensor.gas", "gas_price": 1.4, "grid_operator_gas": 0.5}
TODAY = "sensor.fusewatch_electricity_cost_today"
YESTERDAY = "sensor.fusewatch_electricity_cost_yesterday"
COSTS = {
    f"sensor.fusewatch_{kind}_cost_{day}"
    for kind in ("electricity", "gas", "total")
    for day in ("today", "yesterday")
}


@pytest.fixture
def priced(payload):
    """Return a response with prices from yesterday noon until tomorrow."""
    payload["prices"] = [
        {"start_ts": ts, "buy_eur_kwh": 0.3, "sell_eur_kwh": 0.1}
        for ts in range(NOON_TS - 86400, NOON_TS + 2 * 86400, 900)
    ]
    return payload


def _entry(options: dict) -> MockConfigEntry:
    return MockConfigEntry(
        domain="fusewatch",
        title="Dorpsstraat 1",
        unique_id=AGENT_ID,
        data={"api_key": KEY},
        options=options,
    )


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _at(hass: HomeAssistant, freezer, ts: float) -> None:
    freezer.move_to(datetime.fromtimestamp(ts, UTC))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _meters(hass: HomeAssistant, low: float, high_wh: float, out: float) -> None:
    hass.states.async_set("sensor.p1_in_1", str(low), KWH)
    hass.states.async_set("sensor.p1_in_2", str(high_wh), WH)
    hass.states.async_set("sensor.p1_out", str(out), KWH)


def _cost_ids(hass: HomeAssistant) -> set[str]:
    return {s.entity_id for s in hass.states.async_all() if "_cost_" in s.entity_id}


async def test_costs_of_electricity_and_gas(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    _meters(hass, 100, 200_000, 50)
    hass.states.async_set("sensor.gas", "10", M3)
    await _setup(hass, _entry(POWER_OPTIONS | GAS_OPTIONS))
    _meters(hass, 101, 200_500, 52)
    hass.states.async_set("sensor.gas", "11", M3)
    await _at(hass, freezer, NOON_TS + 60)

    assert _cost_ids(hass) == COSTS
    state = hass.states.get(TODAY)
    assert float(state.state) == pytest.approx(0.45 - 0.2 + 1.25 + 0.2 - 1.7)
    assert state.attributes["unit_of_measurement"] == "EUR"
    assert state.attributes["device_class"] == "monetary"
    expected = {
        "usage": 0.45,
        "feed_in": 0.2,
        "grid_operator": 1.25,
        "fixed_costs": 0.2,
        "tax_reduction": -1.7,
        "approximate": True,
    }
    assert {k: state.attributes[k] for k in expected} == expected
    gas = hass.states.get("sensor.fusewatch_gas_cost_today")
    assert float(gas.state) == pytest.approx(1.9)
    assert (gas.attributes["usage"], gas.attributes["grid_operator"]) == (1.4, 0.5)
    assert "feed_in" not in gas.attributes
    total = hass.states.get("sensor.fusewatch_total_cost_today")
    assert float(total.state) == pytest.approx(1.9)
    assert hass.states.get(YESTERDAY).state == "unknown"


async def test_only_what_is_configured(
    hass: HomeAssistant, aioclient_mock, priced
) -> None:
    aioclient_mock.get(URL, json=priced)
    await _setup(hass, _entry({"usage_sensors": ["sensor.p1_in_1"]}))
    assert _cost_ids(hass) == {i for i in COSTS if "gas" not in i}


async def test_unavailable_meter_is_skipped(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    await _setup(hass, _entry({"usage_sensors": ["sensor.p1_in_1"]}))
    for i, value in enumerate(("unavailable", "unknown", "nan", "101"), start=1):
        hass.states.async_set("sensor.p1_in_1", value, KWH)
        await _at(hass, freezer, NOON_TS + i * 60)
    assert hass.states.get(TODAY).state == "0.3"


@pytest.mark.parametrize(
    ("repeats", "jump", "cost", "approximate"),
    [(False, 4, 0.8, True), (False, 0.1, 0.03, False), (True, 0.1, 0.03, False)],
)
async def test_meter_that_shows_the_same_value_for_two_hours(
    hass: HomeAssistant,
    aioclient_mock,
    priced,
    freezer,
    repeats,
    jump,
    cost,
    approximate,
) -> None:
    midnight = NOON_TS + 12 * 3600
    for price in priced["prices"]:
        if price["start_ts"] < midnight + 3600:
            price["buy_eur_kwh"] = 0.1
    freezer.move_to(datetime.fromtimestamp(midnight, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    await _setup(hass, _entry({"usage_sensors": ["sensor.p1_in_1"]}))
    for minute in range(1, 120):
        await _at(hass, freezer, midnight + minute * 60)
        if repeats:
            hass.states.async_set("sensor.p1_in_1", "100", KWH)
    freezer.move_to(datetime.fromtimestamp(midnight + 7200, UTC))
    hass.states.async_set("sensor.p1_in_1", str(100 + jump), KWH)
    await _at(hass, freezer, midnight + 7200)
    state = hass.states.get(TODAY)
    assert float(state.state) == pytest.approx(cost)
    assert state.attributes["approximate"] is approximate


async def test_portal_outage_keeps_costs_available(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    await _setup(hass, _entry({"usage_sensors": ["sensor.p1_in_1"]}))
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=503)
    hass.states.async_set("sensor.p1_in_1", "101", KWH)
    await _at(hass, freezer, NOON_TS + 61)
    assert hass.states.get("sensor.fusewatch_battery_soc").state == "unavailable"
    assert hass.states.get(TODAY).state == "0.3"


async def test_gas_price_from_an_entity(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.gas", "10", M3)
    hass.states.async_set("input_number.gas_price", "1.5")
    await _setup(
        hass,
        _entry(
            {"gas_sensor": "sensor.gas", "gas_price_entity": "input_number.gas_price"}
        ),
    )
    hass.states.async_set("sensor.gas", "12", M3)
    await _at(hass, freezer, NOON_TS + 60)
    assert hass.states.get("sensor.fusewatch_gas_cost_today").state == "3.0"


async def test_midnight_moves_today_to_yesterday(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    midnight = NOON_TS + 12 * 3600
    freezer.move_to(datetime.fromtimestamp(midnight - 120, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    await _setup(hass, _entry({"usage_sensors": ["sensor.p1_in_1"]}))
    hass.states.async_set("sensor.p1_in_1", "102", KWH)
    await _at(hass, freezer, midnight)
    assert hass.states.get(YESTERDAY).state == "0.6"
    assert hass.states.get(TODAY).state == "0.0"
    assert hass.states.get(TODAY).attributes["approximate"] is False


async def test_reload_keeps_the_readings(
    hass: HomeAssistant, aioclient_mock, priced, freezer, hass_storage
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    entry = _entry({"usage_sensors": ["sensor.p1_in_1"]})
    await _setup(hass, entry)
    hass.states.async_set("sensor.p1_in_1", "101", KWH)
    await _at(hass, freezer, NOON_TS + 60)
    await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_set("sensor.p1_in_1", "102", KWH)
    freezer.move_to(datetime.fromtimestamp(NOON_TS + 120, UTC))
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(TODAY).state == "0.6"
    stored = [key for key in hass_storage if key.startswith("fusewatch")]
    assert len(stored) == 1
    assert KEY not in str(hass_storage[stored[0]])

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert stored[0] not in hass_storage


async def test_saved_when_home_assistant_stops(
    hass: HomeAssistant, aioclient_mock, priced, freezer, hass_storage
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS + 60, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    entry = _entry({"usage_sensors": ["sensor.p1_in_1"]})
    await _setup(hass, entry)
    hass.states.async_set("sensor.p1_in_1", "101", KWH)
    freezer.move_to(datetime.fromtimestamp(NOON_TS + 90, UTC))
    hass.set_state(CoreState.stopping)
    hass.bus.async_fire_internal("homeassistant_stop")
    await hass.async_block_till_done()
    hass.bus.async_fire_internal("homeassistant_final_write")
    await hass.async_block_till_done()
    (key,) = [key for key in hass_storage if key.startswith("fusewatch")]
    assert hass_storage[key]["data"]["meters"]["sensor.p1_in_1"]["last_value"] == 101


async def test_dutch_home_assistant_has_english_ids(
    hass: HomeAssistant, aioclient_mock, priced
) -> None:
    hass.config.language = "nl"
    aioclient_mock.get(URL, json=priced)
    await _setup(hass, _entry(POWER_OPTIONS | GAS_OPTIONS))
    assert hass.states.get("binary_sensor.fusewatch_good_moment")
    assert hass.states.get("sensor.fusewatch_price_now")
    assert _cost_ids(hass) == COSTS
    name = er.async_get(hass).async_get(TODAY).original_name
    assert name == "Stroomkosten vandaag"


async def test_removed_meter_makes_the_next_day_unknown(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    options = {"usage_sensors": ["sensor.p1_in_1"], "grid_operator": 1.25}
    await _setup(hass, _entry(options))
    hass.states.async_remove("sensor.p1_in_1")
    await _at(hass, freezer, NOON_TS + 30 * 3600)
    assert hass.states.get(TODAY).state == "unknown"
    assert hass.states.get(YESTERDAY).state == "1.25"


async def test_old_value_after_a_restart_does_not_end_the_gap(
    hass: HomeAssistant, aioclient_mock, priced, freezer
) -> None:
    back = NOON_TS + 3 * 3600
    for price in priced["prices"]:
        if price["start_ts"] < back:
            price["buy_eur_kwh"] = 0.1
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    entry = _entry({"usage_sensors": ["sensor.p1_in_1"]})
    await _setup(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_remove("sensor.p1_in_1")
    freezer.move_to(datetime.fromtimestamp(back, UTC))
    hass.states.async_set("sensor.p1_in_1", "100", KWH)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.p1_in_1", "103", KWH)
    await _at(hass, freezer, back + 60)
    state = hass.states.get(TODAY)
    assert float(state.state) == pytest.approx(3 * (180 * 0.1 + 0.3) / 181, abs=1e-4)
    assert state.attributes["approximate"] is True


@pytest.mark.parametrize(("fixed", "cost"), [(True, 2 * 1.4), (False, 14 + 1.4)])
async def test_corrected_gas_price(
    hass: HomeAssistant, aioclient_mock, priced, freezer, fixed, cost
) -> None:
    freezer.move_to(datetime.fromtimestamp(NOON_TS, UTC))
    aioclient_mock.get(URL, json=priced)
    hass.states.async_set("sensor.gas", "10", M3)
    hass.states.async_set("input_number.gas_price", "14")
    gas = {"gas_sensor": "sensor.gas"}
    price = (
        {"gas_price": 14} if fixed else {"gas_price_entity": "input_number.gas_price"}
    )
    entry = _entry(gas | price)
    await _setup(hass, entry)
    hass.states.async_set("sensor.gas", "11", M3)
    await _at(hass, freezer, NOON_TS + 840)
    if fixed:
        hass.config_entries.async_update_entry(entry, options=gas | {"gas_price": 1.4})
        await hass.config_entries.async_reload(entry.entry_id)
    hass.states.async_set("input_number.gas_price", "1.4")
    await _at(hass, freezer, NOON_TS + 900)
    hass.states.async_set("sensor.gas", "12", M3)
    await _at(hass, freezer, NOON_TS + 960)
    state = hass.states.get("sensor.fusewatch_gas_cost_today")
    assert float(state.state) == pytest.approx(cost)
