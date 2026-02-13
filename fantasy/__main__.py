"""CLI entrypoint: sync and league/betting helpers."""

from __future__ import annotations

import argparse
import os
import sys

from pathlib import Path

from fantasy import config as fantasy_config
from fantasy.config import DB_PATH, INITIAL_BALANCE, LEAGUE_ID
from fantasy.db import get_connection, init_db
from fantasy.league import (
    LeagueError,
    add_balance_delta,
    add_league_player,
    get_balance,
    list_league_players,
    set_balance,
)
from fantasy.sync import full_sync, get_events_as_dicts, get_league_standings


def _cmd_sync(args: argparse.Namespace) -> int:
    league_id = args.league_id or os.environ.get("FPL_LEAGUE_ID") or LEAGUE_ID
    entry_ids = []
    if args.entry_ids:
        entry_ids = [int(x) for x in args.entry_ids.split(",")]
    conn = get_connection()
    try:
        full_sync(conn=conn, league_id=league_id or None, entry_ids=entry_ids or None)
        print("Sync completed.")
    except Exception as e:
        print(f"Sync failed: {e}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


def _cmd_events(_: argparse.Namespace) -> int:
    for ev in get_events_as_dicts():
        print(ev)
    return 0


def _cmd_standings(args: argparse.Namespace) -> int:
    league_id = args.league_id or LEAGUE_ID
    if not league_id:
        print("Set FPL_LEAGUE_ID or pass --league-id", file=sys.stderr)
        return 1
    for row in get_league_standings(int(league_id)):
        print(row)
    return 0


def _cmd_players_add(args: argparse.Namespace) -> int:
    try:
        pid = add_league_player(
            fpl_entry_id=int(args.entry_id),
            display_name=args.name,
            initial_balance=float(args.initial_balance) if args.initial_balance is not None else None,
        )
        print(f"Added league player id={pid}")
    except LeagueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


def _cmd_players_list(_: argparse.Namespace) -> int:
    for p in list_league_players():
        print(p)
    return 0


def _cmd_balance_add(args: argparse.Namespace) -> int:
    try:
        new_bal = add_balance_delta(
            delta=float(args.delta),
            fpl_entry_id=int(args.entry_id) if args.entry_id is not None else None,
            league_player_id=int(args.player_id) if args.player_id is not None else None,
        )
        print(f"New balance: {new_bal}")
    except LeagueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


def _cmd_balance_set(args: argparse.Namespace) -> int:
    try:
        set_balance(
            balance=float(args.balance),
            fpl_entry_id=int(args.entry_id) if args.entry_id is not None else None,
            league_player_id=int(args.player_id) if args.player_id is not None else None,
        )
        print(f"Balance set to {args.balance}")
    except LeagueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


def _cmd_balance_show(args: argparse.Namespace) -> int:
    bal = get_balance(
        fpl_entry_id=int(args.entry_id) if args.entry_id is not None else None,
        league_player_id=int(args.player_id) if args.player_id is not None else None,
    )
    if bal is None:
        print("Player not found or no balance.", file=sys.stderr)
        return 1
    print(bal)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="fantasy", description="Fantasy league manager: FPL sync and betting balances")
    parser.add_argument("--db", default=None, help="DuckDB file path (default: FANTASY_DB_PATH or fantasy.duckdb)")
    sub = parser.add_subparsers(dest="command", help="Command")

    # sync
    p_sync = sub.add_parser("sync", help="Full sync from FPL API")
    p_sync.add_argument("--league-id", type=str, help="Classic league ID (or FPL_LEAGUE_ID)")
    p_sync.add_argument("--entry-ids", type=str, help="Comma-separated entry IDs for history sync")
    p_sync.set_defaults(func=_cmd_sync)

    # events
    p_ev = sub.add_parser("events", help="List gameweeks from DB")
    p_ev.set_defaults(func=_cmd_events)

    # standings
    p_stand = sub.add_parser("standings", help="List league standings from DB")
    p_stand.add_argument("--league-id", type=str, help="Classic league ID (or FPL_LEAGUE_ID)")
    p_stand.set_defaults(func=_cmd_standings)

    # players add
    p_add = sub.add_parser("players-add", help="Add a league player")
    p_add.add_argument("entry_id", type=int, help="FPL entry ID")
    p_add.add_argument("name", type=str, help="Display name")
    p_add.add_argument("--initial-balance", type=float, default=None, help=f"Initial balance (default: {INITIAL_BALANCE})")
    p_add.set_defaults(func=_cmd_players_add)

    # players list
    p_list = sub.add_parser("players-list", help="List league players and balances")
    p_list.set_defaults(func=_cmd_players_list)

    # balance add
    p_bal_add = sub.add_parser("balance-add", help="Add delta to a player's balance")
    p_bal_add.add_argument("delta", type=float, help="Amount to add (negative to subtract)")
    p_bal_add.add_argument("--entry-id", type=int, help="FPL entry ID")
    p_bal_add.add_argument("--player-id", type=int, help="League player id (alternative to entry-id)")
    p_bal_add.set_defaults(func=_cmd_balance_add)

    # balance set
    p_bal_set = sub.add_parser("balance-set", help="Set a player's balance to a value")
    p_bal_set.add_argument("balance", type=float, help="New balance")
    p_bal_set.add_argument("--entry-id", type=int, help="FPL entry ID")
    p_bal_set.add_argument("--player-id", type=int, help="League player id")
    p_bal_set.set_defaults(func=_cmd_balance_set)

    # balance show
    p_bal_show = sub.add_parser("balance-show", help="Show a player's balance")
    p_bal_show.add_argument("--entry-id", type=int, help="FPL entry ID")
    p_bal_show.add_argument("--player-id", type=int, help="League player id")
    p_bal_show.set_defaults(func=_cmd_balance_show)

    args = parser.parse_args()
    if getattr(args, "db", None) is not None:
        fantasy_config.DB_PATH = Path(args.db)
    if not args.command:
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
