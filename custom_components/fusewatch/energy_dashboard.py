"""Suggests meters from the energy dashboard of Home Assistant."""

from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant
from homeassistant.util.unit_conversion import VolumeConverter

from .const import (
    CONF_FEED_IN_SENSORS,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_GAS_SENSOR,
    CONF_USAGE_SENSORS,
)


def _is_sensor(statistic_id: str | None) -> bool:
    # The dashboard also accepts statistics without an entity, such as tibber:energy.
    return statistic_id is not None and statistic_id.startswith("sensor.")


def _counts_volume(hass: HomeAssistant, entity_id: str) -> bool:
    # The dashboard also accepts gas in kWh, which has no price per m³.
    state = hass.states.get(entity_id)
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
    return unit is None or unit in VolumeConverter.VALID_UNITS


async def async_suggest_meters(hass: HomeAssistant) -> dict[str, Any]:
    """Return the chosen grid and gas meters as options, empty when there are none."""
    if "energy" not in hass.config.components:
        return {}
    from homeassistant.components.energy.data import async_get_manager

    preferences = (await async_get_manager(hass)).data
    sources = preferences["energy_sources"] if preferences else []
    suggestions: dict[str, Any] = {}
    for option, field in (
        (CONF_USAGE_SENSORS, "stat_energy_from"),
        (CONF_FEED_IN_SENSORS, "stat_energy_to"),
    ):
        sensors = [
            source[field]
            for source in sources
            if source["type"] == "grid" and _is_sensor(source.get(field))
        ]
        if sensors:
            suggestions[option] = list(dict.fromkeys(sensors))
    for source in sources:
        if (
            source["type"] == "gas"
            and _is_sensor(source["stat_energy_from"])
            and _counts_volume(hass, source["stat_energy_from"])
        ):
            suggestions[CONF_GAS_SENSOR] = source["stat_energy_from"]
            if (price := source.get("number_energy_price")) is not None:
                suggestions[CONF_GAS_PRICE] = price
            elif entity_id := source.get("entity_energy_price"):
                suggestions[CONF_GAS_PRICE_ENTITY] = entity_id
            break
    return suggestions
