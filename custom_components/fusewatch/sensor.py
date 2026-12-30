"""Measurements, totals, best moments and the price of an agent."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from functools import partial
from typing import Any, NamedTuple

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    MAX_LENGTH_STATE_STATE,
    PERCENTAGE,
    Platform,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.util import dt as dt_util

from .coordinator import FusewatchConfigEntry
from .cost_tracker import CostTracker
from .costs import DayCost, day_bounds, day_of
from .entity import FusewatchEntity, section

PARALLEL_UPDATES = 0
QUARTER_SECONDS = 900
NO_MODE = "none"
MODES = ["normal", "hold", "charge", "sell", NO_MODE]


def _number(value: Any) -> float | None:
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return value if is_number else None


def _text(value: Any) -> str | None:
    return value[:MAX_LENGTH_STATE_STATE] if isinstance(value, str) else None


def _time(value: Any) -> datetime | None:
    parsed = dt_util.parse_datetime(value) if isinstance(value, str) else None
    return parsed if parsed and parsed.tzinfo else None


def _mode(data: dict[str, Any]) -> str | None:
    # An explicit null means Fusewatch does not control the battery now.
    if "mode" in data and data["mode"] is None:
        return NO_MODE
    mode = data.get("mode")
    return mode if mode in MODES else None


def _prices(data: dict[str, Any]) -> list[dict[str, Any]]:
    prices = data.get("prices")
    if not isinstance(prices, list):
        return []
    return [price for price in prices if isinstance(price, dict)]


class Cheapest(NamedTuple):
    """The cheapest hours that are still to come today."""

    start: datetime
    end: datetime
    price: float


def _shown_cents(price: float) -> Decimal:
    return Decimal(price * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)


def _cheapest(prices: list[dict[str, Any]]) -> Cheapest | None:
    """Return what the page calls cheapest from now on: _extremes in the panel."""
    now = dt_util.now()
    known = {
        price["start_ts"]: price["buy_eur_kwh"]
        for price in prices
        if _number(price.get("start_ts")) is not None
        and _number(price.get("buy_eur_kwh")) is not None
    }
    ahead = {
        ts: known[ts]
        for ts in sorted(known)
        if ts + QUARTER_SECONDS > now.timestamp()
        and dt_util.as_local(dt_util.utc_from_timestamp(ts)).date() == now.date()
    }
    if not ahead:
        return None
    low, high = min(ahead.values()), max(ahead.values())
    if _shown_cents(low) == _shown_cents(high):
        return None
    # Quarters that hardly differ from the lowest price belong to it.
    near = (high - low) / 10
    start = next(ts for ts, price in ahead.items() if price == low)
    end = start + QUARTER_SECONDS
    while ahead.get(start - QUARTER_SECONDS, high) - low <= near:
        start -= QUARTER_SECONDS
    while ahead.get(end, high) - low <= near:
        end += QUARTER_SECONDS
    return Cheapest(
        dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(end), low
    )


@dataclass(frozen=True, kw_only=True)
class FusewatchSensorDescription(SensorEntityDescription):
    """A value and where to find it."""

    value_fn: Callable[[dict[str, Any]], str | float | datetime | None]


def _power(key: str, field: str) -> FusewatchSensorDescription:
    return FusewatchSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda data: _number(data.get(field)),
    )


def _moment_text(key: str, part: str) -> FusewatchSensorDescription:
    return FusewatchSensorDescription(
        key=key,
        translation_key=key,
        value_fn=lambda data: _text(section(data, part).get("text")),
    )


def _moment_time(key: str, part: str, field: str) -> FusewatchSensorDescription:
    return FusewatchSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: _time(section(data, part).get(field)),
    )


def _moment_minutes(key: str, part: str) -> FusewatchSensorDescription:
    return FusewatchSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=lambda data: _number(section(data, part).get("starts_in_minutes")),
    )


SENSORS = (
    FusewatchSensorDescription(
        key="battery_soc",
        translation_key="battery_soc",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda data: _number(data.get("battery_soc")),
    ),
    _power("grid_power", "grid_w"),
    _power("house_power", "house_w"),
    _power("solar_power", "solar_w"),
    _power("battery_power", "battery_w"),
    FusewatchSensorDescription(
        key="updated",
        translation_key="updated",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: _time(data.get("updated")),
    ),
    _moment_text("best_moment_text", "best_moment"),
    _moment_time("best_moment_start", "best_moment", "start"),
    _moment_time("best_moment_end", "best_moment", "end"),
    _moment_minutes("minutes_until_best_moment", "best_moment"),
    _moment_text("car_charging_text", "car_charging"),
    _moment_time("car_charging_start", "car_charging", "start"),
    _moment_minutes("minutes_until_car_charging", "car_charging"),
    FusewatchSensorDescription(
        key="car_charging_energy",
        translation_key="car_charging_energy",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        value_fn=lambda data: _number(section(data, "car_charging").get("energy_kwh")),
    ),
)

LIVE_SENSORS = (
    FusewatchSensorDescription(
        key="battery_temperature",
        translation_key="battery_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda live: _number(live.get("battery_temp_c")),
    ),
    FusewatchSensorDescription(
        key="battery_energy",
        translation_key="battery_energy",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        value_fn=lambda live: _number(live.get("battery_kwh")),
    ),
)


@dataclass(frozen=True, kw_only=True)
class FusewatchTotalDescription(FusewatchSensorDescription):
    """A total and the first day that counts in it."""

    state_class: SensorStateClass = SensorStateClass.TOTAL
    since: Callable[[date], date] = lambda today: today


def _energy_today(key: str) -> FusewatchTotalDescription:
    return FusewatchTotalDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
        value_fn=lambda live: _number(live.get(f"{key}_kwh")),
    )


def _battery_gain(
    period: str, since: Callable[[date], date]
) -> FusewatchTotalDescription:
    key = f"battery_gain_{period}"
    return FusewatchTotalDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement="EUR",
        suggested_display_precision=2,
        value_fn=lambda live: _number(live.get(f"{key}_eur")),
        since=since,
    )


TOTAL_SENSORS = (
    _energy_today("solar_today"),
    _energy_today("house_today"),
    _energy_today("grid_import_today"),
    _energy_today("grid_export_today"),
    _energy_today("battery_charge_today"),
    _energy_today("battery_discharge_today"),
    _battery_gain("today", lambda today: today),
    _battery_gain("month", lambda today: today.replace(day=1)),
    _battery_gain("year", lambda today: today.replace(month=1, day=1)),
)
MODE = FusewatchSensorDescription(
    key="mode",
    translation_key="mode",
    device_class=SensorDeviceClass.ENUM,
    options=MODES,
    value_fn=_mode,
)
PRICE_NOW = SensorEntityDescription(
    key="price_now",
    translation_key="price_now",
    state_class=SensorStateClass.MEASUREMENT,
    native_unit_of_measurement="EUR/kWh",
    suggested_display_precision=3,
)


@dataclass(frozen=True, kw_only=True)
class FusewatchCheapestDescription(SensorEntityDescription):
    """One fact about the cheapest hours."""

    value_fn: Callable[[Cheapest], datetime | float]


CHEAPEST_SENSORS = (
    FusewatchCheapestDescription(
        key="cheapest_start",
        translation_key="cheapest_start",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda cheapest: cheapest.start,
    ),
    FusewatchCheapestDescription(
        key="cheapest_end",
        translation_key="cheapest_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda cheapest: cheapest.end,
    ),
    FusewatchCheapestDescription(
        key="cheapest_price",
        translation_key="cheapest_price",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="EUR/kWh",
        suggested_display_precision=3,
        value_fn=lambda cheapest: cheapest.price,
    ),
)


@dataclass(frozen=True, kw_only=True)
class FusewatchCostDescription(SensorEntityDescription):
    """The cost of one day."""

    cost_fn: Callable[[CostTracker], DayCost | None]


def _costs(
    kind: str, cost_fn: Callable[[CostTracker, int], DayCost | None]
) -> list[FusewatchCostDescription]:
    return [
        FusewatchCostDescription(
            key=f"{kind}_cost_{day}",
            translation_key=f"{kind}_cost_{day}",
            device_class=SensorDeviceClass.MONETARY,
            native_unit_of_measurement="EUR",
            suggested_display_precision=2,
            cost_fn=partial(cost_fn, days_ago=days_ago),
        )
        for days_ago, day in enumerate(("today", "yesterday"))
    ]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FusewatchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the values of one agent."""
    coordinator = entry.runtime_data
    tracker = coordinator.costs
    costs: list[FusewatchCostDescription] = []
    if tracker.has_electricity:
        costs += _costs("electricity", CostTracker.electricity)
    if tracker.has_gas:
        costs += _costs("gas", CostTracker.gas)
    if costs:
        costs += _costs("total", CostTracker.total)
    async_add_entities(
        [
            *(FusewatchSensor(coordinator, description) for description in SENSORS),
            *(FusewatchLiveSensor(coordinator, item) for item in LIVE_SENSORS),
            *(FusewatchTotalSensor(coordinator, item) for item in TOTAL_SENSORS),
            FusewatchModeSensor(coordinator, MODE),
            FusewatchPriceSensor(coordinator, PRICE_NOW),
            *(FusewatchCheapestSensor(coordinator, item) for item in CHEAPEST_SENSORS),
            *(FusewatchCostSensor(coordinator, description) for description in costs),
        ]
    )


