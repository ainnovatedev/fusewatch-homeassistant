"""Records the electricity meter at midnight and sends that to the portal later.

The portal corrects the day between two of these readings, so a missing reading is
better than a wrong one: nothing is recorded afterwards or estimated.
"""

import asyncio
import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import date, datetime, timedelta
from http import HTTPStatus
from typing import Any

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
)
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import (
    async_track_point_in_utc_time,
    async_track_utc_time_change,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey
from homeassistant.util.unit_conversion import EnergyConverter

from .api import FusewatchConnectionError, async_send_meter_reading
from .const import CONF_FEED_IN_SENSORS, CONF_METER_KEY, CONF_USAGE_SENSORS, DOMAIN
from .coordinator import FusewatchConfigEntry
from .cost_tracker import read_number
from .costs import AMSTERDAM, day_bounds, day_of

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
# The portal refuses a reading taken further from midnight.
MIDNIGHT_SECONDS = 60
# Integrations that poll a meter once a minute may miss one round.
ALIVE_SECONDS = 150
# Spreads all agents over four hours, from 00:15.
SEND_FROM_SECONDS = 15 * 60
SEND_SPREAD_SECONDS = 4 * 3600
FIRST_RETRY_SECONDS = 5 * 60
LAST_RETRY_SECONDS = 6 * 3600
# The portal accepts no more counters per direction.
MAX_COUNTERS = 2
EXPIRES_AFTER = timedelta(days=7)
# What the portal answers to a reading it will never take. Any other refusal may come
# from something in front of the portal.
REFUSED_FOR_GOOD = (
    HTTPStatus.BAD_REQUEST,
    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
    HTTPStatus.UNPROCESSABLE_ENTITY,
)


def meter_readings_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return where the unsent readings of an entry are kept."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.meter_readings")


async def async_start_meter_readings(
    hass: HomeAssistant, entry: FusewatchConfigEntry
) -> None:
    """Record and send for this entry, also while its setup keeps failing.

    Home Assistant cleans up what belongs to an entry after every failed setup. This
    goes on until the entry is unloaded, so a next attempt finds it running.
    """
    running = hass.data.setdefault(_RUNNING, {})
    if previous := running.get(entry.entry_id):
        if previous.is_current:
            return
        await previous.async_finish()
    readings = MeterReadings(hass, entry)
    await readings.async_start()
    running[entry.entry_id] = readings


async def async_forget_meter_readings(hass: HomeAssistant, entry_id: str) -> None:
    """Stop for a removed entry and drop its unsent readings."""
    if readings := hass.data.get(_RUNNING, {}).pop(entry_id, None):
        await readings.async_finish()
    await meter_readings_store(hass, entry_id).async_remove()


def _send_offset(agent_id: str) -> int:
    digest = hashlib.sha256(agent_id.encode()).digest()
    return SEND_FROM_SECONDS + int.from_bytes(digest[:4]) % SEND_SPREAD_SECONDS


