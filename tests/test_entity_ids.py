"""Tests that entity ids are the documented ones, whatever room is chosen."""

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from .conftest import AGENT_ID, OTHER_KEY, URL
from .test_cost_sensors import COSTS, GAS_OPTIONS, POWER_OPTIONS
from .test_entities import EXPECTED

COST_OPTIONS = POWER_OPTIONS | GAS_OPTIONS
OTHER_AGENT = "agent-b"


@pytest.fixture(autouse=True)
def noon(freezer) -> None:
    freezer.move_to("2026-12-20T11:00:10+00:00")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _ids(hass: HomeAssistant, entry: MockConfigEntry) -> set[str]:
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return {e.entity_id for e in entries}


async def _choose_room(
    hass: HomeAssistant, hass_ws_client, entry: MockConfigEntry, room: str
) -> None:
    """Do what the browser does when the customer closes the last step."""
    assert await async_setup_component(hass, "config", {})
    client = await hass_ws_client(hass)

    async def call(**message) -> dict:
        await client.send_json_auto_id(message)
        response = await client.receive_json()
        assert response["success"], response
        return response["result"]

    area = ar.async_get(hass).async_get_or_create(room)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    await call(
        type="config/device_registry/update", device_id=device.id, area_id=area.id
    )
    new_ids = await call(
        type="config/entity_registry/get_automatic_entity_ids",
        entity_ids=sorted(_ids(hass, entry)),
    )
    for entity_id, new_id in new_ids.items():
        await call(
            type="config/entity_registry/update",
            entity_id=entity_id,
            new_entity_id=new_id,
        )
    await hass.async_block_till_done()


@pytest.mark.parametrize("options", [{}, COST_OPTIONS])
async def test_room_chosen_after_adding(
    hass: HomeAssistant, aioclient_mock, payload, entry, hass_ws_client, options
) -> None:
    aioclient_mock.get(URL, json=payload)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=options)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _choose_room(hass, hass_ws_client, entry, "Main")
    assert _ids(hass, entry) == EXPECTED.keys() | (COSTS if options else set())


async def test_costs_configured_when_the_device_is_in_a_room(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    registry = dr.async_get(hass)
    (device,) = dr.async_entries_for_config_entry(registry, entry.entry_id)
    area = ar.async_get(hass).async_get_or_create("Main")
    registry.async_update_device(device.id, area_id=area.id)
    hass.config_entries.async_update_entry(entry, options=COST_OPTIONS)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _ids(hass, entry) == EXPECTED.keys() | COSTS


async def test_registered_ids_stay(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    aioclient_mock.get(URL, json=payload)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    registered = {
        "grid_power": "sensor.main_fusewatch_grid_power",
        "house_power": "sensor.fusewatch_house_power",
    }
    for key, entity_id in registered.items():
        registry.async_get_or_create(
            "sensor",
            "fusewatch",
            f"{AGENT_ID}_{key}",
            config_entry=entry,
            suggested_object_id=entity_id.removeprefix("sensor."),
        )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    for key, entity_id in registered.items():
        unique_id = f"{AGENT_ID}_{key}"
        assert (
            registry.async_get_entity_id("sensor", "fusewatch", unique_id) == entity_id
        )
        assert hass.states.get(entity_id).state == EXPECTED[f"sensor.fusewatch_{key}"]
    assert "sensor.fusewatch_grid_power" not in _ids(hass, entry)


async def test_second_agent_gets_a_number(
    hass: HomeAssistant, aioclient_mock, payload, entry, hass_ws_client
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await _choose_room(hass, hass_ws_client, entry, "Main")
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload | {"agent_id": OTHER_AGENT})
    other = MockConfigEntry(
        domain="fusewatch", unique_id=OTHER_AGENT, data={"api_key": OTHER_KEY}
    )
    await _setup(hass, other)
    await _choose_room(hass, hass_ws_client, other, "Garage")
    assert _ids(hass, entry) == EXPECTED.keys()
    assert _ids(hass, other) == {f"{entity_id}_2" for entity_id in EXPECTED}
