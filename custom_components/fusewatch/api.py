"""Client for the Fusewatch portal.

Errors never carry the key or the response: Home Assistant writes them to its log.
"""

import asyncio
import re
from http import HTTPStatus
from typing import Any

import aiohttp

READ_URL = "https://app.fusewatch.com/api/v1/lezen"
METER_URL = "https://app.fusewatch.com/api/v1/meterstand"
# The portal admits one request per agent in this period, for all its keys together.
READ_LIMIT_SECONDS = 30
TIMEOUT_SECONDS = 20


class FusewatchError(Exception):
    """The agent could not be read."""


class FusewatchAuthError(FusewatchError):
    """The portal does not know this key."""


class FusewatchConnectionError(FusewatchError):
    """The portal is unreachable or gave an unusable answer."""


class FusewatchRateLimitError(FusewatchError):
    """The agent was read too recently."""

    def __init__(self, retry_after: int) -> None:
        """Store how many seconds the portal asks to wait."""
        super().__init__("HTTP 429")
        self.retry_after = retry_after


def parse_key(pasted: str) -> str | None:
    """Return the key from pasted text such as `Bearer fwl_…`, or None."""
    match = re.search(r"fwl_[A-Za-z0-9_-]+", "".join(pasted.split()))
    return match.group() if match else None


def _retry_after(response: aiohttp.ClientResponse) -> int:
    value = response.headers.get("Retry-After", "")
    seconds = int(value) if value.isdecimal() else READ_LIMIT_SECONDS
    return min(max(seconds, 1), 300)


async def async_read(
    session: aiohttp.ClientSession,
    key: str,
    language: str,
    *,
    live: bool = False,
    fuse: bool = False,
) -> dict[str, Any]:
    """Read the current state of the agent this key belongs to."""
    params = {"lang": language, "prices": "1", "quarters": "1"}
    if live:
        params["live"] = "1"
    if fuse:
        params["fuse"] = "1"
    try:
        async with (
            asyncio.timeout(TIMEOUT_SECONDS),
            session.get(
                READ_URL,
                params=params,
                headers={"Authorization": f"Bearer {key}"},
                allow_redirects=False,
            ) as response,
        ):
            if response.status == HTTPStatus.UNAUTHORIZED:
                raise FusewatchAuthError("HTTP 401")
            if response.status == HTTPStatus.TOO_MANY_REQUESTS:
                raise FusewatchRateLimitError(_retry_after(response))
            if response.status != HTTPStatus.OK:
                raise FusewatchConnectionError(f"HTTP {response.status}")
            data = await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise FusewatchConnectionError(type(err).__name__) from None
    if not isinstance(data, dict):
        raise FusewatchConnectionError("unexpected response")
    return data


async def async_send_meter_reading(
    session: aiohttp.ClientSession, key: str, reading: dict[str, Any]
) -> int:
    """Send the meter reading of one midnight and return the HTTP status."""
    try:
        async with (
            asyncio.timeout(TIMEOUT_SECONDS),
            session.post(
                METER_URL,
                json=reading,
                headers={"Authorization": f"Bearer {key}"},
                allow_redirects=False,
            ) as response,
        ):
            return response.status
    except (aiohttp.ClientError, TimeoutError) as err:
        raise FusewatchConnectionError(type(err).__name__) from None
