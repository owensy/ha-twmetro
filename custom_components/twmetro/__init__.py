"""Live Tyne and Wear Metro arrivals, from the Nexus live map."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN
from .coordinator import MetroCoordinator

PLATFORMS = [Platform.SENSOR]

type MetroConfigEntry = ConfigEntry[MetroCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: MetroConfigEntry) -> bool:
    """Set up a station. All stations share one feed poller."""
    shared = hass.data.setdefault(DOMAIN, {"coordinator": None, "users": set()})
    if shared["coordinator"] is None:
        coordinator = MetroCoordinator(hass)
        await coordinator.async_refresh()
        if not coordinator.last_update_success:
            raise ConfigEntryNotReady("Couldn't reach the Nexus live map")
        shared["coordinator"] = coordinator
    shared["users"].add(entry.entry_id)
    entry.runtime_data = shared["coordinator"]

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: MetroConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MetroConfigEntry) -> bool:
    """Remove a station; stop polling when none are left."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        shared = hass.data[DOMAIN]
        shared["users"].discard(entry.entry_id)
        if not shared["users"] and shared["coordinator"] is not None:
            await shared["coordinator"].async_shutdown()
            shared["coordinator"] = None
    return unloaded