class FusewatchSensor(FusewatchEntity, SensorEntity):
    """A value of one agent."""

    _platform = Platform.SENSOR
    entity_description: FusewatchSensorDescription

    @property
    def native_value(self) -> str | float | datetime | None:
        """Return the value, or None when the portal does not know it."""
        return self.entity_description.value_fn(self.coordinator.data)


class FusewatchLiveSensor(FusewatchSensor):
    """A value that the portal only gives together with live."""

    @property
    def native_value(self) -> str | float | datetime | None:
        """Return the value, or None when it is missing or too old."""
        return self.entity_description.value_fn(self.coordinator.live_recent)

    @property
    def available(self) -> bool:
        """Return whether there is a recent value."""
        return super().available and self.native_value is not None


class FusewatchModeSensor(FusewatchSensor):
    """What the battery does now and, per quarter, what it will do."""

    _unrecorded_attributes = frozenset({"quarters"})

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the plan from this quarter until the end of tomorrow."""
        quarters = self.coordinator.data.get("quarters")
        return {
            "quarters": [
                {"start_ts": quarter.get("start_ts"), "mode": quarter.get("mode")}
                for quarter in (quarters if isinstance(quarters, list) else [])
                if isinstance(quarter, dict)
            ]
        }


class FusewatchQuarterSensor(FusewatchEntity, SensorEntity):
    """A value that depends on the clock."""

    _platform = Platform.SENSOR

    async def async_added_to_hass(self) -> None:
        """Change on the quarter instead of at the next poll."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_utc_time_change(
                self.hass, self._async_quarter_started, minute=[0, 15, 30, 45], second=0
            )
        )

    @callback
    def _async_quarter_started(self, now: datetime) -> None:
        self.async_write_ha_state()


