"""Resolve energy consumption sources from Home Assistant's Energy Dashboard.

The Energy dashboard (Settings > Dashboards > Energy) stores which entities
and statistics represent grid consumption, solar, etc. We use the grid
consumption source(s) so the backtest uses the same data as the dashboard.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def async_get_grid_consumption_statistic_ids(hass: HomeAssistant) -> list[str]:
    """Return statistic_id(s) for grid consumption from the Energy dashboard.

    Reads the Energy integration's preferences and collects stat_energy_from
    from every grid source. If the Energy dashboard is not configured or has
    no grid sources, returns an empty list.

    Returns:
        List of statistic IDs (e.g. sensor.grid_consumption). These can be
        passed to the recorder's statistics_during_period for usage series.
    """
    try:
        from homeassistant.components.energy.data import async_get_manager
    except ImportError:
        return []

    try:
        manager = await async_get_manager(hass)
    except Exception:
        return []

    if manager.data is None:
        return []

    sources = manager.data.get("energy_sources") or []
    stat_ids: list[str] = []
    for source in sources:
        if source.get("type") != "grid":
            continue
        # Unified format (current HA): stat_energy_from on the grid source
        sid = source.get("stat_energy_from")
        if sid and isinstance(sid, str):
            stat_ids.append(sid)
            continue
        # Legacy format: flow_from list with stat_energy_from per entry
        flow_from = source.get("flow_from") or []
        for flow in flow_from:
            if isinstance(flow, dict):
                sid = flow.get("stat_energy_from")
                if sid and isinstance(sid, str):
                    stat_ids.append(sid)
    return stat_ids
