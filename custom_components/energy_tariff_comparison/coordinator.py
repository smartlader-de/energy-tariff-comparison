"""DataUpdateCoordinator for energy_tariff_comparison."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .backtest import run_backtest
from .const import CONF_ENERGY_ENTITY_ID, CONF_INTERVAL_DAYS, CONF_PLZ
from .recorder_usage import async_get_usage_series
from .smard import (
    RESOLUTION_HOUR,
    get_smard_region_for_plz,
    SmardClient,
    SmardClientCommunicationError,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import EnergyTariffComparisonConfigEntry


# https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
class EnergyTariffComparisonCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data and running the backtest."""

    config_entry: EnergyTariffComparisonConfigEntry
    smard_client: SmardClient | None = None

    async def _async_update_data(self) -> Any:
        """Fetch usage, SMARD prices, run backtest; return result dict."""
        if self.smard_client is None:
            return {"body": None, "backtest_error": "SMARD client not initialized"}

        entry = self.config_entry
        data = entry.data
        plz = data.get(CONF_PLZ, "")
        interval_days_str = data.get(CONF_INTERVAL_DAYS, "30")
        try:
            interval_days = int(interval_days_str)
        except (TypeError, ValueError):
            interval_days = 30
        entity_id = data.get(CONF_ENERGY_ENTITY_ID)
        if not entity_id:
            return {
                "backtest_error": "No energy entity configured",
                "backtest_total_cost": None,
                "backtest_total_kwh": None,
                "backtest_interval_start": None,
                "backtest_interval_end": None,
            }

        now = datetime.now(timezone.utc)
        end = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=interval_days)

        # 1) Usage from recorder
        try:
            usage_series = await async_get_usage_series(
                self.hass,
                entity_id,
                start,
                end,
            )
        except Exception as e:
            return {
                "backtest_error": f"Recorder error: {e}",
                "backtest_total_cost": None,
                "backtest_total_kwh": None,
                "backtest_interval_start": start.isoformat(),
                "backtest_interval_end": end.isoformat(),
            }

        if not usage_series:
            return {
                "backtest_error": "No usage data for the selected period",
                "backtest_total_cost": None,
                "backtest_total_kwh": None,
                "backtest_interval_start": start.isoformat(),
                "backtest_interval_end": end.isoformat(),
            }

        # 2) SMARD prices
        filter_id, region = get_smard_region_for_plz(plz)
        try:
            indices = await self.smard_client.async_get_indices(
                filter_id,
                region,
                RESOLUTION_HOUR,
            )
        except SmardClientCommunicationError as e:
            return {
                "backtest_error": f"SMARD error: {e}",
                "backtest_total_cost": None,
                "backtest_total_kwh": None,
                "backtest_interval_start": start.isoformat(),
                "backtest_interval_end": end.isoformat(),
            }

        start_ts = int(start.timestamp() * 1000)
        end_ts = int(end.timestamp() * 1000)
        timestamps_in_range = [t for t in indices if start_ts <= t <= end_ts]
        if not timestamps_in_range:
            timestamps_in_range = indices[-24:] if indices else []

        price_series: list[tuple[datetime, float]] = []
        for ts_ms in timestamps_in_range:
            try:
                series = await self.smard_client.async_get_timeseries(
                    filter_id,
                    region,
                    RESOLUTION_HOUR,
                    ts_ms,
                )
                for point in series:
                    if len(point) >= 2:
                        t_ms, val = point[0], point[1]
                        dt = datetime.fromtimestamp(t_ms / 1000.0, tz=timezone.utc)
                        price_series.append((dt, float(val)))
            except SmardClientCommunicationError:
                continue

        if not price_series:
            return {
                "backtest_error": "No price data for the selected period",
                "backtest_total_cost": None,
                "backtest_total_kwh": None,
                "backtest_interval_start": start.isoformat(),
                "backtest_interval_end": end.isoformat(),
            }

        # 3) Backtest
        result = run_backtest(usage_series, price_series)
        return {
            "backtest_error": None,
            "backtest_total_cost": result.total_cost_eur,
            "backtest_total_kwh": result.total_kwh,
            "backtest_interval_start": start.isoformat(),
            "backtest_interval_end": end.isoformat(),
            "backtest_period_count": result.period_count,
        }
