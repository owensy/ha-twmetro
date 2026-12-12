"""Fetches the Nexus live map once a minute for all stations."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
import logging
from zoneinfo import ZoneInfo

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import ALERTS_URL, DOMAIN, TRAINS_URL, UPDATE_INTERVAL, USER_AGENT
from .feed import HopLearner, Train, parse_alerts, parse_trains

_LOGGER = logging.getLogger(__name__)
UK = ZoneInfo("Europe/London")


@dataclass
class MetroData:
    """One snapshot of the live map."""

    trains: list[Train]
    alerts: list[str]
    fetched: datetime


class MetroCoordinator(DataUpdateCoordinator[MetroData]):
    """Polls the live map feeds."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=None,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.hops = HopLearner()
        self._session = async_get_clientsession(hass)
        self._alerts: list[str] = []

    async def _get(self, url: str) -> str:
        async with asyncio.timeout(20):
            resp = await self._session.get(url, headers={"User-Agent": USER_AGENT})
            resp.raise_for_status()
            return await resp.text()

    async def _async_update_data(self) -> MetroData:
        try:
            trains_kml = await self._get(TRAINS_URL)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Couldn't reach the Nexus live map: {err}") from err
        # Alerts are a nice extra: keep the last ones if this fetch fails.
        try:
            self._alerts = parse_alerts(await self._get(ALERTS_URL))
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug("Couldn't fetch Metro alerts: %s", err)

        trains = parse_trains(trains_kml)
        if not trains and "<kml" not in trains_kml:
            raise UpdateFailed("The Nexus live map returned something unexpected")
        now = datetime.now(UK)
        self.hops.observe(trains, now)
        return MetroData(trains=trains, alerts=self._alerts, fetched=now)
