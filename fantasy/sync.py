"""Sync FPL API data into the local database."""

from __future__ import annotations

from typing import Any

import duckdb

from fantasy.config import FPL_BASE_URL, LEAGUE_ID
from fantasy.db import get_connection, run_many
from fantasy.fpl_client import (
    FPLClientError,
    fetch_bootstrap_static,
    fetch_entry,
    fetch_entry_history,
    fetch_fixtures,
    fetch_league_standings,
)


# Subset of fields we persist (must match DB columns)
TEAM_COLS = [
    "id", "name", "short_name", "strength", "strength_overall_home", "strength_overall_away",
    "strength_attack_home", "strength_attack_away", "strength_defence_home", "strength_defence_away",
    "pulse_id",
]
ELEMENT_TYPE_COLS = ["id", "singular_name", "plural_name", "short_name"]
ELEMENT_COLS = [
    "id", "element_type", "team_id", "web_name", "now_cost", "total_points", "event_points",
    "form", "points_per_game", "selected_by_percent", "minutes", "goals_scored", "assists",
    "clean_sheets", "goals_conceded", "own_goals", "penalties_saved", "penalties_missed",
    "yellow_cards", "red_cards", "saves", "bonus", "bps",
]
EVENT_COLS = [
    "id", "name", "deadline_time", "average_entry_score", "finished", "data_checked",
    "highest_scoring_entry", "deadline_time_epoch", "deadline_time_game_offset", "highest_score",
    "is_previous", "is_current", "is_next",
]
FIXTURE_COLS = [
    "id", "code", "event", "kickoff_time", "team_h", "team_a", "team_h_score", "team_a_score",
    "finished", "minutes", "started", "team_h_difficulty", "team_a_difficulty",
]


def _row(d: dict[str, Any], columns: list[str], renames: dict[str, str] | None = None) -> dict[str, Any]:
    renames = renames or {}
    out = {}
    for c in columns:
        key = renames.get(c, c)
        out[c] = d.get(key) if key in d else d.get(c)
    return out


def sync_bootstrap_static(conn: duckdb.DuckDBPyConnection, base_url: str = FPL_BASE_URL) -> None:
    """Fetch and persist teams, element_types, elements, events. Raises on API error."""
    data = fetch_bootstrap_static(base_url=base_url)
    teams = data.get("teams") or []
    element_types = data.get("element_types") or []
    elements = data.get("elements") or []
    events = data.get("events") or []

    # API uses "team" for team_id in elements
    for row in teams:
        r = _row(row, TEAM_COLS)
        run_many(conn, "teams", [r], ["id"])

    for row in element_types:
        r = _row(row, ELEMENT_TYPE_COLS)
        run_many(conn, "element_types", [r], ["id"])

    for row in elements:
        r = _row(row, ELEMENT_COLS, renames={"team": "team_id"})
        if "team_id" not in r and "team" in row:
            r["team_id"] = row["team"]
        run_many(conn, "elements", [r], ["id"])

    for row in events:
        r = _row(row, EVENT_COLS)
        run_many(conn, "events", [r], ["id"])


def sync_fixtures(conn: duckdb.DuckDBPyConnection, base_url: str = FPL_BASE_URL) -> None:
    """Fetch and persist fixtures."""
    data = fetch_fixtures(base_url=base_url)
    rows = []
    for f in data:
        r = _row(f, FIXTURE_COLS)
        rows.append(r)
    for r in rows:
        run_many(conn, "fixtures", [r], ["id"])


