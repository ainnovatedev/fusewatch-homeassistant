"""Reads the customer's own meters every minute and remembers the use per quarter."""

import math
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import (
    BaseUnitConverter,
    EnergyConverter,
    VolumeConverter,
)

from .const import (
    CONF_FEED_IN_SENSORS,
    CONF_FIXED_COSTS,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_GAS_SENSOR,
    CONF_GRID_OPERATOR,
    CONF_GRID_OPERATOR_GAS,
    CONF_TAX_REDUCTION,
    CONF_USAGE_SENSORS,
    DOMAIN,
)
from .coordinator import FusewatchConfigEntry, FusewatchCoordinator
from .costs import (
    ELECTRICITY,
    GAS,
    DayCost,
    Ledger,
    Silence,
    day_cost,
    day_of,
    total_cost,
)

STORAGE_VERSION = 1
SAVE_DELAY_SECONDS = 15


def cost_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return where the readings of an entry are kept."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


def read_number(
    hass: HomeAssistant,
    entity_id: str,
    converter: type[BaseUnitConverter] | None,
    unit: str,
) -> float | None:
    """Return the state of an entity in a unit, None if it is not a usable number."""
    state = hass.states.get(entity_id)
    if state is None:
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    if converter is None:
        return value
    own_unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if own_unit not in converter.VALID_UNITS:
        return None
    return converter.convert(value, own_unit, unit)


class CostTracker:
    """The costs of one customer's electricity and gas."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: FusewatchConfigEntry,
        coordinator: FusewatchCoordinator,
    ) -> None:
        """Read which meters the customer chose."""
        self._hass = hass
        self._entry = entry
        self._coordinator = coordinator
        self._options = entry.options
        self._usage: list[str] = entry.options.get(CONF_USAGE_SENSORS, [])
        self._feed_in: list[str] = entry.options.get(CONF_FEED_IN_SENSORS, [])
        self._gas: str | None = entry.options.get(CONF_GAS_SENSOR)
        self._store = cost_store(hass, entry.entry_id)
        self._ledger = Ledger()
        self._listeners: set[Callable[[], None]] = set()

    @property
    def has_electricity(self) -> bool:
        """Return whether the customer chose an electricity meter."""
        return bool(self._usage)

    @property
    def has_gas(self) -> bool:
        """Return whether the customer chose a gas meter."""
        return self._gas is not None

    async def async_start(self) -> None:
        """Continue where the previous run stopped."""
        if not (self.has_electricity or self.has_gas):
            return
        if stored := await self._store.async_load():
            self._ledger = Ledger.from_dict(stored)
        self._ledger.add_prices(self._coordinator.data.get("prices"))
        self._read_meters(dt_util.utcnow().timestamp())
        self._prune()
        for stop in (
            self._coordinator.async_add_listener(self._async_prices_changed),
            async_track_utc_time_change(self._hass, self._async_minute, second=0),
            self._hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._async_stopping),
        ):
            self._entry.async_on_unload(stop)
        self._entry.async_on_unload(self._async_save_now)

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call a listener after every change; returns how to stop that."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    def electricity(self, days_ago: int) -> DayCost | None:
        """Return the electricity cost of a day."""
        return self._day_cost(
            days_ago,
            self._usage,
            self._feed_in,
            {
                "grid_operator": CONF_GRID_OPERATOR,
                "fixed_costs": CONF_FIXED_COSTS,
                "tax_reduction": CONF_TAX_REDUCTION,
            },
        )

    def gas(self, days_ago: int) -> DayCost | None:
        """Return the gas cost of a day."""
        return self._day_cost(
            days_ago,
            [self._gas] if self._gas else [],
            [],
            {"grid_operator": CONF_GRID_OPERATOR_GAS},
            gas=True,
        )

    def total(self, days_ago: int) -> DayCost | None:
        """Return the cost of a day for all chosen meters together."""
        costs = []
        if self.has_electricity:
            costs.append(self.electricity(days_ago))
        if self.has_gas:
            costs.append(self.gas(days_ago))
        return total_cost(costs)

    def _day_cost(
        self,
        days_ago: int,
        usage: list[str],
        feed_in: list[str],
        fixed: dict[str, str],
        *,
        gas: bool = False,
    ) -> DayCost | None:
        now = dt_util.utcnow().timestamp()
        return day_cost(
            self._ledger,
            day_of(now) - timedelta(days=days_ago),
            now,
            usage,
            feed_in,
            {
                post: self._options[key]
                for post, key in fixed.items()
                if key in self._options
            },
            gas=gas,
        )

    def _read_meter(
        self,
        ts: float,
        sensor: str,
        converter: type[BaseUnitConverter],
        unit: str,
        silence: Silence,
    ) -> None:
        value = read_number(self._hass, sensor, converter, unit)
        state = self._hass.states.get(sensor)
        if value is not None and state is not None:
            self._ledger.read(sensor, ts, value, state.last_reported_timestamp, silence)

    def _read_meters(self, ts: float) -> None:
        for sensor in (*self._usage, *self._feed_in):
            self._read_meter(ts, sensor, EnergyConverter, "kWh", ELECTRICITY)
        if self._gas is None:
            return
        self._read_meter(ts, self._gas, VolumeConverter, "m³", GAS)
        fixed_price = price = self._options.get(CONF_GAS_PRICE)
        if price is None and (entity_id := self._options.get(CONF_GAS_PRICE_ENTITY)):
            price = read_number(self._hass, entity_id, None, "")
        if price is not None:
            self._ledger.note_gas_price(ts, price, whole_day=fixed_price is not None)

    def _prune(self) -> None:
        sensors = {*self._usage, *self._feed_in, *([self._gas] if self._gas else [])}
        self._ledger.prune(dt_util.utcnow().timestamp(), sensors)

    @callback
    def _async_minute(self, now: datetime) -> None:
        # The timer fires just after the minute; the reading belongs to the minute, so
        # that a quarter and a day end exactly on time.
        self._read_meters(now.replace(second=0, microsecond=0).timestamp())
        if now.minute % 15 == 0:
            self._prune()
            self._store.async_delay_save(self._ledger.as_dict, SAVE_DELAY_SECONDS)
        self._notify()

    @callback
    def _async_prices_changed(self) -> None:
        self._ledger.add_prices(self._coordinator.data.get("prices"))
        self._notify()

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def _async_stopping(self, event: Event) -> None:
        # Entries are not unloaded when Home Assistant stops; the store writes last.
        self._read_meters(dt_util.utcnow().timestamp())
        self._store.async_delay_save(self._ledger.as_dict)

    async def _async_save_now(self) -> None:
        self._read_meters(dt_util.utcnow().timestamp())
        await self._store.async_save(self._ledger.as_dict())
