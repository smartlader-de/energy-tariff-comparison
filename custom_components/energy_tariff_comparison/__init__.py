"""
Custom integration to integrate energy_tariff_comparison with Home Assistant.

For more details about this integration, please refer to
https://github.com/ludeeus/integration_blueprint
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_loaded_integration

from .const import DOMAIN, LOGGER
from .coordinator import EnergyTariffComparisonCoordinator
from .data import EnergyTariffComparisonData
from .smard import SmardClient

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import EnergyTariffComparisonConfigEntry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
]


# https://developers.home-assistant.io/docs/config_entries_index/#setting-up-an-entry
async def async_setup_entry(
    hass: HomeAssistant,
    entry: EnergyTariffComparisonConfigEntry,
) -> bool:
    """Set up this integration using UI."""
    session = async_get_clientsession(hass)
    smard_client = SmardClient(session)
    coordinator = EnergyTariffComparisonCoordinator(
        hass=hass,
        logger=LOGGER,
        name=DOMAIN,
        update_interval=timedelta(hours=1),
    )
    coordinator.config_entry = entry
    coordinator.smard_client = smard_client
    entry.runtime_data = EnergyTariffComparisonData(
        integration=async_get_loaded_integration(hass, entry.domain),
        coordinator=coordinator,
    )

    # https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
    await coordinator.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    if not hass.services.has_service(DOMAIN, "run_backtest"):
        hass.services.async_register(
            DOMAIN,
            "run_backtest",
            _async_handle_run_backtest,
        )

    return True


async def _async_handle_run_backtest(hass: HomeAssistant, call) -> None:
    """Handle run_backtest service: trigger coordinator refresh."""
    entries = hass.config_entries.async_entries(DOMAIN)
    for entry in entries:
        if entry.runtime_data and hasattr(entry.runtime_data, "coordinator"):
            coordinator = entry.runtime_data.coordinator
            await coordinator.async_request_refresh()
            return


async def async_unload_entry(
    hass: HomeAssistant,
    entry: EnergyTariffComparisonConfigEntry,
) -> bool:
    """Handle removal of an entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(
    hass: HomeAssistant,
    entry: EnergyTariffComparisonConfigEntry,
) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)
