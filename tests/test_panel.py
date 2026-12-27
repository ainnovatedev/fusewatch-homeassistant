"""Tests for the sidebar panel."""

import logging
import subprocess
from pathlib import Path
from typing import Any

import pytest
from homeassistant.auth.models import Group
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
from pytest_homeassistant.common import MockConfigEntry

from .conftest import AGENT_ID, KEY, OTHER_KEY, URL


@pytest.fixture(autouse=True)
def portal(aioclient_mock, payload) -> None:
    aioclient_mock.get(URL, json=payload)


@pytest.fixture
def second_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain="fusewatch",
        title="Dorpsstraat 2",
        unique_id="agent-b",
        data={"api_key": OTHER_KEY},
    )


async def _setup(hass: HomeAssistant, *entries: MockConfigEntry) -> None:
    for entry in entries:
        entry.add_to_hass(hass)
    for entry in entries:
        # Setting up the first agent also sets up the others.
        if entry.state is ConfigEntryState.NOT_LOADED:
            assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _ask(hass_ws_client, message: dict[str, Any]) -> dict[str, Any]:
    client = await hass_ws_client()
    await client.send_json_auto_id(message)
    return await client.receive_json()


async def test_no_address_hands_out_the_key(
    hass: HomeAssistant, hass_client, entry
) -> None:
    await _setup(hass, entry)
    path = f"/api/fusewatch/live_url/{entry.entry_id}?language=nl"
    response = await (await hass_client()).get(path)
    assert response.status == 404
    assert KEY not in await response.text()


async def test_reading_user_sees_which_agent_needs_a_new_key(
    hass: HomeAssistant,
    hass_ws_client,
    hass_admin_user,
    hass_read_only_user,
    aioclient_mock,
    payload,
    entry,
    second_entry,
) -> None:
    await _setup(hass, entry, second_entry)
    hass_admin_user.groups = hass_read_only_user.groups

    async def needs_key() -> dict[str, bool]:
        answer = await _ask(hass_ws_client, {"type": "fusewatch/agents"})
        assert KEY not in str(answer)
        return {agent["entry_id"]: agent["needs_key"] for agent in answer["result"]}

    async def refresh(**response: Any) -> None:
        hass.data.pop("fusewatch", None)  # The reading the limit would reuse.
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, **response)
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()

    await refresh(status=503)
    assert await needs_key() == {entry.entry_id: False, second_entry.entry_id: False}
    await refresh(status=401)
    assert await needs_key() == {entry.entry_id: True, second_entry.entry_id: False}

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    (flow,) = hass.config_entries.flow.async_progress()
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"api_key": OTHER_KEY}
    )
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert await needs_key() == {entry.entry_id: False, second_entry.entry_id: False}


def _entity_policy(hass: HomeAssistant, *entries: MockConfigEntry) -> dict[str, Any]:
    registry = er.async_get(hass)
    return {
        "entity_ids": {
            entity.entity_id: {"read": True}
            for entry in entries
            for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
        }
    }


@pytest.mark.parametrize(
    "policy",
    [
        {},
        {"entities": {"domains": {"light": True}}},
        {"entities": {"all": {"control": True}}},
        {"entities": {"entity_ids": {"binary_sensor.fusewatch_agent_online": True}}},
    ],
)
async def test_user_without_read_access_is_refused(
    hass: HomeAssistant, hass_ws_client, hass_admin_user, entry, policy
) -> None:
    await _setup(hass, entry)
    assert hass.states.get("binary_sensor.fusewatch_agent_online")
    hass_admin_user.groups = [Group(name="Guests", policy=policy)]
    for message in (
        {"type": "fusewatch/agents"},
        {"type": "fusewatch/live", "entry_id": entry.entry_id},
    ):
        answer = await _ask(hass_ws_client, message)
        assert answer["success"] is False
        assert answer["error"]["code"] == "unauthorized"
        assert entry.title not in str(answer)


async def test_user_without_read_access_is_refused_before_there_are_entities(
    hass: HomeAssistant, hass_ws_client, hass_admin_user, aioclient_mock, entry
) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=503)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    hass_admin_user.groups = [Group(name="Guests", policy={})]
    answer = await _ask(hass_ws_client, {"type": "fusewatch/agents"})
    assert answer["error"]["code"] == "unauthorized"


