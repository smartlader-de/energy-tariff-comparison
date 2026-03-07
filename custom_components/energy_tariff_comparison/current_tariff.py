"""Detect current electricity price from known integrations (Tibber, Awattar, Ostrom, Octopus)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

# Domains that expose current electricity price sensors
PRICE_INTEGRATION_DOMAINS = ("tibber", "awattar", "ostrom", "octopus")


@dataclass
class CurrentTariffInfo:
    """Current tariff/price from a detected integration."""

    price: float  # EUR/kWh
    source: str
    entity_id: str | None


def _parse_price_state(state: str | None) -> float | None:
    """Parse state as price (float). Returns None if invalid."""
    if state is None or state in ("unknown", "unavailable", ""):
        return None
    try:
        # Handle comma decimal
        cleaned = str(state).strip().replace(",", ".")
        return float(cleaned)
    except (TypeError, ValueError):
        return None


async def async_get_current_tariff(hass: HomeAssistant) -> CurrentTariffInfo | None:
    """Detect current electricity price from Tibber, Awattar, Ostrom, or Octopus.

    Uses entity registry and state only (no internal component APIs).
    Returns the first valid price found; preference order follows PRICE_INTEGRATION_DOMAINS.
    """
    er = hass.helpers.entity_registry.async_get(hass)
    for domain in PRICE_INTEGRATION_DOMAINS:
        entries = hass.config_entries.async_entries(domain)
        for entry in entries:
            entities = er.async_entries_for_config_entry(entry.entry_id)
            for entity in entities:
                if entity.domain != "sensor":
                    continue
                # Prefer entities that look like price (name or id)
                aid = entity.entity_id.lower()
                aname = (entity.original_name or "").lower()
                if "price" not in aid and "price" not in aname and "cost" not in aname:
                    continue
                state = hass.states.get(entity.entity_id)
                if state is None:
                    continue
                price = _parse_price_state(state.state)
                if price is not None and price >= 0:
                    return CurrentTariffInfo(
                        price=price,
                        source=domain,
                        entity_id=entity.entity_id,
                    )
    return None
