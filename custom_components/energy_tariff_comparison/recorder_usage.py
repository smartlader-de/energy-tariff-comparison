"""Recorder usage fetcher for energy_tariff_comparison."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def async_get_usage_series_from_statistics(
    hass: HomeAssistant,
    statistic_ids: list[str],
    start: datetime,
    end: datetime,
) -> list[tuple[datetime, float]]:
    """Fetch hourly usage (kWh) from recorder long-term statistics.

    Uses the same statistics the Energy dashboard uses (statistic_id).
    Merges multiple statistic IDs by summing consumption per hour.

    Returns a list of (datetime, kWh) where datetime is the start of each hour.
    """
    if not statistic_ids:
        return []

    from homeassistant.components.recorder.statistics import statistics_during_period

    def _fetch() -> list[tuple[datetime, float]]:
        stat_ids_set = set(statistic_ids)
        result = statistics_during_period(
            hass,
            start,
            end,
            stat_ids_set,
            period="hour",
            units=None,
            types={"sum"},
        )
        if not result:
            return []

        # Merge all statistic_id series by hour: hour_start -> total kWh
        by_hour: dict[datetime, float] = {}
        for _stat_id, rows in result.items():
            for row in rows:
                start_ts = row.get("start")
                sum_val = row.get("sum")
                if start_ts is None or sum_val is None:
                    continue
                try:
                    dt = datetime.fromtimestamp(start_ts, tz=timezone.utc)
                except (TypeError, OSError):
                    continue
                if start <= dt < end:
                    by_hour[dt] = by_hour.get(dt, 0.0) + sum_val

        return sorted(by_hour.items(), key=lambda x: x[0])

    return await hass.async_add_executor_job(_fetch)


def _parse_state_value(state: str) -> float:
    """Parse numeric state to float; return 0.0 if invalid."""
    try:
        return float(state)
    except (TypeError, ValueError):
        return 0.0


async def async_get_usage_series(
    hass: HomeAssistant,
    entity_id: str,
    start: datetime,
    end: datetime,
) -> list[tuple[datetime, float]]:
    """Fetch hourly usage (kWh) for the given entity from the recorder.

    Returns a list of (datetime, kWh) where datetime is the start of each hour.
    Uses the history component to get state history and computes deltas for
    cumulative energy sensors.
    """
    from homeassistant.components import history

    # get_significant_states is sync; run in executor to avoid blocking
    def _fetch() -> list[tuple[datetime, float]]:
        states = history.get_significant_states(
            hass,
            start - timedelta(minutes=5),  # small overlap to get state at boundary
            end + timedelta(minutes=5),
            [entity_id],
            minimal_response=False,
            significant_changes_only=False,
        )
        if not states or entity_id not in states or not states[entity_id]:
            return []
        entity_states = states[entity_id]

        # Build (timestamp, value) sorted by time
        points: list[tuple[datetime, float]] = []
        for s in entity_states:
            val = _parse_state_value(s.state)
            points.append((s.last_updated, val))
        points.sort(key=lambda p: p[0])

        # Resample to hourly: for each hour, use last known state before end of hour
        result: list[tuple[datetime, float]] = []
        hour_start = start.replace(minute=0, second=0, microsecond=0)
        last_value: float | None = None
        while hour_start < end:
            hour_end = hour_start + timedelta(hours=1)
            # value at end of this hour = last state with timestamp <= hour_end
            value_at_end: float | None = None
            for t, v in points:
                if t <= hour_end:
                    value_at_end = v
                else:
                    break
            if value_at_end is not None:
                if last_value is not None:
                    delta = max(0.0, value_at_end - last_value)
                    result.append((hour_start, delta))
                last_value = value_at_end
            hour_start = hour_end

        return result

    return await hass.async_add_executor_job(_fetch)
