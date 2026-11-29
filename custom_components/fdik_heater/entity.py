"""Gedeelde basis voor de entiteiten van de FDIK-dieselkachel."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FdikCoordinator


class FdikEntity(CoordinatorEntity[FdikCoordinator]):
    """Entiteit die bij één kachel hoort."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FdikCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=coordinator.device_name,
            manufacturer="FDIK",
            model="Air Parking Heater",
        )
