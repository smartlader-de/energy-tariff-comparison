"""Custom types for energy_tariff_comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.loader import Integration

    from .coordinator import EnergyTariffComparisonCoordinator


type EnergyTariffComparisonConfigEntry = ConfigEntry[EnergyTariffComparisonData]


@dataclass
class EnergyTariffComparisonData:
    """Runtime data for the Energy Tariff Comparison integration."""

    coordinator: EnergyTariffComparisonCoordinator
    integration: Integration
