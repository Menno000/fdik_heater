"""Bedieningsknoppen van de FDIK-dieselkachel.

De kachel kent geen aan/uit-opdracht maar een wisselknop, net als het paneel en de
app. Daarom knoppen en geen schakelaar: een schakelaar zou een stand beloven die het
protocol niet kent.

⛔ De brandstofpomp (AA 55 03 BB 04 C1, "Manual oiling") ontbreekt met opzet.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FdikConfigEntry
from .const import CMD_DOWN, CMD_MANUAL, CMD_POWER, CMD_THERMOSTAT, CMD_UP
from .entity import FdikEntity


@dataclass(frozen=True, kw_only=True)
class FdikButtonDescription(ButtonEntityDescription):
    """Beschrijving van een knop met het frame dat hij stuurt."""

    frame: bytes


BUTTONS: tuple[FdikButtonDescription, ...] = (
    FdikButtonDescription(
        key="power",
        translation_key="power",
        icon="mdi:power",
        frame=CMD_POWER,
    ),
    FdikButtonDescription(
        key="up",
        translation_key="up",
        icon="mdi:plus",
        frame=CMD_UP,
    ),
    FdikButtonDescription(
        key="down",
        translation_key="down",
        icon="mdi:minus",
        frame=CMD_DOWN,
    ),
    FdikButtonDescription(
        key="manual_mode",
        translation_key="manual_mode",
        icon="mdi:hand-back-right",
        entity_category=EntityCategory.CONFIG,
        frame=CMD_MANUAL,
    ),
    FdikButtonDescription(
        key="thermostat_mode",
        translation_key="thermostat_mode",
        icon="mdi:thermostat",
        entity_category=EntityCategory.CONFIG,
        frame=CMD_THERMOSTAT,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FdikConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Maak de knoppen aan."""
    coordinator = entry.runtime_data
    async_add_entities(FdikButton(coordinator, d) for d in BUTTONS)


class FdikButton(FdikEntity, ButtonEntity):
    """Eén bedieningsknop."""

    entity_description: FdikButtonDescription

    def __init__(self, coordinator, description: FdikButtonDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await self.coordinator.async_send_command(self.entity_description.frame)
