"""Adding an agent with its read key, replacing that key and choosing meters."""

import re
from asyncio import sleep
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    READ_LIMIT_SECONDS,
    FusewatchAuthError,
    FusewatchConnectionError,
    FusewatchRateLimitError,
    async_read,
    parse_key,
)
from .const import (
    CONF_FEED_IN_SENSORS,
    CONF_FIXED_COSTS,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_GAS_SENSOR,
    CONF_GRID_OPERATOR,
    CONF_GRID_OPERATOR_GAS,
    CONF_SHOW_TO_ALL_USERS,
    CONF_TAX_REDUCTION,
    CONF_USAGE_SENSORS,
    DOMAIN,
)
from .coordinator import (
    FusewatchConfigEntry,
    async_remember_reading,
    portal_language,
)
from .energy_dashboard import async_suggest_meters

KEY_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)

ENERGY_SENSORS = EntitySelector(
    EntitySelectorConfig(
        filter={"domain": "sensor", "device_class": "energy"}, multiple=True
    )
)
# Text, because a number field in an English browser silently turns 1,70 into 170.
EURO_PER_DAY = TextSelector(TextSelectorConfig(suffix="€"))
AMOUNT = re.compile(r"-?\d+(?:[.,]\d+)?")
AMOUNTS = (
    CONF_GRID_OPERATOR,
    CONF_FIXED_COSTS,
    CONF_TAX_REDUCTION,
    CONF_GAS_PRICE,
    CONF_GRID_OPERATOR_GAS,
)

METER_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_USAGE_SENSORS): ENERGY_SENSORS,
        vol.Optional(CONF_FEED_IN_SENSORS): ENERGY_SENSORS,
    }
)
COSTS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_GRID_OPERATOR): EURO_PER_DAY,
        vol.Optional(CONF_FIXED_COSTS): EURO_PER_DAY,
        vol.Optional(CONF_TAX_REDUCTION): EURO_PER_DAY,
        vol.Optional(CONF_GAS_SENSOR): EntitySelector(
            EntitySelectorConfig(filter={"domain": "sensor", "device_class": "gas"})
        ),
        vol.Optional(CONF_GAS_PRICE): TextSelector(TextSelectorConfig(suffix="€/m³")),
        vol.Optional(CONF_GAS_PRICE_ENTITY): EntitySelector(
            EntitySelectorConfig(domain=["sensor", "input_number", "number"])
        ),
        vol.Optional(CONF_GRID_OPERATOR_GAS): EURO_PER_DAY,
    }
)
SCREEN_SCHEMA = vol.Schema(
    {vol.Required(CONF_SHOW_TO_ALL_USERS, default=False): BooleanSelector()}
)


