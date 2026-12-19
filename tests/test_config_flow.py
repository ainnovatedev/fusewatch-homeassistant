"""Tests for adding an agent and replacing its key."""

import logging
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section
from homeassistant.setup import async_setup_component

from .conftest import AGENT_ID, KEY, OTHER_KEY, URL

METER_KEY = "fwm_not-a-real_key"

P1 = {
    "usage_sensors": ["sensor.p1_in_1", "sensor.p1_in_2"],
    "feed_in_sensors": ["sensor.p1_out"],
}


def _costs(period=None, **fields) -> dict:
    """Return the costs the way the browser sends them, per section."""
    gas = {k: v for k, v in fields.items() if "gas" in k}
    electricity = {k: v for k, v in fields.items() if "gas" not in k}
    answer = {"electricity": electricity, "gas": gas}
    return answer | ({"period": period} if period else {})


async def _finish(hass: HomeAssistant, result, meter=None, costs=None):
    """Answer the questions after the key; without costs the customer is done."""
    flow = hass.config_entries.flow
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "meter")
    result = await flow.async_configure(result["flow_id"], meter or {})
    assert (result["type"], result["step_id"]) == (FlowResultType.MENU, "more")
    assert result["menu_options"] == ["finish", "costs"]
    result = await flow.async_configure(
        result["flow_id"], {"next_step_id": "costs" if costs else "finish"}
    )
    if not costs:
        return result
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "costs")
    return await flow.async_configure(result["flow_id"], costs)


def _suggested(result) -> dict:
    """Return what is filled in, with the fields of sections among the others."""
    filled = {}
    schemas = [result["data_schema"]]
    for schema in schemas:
        for key, value in schema.schema.items():
            if isinstance(value, section):
                schemas.append(value.schema)
            elif key.description and "suggested_value" in key.description:
                filled[str(key)] = key.description["suggested_value"]
    return filled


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
    assert dict(url.query) == {"lang": "en", "prices": "1", "quarters": "1"}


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
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "costs"}
    )
    gas = {"gas_sensor": "sensor.gas", "gas_price": "1.4"}
    assert _suggested(result) == gas
    costs = _costs("day", **gas, tax_reduction="-1.7", fixed_costs="0")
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
    result = await _finish(hass, result, P1, _costs(**answer))
    assert (result["step_id"], result["errors"]) == ("costs", {"gas": error})


@pytest.mark.parametrize(
    ("step", "answer", "expected"),
    [
        ("meter", {}, {"grid_operator": 1.25}),
        (
            "meter",
            {"usage_sensors": ["sensor.new"]},
            {"usage_sensors": ["sensor.new"], "grid_operator": 1.25},
        ),
        ("costs", _costs("day", fixed_costs="0.2"), P1 | {"fixed_costs": 0.2}),
    ],
)
async def test_options_change_one_part(
    hass: HomeAssistant, aioclient_mock, payload, entry, step, answer, expected
) -> None:
    aioclient_mock.get(URL, json=payload)
    entry.add_to_hass(hass)
    meter_key = {"meter_key": METER_KEY}
    hass.config_entries.async_update_entry(
        entry, options=P1 | {"grid_operator": 1.25} | meter_key
    )
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    assert result["menu_options"] == ["meter", "costs", "meter_key"]
    result = await flows.async_configure(result["flow_id"], {"next_step_id": step})
    if step == "meter":
        assert _suggested(result) == P1
    result = await flows.async_configure(result["flow_id"], answer)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == expected | meter_key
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
    for answer in (
        {"api_key": "no key"},
        {"api_key": KEY},
        {},
        {"next_step_id": "finish"},
    ):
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
    answer = _costs("day", tax_reduction=typed)
    result = await _finish(hass, await _submit(hass, KEY), P1, answer)
    assert str(float(result["options"]["tax_reduction"])) == stored
    assert str(result["options"]["tax_reduction"]) != "-0.0"

    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=P1)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "costs"})
    result = await flows.async_configure(result["flow_id"], answer)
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
    typed = _costs("day", tax_reduction="1,70", gas_price=" 1,35 ", fixed_costs="")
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
    assert _suggested(result) == {
        "period": "day",
        "tax_reduction": "1,7",
        "gas_price": "1,35",
    }


