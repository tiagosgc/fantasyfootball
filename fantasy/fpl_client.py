"""Thin client for the Fantasy Premier League public API."""

from __future__ import annotations

import json
from typing import Any

import requests

from fantasy.config import FPL_BASE_URL


class FPLClientError(Exception):
    """Raised when an FPL API request fails or response is invalid."""


def _get(url: str, base_url: str = FPL_BASE_URL) -> Any:
    """GET JSON from a path (relative to base_url). Raises FPLClientError on failure."""
    full = f"{base_url.rstrip('/')}/{url.lstrip('/')}" if url.startswith("/") else f"{base_url}/{url}"
    try:
        r = requests.get(full, timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise FPLClientError(f"Request failed: {e}") from e
    except json.JSONDecodeError as e:
        raise FPLClientError(f"Invalid JSON: {e}") from e


def fetch_bootstrap_static(base_url: str = FPL_BASE_URL) -> dict[str, Any]:
    """Fetch bootstrap-static: teams, elements, element_types, events."""
    data = _get("bootstrap-static/", base_url=base_url)
    if not isinstance(data, dict):
        raise FPLClientError("bootstrap-static did not return an object")
    return data


def fetch_fixtures(base_url: str = FPL_BASE_URL) -> list[dict[str, Any]]:
    """Fetch all fixtures."""
    data = _get("fixtures/", base_url=base_url)
    if not isinstance(data, list):
        raise FPLClientError("fixtures did not return a list")
    return data


def fetch_league_standings(league_id: int | str, base_url: str = FPL_BASE_URL) -> dict[str, Any]:
    """Fetch classic league standings. league_id is the classic league ID."""
    data = _get(f"leagues-classic/{league_id}/standings/", base_url=base_url)
    if not isinstance(data, dict):
        raise FPLClientError("league standings did not return an object")
    return data


def fetch_entry(entry_id: int | str, base_url: str = FPL_BASE_URL) -> dict[str, Any]:
    """Fetch single entry (manager) summary."""
    data = _get(f"entry/{entry_id}/", base_url=base_url)
    if not isinstance(data, dict):
        raise FPLClientError("entry did not return an object")
    return data


def fetch_entry_history(entry_id: int | str, base_url: str = FPL_BASE_URL) -> dict[str, Any]:
    """Fetch entry history (current/past seasons and gameweeks)."""
    data = _get(f"entry/{entry_id}/history/", base_url=base_url)
    if not isinstance(data, dict):
        raise FPLClientError("entry history did not return an object")
    return data
