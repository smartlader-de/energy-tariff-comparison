"""Adds config flow for Energy Tariff Comparison."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_ENERGY_ENTITY_ID,
    CONF_INTERVAL_DAYS,
    CONF_PLZ,
    DOMAIN,
    INTERVAL_PRESETS,
)


class EnergyTariffComparisonFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Energy Tariff Comparison."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle a flow initialized by the user."""
        if user_input is not None:
            await self.async_set_unique_id("energy_tariff_comparison")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Energy Tariff Comparison ({user_input[CONF_PLZ]})",
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_PLZ,
                        default=(user_input or {}).get(CONF_PLZ, ""),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.TEXT,
                            autocomplete="postal-code",
                        ),
                    ),
                    vol.Required(
                        CONF_INTERVAL_DAYS,
                        default=(user_input or {}).get(CONF_INTERVAL_DAYS, "30"),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                selector.SelectOptionDict(value=str(d), label=f"Last {d} days")
                                for d in INTERVAL_PRESETS
                            ],
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        ),
                    ),
                    vol.Required(CONF_ENERGY_ENTITY_ID): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain="sensor",
                            multiple=False,
                        ),
                    ),
                },
            ),
        )
