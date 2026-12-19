"""Yes/no values of an agent."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FusewatchConfigEntry
from .entity import FusewatchEntity, section

PARALLEL_UPDATES = 0


def _boolean(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def _now_good(data: dict[str, Any], key: str) -> bool | None:
    # An explicit null means there is no advice, so now is not a good moment.
    if key in data and data[key] is None:
        return False
    return _boolean(section(data, key).get("now_good"))


@dataclass(frozen=True, kw_only=True)
class FusewatchBinarySensorDescription(BinarySensorEntityDescription):
    """A yes/no value and where to find it."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS = (
    FusewatchBinarySensorDescription(
        key="good_moment",
        translation_key="good_moment",
        value_fn=lambda data: _now_good(data, "best_moment"),
    ),
    FusewatchBinarySensorDescription(
        key="good_moment_car_charging",
        translation_key="good_moment_car_charging",
        value_fn=lambda data: _now_good(data, "car_charging"),
    ),
    FusewatchBinarySensorDescription(
        key="agent_online",
        translation_key="agent_online",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value_fn=lambda data: _boolean(data.get("online")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FusewatchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the yes/no values of one agent."""
    async_add_entities(
        FusewatchBinarySensor(entry.runtime_data, description)
        for description in BINARY_SENSORS
    )


class FusewatchBinarySensor(FusewatchEntity, BinarySensorEntity):
    """A yes/no value of one agent."""

    _platform = Platform.BINARY_SENSOR
    entity_description: FusewatchBinarySensorDescription

    @property
    def is_on(self) -> bool | None:
        """Return the value, or None when the portal does not know it."""
        return self.entity_description.value_fn(self.coordinator.data)
