"""Tests for adding an agent and replacing its key."""

import logging
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

from .conftest import AGENT_ID, KEY, OTHER_KEY, URL

P1 = {
    "usage_sensors": ["sensor.p1_in_1", "sensor.p1_in_2"],
    "feed_in_sensors": ["sensor.p1_out"],
}


async def _finish(hass: HomeAssistant, result, meter=None, costs=None):
    """Answer the questions after the key."""
    for step, answer in (("meter", meter or {}), ("costs", costs or {})):
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, step)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], answer
        )
    return result


def _suggested(result) -> dict:
    return {
        str(key): key.description["suggested_value"]
        for key in result["data_schema"].schema
        if key.description and "suggested_value" in key.description
    }


async def _submit(hass: HomeAssistant, key: str):
    result = await hass.config_entries.flow.async_init(
        "fusewatch", context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": key}
    )


@pytest.mark.parametrize(
    "pasted",
    [KEY, f"  {KEY}\n", f"Bearer {KEY}", f" bearer  {KEY} ", f'"Bearer {KEY}"'],
)
async def test_adds_agent_with_one_request(
    hass: HomeAssistant, aioclient_mock, payload, pasted
) -> None:
    aioclient_mock.get(URL, json=payload)
    result = await _finish(hass, await _submit(hass, pasted))
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Dorpsstraat 1"
    assert result["data"] == {"api_key": KEY}
    assert result["options"] == {}
    assert result["result"].unique_id == AGENT_ID
    assert result["result"].state is ConfigEntryState.LOADED
    # The portal refuses a second request within 30 seconds.
    assert aioclient_mock.call_count == 1
    _, url, _, headers = aioclient_mock.mock_calls[0]
    assert headers["Authorization"] == f"Bearer {KEY}"
    assert dict(url.query) == {"lang": "en", "prices": "1"}


async def test_agent_without_name(hass: HomeAssistant, aioclient_mock, payload) -> None:
    aioclient_mock.get(URL, json=payload | {"name": None})
    result = await _finish(hass, await _submit(hass, KEY))
    assert result["title"] == "Fusewatch"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"status": 401}, "invalid_auth"),
        ({"status": 429, "headers": {"Retry-After": "12"}}, "rate_limited"),
        ({"status": 503}, "cannot_connect"),
        ({"status": 302, "headers": {"Location": "/"}}, "cannot_connect"),
        ({"exc": aiohttp.ClientConnectionError()}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"text": "<html>"}, "cannot_connect"),
        ({"json": []}, "cannot_connect"),
        ({"json": {"battery_soc": 50}}, "no_agent_id"),
    ],
)
async def test_error_then_recovery(
    hass: HomeAssistant, aioclient_mock, payload, response, error
) -> None:
    aioclient_mock.get(URL, **response)
    result = await _submit(hass, KEY)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": KEY}
    )
    result = await _finish(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_text_that_is_no_key_is_not_sent(
    hass: HomeAssistant, aioclient_mock
) -> None:
    result = await _submit(hass, "hunter2")
    assert result["errors"] == {"base": "invalid_key"}
    assert aioclient_mock.call_count == 0


async def test_abandoned_flow_does_not_block_a_new_one(
    hass: HomeAssistant, aioclient_mock, payload
) -> None:
    aioclient_mock.get(URL, json=payload)
    # The browser tab was closed at the meter question, so this flow stays open.
    abandoned = await _submit(hass, KEY)
    assert abandoned["step_id"] == "meter"

    result = await _finish(hass, await _submit(hass, KEY))
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(hass.config_entries.async_entries("fusewatch")) == 1
    assert hass.config_entries.flow.async_progress() == []


async def test_same_agent_twice(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(URL, json=payload)
    result = await _submit(hass, OTHER_KEY)
    assert (result["type"], result["reason"]) == (
        FlowResultType.ABORT,
        "already_configured",
    )
    assert entry.data["api_key"] == KEY


async def test_same_key_twice_needs_no_request(
    hass: HomeAssistant, aioclient_mock, entry
) -> None:
    entry.add_to_hass(hass)
    result = await _submit(hass, KEY)
    assert result["reason"] == "already_configured"
    assert aioclient_mock.call_count == 0


async def test_revoked_key_asks_for_new_one(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(URL, status=401)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["step_id"] == "reauth_confirm"

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=payload)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"api_key": OTHER_KEY}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"
    assert entry.data["api_key"] == OTHER_KEY
    assert entry.state is ConfigEntryState.LOADED
    assert aioclient_mock.call_count == 1


async def test_reauth_refuses_key_of_other_agent(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(URL, json=payload | {"agent_id": "agent-b"})
    result = await entry.start_reauth_flow(hass)
    with patch("custom_components.fusewatch.async_setup_entry") as setup:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": OTHER_KEY}
        )
    assert result["reason"] == "wrong_agent"
    assert entry.data["api_key"] == KEY
    setup.assert_not_called()


async def test_new_key_without_a_refusal(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    entry.add_to_hass(hass)
    # The regular reading just before this one makes the portal refuse once.
    aioclient_mock.get(URL, status=429, headers={"Retry-After": "12"})

    async def portal_is_ready(seconds: float) -> None:
        assert seconds == 12
        aioclient_mock.clear_requests()
        aioclient_mock.get(URL, json=payload)

    result = await entry.start_reconfigure_flow(hass)
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "reconfigure")
    with patch("custom_components.fusewatch.config_flow.sleep", portal_is_ready):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"api_key": OTHER_KEY}
        )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["api_key"] == OTHER_KEY
    assert entry.state is ConfigEntryState.LOADED


