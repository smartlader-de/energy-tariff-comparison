"""Sensor platform for energy_tariff_comparison."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import ATTRIBUTION
from .entity import EnergyTariffComparisonEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .coordinator import EnergyTariffComparisonCoordinator
    from .data import EnergyTariffComparisonConfigEntry

ENTITY_DESCRIPTIONS = (
    SensorEntityDescription(
        key="backtest_total_cost",
        name="Backtest total cost (dynamic tariff)",
        icon="mdi:currency-eur",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="backtest_total_kwh",
        name="Backtest total consumption",
        icon="mdi:flash",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    ),
    SensorEntityDescription(
        key="backtest_interval_start",
        name="Backtest interval start",
        icon="mdi:calendar-start",
    ),
    SensorEntityDescription(
        key="backtest_interval_end",
        name="Backtest interval end",
        icon="mdi:calendar-end",
    ),
    SensorEntityDescription(
        key="backtest_error",
        name="Backtest error",
        icon="mdi:alert",
    ),
    SensorEntityDescription(
        key="contribution_status",
        name="Contribution status",
        icon="mdi:cloud-upload",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EnergyTariffComparisonConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    async_add_entities(
        EnergyTariffComparisonSensor(
            coordinator=entry.runtime_data.coordinator,
            entity_description=entity_description,
        )
        for entity_description in ENTITY_DESCRIPTIONS
    )


class EnergyTariffComparisonSensor(EnergyTariffComparisonEntity, SensorEntity):
    """Energy Tariff Comparison Sensor class."""

    def __init__(
        self,
        coordinator: EnergyTariffComparisonCoordinator,
        entity_description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor class."""
        super().__init__(coordinator)
        self.entity_description = entity_description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{entity_description.key}"

    @property
    def native_value(self):
        """Return the native value of the sensor."""
        if self.coordinator.data is None:
            return None
        key = self.entity_description.key
        if key == "contribution_status":
            opted_in = self.coordinator.data.get("contribution_opted_in", False)
            if not opted_in:
                return "opted_out"
            success = self.coordinator.data.get("contribution_last_success")
            if success is True:
                return "last_success"
            if success is False:
                return "last_failure"
            return "pending"
        val = self.coordinator.data.get(key)
        if key == "backtest_error" and val:
            return val
        if key in ("backtest_interval_start", "backtest_interval_end") and val:
            return val
        if key == "backtest_total_cost" and val is not None:
            return round(float(val), 2)
        if key == "backtest_total_kwh" and val is not None:
            return float(val)
        return val

    @property
    def available(self) -> bool:
        """Return True if data is valid (no backtest_error for backtest sensors)."""
        if self.coordinator.data is None:
            return False
        if self.entity_description.key in ("backtest_error", "contribution_status"):
            return True
        return self.coordinator.data.get("backtest_error") is None
