"""De FDIK-dieselkachel-integratie."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .coordinator import FdikCoordinator

PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.SENSOR]

type FdikConfigEntry = ConfigEntry[FdikCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: FdikConfigEntry) -> bool:
    """Zet een kachel op."""
    address: str = entry.data[CONF_ADDRESS]
    coordinator = FdikCoordinator(hass, address, entry.title)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FdikConfigEntry) -> bool:
    """Ruim een kachel op."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