async def test_reconfigure_refuses_key_of_other_agent(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(URL, json=payload | {"agent_id": "agent-b"})
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": OTHER_KEY}
    )
    assert result["reason"] == "wrong_agent"
    assert entry.data["api_key"] == KEY


async def test_energy_dashboard_is_suggested(
    recorder_mock, hass: HomeAssistant, aioclient_mock, payload
) -> None:
    from homeassistant.components.energy.data import async_get_manager

    assert await async_setup_component(hass, "energy", {})
    hass.states.async_set("sensor.gas_kwh", "1", {"unit_of_measurement": "kWh"})
    grid = {"type": "grid", "cost_adjustment_day": 0}
    manager = await async_get_manager(hass)
    await manager.async_update(
        {
            "energy_sources": [
                grid
                | {
                    "stat_energy_from": "sensor.p1_in_1",
                    "stat_energy_to": "sensor.p1_out",
                },
                grid | {"stat_energy_from": "sensor.p1_in_2", "stat_energy_to": None},
                grid | {"stat_energy_from": "tibber:energy", "stat_energy_to": None},
                {
                    "type": "solar",
                    "stat_energy_from": "sensor.solar",
                    "config_entry_solar_forecast": None,
                },
                {"type": "gas", "stat_energy_from": "sensor.gas_kwh"},
                {
                    "type": "gas",
                    "stat_energy_from": "sensor.gas",
                    "number_energy_price": 1.4,
                },
            ]
        }
    )
    aioclient_mock.get(URL, json=payload)
    result = await _submit(hass, KEY)
    assert _suggested(result) == P1
    result = await hass.config_entries.flow.async_configure(result["flow_id"], P1)
    gas = {"gas_sensor": "sensor.gas", "gas_price": "1.4"}
    assert _suggested(result) == gas
    costs = gas | {"tax_reduction": "-1.7", "fixed_costs": "0"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], costs)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == P1 | {
        "gas_sensor": "sensor.gas",
        "gas_price": 1.4,
        "tax_reduction": -1.7,
        "fixed_costs": 0,
    }


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ({"feed_in_sensors": ["sensor.p1_out"]}, "usage_required"),
        (
            {"usage_sensors": ["sensor.a"], "feed_in_sensors": ["sensor.a"]},
            "same_sensor",
        ),
    ],
)
async def test_meter_errors(
    hass: HomeAssistant, aioclient_mock, payload, answer, error
) -> None:
    aioclient_mock.get(URL, json=payload)
    result = await _submit(hass, KEY)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], answer)
    assert (result["step_id"], result["errors"]) == ("meter", {"base": error})
    assert _suggested(result) == answer


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ({"gas_sensor": "sensor.gas"}, "gas_price_required"),
        (
            {
                "gas_sensor": "sensor.gas",
                "gas_price": "1.4",
                "gas_price_entity": "sensor.price",
            },
            "one_gas_price",
        ),
    ],
)
async def test_cost_errors(
    hass: HomeAssistant, aioclient_mock, payload, answer, error
) -> None:
    aioclient_mock.get(URL, json=payload)
    result = await _submit(hass, KEY)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], P1)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], answer)
    assert (result["step_id"], result["errors"]) == ("costs", {"base": error})


@pytest.mark.parametrize(
    ("step", "answer", "expected"),
    [
        ("meter", {}, {"grid_operator": 1.25}),
        (
            "meter",
            {"usage_sensors": ["sensor.new"]},
            {"usage_sensors": ["sensor.new"], "grid_operator": 1.25},
        ),
        ("costs", {"fixed_costs": "0.2"}, P1 | {"fixed_costs": 0.2}),
        (
            "screen",
            {"show_to_all_users": True},
            P1 | {"grid_operator": 1.25, "show_to_all_users": True},
        ),
    ],
)
async def test_options_change_one_part(
    hass: HomeAssistant, aioclient_mock, payload, entry, step, answer, expected
) -> None:
    aioclient_mock.get(URL, json=payload)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=P1 | {"grid_operator": 1.25})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    assert result["menu_options"] == ["meter", "costs", "screen"]
    result = await flows.async_configure(result["flow_id"], {"next_step_id": step})
    if step == "meter":
        assert _suggested(result) == P1
    result = await flows.async_configure(result["flow_id"], answer)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == expected
    assert entry.state is ConfigEntryState.LOADED


