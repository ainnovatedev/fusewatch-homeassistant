"""Tests for polling, recovery and keeping the key secret."""

import json
import logging
from datetime import timedelta

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry

from custom_components.fusewatch import api

from .conftest import AGENT_ID, KEY, URL

SOC = "sensor.fusewatch_battery_soc"


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _advance(hass: HomeAssistant, freezer, seconds: float) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.parametrize(
    "response", [{"status": 503}, {"exc": aiohttp.ClientConnectionError()}]
)
async def test_outage_recovers_by_itself(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer, response
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    assert hass.states.get(SOC).state == "64"

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, **response)
    await _advance(hass, freezer, 61)
    assert hass.states.get(SOC).state == "unavailable"

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload | {"battery_soc": 65})
    await _advance(hass, freezer, 61)
    assert hass.states.get(SOC).state == "65"


async def test_rate_limit_waits_as_long_as_the_portal_asks(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=429, headers={"Retry-After": "20"})
    await _advance(hass, freezer, 61)

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    await _advance(hass, freezer, 15)
    assert aioclient_mock.call_count == 0
    await _advance(hass, freezer, 7)
    assert aioclient_mock.call_count == 1
    assert hass.states.get(SOC).state == "64"


async def test_setup_retries_when_portal_is_down(
    hass: HomeAssistant, aioclient_mock, entry
) -> None:
    aioclient_mock.get(URL, status=503)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_revoked_key_while_running(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=401)
    await _advance(hass, freezer, 61)
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH
    # Ten wrong keys a minute would block the address, so polling stops.
    await _advance(hass, freezer, 61)
    assert aioclient_mock.call_count == 1


async def test_reload_reuses_recent_reading(
    hass: HomeAssistant, aioclient_mock, payload, entry, freezer
) -> None:
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert aioclient_mock.call_count == 1

    freezer.tick(timedelta(seconds=31))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 2


async def test_key_and_owner_stay_secret(
    hass: HomeAssistant, hass_client, aioclient_mock, payload, entry, freezer, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    diagnostics = json.dumps(
        await get_diagnostics_for_config_entry(hass, hass_client, entry)
    )
    assert '"battery_soc": 64' in diagnostics
    assert '"has_live": true' in diagnostics
    for private in ("battery_gain_today_eur", ": 0.79", "headline", "limit_a"):
        assert private not in diagnostics
    for secret in (KEY, AGENT_ID, "Dorpsstraat 1"):
        assert secret not in diagnostics

    for response in ({"exc": aiohttp.ClientError(KEY)}, {"text": KEY}, {"status": 401}):
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, **response)
        await _advance(hass, freezer, 61)
    assert KEY not in caplog.text
    for state in hass.states.async_all():
        assert KEY not in json.dumps(state.as_dict(), default=str)


@pytest.mark.usefixtures("socket_enabled")
async def test_redirect_never_receives_the_key(
    hass: HomeAssistant, monkeypatch
) -> None:
    """Use a real HTTP server: the mocked client ignores redirect handling."""
    paths = []

    async def handler(request: web.Request) -> web.Response:
        paths.append(request.path)
        return web.Response(status=307, headers={"Location": "/elsewhere"})

    app = web.Application()
    app.router.add_get("/{path:.*}", handler)
    async with TestServer(app) as server:
        monkeypatch.setattr(api, "READ_URL", str(server.make_url("/lezen")))
        with pytest.raises(api.FusewatchConnectionError):
            await api.async_read(async_get_clientsession(hass), KEY, "en")
    assert paths == ["/lezen"]


def test_address_is_https() -> None:
    assert api.READ_URL == "https://app.fusewatch.com/api/v1/lezen"


async def test_diagnostics_of_an_entry_that_is_not_loaded(
    hass: HomeAssistant, hass_client, aioclient_mock, payload, entry
) -> None:
    """No reading, but the state of the entry; the key stays masked."""
    aioclient_mock.get(URL, json=payload)
    await _setup(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diagnostics["entry"]["state"] == "not_loaded"
    assert diagnostics["reading"] is None
    assert KEY not in json.dumps(diagnostics)
