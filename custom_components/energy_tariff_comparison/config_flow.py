"""Adds config flow for Energy Tariff Comparison."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_BACKEND_API_KEY,
    CONF_BACKEND_URL,
    CONF_CONTRIBUTION_OPT_IN,
    CONF_ENERGY_ENTITY_ID,
    CONF_INTERVAL_DAYS,
    CONF_PLZ,
    CONF_USE_ENERGY_DASHBOARD,
    DOMAIN,
    INTERVAL_PRESETS,
)
from .energy_dashboard import async_get_grid_consumption_statistic_ids


class EnergyTariffComparisonFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Energy Tariff Comparison."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle a flow initialized by the user."""
        if user_input is not None:
            use_dashboard = user_input.get(CONF_USE_ENERGY_DASHBOARD, False)
            if not use_dashboard and not user_input.get(CONF_ENERGY_ENTITY_ID):
                return self.async_show_form(
                    step_id="user",
                    data_schema=self._schema(user_input),
                    errors={"base": "entity_required"},
                )
            contribution_opt_in = user_input.get(CONF_CONTRIBUTION_OPT_IN, False)
            if contribution_opt_in and not (user_input.get(CONF_BACKEND_URL) or "").strip():
                return self.async_show_form(
                    step_id="user",
                    data_schema=self._schema(user_input),
                    errors={"base": "backend_url_required"},
                )
            await self.async_set_unique_id("energy_tariff_comparison")
            self._abort_if_unique_id_configured()
            # Normalize empty entity id to None
            energy_entity_id = user_input.get(CONF_ENERGY_ENTITY_ID)
            if use_dashboard or not (energy_entity_id and str(energy_entity_id).strip()):
                user_input = {**user_input, CONF_ENERGY_ENTITY_ID: None}
            return self.async_create_entry(
                title=f"Energy Tariff Comparison ({user_input[CONF_PLZ]})",
                data=user_input,
            )

        # First time showing form: pre-fill energy entity from Energy Dashboard
        defaults: dict = {}
        if user_input is None:
            try:
                stat_ids = await async_get_grid_consumption_statistic_ids(self.hass)
                if stat_ids:
                    # statistic_id is usually the same as entity_id for energy sensors
                    defaults[CONF_ENERGY_ENTITY_ID] = stat_ids[0]
            except Exception:
                pass
        else:
            defaults = user_input

        return self.async_show_form(
            step_id="user",
            data_schema=self._schema(defaults),
        )

    async def async_get_options_flow(
        self, config_entry: config_entries.ConfigEntry
    ) -> EnergyTariffComparisonOptionsFlowHandler:
        """Return options flow handler for backend and contribution."""
        return EnergyTariffComparisonOptionsFlowHandler(config_entry)

    def _schema(self, user_input: dict | None = None) -> vol.Schema:
        """Build config schema; user_input used for defaults on re-show."""
        u = user_input or {}
        return vol.Schema(
            {
                vol.Required(CONF_PLZ, default=u.get(CONF_PLZ, "")): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                        autocomplete="postal-code",
                    ),
                ),
                vol.Required(
                    CONF_INTERVAL_DAYS,
                    default=u.get(CONF_INTERVAL_DAYS, "30"),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(value=str(d), label=f"Last {d} days")
                            for d in INTERVAL_PRESETS
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    ),
                ),
                vol.Required(
                    CONF_USE_ENERGY_DASHBOARD,
                    default=u.get(CONF_USE_ENERGY_DASHBOARD, False),
                ): selector.BooleanSelector(selector.BooleanSelectorConfig()),
                vol.Optional(
                    CONF_ENERGY_ENTITY_ID,
                    default=u.get(CONF_ENERGY_ENTITY_ID) or "",
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="sensor",
                        multiple=False,
                    ),
                ),
                vol.Optional(
                    CONF_CONTRIBUTION_OPT_IN,
                    default=u.get(CONF_CONTRIBUTION_OPT_IN, False),
                ): selector.BooleanSelector(selector.BooleanSelectorConfig()),
                vol.Optional(CONF_BACKEND_URL, default=u.get(CONF_BACKEND_URL, "")): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.URL,
                    ),
                ),
                vol.Optional(CONF_BACKEND_API_KEY, default=u.get(CONF_BACKEND_API_KEY, "")): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.PASSWORD,
                    ),
                ),
            },
        )


class EnergyTariffComparisonOptionsFlowHandler(config_entries.OptionsFlow):
    """Options flow for Energy Tariff Comparison (backend & contribution)."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self,
        user_input: dict | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Manage options: backend URL, API key, contribution opt-in."""
        if user_input is not None:
            contribution_opt_in = user_input.get(CONF_CONTRIBUTION_OPT_IN, False)
            if contribution_opt_in and not (user_input.get(CONF_BACKEND_URL) or "").strip():
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._schema(user_input),
                    errors={"base": "backend_url_required"},
                )
            return self.async_create_entry(title="", data=user_input)

        data = self.config_entry.data or {}
        return self.async_show_form(
            step_id="init",
            data_schema=self._schema(
                {
                    CONF_BACKEND_URL: data.get(CONF_BACKEND_URL, ""),
                    CONF_BACKEND_API_KEY: data.get(CONF_BACKEND_API_KEY, ""),
                    CONF_CONTRIBUTION_OPT_IN: data.get(CONF_CONTRIBUTION_OPT_IN, False),
                },
            ),
        )

    def _schema(self, u: dict) -> vol.Schema:
        """Build options schema."""
        return vol.Schema(
            {
                vol.Optional(
                    CONF_CONTRIBUTION_OPT_IN,
                    default=u.get(CONF_CONTRIBUTION_OPT_IN, False),
                ): selector.BooleanSelector(selector.BooleanSelectorConfig()),
                vol.Optional(CONF_BACKEND_URL, default=u.get(CONF_BACKEND_URL, "")): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.URL),
                ),
                vol.Optional(CONF_BACKEND_API_KEY, default=u.get(CONF_BACKEND_API_KEY, "")): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
                ),
            },
        )