def sync_league_standings(
    conn: duckdb.DuckDBPyConnection,
    league_id: int | str,
    base_url: str = FPL_BASE_URL,
) -> None:
    """Fetch and persist standings for a classic league."""
    data = fetch_league_standings(league_id, base_url=base_url)
    results = data.get("standings", {}).get("results") if isinstance(data.get("standings"), dict) else data.get("results") or []
    rows = []
    for r in results:
        entry = r.get("entry") or r.get("id")
        if entry is None:
            continue
        rows.append({
            "league_id": int(league_id),
            "entry_id": int(entry),
            "entry_name": r.get("entry_name") or r.get("name") or "",
            "player_name": r.get("player_name") or r.get("entry_name") or "",
            "rank": r.get("rank"),
            "total": r.get("total"),
            "event_total": r.get("event_total"),
        })
    for row in rows:
        run_many(conn, "league_standings", [row], ["league_id", "entry_id"])


def sync_entry_history(
    conn: duckdb.DuckDBPyConnection,
    entry_id: int | str,
    base_url: str = FPL_BASE_URL,
) -> None:
    """Fetch and persist entry history (gameweek history) for one entry."""
    hist = fetch_entry_history(entry_id, base_url=base_url)
    current = hist.get("current") or []
    rows = []
    for h in current:
        rows.append({
            "entry_id": int(entry_id),
            "event": h.get("event"),
            "points": h.get("points"),
            "total_points": h.get("total_points"),
            "rank": h.get("rank"),
            "rank_sort": h.get("rank_sort"),
            "overall_rank": h.get("overall_rank"),
            "bank": h.get("bank"),
            "value": h.get("value"),
            "event_transfers": h.get("event_transfers"),
            "event_transfers_cost": h.get("event_transfers_cost"),
            "points_on_bench": h.get("points_on_bench"),
        })
    for row in rows:
        if row["event"] is not None:
            run_many(conn, "entry_history", [row], ["entry_id", "event"])


def full_sync(
    conn: duckdb.DuckDBPyConnection | None = None,
    league_id: str | int | None = None,
    entry_ids: list[int | str] | None = None,
    base_url: str = FPL_BASE_URL,
) -> None:
    """
    Run full sync: bootstrap-static, fixtures, league standings (if league_id),
    then entry history for each entry_id. Does not close conn.
    """
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    try:
        sync_bootstrap_static(conn, base_url=base_url)
        sync_fixtures(conn, base_url=base_url)
        lid = league_id or LEAGUE_ID
        if lid:
            sync_league_standings(conn, lid, base_url=base_url)
        for eid in entry_ids or []:
            sync_entry_history(conn, eid, base_url=base_url)
    finally:
        if own_conn:
            conn.close()


# --- Query API (spec: expose functions to query synced data)

def get_events(conn: duckdb.DuckDBPyConnection | None = None) -> list[dict[str, Any]]:
    """Return persisted gameweeks (events)."""
    if conn is None:
        conn = get_connection()
    try:
        return conn.execute(
            "SELECT id, name, deadline_time, finished, is_current, is_next FROM events ORDER BY id"
        ).fetchall()
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def get_events_as_dicts(conn: duckdb.DuckDBPyConnection | None = None) -> list[dict[str, Any]]:
    """Return persisted gameweeks as list of dicts."""
    own = conn is None
    if own:
        conn = get_connection()
    try:
        r = conn.execute(
            "SELECT id, name, deadline_time, finished, is_current, is_next FROM events ORDER BY id"
        )
        cols = [d[0] for d in r.description]
        return [dict(zip(cols, row)) for row in r.fetchall()]
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass


def get_league_standings(
    league_id: int | str,
    conn: duckdb.DuckDBPyConnection | None = None,
) -> list[dict[str, Any]]:
    """Return persisted standings for a league."""
    own = conn is None
    if own:
        conn = get_connection()
    try:
        r = conn.execute(
            "SELECT entry_id, entry_name, player_name, rank, total, event_total FROM league_standings WHERE league_id = ? ORDER BY rank",
            [int(league_id)],
        )
        cols = [d[0] for d in r.description]
        return [dict(zip(cols, row)) for row in r.fetchall()]
    finally:
        if own:
            try:
                conn.close()
            except Exception:
                pass
