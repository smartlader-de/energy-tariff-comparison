"""Backtest engine for energy_tariff_comparison."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class BacktestResult:
    """Result of a backtest run."""

    total_cost_eur: float
    total_kwh: float
    period_count: int


def run_backtest(
    usage_series: list[tuple[datetime, float]],
    price_series_eur_per_mwh: list[tuple[datetime, float]],
) -> BacktestResult:
    """Compute cost of usage at given prices.

    usage_series: list of (datetime, kWh) per period (e.g. per hour).
    price_series_eur_per_mwh: list of (datetime, EUR/MWh) for same periods.
    SMARD prices are in EUR/MWh; we convert to EUR/kWh (divide by 1000) for cost.
    Aligns by matching timestamps (hour); uses overlapping periods only.
    """
    # Build lookup: hour_start -> (kwh, price_eur_per_kwh)
    usage_by_hour: dict[datetime, float] = {}
    for ts, kwh in usage_series:
        hour = ts.replace(minute=0, second=0, microsecond=0)
        usage_by_hour[hour] = usage_by_hour.get(hour, 0.0) + kwh

    price_by_hour: dict[datetime, float] = {}
    for ts, eur_per_mwh in price_series_eur_per_mwh:
        hour = ts.replace(minute=0, second=0, microsecond=0)
        eur_per_kwh = eur_per_mwh / 1000.0
        price_by_hour[hour] = eur_per_kwh

    total_cost = 0.0
    total_kwh = 0.0
    period_count = 0
    for hour, kwh in usage_by_hour.items():
        if hour in price_by_hour:
            price = price_by_hour[hour]
            total_cost += kwh * price
            total_kwh += kwh
            period_count += 1

    return BacktestResult(
        total_cost_eur=round(total_cost, 4),
        total_kwh=round(total_kwh, 4),
        period_count=period_count,
    )