class FusewatchTotalSensor(FusewatchQuarterSensor):
    """A total of today, this month or this year; without a value after midnight."""

    entity_description: FusewatchTotalDescription

    @property
    def native_value(self) -> float | None:
        """Return the total, or None when it is missing or of a past day."""
        today = self.coordinator.live_today
        return self.entity_description.value_fn(today[1]) if today else None

    @property
    def last_reset(self) -> datetime | None:
        """Return the start of the period, so that statistics add up over it."""
        today = self.coordinator.live_today
        if today is None:
            return None
        start, _ = day_bounds(self.entity_description.since(day_of(today[0])))
        return dt_util.as_local(dt_util.utc_from_timestamp(start))

    @property
    def available(self) -> bool:
        """Return whether there is a total of today."""
        return super().available and self.native_value is not None


class FusewatchCheapestSensor(FusewatchQuarterSensor):
    """The cheapest hours from now on, as on the page."""

    entity_description: FusewatchCheapestDescription

    @property
    def native_value(self) -> datetime | float | None:
        """Return the value, or None without prices or when all are the same."""
        cheapest = _cheapest(_prices(self.coordinator.data))
        return self.entity_description.value_fn(cheapest) if cheapest else None


class FusewatchPriceSensor(FusewatchQuarterSensor):
    """The purchase price of the current quarter."""

    _unrecorded_attributes = frozenset({"prices"})

    @property
    def native_value(self) -> float | None:
        """Return the price now, or None when this quarter is not in the list."""
        quarter = int(dt_util.utcnow().timestamp()) // QUARTER_SECONDS * QUARTER_SECONDS
        for price in _prices(self.coordinator.data):
            if price.get("start_ts") == quarter:
                return _number(price.get("buy_eur_kwh"))
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the known prices of today and tomorrow."""
        return {"prices": _prices(self.coordinator.data)}


class FusewatchCostSensor(FusewatchEntity, SensorEntity):
    """What one day costs according to the customer's own meter."""

    _platform = Platform.SENSOR
    entity_description: FusewatchCostDescription

    async def async_added_to_hass(self) -> None:
        """Change after every reading of the meter."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.costs.async_add_listener(self._async_costs_changed)
        )
        self._update()

    @callback
    def _async_costs_changed(self) -> None:
        self._update()
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Do nothing: the tracker passes on new prices."""

    def _update(self) -> None:
        cost = self.entity_description.cost_fn(self.coordinator.costs)
        if cost is None:
            self._attr_native_value = None
            self._attr_extra_state_attributes = {}
            return
        self._attr_native_value = None if cost.total is None else round(cost.total, 4)
        self._attr_extra_state_attributes = {
            **{post: round(amount, 4) for post, amount in cost.posts.items()},
            "approximate": cost.approximate,
        }

    @property
    def available(self) -> bool:
        """Stay available when the portal is not: the meter is in the house."""
        return True
