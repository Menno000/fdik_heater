"""Sensoren van de FDIK-dieselkachel."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfElectricPotential, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FdikConfigEntry
from .const import FAULT_NAMES, FAULT_NONE, MODE_NAMES, STATE_NAMES
from .entity import FdikEntity


@dataclass(frozen=True, kw_only=True)
class FdikSensorDescription(SensorEntityDescription):
    """Beschrijving van een sensor met zijn uitlezing."""

    value: Callable[[dict], int | str | None]


SENSORS: tuple[FdikSensorDescription, ...] = (
    FdikSensorDescription(
        key="temperature",
        translation_key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value=lambda d: d.get("temperature"),
    ),
    FdikSensorDescription(
        key="voltage",
        translation_key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value=lambda d: d.get("voltage"),
    ),
    FdikSensorDescription(
        key="state",
        translation_key="heater_state",
        device_class=SensorDeviceClass.ENUM,
        options=[*STATE_NAMES.values(), "unknown"],
        value=lambda d: d.get("state_name"),
    ),
    FdikSensorDescription(
        key="mode",
        translation_key="mode",
        device_class=SensorDeviceClass.ENUM,
        options=[*MODE_NAMES.values(), "unknown"],
        value=lambda d: d.get("mode_name"),
    ),
    FdikSensorDescription(
        key="level",
        translation_key="level",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda d: d.get("level"),
    ),
    FdikSensorDescription(
        key="target_temperature",
        translation_key="target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        # Alleen in thermostaatstand; in handmatige stand is er geen doel.
        value=lambda d: d.get("target_temperature"),
    ),
    FdikSensorDescription(
        key="fault",
        translation_key="fault",
        device_class=SensorDeviceClass.ENUM,
        options=[FAULT_NONE, *FAULT_NAMES.values(), "unknown"],
        value=lambda d: d.get("fault"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FdikConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Maak de sensoren aan."""
    coordinator = entry.runtime_data
    async_add_entities(FdikSensor(coordinator, d) for d in SENSORS)


class FdikSensor(FdikEntity, SensorEntity):
    """Eén uitlezing van de kachel."""

    entity_description: FdikSensorDescription

    def __init__(self, coordinator, description: FdikSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | str | None:
        if not self.coordinator.data:
            return None
        return self.entity_description.value(self.coordinator.data)
