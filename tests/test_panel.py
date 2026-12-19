"""Tests for the sidebar panel and who may see the Live address."""

import logging
from typing import Any

import pytest
from homeassistant.components.frontend import DATA_PANELS
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from pytest_homeassistant.common import MockConfigEntry

from .conftest import AGENT_ID, KEY, OTHER_KEY, URL

LIVE_URL = f"https://app.fusewatch.com/kijk?lang=nl#{KEY}"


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


def _path(entry_id: str, language: str = "nl") -> str:
    return f"/api/fusewatch/live_url/{entry_id}?language={language}"


async def test_admin_gets_the_live_address(
    hass: HomeAssistant, hass_client, entry
) -> None:
    await _setup(hass, entry)
    response = await (await hass_client()).get(_path(entry.entry_id))
    assert response.status == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert await response.json() == {"url": LIVE_URL}


async def test_debug_logging_does_not_show_the_key(
    hass: HomeAssistant, hass_client, hass_ws_client, entry, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    for name in ("homeassistant.components.websocket_api", "aiohttp.access"):
        caplog.set_level(logging.DEBUG, name)
    await _setup(hass, entry)
    response = await (await hass_client()).get(_path(entry.entry_id))
    assert await response.json() == {"url": LIVE_URL}
    await _ask(hass_ws_client, {"type": "fusewatch/agents"})
    # Proof that both routes were logged at debug level.
    assert "Serving /api/fusewatch/live_url/" in caplog.text
    assert "Sending" in caplog.text
    assert [line for line in caplog.text.splitlines() if KEY in line] == []


@pytest.mark.parametrize("options", [{}, {"show_to_all_users": False}])
async def test_user_without_the_option_gets_no_address(
    hass: HomeAssistant,
    hass_client,
    hass_ws_client,
    hass_admin_user,
    entry,
    options,
    caplog,
) -> None:
    caplog.set_level(logging.DEBUG)
    await _setup(hass, entry)
    hass.config_entries.async_update_entry(entry, options=options)
    hass_admin_user.groups = []
    client = await hass_client()
    caplog.clear()
    response = await client.get(_path(entry.entry_id))
    assert response.status == 403
    assert KEY not in await response.text()
    assert KEY not in caplog.text
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    agents = await _ask(hass_ws_client, {"type": "fusewatch/agents"})
    assert agents["result"] == [
        {"entry_id": entry.entry_id, "name": "Dorpsstraat 1", "needs_key": False}
    ]


async def test_every_user_sees_which_agent_needs_a_new_key(
    hass: HomeAssistant,
    hass_ws_client,
    hass_admin_user,
    aioclient_mock,
    payload,
    entry,
    second_entry,
) -> None:
    await _setup(hass, entry, second_entry)
    hass_admin_user.groups = []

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


async def test_user_with_the_option_gets_the_address(
    hass: HomeAssistant, hass_client, hass_admin_user, entry
) -> None:
    await _setup(hass, entry)
    hass.config_entries.async_update_entry(entry, options={"show_to_all_users": True})
    hass_admin_user.groups = []
    response = await (await hass_client()).get(_path(entry.entry_id))
    assert await response.json() == {"url": LIVE_URL}


async def test_option_counts_per_agent(
    hass: HomeAssistant, hass_client, hass_admin_user, entry, second_entry
) -> None:
    await _setup(hass, entry, second_entry)
    hass.config_entries.async_update_entry(entry, options={"show_to_all_users": True})
    hass_admin_user.groups = []
    client = await hass_client()
    assert (await client.get(_path(entry.entry_id))).status == 200
    assert (await client.get(_path(second_entry.entry_id))).status == 403


async def test_address_requires_a_login(
    hass: HomeAssistant, hass_client_no_auth, entry
) -> None:
    await _setup(hass, entry)
    response = await (await hass_client_no_auth()).get(_path(entry.entry_id))
    assert response.status == 401
    assert KEY not in await response.text()


async def test_unusable_requests_get_no_key(
    hass: HomeAssistant, hass_client, entry
) -> None:
    await _setup(hass, entry)
    other = MockConfigEntry(domain="other", data={"api_key": "secret"})
    other.add_to_hass(hass)
    client = await hass_client()
    for path, status in (
        (_path("unknown"), 404),
        (_path(other.entry_id), 404),
        (_path(entry.entry_id, "de"), 400),
        (f"/api/fusewatch/live_url/{entry.entry_id}", 400),
    ):
        response = await client.get(path)
        assert response.status == status
        answer = await response.text()
        assert KEY not in answer
        assert "secret" not in answer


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
