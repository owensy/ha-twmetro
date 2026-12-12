"""Sensors: minutes until the next train on each platform, and service alerts."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MetroConfigEntry
from .const import CONF_MAX_TRAINS, CONF_STATION, DEFAULT_MAX_TRAINS, DOMAIN
from .coordinator import MetroCoordinator
from .feed import Arrival, predict, station_platforms

UK = ZoneInfo("Europe/London")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MetroConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    station = entry.data[CONF_STATION]
    max_trains = int(entry.options.get(CONF_MAX_TRAINS, DEFAULT_MAX_TRAINS))
    entities: list[SensorEntity] = [
        PlatformSensor(coordinator, entry, station, platform, towards, max_trains)
        for platform, towards in station_platforms(station).items()
    ]
    entities.append(AlertsSensor(coordinator, entry, station))
    async_add_entities(entities)


class MetroEntity(CoordinatorEntity[MetroCoordinator]):
    _attr_has_entity_name = True
    _attr_attribution = "Live train data from the Nexus Tyne and Wear Metro live map"

    def __init__(self, coordinator: MetroCoordinator, entry: MetroConfigEntry, station: str) -> None:
        super().__init__(coordinator)
        self._station = station
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=f"{station} Metro",
            manufacturer="Tyne and Wear Metro",
            model="Live arrivals",
            entry_type=DeviceEntryType.SERVICE,
        )


def _arrival_attrs(a: Arrival, now: datetime) -> dict[str, Any]:
    return {
        "destination": a.destination,
        "minutes": max(0, round((a.due - now).total_seconds() / 60)),
        "due": a.due.strftime("%H:%M"),
        "line": a.line,
        "train": a.train,
        "stops_away": a.stops_away,
        "estimated": a.estimated,
        "last_seen": a.last_seen,
    }


class PlatformSensor(MetroEntity, SensorEntity):
    """Minutes until the next train on one platform."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:train"

    def __init__(self, coordinator, entry, station, platform: int, towards: list[str], max_trains: int) -> None:
        super().__init__(coordinator, entry, station)
        self._platform = platform
        self._towards = towards
        self._max = max_trains
        self._attr_unique_id = f"{entry.unique_id}_platform_{platform}"
        self._attr_translation_key = "platform"
        self._attr_translation_placeholders = {"platform": str(platform)}
        self._update_from_data()

    def _update_from_data(self) -> None:
        data = self.coordinator.data
        if data is None:
            self._attr_native_value = None
            self._attr_extra_state_attributes = {"platform": self._platform, "towards": self._towards}
            return
        now = datetime.now(UK)
        arrivals = [
            a
            for a in predict(data.trains, self._station, now, self.coordinator.hops)
            if a.platform == self._platform
        ][: self._max]
        trains = [_arrival_attrs(a, now) for a in arrivals]
        self._attr_native_value = trains[0]["minutes"] if trains else None
        attrs: dict[str, Any] = {"platform": self._platform, "towards": self._towards}
        if trains:
            first = trains[0]
            attrs.update(
                destination=first["destination"],
                due=first["due"],
                estimated=first["estimated"],
            )
        attrs["trains"] = trains
        self._attr_extra_state_attributes = attrs

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_from_data()
        super()._handle_coordinator_update()


class AlertsSensor(MetroEntity, SensorEntity):
    """Number of Nexus service alerts, with their text."""

    _attr_icon = "mdi:alert-circle-outline"
    _attr_translation_key = "alerts"

    def __init__(self, coordinator, entry, station) -> None:
        super().__init__(coordinator, entry, station)
        self._attr_unique_id = f"{entry.unique_id}_alerts"
        self._update_from_data()

    def _update_from_data(self) -> None:
        alerts = self.coordinator.data.alerts if self.coordinator.data else []
        here = [a for a in alerts if self._station.lower() in a.lower()]
        self._attr_native_value = len(alerts)
        self._attr_extra_state_attributes = {"alerts": alerts, "mentions_this_station": here}

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_from_data()
        super()._handle_coordinator_update()