class MeterReadings:
    """The readings at midnight of one customer's electricity meter."""

    def __init__(self, hass: HomeAssistant, entry: FusewatchConfigEntry) -> None:
        """Read which counters the customer chose and the key to send them with."""
        self._hass = hass
        self._entry = entry
        self._options = entry.options
        self._key: str = entry.options.get(CONF_METER_KEY, "")
        self._usage: list[str] = entry.options.get(CONF_USAGE_SENSORS, [])
        self._feed_in: list[str] = entry.options.get(CONF_FEED_IN_SENSORS, [])
        self._store = meter_readings_store(hass, entry.entry_id)
        self._send_offset = _send_offset(entry.unique_id or entry.entry_id)
        self._meter_ref = secrets.token_urlsafe(16)
        self._queue: list[dict[str, Any]] = []
        self._retry_seconds = FIRST_RETRY_SECONDS
        self._retry_at = 0.0
        self._key_refused = False
        self._feature_off = False
        self._issue_id = f"meter_key_refused_{entry.entry_id}"
        self._cancel_timer: Callable[[], None] | None = None
        self._ha_started_at: float | None = None
        self._stopped = False
        self._listeners: list[Callable[[], None]] = []
        self._sending: asyncio.Task[None] | None = None
        self._tasks: set[asyncio.Task[None]] = set()

    @property
    def is_current(self) -> bool:
        """Return whether this still runs, with the options the entry has now."""
        return not self._stopped and self._options == self._entry.options

    async def async_start(self) -> None:
        """Continue where the previous run stopped, if there is a key and a meter."""
        if not (self._key and self._usage):
            ir.async_delete_issue(self._hass, DOMAIN, self._issue_id)
            return
        if stored := await self._store.async_load():
            self._queue = stored["queue"]
            if stored["sensors"] == [self._usage, self._feed_in]:
                self._meter_ref = stored["meter_ref"]
        # Several attempts within the minute: after a restart the integration of the
        # meter may need some seconds before its sensors are back.
        self._listeners = [
            async_track_utc_time_change(
                self._hass, self._async_record, minute=0, second="/10"
            ),
            async_dispatcher_connect(
                self._hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._async_entry_changed
            ),
        ]
        if self._hass.state is CoreState.running:
            self._ha_started_at = 0.0
        else:
            self._listeners.append(async_at_started(self._hass, self._async_ha_started))
        self._async_record()
        self._schedule()

    @callback
    def _async_ha_started(self, _hass: HomeAssistant) -> None:
        self._ha_started_at = dt_util.utcnow().timestamp()

    @callback
    def _async_entry_changed(
        self, _change: ConfigEntryChange, entry: ConfigEntry
    ) -> None:
        # An entry whose setup failed is unloaded without calling this integration.
        if entry.entry_id == self._entry.entry_id and (
            entry.state is ConfigEntryState.NOT_LOADED or entry.disabled_by
        ):
            self._stop()

    @callback
    def _stop(self) -> None:
        self._stopped = True
        while self._listeners:
            self._listeners.pop()()
        self._stop_timer()
        if self._sending:
            self._sending.cancel()

    async def async_finish(self) -> None:
        """Stop, and wait until the queue is stored."""
        self._stop()
        if self._tasks:
            await asyncio.wait(self._tasks)

    @callback
    def _async_record(self, _now: datetime | None = None) -> None:
        now = dt_util.utcnow().timestamp()
        day = day_of(now)
        if (
            now - day_bounds(day)[0] >= MIDNIGHT_SECONDS
            or any(reading["dag"] == day.isoformat() for reading in self._queue)
            or not self._is_alive(now)
        ):
            return
        usage = self._watt_hours(self._usage)
        feed_in = self._watt_hours(self._feed_in)
        if usage is None or feed_in is None:
            return
        self._queue.append(
            {
                "dag": day.isoformat(),
                "gemeten_op": int(now),
                "meter_ref": self._meter_ref,
                "import_wh": usage,
                "export_wh": feed_in,
            }
        )
        # With older readings a timer or a send in progress already continues the queue.
        if len(self._queue) == 1:
            self._schedule()
        self._save()

    def _watt_hours(self, sensors: list[str]) -> list[int] | None:
        values = [
            read_number(self._hass, sensor, EnergyConverter, "Wh") for sensor in sensors
        ]
        if None in values:
            return None
        counters = [round(value) for value in values if value is not None]
        return counters if len(counters) <= MAX_COUNTERS else [sum(counters)]

    def _is_alive(self, now: float) -> bool:
        """Return whether every meter reported recently.

        A counter that stands still is not reported again, so any sensor of the same
        device counts. Chosen sensors without a device count for each other.

        During startup integrations restore old states, which then look just reported.
        Shortly after it, every chosen counter has to report again itself.
        """
        if self._ha_started_at is None:
            return False
        if now - self._ha_started_at <= ALIVE_SECONDS and not all(
            self._reported_after_startup(sensor, self._ha_started_at)
            for sensor in (*self._usage, *self._feed_in)
        ):
            return False
        registry = er.async_get(self._hass)
        siblings: dict[str | None, set[str]] = {}
        for sensor in (*self._usage, *self._feed_in):
            entity = registry.async_get(sensor)
            device_id = entity.device_id if entity else None
            siblings.setdefault(device_id, set()).add(sensor)
        for device_id, sensors in siblings.items():
            if device_id is not None:
                sensors.update(
                    entity.entity_id
                    for entity in er.async_entries_for_device(registry, device_id)
                    if entity.domain == "sensor"
                )
        return all(
            any(self._reported_recently(sensor, now) for sensor in sensors)
            for sensors in siblings.values()
        )

    def _reported_after_startup(self, sensor: str, started_at: float) -> bool:
        state = self._hass.states.get(sensor)
        return state is not None and state.last_reported_timestamp > started_at

    def _reported_recently(self, sensor: str, now: float) -> bool:
        state = self._hass.states.get(sensor)
        return (
            state is not None
            and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
            and now - state.last_reported_timestamp <= ALIVE_SECONDS
        )

    def _send_at(self, day: date) -> float:
        midnight = datetime(day.year, day.month, day.day, tzinfo=AMSTERDAM)
        return (midnight + timedelta(seconds=self._send_offset)).timestamp()

    @callback
    def _stop_timer(self) -> None:
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def _schedule(self) -> None:
        self._stop_timer()
        if self._key_refused or not self._queue:
            return
        first_day = date.fromisoformat(self._queue[0]["dag"])
        self._cancel_timer = async_track_point_in_utc_time(
            self._hass,
            self._async_send_due,
            dt_util.utc_from_timestamp(max(self._send_at(first_day), self._retry_at)),
        )

    @callback
    def _async_send_due(self, _now: datetime) -> None:
        self._cancel_timer = None
        self._sending = self._hass.async_create_background_task(
            self._async_send(), "fusewatch meter readings"
        )
        self._keep(self._sending)

    @callback
    def _keep(self, task: asyncio.Task[None]) -> None:
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _async_send(self) -> None:
        while self._queue:
            now = dt_util.utcnow().timestamp()
            reading = self._queue[0]
            day = date.fromisoformat(reading["dag"])
            if day_of(now) - day > EXPIRES_AFTER:
                _LOGGER.warning("The meter reading of %s was never sent", day)
            elif self._send_at(day) > now:
                break
            elif not await self._async_is_settled(reading):
                break
            self._retry_seconds = FIRST_RETRY_SECONDS
            self._queue.remove(reading)
            # Stopping ends the sending, but never halfway through a save.
            await asyncio.shield(self._save())
        self._schedule()

    async def _async_is_settled(self, reading: dict[str, Any]) -> bool:
        """Send a reading; return whether the portal is done with it."""
        try:
            status = await async_send_meter_reading(
                async_get_clientsession(self._hass), self._key, reading
            )
        except FusewatchConnectionError as err:
            return self._try_later(str(err))
        if status == HTTPStatus.NO_CONTENT:
            ir.async_delete_issue(self._hass, DOMAIN, self._issue_id)
            self._feature_off = False
            return True
        if status == HTTPStatus.UNAUTHORIZED:
            self._key_refused = True
            ir.async_create_issue(
                self._hass,
                DOMAIN,
                self._issue_id,
                config_entry_id=self._entry.entry_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="meter_key_refused",
                translation_placeholders={"name": self._entry.title},
            )
            return False
        if status == HTTPStatus.NOT_FOUND:
            if not self._feature_off:
                _LOGGER.info(
                    "The portal does not take meter readings now (HTTP 404); "
                    "trying again every night"
                )
            self._feature_off = True
            tomorrow = day_of(dt_util.utcnow().timestamp()) + timedelta(days=1)
            self._retry_at = self._send_at(tomorrow)
            return False
        if status == HTTPStatus.CONFLICT:
            _LOGGER.warning(
                "The portal already has another meter reading of %s", reading["dag"]
            )
            return True
        if status in REFUSED_FOR_GOOD:
            _LOGGER.warning(
                "The portal refused the meter reading of %s (HTTP %s)",
                reading["dag"],
                status,
            )
            return True
        return self._try_later(f"HTTP {status}")

    def _try_later(self, reason: str) -> bool:
        _LOGGER.debug(
            "Meter reading not sent (%s); again in %s s", reason, self._retry_seconds
        )
        self._retry_at = dt_util.utcnow().timestamp() + self._retry_seconds
        self._retry_seconds = min(self._retry_seconds * 2, LAST_RETRY_SECONDS)
        return False

    @callback
    def _save(self) -> asyncio.Task[None]:
        task = self._hass.async_create_task(
            self._store.async_save(
                {
                    "sensors": [self._usage, self._feed_in],
                    "meter_ref": self._meter_ref,
                    "queue": list(self._queue),
                }
            ),
            "fusewatch save meter readings",
        )
        self._keep(task)
        return task


_RUNNING: HassKey[dict[str, MeterReadings]] = HassKey(f"{DOMAIN}_meter_readings")
