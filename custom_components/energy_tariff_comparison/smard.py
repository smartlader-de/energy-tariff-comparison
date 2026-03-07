"""SMARD API client for energy_tariff_comparison."""

from __future__ import annotations

from typing import Any

import aiohttp
import async_timeout

SMARD_BASE_URL = "https://www.smard.de/app"

# Day-ahead market price: Germany/Luxembourg (EUR/MWh)
# Other regions (AT, DK1, DK2, etc.) can be added later via get_smard_region_for_plz
DEFAULT_FILTER_ID = 4169
DEFAULT_REGION = "DE-LU"
RESOLUTION_HOUR = "hour"
TIMEOUT = 10


def get_smard_region_for_plz(plz: str) -> tuple[int, str]:
    """Map PLZ (postal code) to SMARD filter_id and region.

    For v1 we use DE-LU (Germany/Luxembourg) for all PLZ.
    Extend with AT, CH, etc. by parsing PLZ prefix or adding a region selector.
    """
    # German PLZ are 5 digits; Austrian 4; Swiss 4. For v1, default to DE-LU.
    plz_stripped = (plz or "").strip()
    if not plz_stripped:
        return (DEFAULT_FILTER_ID, DEFAULT_REGION)
    # Optional: if plz starts with 1-9 and len 4 -> AT (filter 4170, region AT), etc.
    return (DEFAULT_FILTER_ID, DEFAULT_REGION)


class SmardClientError(Exception):
    """Base exception for SMARD client."""


class SmardClientCommunicationError(SmardClientError):
    """SMARD request failed (timeout, connection)."""


class SmardClient:
    """Client for SMARD (Bundesnetzagentur) day-ahead price API."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Initialize with an aiohttp session."""
        self._session = session
        self._cache: dict[tuple[int, str, str, int], list[list[float]]] = {}

    async def async_get_indices(
        self,
        filter_id: int,
        region: str,
        resolution: str = RESOLUTION_HOUR,
    ) -> list[int]:
        """Fetch available timestamps for the given filter/region/resolution."""
        url = f"{SMARD_BASE_URL}/chart_data/{filter_id}/{region}/index_{resolution}.json"
        try:
            async with async_timeout.timeout(TIMEOUT):
                async with self._session.get(url) as resp:
                    resp.raise_for_status()
                    data: dict[str, list[int]] = await resp.json()
                    return data.get("timestamps", [])
        except (TimeoutError, aiohttp.ClientError) as e:
            raise SmardClientCommunicationError(str(e)) from e

    async def async_get_timeseries(
        self,
        filter_id: int,
        region: str,
        resolution: str,
        timestamp: int,
    ) -> list[list[float]]:
        """Fetch time series for one timestamp. Returns list of [timestamp_ms, value]."""
        cache_key = (filter_id, region, resolution, timestamp)
        if cache_key in self._cache:
            return self._cache[cache_key]
        url = f"{SMARD_BASE_URL}/chart_data/{filter_id}/{region}/{filter_id}_{region}_{resolution}_{timestamp}.json"
        try:
            async with async_timeout.timeout(TIMEOUT):
                async with self._session.get(url) as resp:
                    resp.raise_for_status()
                    data: dict[str, Any] = await resp.json()
                    series = data.get("series", [])
                    self._cache[cache_key] = series
                    return series
        except (TimeoutError, aiohttp.ClientError) as e:
            raise SmardClientCommunicationError(str(e)) from e
