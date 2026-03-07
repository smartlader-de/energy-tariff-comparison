"""API client and contribution backend for energy_tariff_comparison."""

from __future__ import annotations

import socket
from typing import TYPE_CHECKING, Any

import aiohttp
import async_timeout

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


class EnergyTariffComparisonApiClientError(Exception):
    """Exception to indicate a general API error."""


class EnergyTariffComparisonApiClientCommunicationError(
    EnergyTariffComparisonApiClientError,
):
    """Exception to indicate a communication error."""


class EnergyTariffComparisonApiClientAuthenticationError(
    EnergyTariffComparisonApiClientError,
):
    """Exception to indicate an authentication error."""


def _verify_response_or_raise(response: aiohttp.ClientResponse) -> None:
    """Verify that the response is valid."""
    if response.status in (401, 403):
        msg = "Invalid credentials"
        raise EnergyTariffComparisonApiClientAuthenticationError(
            msg,
        )
    response.raise_for_status()


class EnergyTariffComparisonApiClient:
    """Sample API Client."""

    def __init__(
        self,
        username: str,
        password: str,
        session: aiohttp.ClientSession,
    ) -> None:
        """Sample API Client."""
        self._username = username
        self._password = password
        self._session = session

    async def async_get_data(self) -> Any:
        """Get data from the API."""
        return await self._api_wrapper(
            method="get",
            url="https://jsonplaceholder.typicode.com/posts/1",
        )

    async def async_set_title(self, value: str) -> Any:
        """Get data from the API."""
        return await self._api_wrapper(
            method="patch",
            url="https://jsonplaceholder.typicode.com/posts/1",
            data={"title": value},
            headers={"Content-type": "application/json; charset=UTF-8"},
        )

    async def _api_wrapper(
        self,
        method: str,
        url: str,
        data: dict | None = None,
        headers: dict | None = None,
    ) -> Any:
        """Get information from the API."""
        try:
            async with async_timeout.timeout(10):
                response = await self._session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                )
                _verify_response_or_raise(response)
                return await response.json()

        except TimeoutError as exception:
            msg = f"Timeout error fetching information - {exception}"
            raise EnergyTariffComparisonApiClientCommunicationError(
                msg,
            ) from exception
        except (aiohttp.ClientError, socket.gaierror) as exception:
            msg = f"Error fetching information - {exception}"
            raise EnergyTariffComparisonApiClientCommunicationError(
                msg,
            ) from exception
        except Exception as exception:  # pylint: disable=broad-except
            msg = f"Something really wrong happened! - {exception}"
            raise EnergyTariffComparisonApiClientError(
                msg,
            ) from exception


async def submit_contribution(
    hass: HomeAssistant,
    backend_url: str,
    plz: str,
    price_now: float,
    source: str = "manual",
    api_key: str | None = None,
) -> bool:
    """Submit current price + PLZ to the contribution backend (opt-in).

    Backend contract: POST to backend_url/v1/contribute (or backend_url if it
    already includes path) with JSON body:
    { "plz": "<plz>", "price_now": <float>, "currency": "EUR", "source": "<source>" }
    Expects 2xx for success. No retry; best-effort only.
    """
    url = backend_url.rstrip("/") + "/v1/contribute" if "/v1/" not in backend_url else backend_url
    payload: dict[str, Any] = {
        "plz": plz,
        "price_now": round(price_now, 4),
        "currency": "EUR",
        "source": source,
    }
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .const import LOGGER

    try:
        session = async_get_clientsession(hass)
        async with async_timeout.timeout(10):
            async with session.post(url, json=payload, headers=headers) as resp:
                ok = 200 <= resp.status < 300
                if not ok:
                    LOGGER.warning(
                        "Contribution backend returned %s for %s",
                        resp.status,
                        url,
                    )
                return ok
    except Exception as err:  # pylint: disable=broad-except
        LOGGER.warning("Contribution request failed: %s", err)
        return False