@pytest.mark.parametrize("who", ["admin", "read_only", "every_entity"])
async def test_user_with_read_access_gets_the_data(
    hass: HomeAssistant,
    hass_ws_client,
    hass_admin_user,
    hass_read_only_user,
    entry,
    who,
) -> None:
    await _setup(hass, entry)
    if who == "read_only":
        hass_admin_user.groups = hass_read_only_user.groups
    elif who == "every_entity":
        policy = {"entities": _entity_policy(hass, entry)}
        hass_admin_user.groups = [Group(name="Housemates", policy=policy)]
    agents = await _ask(hass_ws_client, {"type": "fusewatch/agents"})
    assert [agent["entry_id"] for agent in agents["result"]] == [entry.entry_id]
    live = await _ask(
        hass_ws_client, {"type": "fusewatch/live", "entry_id": entry.entry_id}
    )
    assert live["result"].keys() == {"received_ts", "live", "fuse"}


async def test_user_sees_only_the_agent_he_may_read(
    hass: HomeAssistant, hass_ws_client, hass_admin_user, entry, second_entry
) -> None:
    await _setup(hass, entry, second_entry)
    policy = {"entities": _entity_policy(hass, second_entry)}
    hass_admin_user.groups = [Group(name="Neighbours", policy=policy)]
    agents = await _ask(hass_ws_client, {"type": "fusewatch/agents"})
    assert [agent["name"] for agent in agents["result"]] == [second_entry.title]
    refused = await _ask(
        hass_ws_client, {"type": "fusewatch/live", "entry_id": entry.entry_id}
    )
    assert refused["error"]["code"] == "unauthorized"


async def test_panel_holds_no_key_and_its_script_is_served(
    hass: HomeAssistant, hass_client, entry
) -> None:
    await _setup(hass, entry)
    panel = hass.data[DATA_PANELS]["fusewatch"]
    assert panel.require_admin is False
    assert KEY not in str(panel.to_response())
    script_url = panel.config["_panel_custom"]["module_url"]
    version = (await async_get_integration(hass, "fusewatch")).version
    assert str(version) in script_url

    response = await (await hass_client()).get(script_url)
    assert response.status == 200
    script = await response.text()
    assert "customElements.define" in script
    assert "innerHTML" not in script
    assert "iframe" not in script
    assert "live_url" not in script


def test_panel_script() -> None:
    """Draw the page in Node and look at what is on it."""
    result = subprocess.run(
        ["node", "--test", Path(__file__).with_name("panel.test.mjs")],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


async def test_panel_stays_until_the_last_agent_is_gone(
    hass: HomeAssistant, entry, second_entry, caplog
) -> None:
    await _setup(hass, entry, second_entry)
    await hass.config_entries.async_reload(entry.entry_id)
    assert "fusewatch" in hass.data[DATA_PANELS]
    await hass.config_entries.async_remove(entry.entry_id)
    assert "fusewatch" in hass.data[DATA_PANELS]
    await hass.config_entries.async_remove(second_entry.entry_id)
    assert "fusewatch" not in hass.data[DATA_PANELS]

    again = MockConfigEntry(
        domain="fusewatch", unique_id=AGENT_ID, data={"api_key": KEY}
    )
    await _setup(hass, again)
    assert "fusewatch" in hass.data[DATA_PANELS]
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


async def test_panel_follows_disabling_the_only_agent(
    hass: HomeAssistant, entry
) -> None:
    await _setup(hass, entry)
    await hass.config_entries.async_set_disabled_by(
        entry.entry_id, ConfigEntryDisabler.USER
    )
    assert "fusewatch" not in hass.data[DATA_PANELS]
    await hass.config_entries.async_set_disabled_by(entry.entry_id, None)
    await hass.async_block_till_done()
    assert "fusewatch" in hass.data[DATA_PANELS]


async def test_panel_is_there_while_the_portal_is_down(
    hass: HomeAssistant, aioclient_mock, entry
) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=503)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert "fusewatch" in hass.data[DATA_PANELS]
