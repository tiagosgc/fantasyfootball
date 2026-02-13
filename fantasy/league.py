"""League players and betting balances."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import duckdb

from fantasy.config import DB_PATH, INITIAL_BALANCE
from fantasy.db import get_connection


class LeagueError(Exception):
    """Raised when a league/betting operation is invalid."""


def add_league_player(
    fpl_entry_id: int,
    display_name: str,
    initial_balance: float | Decimal | None = None,
    conn: duckdb.DuckDBPyConnection | None = None,
) -> int:
    """
    Add a league player. Returns the new league_player id.
    Raises LeagueError if fpl_entry_id already exists.
    """
    balance = initial_balance if initial_balance is not None else INITIAL_BALANCE
    own = conn is None
    if own:
        conn = get_connection()
    try:
        # Check duplicate
        r = conn.execute(
            "SELECT id FROM league_players WHERE fpl_entry_id = ?",
            [fpl_entry_id],
        ).fetchone()
        if r:
            raise LeagueError(f"League player with FPL entry ID {fpl_entry_id} already exists")
        # Next id
        next_id = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM league_players").fetchone()[0]
        conn.execute(
            "INSERT INTO league_players (id, fpl_entry_id, display_name) VALUES (?, ?, ?)",
            [next_id, fpl_entry_id, display_name],
        )
        conn.execute(
            "INSERT INTO betting_balances (league_player_id, balance) VALUES (?, ?)",
            [next_id, float(balance)],
        )
        return next_id
    finally:
        if own:
            conn.close()


def list_league_players(conn: duckdb.DuckDBPyConnection | None = None) -> list[dict[str, Any]]:
    """Return all league players with their balance."""
    own = conn is None
    if own:
        conn = get_connection()
    try:
        r = conn.execute("""
            SELECT p.id, p.fpl_entry_id, p.display_name, p.created_at, b.balance, b.updated_at
            FROM league_players p
            JOIN betting_balances b ON b.league_player_id = p.id
            ORDER BY p.id
        """)
        cols = [d[0] for d in r.description]
        return [dict(zip(cols, row)) for row in r.fetchall()]
    finally:
        if own:
            conn.close()


def get_balance(
    league_player_id: int | None = None,
    fpl_entry_id: int | None = None,
    conn: duckdb.DuckDBPyConnection | None = None,
) -> Decimal | None:
    """Return current balance for a league player (by id or fpl_entry_id)."""
    if league_player_id is None and fpl_entry_id is None:
        return None
    own = conn is None
    if own:
        conn = get_connection()
    try:
        if league_player_id is not None:
            r = conn.execute("SELECT balance FROM betting_balances WHERE league_player_id = ?", [league_player_id]).fetchone()
        else:
            r = conn.execute(
                "SELECT b.balance FROM betting_balances b JOIN league_players p ON p.id = b.league_player_id WHERE p.fpl_entry_id = ?",
                [fpl_entry_id],
            ).fetchone()
        return Decimal(str(r[0])) if r else None
    finally:
        if own:
            conn.close()


def add_balance_delta(
    delta: float | Decimal,
    league_player_id: int | None = None,
    fpl_entry_id: int | None = None,
    conn: duckdb.DuckDBPyConnection | None = None,
) -> Decimal:
    """
    Add delta to a league player's balance. Returns new balance.
    Raises LeagueError if player not found.
    """
    if league_player_id is None and fpl_entry_id is None:
        raise LeagueError("Provide league_player_id or fpl_entry_id")
    own = conn is None
    if own:
        conn = get_connection()
    try:
        if fpl_entry_id is not None:
            pid = conn.execute("SELECT id FROM league_players WHERE fpl_entry_id = ?", [fpl_entry_id]).fetchone()
            if not pid:
                raise LeagueError(f"No league player with FPL entry ID {fpl_entry_id}")
            league_player_id = pid[0]
        cur = conn.execute("SELECT balance FROM betting_balances WHERE league_player_id = ?", [league_player_id]).fetchone()
        if not cur:
            raise LeagueError(f"No betting balance for league_player_id {league_player_id}")
        new_balance = float(cur[0]) + float(delta)
        conn.execute(
            "UPDATE betting_balances SET balance = ?, updated_at = current_timestamp WHERE league_player_id = ?",
            [new_balance, league_player_id],
        )
        return Decimal(str(new_balance))
    finally:
        if own:
            conn.close()


def set_balance(
    balance: float | Decimal,
    league_player_id: int | None = None,
    fpl_entry_id: int | None = None,
    conn: duckdb.DuckDBPyConnection | None = None,
) -> Decimal:
    """
    Set a league player's balance to an absolute value. Returns new balance.
    Raises LeagueError if player not found.
    """
    if league_player_id is None and fpl_entry_id is None:
        raise LeagueError("Provide league_player_id or fpl_entry_id")
    own = conn is None
    if own:
        conn = get_connection()
    try:
        if fpl_entry_id is not None:
            pid = conn.execute("SELECT id FROM league_players WHERE fpl_entry_id = ?", [fpl_entry_id]).fetchone()
            if not pid:
                raise LeagueError(f"No league player with FPL entry ID {fpl_entry_id}")
            league_player_id = pid[0]
        affected = conn.execute(
            "UPDATE betting_balances SET balance = ?, updated_at = current_timestamp WHERE league_player_id = ?",
            [float(balance), league_player_id],
        ).fetchone()
        if affected is None:
            # DuckDB execute returns None for UPDATE; check row count or do a select
            r = conn.execute("SELECT balance FROM betting_balances WHERE league_player_id = ?", [league_player_id]).fetchone()
            if not r:
                raise LeagueError(f"No league player with id {league_player_id}")
        return Decimal(str(balance))
    finally:
        if own:
            conn.close()