async def test_debug_logging_of_the_screens_does_not_show_the_key(
    hass: HomeAssistant, hass_client, hass_ws_client, aioclient_mock, payload, caplog
) -> None:
    """Enter keys the way the browser does, while it follows entries and flows."""
    caplog.set_level(logging.DEBUG)
    for name in ("homeassistant.components.websocket_api", "aiohttp.access"):
        caplog.set_level(logging.DEBUG, name)
    aioclient_mock.get(URL, json=payload)
    assert await async_setup_component(hass, "config", {})
    client = await hass_client()
    websocket = await hass_ws_client()

    async def ask(command: str) -> None:
        await websocket.send_json_auto_id({"type": command})
        while (answer := await websocket.receive_json())["type"] != "result":
            pass
        assert answer["success"]

    await ask("config_entries/subscribe")
    await ask("config_entries/flow/subscribe")

    flows = "/api/config/config_entries/flow"
    result = await (await client.post(flows, json={"handler": "fusewatch"})).json()
    for answer in ({"api_key": "no key"}, {"api_key": KEY}, {}, {}):
        response = await client.post(f"{flows}/{result['flow_id']}", json=answer)
        result = await response.json()
        assert KEY not in str(result)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    entry = hass.config_entries.async_entries("fusewatch")[0]
    entry.async_start_reauth(hass)
    await hass.async_block_till_done()
    await ask("config_entries/get")
    await ask("config_entries/flow/progress")
    (flow,) = hass.config_entries.flow.async_progress()
    response = await client.post(
        f"{flows}/{flow['flow_id']}", json={"api_key": OTHER_KEY}
    )
    result = await response.json()
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.data == {"api_key": OTHER_KEY}

    await ask("config_entries/get")
    assert "Sending" in caplog.text
    for key in (KEY, OTHER_KEY):
        assert [line for line in caplog.text.splitlines() if key in line] == []


@pytest.mark.parametrize(
    ("typed", "stored", "shown"),
    [("1.7", "-1.7", "1.7"), ("-1.7", "-1.7", "1.7"), ("0", "0.0", "0.0")],
)
async def test_tax_reduction_is_always_a_deduction(
    hass: HomeAssistant, aioclient_mock, payload, entry, typed, stored, shown
) -> None:
    """Plus or minus typed, it is stored as negative and shown again without minus."""
    aioclient_mock.get(URL, json=payload)
    result = await _finish(hass, await _submit(hass, KEY), P1, {"tax_reduction": typed})
    assert str(float(result["options"]["tax_reduction"])) == stored
    assert str(result["options"]["tax_reduction"]) != "-0.0"

    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=P1)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "costs"})
    result = await flows.async_configure(result["flow_id"], {"tax_reduction": typed})
    assert str(float(entry.options["tax_reduction"])) == stored
    assert str(entry.options["tax_reduction"]) != "-0.0"

    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "costs"})
    assert _suggested(result)["tax_reduction"] == shown


async def _open_costs(hass: HomeAssistant, entry):
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    return await flows.async_configure(result["flow_id"], {"next_step_id": "costs"})


async def test_amounts_with_a_comma(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    """A number field in an English browser would turn 1,70 into 170."""
    hass.config.language = "nl"
    aioclient_mock.get(URL, json=payload)
    typed = {"tax_reduction": "1,70", "gas_price": " 1,35 ", "fixed_costs": ""}
    stored = {"tax_reduction": -1.7, "gas_price": 1.35}
    result = await _finish(hass, await _submit(hass, KEY), {}, typed)
    assert result["options"] == stored

    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await _open_costs(hass, entry)
    await hass.config_entries.options.async_configure(result["flow_id"], typed)
    await hass.async_block_till_done()
    assert entry.options == stored
    result = await _open_costs(hass, entry)
    assert _suggested(result) == {"tax_reduction": "1,7", "gas_price": "1,35"}


@pytest.mark.parametrize("typed", ["1,70 euro", "1.234,50", "nan", "1,"])
async def test_text_that_is_no_amount_is_refused(
    hass: HomeAssistant, aioclient_mock, payload, entry, typed
) -> None:
    aioclient_mock.get(URL, json=payload)
    answer = {"tax_reduction": typed, "grid_operator": "1,25"}
    result = await _finish(hass, await _submit(hass, KEY), {}, answer)
    assert result["errors"] == {"tax_reduction": "invalid_amount"}
    assert _suggested(result) == answer

    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await _open_costs(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["errors"] == {"tax_reduction": "invalid_amount"}
    assert _suggested(result) == answer
    assert "tax_reduction" not in entry.options
