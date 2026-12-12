"""Pick a Metro station."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import CONF_MAX_TRAINS, CONF_STATION, DEFAULT_MAX_TRAINS, DOMAIN
from .feed import ALL_STATIONS


class MetroConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a station."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            station = user_input[CONF_STATION]
            await self.async_set_unique_id(station.lower().replace(" ", "_").replace("'", ""))
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=station, data={CONF_STATION: station})

        schema = vol.Schema(
            {
                vol.Required(CONF_STATION): SelectSelector(
                    SelectSelectorConfig(options=ALL_STATIONS, mode=SelectSelectorMode.DROPDOWN)
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MetroOptionsFlow()


class MetroOptionsFlow(OptionsFlow):
    """How many trains to list."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data={CONF_MAX_TRAINS: int(user_input[CONF_MAX_TRAINS])})
        current = self.config_entry.options.get(CONF_MAX_TRAINS, DEFAULT_MAX_TRAINS)
        schema = vol.Schema(
            {
                vol.Required(CONF_MAX_TRAINS, default=current): NumberSelector(
                    NumberSelectorConfig(min=1, max=10, step=1, mode=NumberSelectorMode.BOX)
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