@pytest.mark.parametrize("typed", ["1,70 euro", "1.234,50", "nan", "1,"])
async def test_text_that_is_no_amount_is_refused(
    hass: HomeAssistant, aioclient_mock, payload, entry, typed
) -> None:
    aioclient_mock.get(URL, json=payload)
    filled = {"tax_reduction": typed, "grid_operator": "1,25"}
    answer = _costs("day", **filled)
    result = await _finish(hass, await _submit(hass, KEY), {}, answer)
    assert result["errors"] == {"electricity": "invalid_amount"}
    assert result["description_placeholders"]["typed"] == typed
    assert _suggested(result) == filled | {"period": "day"}

    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await _open_costs(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["errors"] == {"electricity": "invalid_amount"}
    assert result["description_placeholders"]["typed"] == typed
    assert _suggested(result) == filled | {"period": "day"}
    assert "tax_reduction" not in entry.options


async def _load(hass: HomeAssistant, aioclient_mock, payload, entry, options) -> None:
    aioclient_mock.get(URL, json=payload)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=options)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _open_meter_key(hass: HomeAssistant, entry):
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    return await flows.async_configure(result["flow_id"], {"next_step_id": "meter_key"})


async def _answer_meter_key(hass: HomeAssistant, result, answer):
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    await hass.async_block_till_done()
    return result


async def test_meter_key_is_stored_kept_replaced_and_cleared(
    hass: HomeAssistant, aioclient_mock, payload, entry
) -> None:
    others = P1 | {"grid_operator": 1.25}
    await _load(hass, aioclient_mock, payload, entry, others)
    result = await _open_meter_key(hass, entry)
    assert result["step_id"] == "meter_key"
    assert _suggested(result) == {}
    await _answer_meter_key(hass, result, {"meter_key": f"  {METER_KEY}\n"})
    assert entry.options == others | {"meter_key": METER_KEY}

    result = await _open_meter_key(hass, entry)
    shown = _suggested(result)
    assert shown["meter_key"]
    assert "fwm_" not in shown["meter_key"]
    (field,) = result["data_schema"].schema.values()
    assert field.config["type"] == "password"
    await _answer_meter_key(hass, result, shown)
    assert entry.options == others | {"meter_key": METER_KEY}

    # Pasted behind the dots that stand for the stored key.
    result = await _open_meter_key(hass, entry)
    pasted = shown["meter_key"] + "fwm_other"
    await _answer_meter_key(hass, result, {"meter_key": pasted})
    assert entry.options == others | {"meter_key": "fwm_other"}

    result = await _open_meter_key(hass, entry)
    await _answer_meter_key(hass, result, {})
    assert entry.options == others
    assert entry.state is ConfigEntryState.LOADED


@pytest.mark.parametrize("stored", [{}, {"meter_key": METER_KEY}])
@pytest.mark.parametrize(
    ("typed", "error"),
    [
        (f" {KEY} ", "read_key"),
        ("something", "invalid_meter_key"),
        ("fwm_", "invalid_meter_key"),
        ("fwm_a b", "invalid_meter_key"),
    ],
)
async def test_wrong_meter_key_is_refused(
    hass: HomeAssistant, aioclient_mock, payload, entry, stored, typed, error
) -> None:
    await _load(hass, aioclient_mock, payload, entry, P1 | stored)
    result = await _open_meter_key(hass, entry)
    before = _suggested(result)
    result = await _answer_meter_key(hass, result, {"meter_key": typed})
    assert result["errors"] == {"meter_key": error}
    assert _suggested(result) == before
    assert entry.options == P1 | stored


