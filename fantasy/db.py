"""DuckDB schema and connection."""

from pathlib import Path
from typing import Any

import duckdb

from fantasy.config import DB_PATH

SCHEMA_SQL = """
-- FPL bootstrap-static
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY,
    name VARCHAR,
    short_name VARCHAR,
    strength INTEGER,
    strength_overall_home INTEGER,
    strength_overall_away INTEGER,
    strength_attack_home INTEGER,
    strength_attack_away INTEGER,
    strength_defence_home INTEGER,
    strength_defence_away INTEGER,
    pulse_id INTEGER
);

CREATE TABLE IF NOT EXISTS element_types (
    id INTEGER PRIMARY KEY,
    singular_name VARCHAR,
    plural_name VARCHAR,
    short_name VARCHAR
);

CREATE TABLE IF NOT EXISTS elements (
    id INTEGER PRIMARY KEY,
    element_type INTEGER,
    team_id INTEGER,
    web_name VARCHAR,
    now_cost INTEGER,
    total_points INTEGER,
    event_points INTEGER,
    form VARCHAR,
    points_per_game VARCHAR,
    selected_by_percent VARCHAR,
    minutes INTEGER,
    goals_scored INTEGER,
    assists INTEGER,
    clean_sheets INTEGER,
    goals_conceded INTEGER,
    own_goals INTEGER,
    penalties_saved INTEGER,
    penalties_missed INTEGER,
    yellow_cards INTEGER,
    red_cards INTEGER,
    saves INTEGER,
    bonus INTEGER,
    bps INTEGER
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    name VARCHAR,
    deadline_time TIMESTAMP,
    average_entry_score INTEGER,
    finished BOOLEAN,
    data_checked BOOLEAN,
    highest_scoring_entry INTEGER,
    deadline_time_epoch INTEGER,
    deadline_time_game_offset INTEGER,
    highest_score INTEGER,
    is_previous BOOLEAN,
    is_current BOOLEAN,
    is_next BOOLEAN
);

-- FPL fixtures
CREATE TABLE IF NOT EXISTS fixtures (
    id INTEGER PRIMARY KEY,
    code INTEGER,
    event INTEGER,
    kickoff_time TIMESTAMP,
    team_h INTEGER,
    team_a INTEGER,
    team_h_score INTEGER,
    team_a_score INTEGER,
    finished BOOLEAN,
    minutes INTEGER,
    started BOOLEAN,
    team_h_difficulty INTEGER,
    team_a_difficulty INTEGER
);

-- League standings (classic league)
CREATE TABLE IF NOT EXISTS league_standings (
    league_id BIGINT NOT NULL,
    entry_id BIGINT NOT NULL,
    entry_name VARCHAR,
    player_name VARCHAR,
    rank INTEGER,
    total INTEGER,
    event_total INTEGER,
    PRIMARY KEY (league_id, entry_id)
);

-- Entry history (per gameweek)
CREATE TABLE IF NOT EXISTS entry_history (
    entry_id BIGINT NOT NULL,
    event INTEGER NOT NULL,
    points INTEGER,
    total_points INTEGER,
    rank INTEGER,
    rank_sort INTEGER,
    overall_rank INTEGER,
    bank INTEGER,
    value INTEGER,
    event_transfers INTEGER,
    event_transfers_cost INTEGER,
    points_on_bench INTEGER,
    PRIMARY KEY (entry_id, event)
);

-- League players (our entity, linked to FPL entry)
CREATE TABLE IF NOT EXISTS league_players (
    id INTEGER PRIMARY KEY,
    fpl_entry_id BIGINT NOT NULL UNIQUE,
    display_name VARCHAR NOT NULL,
    created_at TIMESTAMP DEFAULT current_timestamp
);

-- Betting balance per league player
CREATE TABLE IF NOT EXISTS betting_balances (
    league_player_id INTEGER PRIMARY KEY REFERENCES league_players(id),
    balance DECIMAL(12, 2) NOT NULL DEFAULT 0,
    updated_at TIMESTAMP DEFAULT current_timestamp
);
"""


def get_connection(path: Path | str | None = None) -> duckdb.DuckDBPyConnection:
    """Return a DuckDB connection, creating the DB file if needed."""
    p = path or DB_PATH
    conn = duckdb.connect(str(p))
    conn.execute(SCHEMA_SQL)
    return conn


def init_db(path: Path | str | None = None) -> None:
    """Ensure DB file and schema exist."""
    get_connection(path).close()


def run_many(
    conn: duckdb.DuckDBPyConnection,
    table: str,
    rows: list[dict[str, Any]],
    key_columns: list[str],
    replace: bool = True,
) -> int:
    """Upsert rows into a table. key_columns define the unique key for conflict."""
    if not rows:
        return 0
    cols = list(rows[0].keys())
    cols_str = ", ".join(cols)
    placeholders = ", ".join("?" for _ in cols)
    if replace:
        # DuckDB: use INSERT OR REPLACE / ON CONFLICT
        # DuckDB 0.10: INSERT ... ON CONFLICT (key) DO UPDATE
        key_str = ", ".join(key_columns)
        updates = ", ".join(f"{c} = excluded.{c}" for c in cols if c not in key_columns)
        sql = f"""
            INSERT INTO {table} ({cols_str})
            VALUES ({placeholders})
            ON CONFLICT ({key_str}) DO UPDATE SET {updates}
        """
    else:
        sql = f"INSERT OR REPLACE INTO {table} ({cols_str}) VALUES ({placeholders})"
    for row in rows:
        conn.execute(sql, [row.get(c) for c in cols])
    return len(rows)
