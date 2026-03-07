"""DataUpdateCoordinator for energy_tariff_comparison."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import submit_contribution
from .backtest import run_backtest
from .const import (
    CONF_BACKEND_API_KEY,
    CONF_BACKEND_URL,
    CONF_CONTRIBUTION_OPT_IN,
    CONF_ENERGY_ENTITY_ID,
    CONF_INTERVAL_DAYS,
    CONF_PLZ,
    CONF_USE_ENERGY_DASHBOARD,
)
from .current_tariff import async_get_current_tariff
from .energy_dashboard import async_get_grid_consumption_statistic_ids
from .recorder_usage import (
    async_get_usage_series,
    async_get_usage_series_from_statistics,
)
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
    _last_contribution_at: datetime | None = None
    _contribution_interval = timedelta(hours=1)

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
        use_dashboard = data.get(CONF_USE_ENERGY_DASHBOARD, False)
        entity_id = data.get(CONF_ENERGY_ENTITY_ID) if not use_dashboard else None

        if not use_dashboard and not entity_id:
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

        # 1) Usage from recorder (Energy Dashboard grid stats or single entity)
        try:
            if use_dashboard:
                stat_ids = await async_get_grid_consumption_statistic_ids(self.hass)
                if not stat_ids:
                    return {
                        "backtest_error": "Energy Dashboard has no grid consumption source. Configure Settings → Dashboards → Energy with a grid connection.",
                        "backtest_total_cost": None,
                        "backtest_total_kwh": None,
                        "backtest_interval_start": start.isoformat(),
                        "backtest_interval_end": end.isoformat(),
                    }
                usage_series = await async_get_usage_series_from_statistics(
                    self.hass,
                    stat_ids,
                    start,
                    end,
                )
            else:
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
        opts = entry.options or {}
        data_merged = {**entry.data, **opts}
        contribution_opt_in = data_merged.get(CONF_CONTRIBUTION_OPT_IN, False)
        backend_url = (data_merged.get(CONF_BACKEND_URL) or "").strip()

        out: dict[str, Any] = {
            "backtest_error": None,
            "backtest_total_cost": result.total_cost_eur,
            "backtest_total_kwh": result.total_kwh,
            "backtest_interval_start": start.isoformat(),
            "backtest_interval_end": end.isoformat(),
            "backtest_period_count": result.period_count,
            "contribution_opted_in": contribution_opt_in,
            "contribution_last_success": None,
            "contribution_last_at": None,
        }

        # 4) Opt-in contribution (best-effort, rate-limited)
        if contribution_opt_in and backend_url:
            now_utc = datetime.now(timezone.utc)
            if (
                self._last_contribution_at is None
                or (now_utc - self._last_contribution_at) >= self._contribution_interval
            ):
                tariff = await async_get_current_tariff(self.hass)
                if tariff is not None:
                    api_key = (data_merged.get(CONF_BACKEND_API_KEY) or "").strip() or None
                    ok = await submit_contribution(
                        self.hass,
                        backend_url,
                        plz,
                        tariff.price,
                        source=tariff.source,
                        api_key=api_key,
                    )
                    self._last_contribution_at = now_utc
                    out["contribution_last_success"] = ok
                    out["contribution_last_at"] = now_utc.isoformat()
                else:
                    if self.data:
                        out["contribution_last_success"] = self.data.get("contribution_last_success")
                        out["contribution_last_at"] = self.data.get("contribution_last_at")
            else:
                if self.data:
                    out["contribution_last_success"] = self.data.get("contribution_last_success")
                    out["contribution_last_at"] = self.data.get("contribution_last_at")

        return out