@pytest.mark.parametrize(
    ("chosen", "step"),
    [
        (P1, "meter_key"),
        (P1 | {"usage_sensors": ["sensor.p1_in_1"]}, "meter_key_missing_meters"),
        ({"usage_sensors": P1["usage_sensors"]}, "meter_key_missing_meters"),
        (
            {"usage_sensors": ["sensor.a", "sensor.b", "sensor.c"]},
            "meter_key_missing_meters",
        ),
    ],
)
async def test_dashboard_with_more_meters_warns_without_blocking(
    recorder_mock, hass: HomeAssistant, aioclient_mock, payload, entry, chosen, step
) -> None:
    from homeassistant.components.energy.data import async_get_manager

    assert await async_setup_component(hass, "energy", {})
    grid = {"type": "grid", "cost_adjustment_day": 0}
    await (await async_get_manager(hass)).async_update(
        {
            "energy_sources": [
                grid
                | {
                    "stat_energy_from": "sensor.p1_in_1",
                    "stat_energy_to": "sensor.p1_out",
                },
                grid | {"stat_energy_from": "sensor.p1_in_2", "stat_energy_to": None},
            ]
        }
    )
    await _load(hass, aioclient_mock, payload, entry, chosen)
    result = await _open_meter_key(hass, entry)
    assert (result["step_id"], result["errors"]) == (step, {})
    result = await _answer_meter_key(hass, result, {"meter_key": "fwl_wrong"})
    assert result["step_id"] == step
    result = await _answer_meter_key(hass, result, {"meter_key": METER_KEY})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == chosen | {"meter_key": METER_KEY}


async def test_no_costs_without_asking_for_them(
    hass: HomeAssistant, aioclient_mock, payload
) -> None:
    aioclient_mock.get(URL, json=payload)
    result = await _finish(hass, await _submit(hass, KEY), P1)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == P1


@pytest.mark.parametrize(
    ("period", "typed", "per_day"),
    [("day", "1,25", 1.25), ("month", "8", 8 * 12 / 365), ("year", "480", 480 / 365)],
)
async def test_fixed_amounts_are_stored_per_day(
    hass: HomeAssistant, aioclient_mock, payload, period, typed, per_day
) -> None:
    aioclient_mock.get(URL, json=payload)
    fixed = ("grid_operator", "fixed_costs", "tax_reduction", "grid_operator_gas")
    answer = _costs(period, **dict.fromkeys(fixed, typed), gas_price="1,40")
    result = await _finish(hass, await _submit(hass, KEY), {}, answer)
    expected = dict.fromkeys(fixed, per_day) | {"tax_reduction": -per_day}
    assert result["options"] == pytest.approx(expected | {"gas_price": 1.4})


async def test_fixed_amount_needs_a_period(
    hass: HomeAssistant, aioclient_mock, payload
) -> None:
    aioclient_mock.get(URL, json=payload)
    result = await _finish(
        hass, await _submit(hass, KEY), {}, _costs(grid_operator="480")
    )
    assert result["errors"] == {"period": "period_required"}
    # The gas price is per m³, so it needs none.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _costs(gas_price="1,40")
    )
    assert result["options"] == {"gas_price": 1.4}


@pytest.mark.parametrize(
    ("period", "stored"), [("day", 1.234), ("month", None), ("year", None)]
)
async def test_thousands_separator_is_no_decimal_mark(
    hass: HomeAssistant, aioclient_mock, payload, period, stored
) -> None:
    """1.234 euro per year must not become 1 euro and 23 cents."""
    aioclient_mock.get(URL, json=payload)
    result = await _finish(
        hass, await _submit(hass, KEY), {}, _costs(period, grid_operator="1.234")
    )
    if stored:
        assert result["options"] == {"grid_operator": stored}
    else:
        assert result["errors"] == {"electricity": "invalid_amount"}


@pytest.mark.parametrize("language", ["nl", "en"])
async def test_amounts_left_alone_keep_their_value(
    hass: HomeAssistant, aioclient_mock, payload, entry, language
) -> None:
    """Neither rounding on the screen nor another period changes them."""
    hass.config.language = language
    aioclient_mock.get(URL, json=payload)
    stored = P1 | {
        "grid_operator": 480 / 365,
        "tax_reduction": -628.96 / 365,
        "grid_operator_gas": 1.25,
        "gas_sensor": "sensor.gas",
        "gas_price": 1.41237,
    }
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=stored)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    result = await _open_costs(hass, entry)
    shown = _suggested(result)
    assert shown.pop("period") == "day"
    mark = "," if language == "nl" else "."
    assert shown["grid_operator"] == f"1{mark}3151"
    flows = hass.config_entries.options
    await flows.async_configure(result["flow_id"], _costs("day", **shown))
    await hass.async_block_till_done()
    assert entry.options == stored

    result = await _open_costs(hass, entry)
    answer = _costs("year", **shown | {"fixed_costs": "96"})
    await flows.async_configure(result["flow_id"], answer)
    await hass.async_block_till_done()
    assert entry.options == stored | {"fixed_costs": pytest.approx(96 / 365)}
