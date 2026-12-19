"""What all Fusewatch entities share."""

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FusewatchCoordinator


def section(data: dict[str, Any], key: str) -> dict[str, Any]:
    """Return a nested part of the response, empty when absent."""
    value = data.get(key)
    return value if isinstance(value, dict) else {}


class FusewatchEntity(CoordinatorEntity[FusewatchCoordinator]):
    """An entity of one agent."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: FusewatchCoordinator, description: EntityDescription
    ) -> None:
        """Attach the entity to the device of its agent."""
        super().__init__(coordinator)
        self.entity_description = description
        agent_id = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{agent_id}_{description.key}"
        # Entity ids start with the device name. A fixed name keeps them equal to the
        # documented ones for every customer; the entry title shows the agent's name.
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, agent_id)},
            name="Fusewatch",
            manufacturer="Fusewatch",
            configuration_url="https://app.fusewatch.com",
        )

    @property
    def suggested_object_id(self) -> str:
        """Return the English key: by default Home Assistant translates entity ids."""
        return self.entity_description.key
