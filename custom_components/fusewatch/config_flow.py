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
from homeassistant.data_entry_flow import section
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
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
    CONF_METER_KEY,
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
EURO = TextSelector(TextSelectorConfig(suffix="€"))
AMOUNT = re.compile(r"-?\d+(?:[.,]\d+)?")
# In an amount per month or year, 1.234 is more likely a thousand than a fraction.
THOUSANDS = re.compile(r"-?[1-9]\d{0,2}[.,]\d{3}")
# The portal and the cost sensors count in days, invoices often do not.
CONF_PERIOD = "period"
PERIODS_PER_YEAR = {"day": 365, "month": 12, "year": 1}
FIXED_AMOUNTS = (
    CONF_GRID_OPERATOR,
    CONF_FIXED_COSTS,
    CONF_TAX_REDUCTION,
    CONF_GRID_OPERATOR_GAS,
)
AMOUNTS = (*FIXED_AMOUNTS, CONF_GAS_PRICE)
DOCS = {
    "docs": "https://github.com/ainnovatedev/fusewatch-homeassistant/blob/main/docs"
}

METER_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_USAGE_SENSORS): ENERGY_SENSORS,
        vol.Optional(CONF_FEED_IN_SENSORS): ENERGY_SENSORS,
    }
)
SECTION_ELECTRICITY = "electricity"
SECTION_GAS = "gas"
COSTS_SECTIONS = {
    SECTION_ELECTRICITY: vol.Schema(
        {
            vol.Optional(CONF_GRID_OPERATOR): EURO,
            vol.Optional(CONF_FIXED_COSTS): EURO,
            vol.Optional(CONF_TAX_REDUCTION): EURO,
        }
    ),
    SECTION_GAS: vol.Schema(
        {
            vol.Optional(CONF_GAS_SENSOR): EntitySelector(
                EntitySelectorConfig(filter={"domain": "sensor", "device_class": "gas"})
            ),
            vol.Optional(CONF_GAS_PRICE): TextSelector(
                TextSelectorConfig(suffix="€/m³")
            ),
            vol.Optional(CONF_GAS_PRICE_ENTITY): EntitySelector(
                EntitySelectorConfig(domain=["sensor", "input_number", "number"])
            ),
            vol.Optional(CONF_GRID_OPERATOR_GAS): EURO,
        }
    ),
}
COSTS_FIELDS = {
    str(field) for schema in COSTS_SECTIONS.values() for field in schema.schema
}
METER_KEY_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_METER_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)
METER_KEY = re.compile(r"fwm_[A-Za-z0-9_-]+")
# Shown instead of the stored key, which never goes back to the browser.
STORED_KEY = "********"