def _read_amounts(answer: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Return the answer with typed amounts as numbers, and which are no amount."""
    read = dict(answer)
    errors: dict[str, str] = {}
    for field in AMOUNTS:
        if field not in read:
            continue
        typed = read[field].strip()
        if not typed:
            del read[field]
        elif AMOUNT.fullmatch(typed):
            read[field] = float(typed.replace(",", "."))
        else:
            errors[field] = "invalid_amount"
    return read, errors


def _show_amounts(hass: HomeAssistant, values: Mapping[str, Any]) -> dict[str, Any]:
    """Return the values with amounts as text, in Dutch with a comma."""
    mark = "," if portal_language(hass) == "nl" else "."
    return {
        key: str(value).replace(".", mark) if key in AMOUNTS else value
        for key, value in values.items()
    }


def _as_deduction(answer: dict[str, Any]) -> dict[str, Any]:
    """Store the tax reduction as the negative amount, whichever sign was typed."""
    if CONF_TAX_REDUCTION in answer:
        answer = answer | {CONF_TAX_REDUCTION: -abs(answer[CONF_TAX_REDUCTION]) or 0.0}
    return answer


def _meter_errors(answer: dict[str, Any]) -> dict[str, str]:
    usage = answer.get(CONF_USAGE_SENSORS, [])
    feed_in = answer.get(CONF_FEED_IN_SENSORS, [])
    if feed_in and not usage:
        return {"base": "usage_required"}
    if set(usage) & set(feed_in):
        return {"base": "same_sensor"}
    return {}


def _costs_errors(answer: dict[str, Any]) -> dict[str, str]:
    if CONF_GAS_PRICE in answer and CONF_GAS_PRICE_ENTITY in answer:
        return {"base": "one_gas_price"}
    if CONF_GAS_SENSOR in answer and not (
        CONF_GAS_PRICE in answer or CONF_GAS_PRICE_ENTITY in answer
    ):
        return {"base": "gas_price_required"}
    return {}


class FusewatchConfigFlow(ConfigFlow, domain=DOMAIN):
    """Asks for a read key and looks up which agent it belongs to."""

    VERSION = 1

    def __init__(self) -> None:
        """Start without answers."""
        self._key = ""
        self._title = ""
        self._options: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: FusewatchConfigEntry,
    ) -> FusewatchOptionsFlow:
        """Return the flow that changes the meters, costs and screen."""
        return FusewatchOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add an agent."""
        return await self._async_step_key("user", user_input)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start when the portal no longer accepts the key."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new key for the same agent."""
        return await self._async_step_key("reauth_confirm", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Replace a key that still works."""
        return await self._async_step_key("reconfigure", user_input)

    async def async_step_meter(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which sensors are the electricity meter."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _meter_errors(user_input)
            if not errors:
                self._options |= {k: v for k, v in user_input.items() if v}
                return await self.async_step_costs()
        suggested = user_input or await async_suggest_meters(self.hass)
        return self.async_show_form(
            step_id="meter",
            data_schema=self.add_suggested_values_to_schema(METER_SCHEMA, suggested),
            errors=errors,
        )

    async def async_step_costs(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the gas meter and the fixed amounts."""
        errors: dict[str, str] = {}
        if user_input is not None:
            answer, errors = _read_amounts(user_input)
            errors = errors or _costs_errors(answer)
            if not errors:
                return self.async_create_entry(
                    title=self._title,
                    data={CONF_API_KEY: self._key},
                    options=self._options | _as_deduction(answer),
                )
        suggested = user_input or _show_amounts(
            self.hass, await async_suggest_meters(self.hass)
        )
        return self.async_show_form(
            step_id="costs",
            data_schema=self.add_suggested_values_to_schema(COSTS_SCHEMA, suggested),
            errors=errors,
        )

    async def _async_read(self, key: str) -> dict[str, Any]:
        session = async_get_clientsession(self.hass)
        language = portal_language(self.hass)
        try:
            return await async_read(session, key, language)
        except FusewatchRateLimitError as err:
            if self.source != SOURCE_RECONFIGURE:
                raise
            # The regular reading of this agent was just before this one.
            await sleep(min(err.retry_after, READ_LIMIT_SECONDS))
        return await async_read(session, key, language)

    async def _async_step_key(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if key := parse_key(user_input[CONF_API_KEY]):
                if self.source == SOURCE_USER:
                    self._async_abort_entries_match({CONF_API_KEY: key})
                try:
                    data = await self._async_read(key)
                except FusewatchAuthError:
                    errors["base"] = "invalid_auth"
                except FusewatchRateLimitError:
                    errors["base"] = "rate_limited"
                except FusewatchConnectionError:
                    errors["base"] = "cannot_connect"
                else:
                    agent_id = data.get("agent_id")
                    if isinstance(agent_id, str) and agent_id:
                        return await self._async_finish(key, agent_id, data)
                    errors["base"] = "no_agent_id"
            else:
                errors["base"] = "invalid_key"
        return self.async_show_form(
            step_id=step_id, data_schema=KEY_SCHEMA, errors=errors
        )

    async def _async_finish(
        self, key: str, agent_id: str, data: dict[str, Any]
    ) -> ConfigFlowResult:
        # A browser tab closed halfway leaves its flow open; that must not block this.
        await self.async_set_unique_id(agent_id, raise_on_progress=False)
        if self.source in (SOURCE_REAUTH, SOURCE_RECONFIGURE):
            self._abort_if_unique_id_mismatch(reason="wrong_agent")
            async_remember_reading(self.hass, agent_id, data)
            return self.async_update_reload_and_abort(
                self._get_reauth_entry()
                if self.source == SOURCE_REAUTH
                else self._get_reconfigure_entry(),
                data_updates={CONF_API_KEY: key},
            )
        self._abort_if_unique_id_configured()
        async_remember_reading(self.hass, agent_id, data)
        self._key = key
        self._title = data.get("name") or "Fusewatch"
        return await self.async_step_meter()


class FusewatchOptionsFlow(OptionsFlowWithReload):
    """Changes one part of the options at a time."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what to change."""
        return self.async_show_menu(
            step_id="init", menu_options=["meter", "costs", "screen"]
        )

    async def async_step_meter(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the electricity meter."""
        current = dict(self.config_entry.options)
        if CONF_USAGE_SENSORS not in current:
            current = await async_suggest_meters(self.hass)
        return self._async_step("meter", METER_SCHEMA, current, user_input)

    async def async_step_costs(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the gas meter and the fixed amounts."""
        current = dict(self.config_entry.options)
        if CONF_TAX_REDUCTION in current:
            # Stored as a negative amount, but asked for without the minus.
            current[CONF_TAX_REDUCTION] = abs(current[CONF_TAX_REDUCTION])
        return self._async_step(
            "costs", COSTS_SCHEMA, _show_amounts(self.hass, current), user_input
        )

    async def async_step_screen(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change who sees the Live screen."""
        return self._async_step(
            "screen", SCREEN_SCHEMA, self.config_entry.options, user_input
        )

    @callback
    def _async_step(
        self,
        step_id: str,
        schema: vol.Schema,
        current: Mapping[str, Any],
        user_input: dict[str, Any] | None,
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            read, errors = _read_amounts(user_input)
            errors = errors or _meter_errors(read) | _costs_errors(read)
            if not errors:
                others = {
                    key: value
                    for key, value in self.config_entry.options.items()
                    if key not in schema.schema
                }
                answer = _as_deduction({k: v for k, v in read.items() if v != []})
                return self.async_create_entry(data=others | answer)
            current = user_input
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, current),
            errors=errors,
        )
