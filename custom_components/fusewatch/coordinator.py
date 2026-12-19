"""Polls one agent for all its entities."""

import logging
import time
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.hass_dict import HassKey

from .api import (
    READ_LIMIT_SECONDS,
    FusewatchAuthError,
    FusewatchConnectionError,
    FusewatchRateLimitError,
    async_read,
)
from .const import DOMAIN

if TYPE_CHECKING:
    from .cost_tracker import CostTracker

_LOGGER = logging.getLogger(__name__)

# Last reading per agent id, with the monotonic time it was received. Setup right
# after the config flow, and a reload, fall within the portal's limit and use this
# instead of a request.
_READINGS: HassKey[dict[str, tuple[float, dict[str, Any]]]] = HassKey(DOMAIN)

type FusewatchConfigEntry = ConfigEntry[FusewatchCoordinator]


@callback
def async_remember_reading(
    hass: HomeAssistant, agent_id: str, data: dict[str, Any]
) -> None:
    """Keep a reading for as long as the portal would refuse a new request."""
    hass.data.setdefault(_READINGS, {})[agent_id] = (time.monotonic(), data)


def portal_language(hass: HomeAssistant) -> str:
    """Return the portal language closest to that of Home Assistant."""
    return "nl" if hass.config.language.startswith("nl") else "en"


class FusewatchCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Reads one agent every minute."""

    config_entry: FusewatchConfigEntry
    costs: CostTracker

    def __init__(self, hass: HomeAssistant, entry: FusewatchConfigEntry) -> None:
        """Set up polling for this entry."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=60),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        agent_id = self.config_entry.unique_id
        received, data = self.hass.data.get(_READINGS, {}).get(agent_id, (None, {}))
        if received is not None and time.monotonic() - received < READ_LIMIT_SECONDS:
            return data
        try:
            data = await async_read(
                async_get_clientsession(self.hass),
                self.config_entry.data[CONF_API_KEY],
                portal_language(self.hass),
            )
        except FusewatchAuthError:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from None
        except FusewatchRateLimitError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="rate_limited",
                retry_after=err.retry_after,
            ) from None
        except FusewatchConnectionError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from None
        async_remember_reading(self.hass, agent_id, data)
        return data
