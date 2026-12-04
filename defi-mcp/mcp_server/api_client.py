"""HTTPX client for the museum REST API. The MCP server talks to Django only through this.

Configuration (environment variables):
  MUSEUM_API_BASE_URL  default http://127.0.0.1:8000/api/mcp/
  MUSEUM_API_TOKEN     service token sent as "Authorization: Bearer ..." (must match Django's)
  MUSEUM_API_TIMEOUT   seconds, default 15
If the routes change, only ENDPOINTS needs editing.
"""

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8000/api/mcp/"
DEV_TOKEN = "dev-museum-token"  # same development default as MCP/django_settings.py

ENDPOINTS = {
    "overview": "overview/",
    "achievements": "achievements/",
    "achievement": "achievements/{id}/",
    "compare": "achievements/compare/",
    "graph": "graph/",
    "visits": "visits/",
    "activities": "activities/",
    "proposals": "proposals/",
    "contributions": "achievements/{id}/contributions/",
}


class MuseumAPIError(Exception):
    """An error whose message is safe and useful to show to the AI client."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _flatten(errors: Any, prefix: str = "") -> list[str]:
    """{"questions": {"question 1": "..."}} -> ["questions.question 1: ..."]."""
    if isinstance(errors, dict):
        return [line for k, v in errors.items() for line in _flatten(v, f"{prefix}.{k}" if prefix else str(k))]
    if isinstance(errors, list):
        if all(isinstance(e, str) for e in errors):
            return [f"{prefix}: {' '.join(errors)}" if prefix else " ".join(errors)]
        return [line for i, e in enumerate(errors) for line in _flatten(e, f"{prefix}[{i}]")]
    return [f"{prefix}: {errors}" if prefix else str(errors)]


def _params(**values) -> dict:
    """Drops empty values; joins lists with commas (the API accepts ?x=a,b)."""
    out = {}
    for key, value in values.items():
        if value is None or value == "" or value == []:
            continue
        out[key] = ",".join(map(str, value)) if isinstance(value, list) else value
    return out


class MuseumAPI:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: float | None = None):
        base_url = base_url or os.environ.get("MUSEUM_API_BASE_URL", DEFAULT_BASE_URL)
        self.base_url = base_url if base_url.endswith("/") else base_url + "/"
        self.token = token if token is not None else os.environ.get("MUSEUM_API_TOKEN", DEV_TOKEN)
        self.timeout = timeout or float(os.environ.get("MUSEUM_API_TIMEOUT", "15"))

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        headers = {"Accept": "application/json", "User-Agent": "musee2046-mcp"}
        if self.token and method != "GET":
            headers["Authorization"] = f"Bearer {self.token}"
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=headers) as client:
            try:
                response = await client.request(method, path, **kwargs)
            except httpx.ConnectError as exc:
                raise MuseumAPIError(f"Cannot reach the museum API at {self.base_url}. Is Django running?") from exc
            except httpx.TimeoutException as exc:
                raise MuseumAPIError("The museum API did not answer in time. Try again in a moment.") from exc
            except httpx.HTTPError as exc:
                raise MuseumAPIError(f"HTTP error while calling the museum API: {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = {}
        if response.is_error:
            message = data.get("error") if isinstance(data, dict) else None
            message = message or f"HTTP {response.status_code}"
            if isinstance(data, dict) and data.get("fields"):
                message += " " + "; ".join(_flatten(data["fields"]))
            if response.status_code in (401, 403):
                message += " (Check that MUSEUM_API_TOKEN is the same for Django and the MCP server.)"
            if response.status_code == 429:
                message = "Too many write requests: the museum API rate limit was reached. Try again later."
            raise MuseumAPIError(f"The museum API refused the request ({response.status_code}): {message}",
                                 response.status_code)
        return data

    # Reads
    async def overview(self) -> dict:
        return await self._request("GET", ENDPOINTS["overview"])

    async def search(self, **filters) -> dict:
        return await self._request("GET", ENDPOINTS["achievements"], params=_params(**filters))

    async def get_achievement(self, achievement_id: str) -> dict:
        return await self._request("GET", ENDPOINTS["achievement"].format(id=achievement_id))

    async def compare(self, ids: list[str]) -> dict:
        return await self._request("GET", ENDPOINTS["compare"], params=_params(ids=ids))

    async def graph(self, **filters) -> dict:
        return await self._request("GET", ENDPOINTS["graph"], params=_params(**filters))

    # Writes (?dry_run=1 validates and previews without saving)
    async def _post(self, path: str, payload: dict, dry_run: bool) -> dict:
        return await self._request("POST", path, json=payload, params={"dry_run": "1"} if dry_run else None)

    async def create_visit(self, payload: dict, dry_run: bool = False) -> dict:
        return await self._post(ENDPOINTS["visits"], payload, dry_run)

    async def create_activity(self, payload: dict, dry_run: bool = False) -> dict:
        return await self._post(ENDPOINTS["activities"], payload, dry_run)

    async def propose(self, payload: dict, dry_run: bool = False) -> dict:
        return await self._post(ENDPOINTS["proposals"], payload, dry_run)

    async def contribute(self, achievement_id: str, payload: dict, dry_run: bool = False) -> dict:
        return await self._post(ENDPOINTS["contributions"].format(id=achievement_id), payload, dry_run)