def costs_schema(answer: Mapping[str, Any]) -> vol.Schema:
    """Return the costs form, with the gas section closed when it is empty."""
    return vol.Schema(
        {
            vol.Optional(CONF_PERIOD): SelectSelector(
                SelectSelectorConfig(
                    options=list(PERIODS_PER_YEAR),
                    translation_key=CONF_PERIOD,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(SECTION_ELECTRICITY): section(
                COSTS_SECTIONS[SECTION_ELECTRICITY]
            ),
            vol.Required(SECTION_GAS): section(
                COSTS_SECTIONS[SECTION_GAS], {"collapsed": not answer.get(SECTION_GAS)}
            ),
        }
    )


def _show_costs(hass: HomeAssistant, options: Mapping[str, Any]) -> dict[str, Any]:
    """Return the options as answers: amounts as text, in Dutch with a comma."""
    mark = "," if portal_language(hass) == "nl" else "."

    def show(field: str) -> Any:
        value = options[field]
        if field == CONF_TAX_REDUCTION:
            # Stored as a negative amount, but asked for without the minus.
            value = abs(value)
        if field in FIXED_AMOUNTS:
            value = round(value, 4)
        return str(value).replace(".", mark) if field in AMOUNTS else value

    shown: dict[str, Any] = {
        name: {str(field): show(field) for field in schema.schema if field in options}
        for name, schema in COSTS_SECTIONS.items()
    }
    if any(field in options for field in FIXED_AMOUNTS):
        shown[CONF_PERIOD] = "day"
    return shown


def _read_costs(
    hass: HomeAssistant, answer: dict[str, Any], stored: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, str], str]:
    """Return the answer as options per day, the errors, and text that is no amount.

    An amount that was left as it was shown keeps its stored value.
    """
    period = answer.get(CONF_PERIOD)
    shown = _show_costs(hass, stored)
    read: dict[str, Any] = {}
    errors: dict[str, str] = {}
    wrong: list[str] = []
    for name in COSTS_SECTIONS:
        for field, value in answer[name].items():
            if field not in AMOUNTS:
                read[field] = value
                continue
            typed = value.strip()
            if not typed:
                continue
            fixed = field in FIXED_AMOUNTS
            if typed == shown[name].get(field):
                read[field] = stored[field]
            elif not AMOUNT.fullmatch(typed) or (
                fixed and period in ("month", "year") and THOUSANDS.fullmatch(typed)
            ):
                errors[name] = "invalid_amount"
                wrong.append(typed)
            elif fixed and not period:
                errors[CONF_PERIOD] = "period_required"
            else:
                amount = float(typed.replace(",", "."))
                if fixed and period != "day":
                    amount = amount * PERIODS_PER_YEAR[period] / 365
                read[field] = amount
    if CONF_TAX_REDUCTION in read:
        # A deduction, whichever sign was typed.
        read[CONF_TAX_REDUCTION] = -abs(read[CONF_TAX_REDUCTION]) or 0.0
    return read, errors or _gas_errors(read), ", ".join(wrong)


def _meter_errors(answer: dict[str, Any]) -> dict[str, str]:
    usage = answer.get(CONF_USAGE_SENSORS, [])
    feed_in = answer.get(CONF_FEED_IN_SENSORS, [])
    if feed_in and not usage:
        return {"base": "usage_required"}
    if set(usage) & set(feed_in):
        return {"base": "same_sensor"}
    return {}


def _gas_errors(costs: dict[str, Any]) -> dict[str, str]:
    if CONF_GAS_PRICE in costs and CONF_GAS_PRICE_ENTITY in costs:
        return {SECTION_GAS: "one_gas_price"}
    if CONF_GAS_SENSOR in costs and not (
        CONF_GAS_PRICE in costs or CONF_GAS_PRICE_ENTITY in costs
    ):
        return {SECTION_GAS: "gas_price_required"}
    return {}


def _meter_key_errors(key: str) -> dict[str, str]:
    if not key or METER_KEY.fullmatch(key):
        return {}
    if key.startswith("fwl_"):
        return {CONF_METER_KEY: "read_key"}
    return {CONF_METER_KEY: "invalid_meter_key"}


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
        """Return the flow that changes the meters and costs."""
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
                return await self.async_step_more()
        suggested = user_input or await async_suggest_meters(self.hass)
        return self.async_show_form(
            step_id="meter",
            data_schema=self.add_suggested_values_to_schema(METER_SCHEMA, suggested),
            errors=errors,
            description_placeholders=DOCS,
        )

    async def async_step_more(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether to add the costs now; most customers are done here."""
        return self.async_show_menu(step_id="more", menu_options=["finish", "costs"])

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add the agent with the answers so far."""
        return self.async_create_entry(
            title=self._title, data={CONF_API_KEY: self._key}, options=self._options
        )

    async def async_step_costs(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the gas meter and the fixed amounts."""
        errors: dict[str, str] = {}
        typed = ""
        if user_input is not None:
            costs, errors, typed = _read_costs(self.hass, user_input, {})
            if not errors:
                self._options |= costs
                return await self.async_step_finish()
        shown = user_input or _show_costs(
            self.hass, await async_suggest_meters(self.hass)
        )
        return self.async_show_form(
            step_id="costs",
            data_schema=self.add_suggested_values_to_schema(costs_schema(shown), shown),
            errors=errors,
            description_placeholders=DOCS | {"typed": typed},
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
            step_id=step_id,
            data_schema=KEY_SCHEMA,
            errors=errors,
            description_placeholders=DOCS,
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
            step_id="init", menu_options=["meter", "costs", "meter_key"]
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
        stored = self.config_entry.options
        errors: dict[str, str] = {}
        typed = ""
        if user_input is not None:
            costs, errors, typed = _read_costs(self.hass, user_input, stored)
            if not errors:
                others = {k: v for k, v in stored.items() if k not in COSTS_FIELDS}
                return self.async_create_entry(data=others | costs)
        shown = user_input or _show_costs(self.hass, stored)
        return self.async_show_form(
            step_id="costs",
            data_schema=self.add_suggested_values_to_schema(costs_schema(shown), shown),
            errors=errors,
            description_placeholders=DOCS | {"typed": typed},
        )

    async def async_step_meter_key(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the key that sends the meter reading to the portal."""
        options = dict(self.config_entry.options)
        stored = options.pop(CONF_METER_KEY, "")
        errors: dict[str, str] = {}
        if user_input is not None:
            typed = user_input.get(CONF_METER_KEY, "").strip()
            key = stored if typed == STORED_KEY else typed.removeprefix(STORED_KEY)
            errors = _meter_key_errors(key)
            if not errors:
                return self.async_create_entry(
                    data=options | ({CONF_METER_KEY: key} if key else {})
                )
        dashboard = await async_suggest_meters(self.hass)
        missing_meters = any(
            len(dashboard.get(direction, [])) > len(options.get(direction, []))
            for direction in (CONF_USAGE_SENSORS, CONF_FEED_IN_SENSORS)
        )
        return self.async_show_form(
            step_id="meter_key_missing_meters" if missing_meters else "meter_key",
            data_schema=self.add_suggested_values_to_schema(
                METER_KEY_SCHEMA, {CONF_METER_KEY: STORED_KEY} if stored else {}
            ),
            errors=errors,
            description_placeholders=DOCS,
        )

    # The same question, with a warning in its text.
    async_step_meter_key_missing_meters = async_step_meter_key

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
            errors = _meter_errors(user_input)
            if not errors:
                others = {
                    key: value
                    for key, value in self.config_entry.options.items()
                    if key not in schema.schema
                }
                answer = {k: v for k, v in user_input.items() if v != []}
                return self.async_create_entry(data=others | answer)
            current = user_input
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, current),
            errors=errors,
            description_placeholders=DOCS,
        )
