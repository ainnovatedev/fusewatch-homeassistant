"""Diagnostics that are safe to share."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from .const import CONF_METER_KEY
from .coordinator import FusewatchConfigEntry

TO_REDACT = {CONF_API_KEY, CONF_METER_KEY, "agent_id", "name", "title", "unique_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FusewatchConfigEntry
) -> dict[str, Any]:
    """Return the entry and its last reading without key, agent id and name."""
    # Without runtime_data the entry is not loaded: no reading, but still a report.
    coordinator = getattr(entry, "runtime_data", None)
    return async_redact_data(
        {
            "entry": entry.as_dict() | {"state": entry.state.value},
            "last_update_success": coordinator and coordinator.last_update_success,
            "reading": coordinator.data if coordinator else None,
            "has_live": bool(coordinator and coordinator.has_live),
        },
        TO_REDACT,
    )
