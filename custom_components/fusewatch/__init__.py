"""The Fusewatch integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import (
    FusewatchConfigEntry,
    FusewatchCoordinator,
    async_forget_live,
)
from .cost_tracker import CostTracker, cost_store
from .meter_readings import async_forget_meter_readings, async_start_meter_readings
from .panel import async_hide_panel_without_agents, async_setup_panel, async_show_panel

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up what all agents share."""
    await async_setup_panel(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: FusewatchConfigEntry) -> bool:
    """Set up one agent."""
    await async_show_panel(hass)
    # Before the first reading: a midnight must not depend on that one.
    await async_start_meter_readings(hass, entry)
    coordinator = FusewatchCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    coordinator.costs = CostTracker(hass, entry, coordinator)
    await coordinator.costs.async_start()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FusewatchConfigEntry) -> bool:
    """Unload one agent."""
    async_hide_panel_without_agents(hass)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: FusewatchConfigEntry) -> None:
    """Forget the readings of a removed agent, and the panel after the last."""
    await cost_store(hass, entry.entry_id).async_remove()
    await async_forget_meter_readings(hass, entry.entry_id)
    async_forget_live(hass, entry.unique_id)
    async_hide_panel_without_agents(hass)
