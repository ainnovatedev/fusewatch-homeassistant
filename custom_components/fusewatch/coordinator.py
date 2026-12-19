"""Polls one agent for all its entities."""

import logging
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .api import (
    READ_LIMIT_SECONDS,
    FusewatchAuthError,
    FusewatchConnectionError,
    FusewatchRateLimitError,
    async_read,
)
from .const import DOMAIN
from .costs import day_of

if TYPE_CHECKING:
    from .cost_tracker import CostTracker

_LOGGER = logging.getLogger(__name__)

# Last reading per agent id, with the monotonic time it was received. Setup right
# after the config flow, and a reload, fall within the portal's limit and use this
# instead of a request.
_READINGS: HassKey[dict[str, tuple[float, dict[str, Any]]]] = HassKey(DOMAIN)

# The portal calculates live once per five minutes. The margin keeps the fifth poll,
# which may come a fraction early, from waiting another minute.
LIVE_INTERVAL_SECONDS = 5 * 60 - 5
LIVE_MAX_AGE_SECONDS = 15 * 60
# An old answer must not keep saying that the main fuse is protected.
FUSE_MAX_AGE_SECONDS = 5 * 60


@dataclass
class Live:
    """The last answer about what the Live page shows; it survives a reload."""

    asked: float | None = None
    failed: bool = False
    received_ts: int = 0
    data: dict[str, Any] | None = None
    fuse_failed: bool = False
    fuse_received_ts: int = 0
    fuse: dict[str, Any] | None = None


_LIVE: HassKey[dict[str, Live]] = HassKey(f"{DOMAIN}_live")

type FusewatchConfigEntry = ConfigEntry[FusewatchCoordinator]


@callback
def async_remember_reading(
    hass: HomeAssistant, agent_id: str, data: dict[str, Any]
) -> None:
    """Keep a reading for as long as the portal would refuse a new request."""
    hass.data.setdefault(_READINGS, {})[agent_id] = (time.monotonic(), data)


@callback
def async_forget_live(hass: HomeAssistant, agent_id: str | None) -> None:
    """Drop what is kept of a removed agent."""
    hass.data.get(_LIVE, {}).pop(agent_id, None)


def _last_measured(live: dict[str, Any]) -> float | None:
    history = live.get("history")
    last = history[-1] if isinstance(history, list) and history else None
    ts = last.get("start_ts") if isinstance(last, dict) else None
    return ts if isinstance(ts, int | float) else None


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
        self._live = hass.data.setdefault(_LIVE, {}).setdefault(entry.unique_id, Live())

    @property
    def has_live(self) -> bool:
        """Return whether the last answer about live had contents."""
        return self._live.data is not None

    @property
    def fuse(self) -> dict[str, Any] | None:
        """Return the current per phase and the main fuse, unless it is too old."""
        age = dt_util.utcnow().timestamp() - self._live.fuse_received_ts
        return self._live.fuse if age <= FUSE_MAX_AGE_SECONDS else None

    @property
    def live_today(self) -> tuple[int, dict[str, Any]] | None:
        """Return when live was received and its contents, unless of a past day."""
        received_ts, live = self._live.received_ts, self._live.data
        if live is None:
            return None
        today = day_of(dt_util.utcnow().timestamp())
        # Just after midnight the portal may still answer with yesterday's contents.
        measured = _last_measured(live)
        if day_of(received_ts) != today or (
            measured is not None and day_of(measured) != today
        ):
            return None
        return received_ts, live

    @property
    def live_recent(self) -> dict[str, Any]:
        """Return live for the values of this moment, empty when it is too old."""
        age = dt_util.utcnow().timestamp() - self._live.received_ts
        return (self._live.data or {}) if age <= LIVE_MAX_AGE_SECONDS else {}

    async def _async_update_data(self) -> dict[str, Any]:
        agent_id = self.config_entry.unique_id
        received, data = self.hass.data.get(_READINGS, {}).get(agent_id, (None, {}))
        if received is not None and time.monotonic() - received < READ_LIMIT_SECONDS:
            return data
        asked = time.monotonic()
        # After a failure one poll goes without live, so that the readings keep coming
        # when the portal fails on live alone.
        ask_live = not self._live.failed and (
            self._live.asked is None
            or asked - self._live.asked >= LIVE_INTERVAL_SECONDS
        )
        self._live.failed = False
        # The same for fuse, which is otherwise asked every minute.
        ask_fuse = not self._live.fuse_failed
        self._live.fuse_failed = False
        try:
            data = await async_read(
                async_get_clientsession(self.hass),
                self.config_entry.data[CONF_API_KEY],
                portal_language(self.hass),
                live=ask_live,
                fuse=ask_fuse,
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
            self._live.failed = ask_live
            self._live.fuse_failed = ask_fuse
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from None
        # Apart from the reading: too large for entities and not for diagnostics.
        live = data.pop("live", None)
        if ask_live:
            self._live.asked = asked
            self._live.received_ts = int(dt_util.utcnow().timestamp())
            self._live.data = live if isinstance(live, dict) else None
        fuse = data.pop("fuse", None)
        if ask_fuse:
            self._live.fuse_received_ts = int(dt_util.utcnow().timestamp())
            self._live.fuse = fuse if isinstance(fuse, dict) else None
        async_remember_reading(self.hass, agent_id, data)
        return data
