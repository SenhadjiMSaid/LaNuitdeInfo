"""HTTPX client for the museum REST API. The MCP server only talks to Django through this.

To switch to other endpoints later, change MUSEUM_API_BASE_URL (env var) and,
if the routes differ, the paths in ENDPOINTS. Nothing else needs to change.
"""

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8000/api/mcp-test/"

ENDPOINTS = {
    "overview": "overview/",
    "achievements": "achievements/",
    "search": "achievements/search/",
    "detail": "achievements/{id}/",
}


class MuseumAPIError(Exception):
    """An error with a message that is safe and useful to show to the AI client."""


def _params(**values) -> dict:
    return {k: v for k, v in values.items() if v is not None and v != ""}


class MuseumAPI:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: float = 10.0):
        base_url = base_url or os.environ.get("MUSEUM_API_BASE_URL", DEFAULT_BASE_URL)
        self.base_url = base_url if base_url.endswith("/") else base_url + "/"
        self.token = token if token is not None else os.environ.get("MCP_TEST_WRITE_TOKEN")
        self.timeout = timeout

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["X-MCP-Token"] = self.token
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=headers) as client:
            try:
                response = await client.request(method, path, **kwargs)
            except httpx.ConnectError as exc:
                raise MuseumAPIError(f"Cannot reach the museum API at {self.base_url}. Is Django running?") from exc
            except httpx.TimeoutException as exc:
                raise MuseumAPIError("The museum API did not answer in time.") from exc
            except httpx.HTTPError as exc:
                raise MuseumAPIError(f"HTTP error while calling the museum API: {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = {}
        if response.is_error:
            message = data.get("error") or f"HTTP {response.status_code}"
            if data.get("fields"):
                details = "; ".join(f"{field}: {' '.join(map(str, errs))}" for field, errs in data["fields"].items())
                message = f"{message} {details}"
            raise MuseumAPIError(f"The museum API rejected the request ({response.status_code}): {message}")
        return data

    async def get_overview(self) -> dict:
        return await self._request("GET", ENDPOINTS["overview"])

    async def list_achievements(self, room_id=None, domain=None, reality_status=None, year_from=None, year_to=None) -> dict:
        params = _params(room_id=room_id, domain=domain, reality_status=reality_status, year_from=year_from, year_to=year_to)
        return await self._request("GET", ENDPOINTS["achievements"], params=params)

    async def search_achievements(self, query: str, room_id=None, domain=None, reality_status=None) -> dict:
        params = _params(q=query, room_id=room_id, domain=domain, reality_status=reality_status)
        return await self._request("GET", ENDPOINTS["search"], params=params)

    async def get_achievement(self, achievement_id: str) -> dict:
        return await self._request("GET", ENDPOINTS["detail"].format(id=achievement_id))

    async def create_achievement(self, payload: dict, dry_run: bool = False) -> dict:
        params = {"dry_run": "1"} if dry_run else None
        return await self._request("POST", ENDPOINTS["achievements"], json=payload, params=params)
