# Fantasy Football League Manager

Tool for managing a fantasy football league: fetch data from the [Fantasy Premier League API](https://fantasy.premierleague.com/) and track **betting balances** for league players.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Optional environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `FPL_BASE_URL` | FPL API base URL | `https://fantasy.premierleague.com/api` |
| `FANTASY_DB_PATH` or `DB_PATH` | DuckDB file path | `fantasy.duckdb` (in project root) |
| `FPL_LEAGUE_ID` | Classic league ID for standings sync | (none) |
| `FANTASY_INITIAL_BALANCE` | Default balance for new league players | `0` |

## Commands

Run with `python -m fantasy <command>` (or `./.venv/bin/python -m fantasy <command>`).

- **`sync`** – Full sync from FPL API (bootstrap-static, fixtures, league standings if `FPL_LEAGUE_ID` set, optional entry history).
  - `--league-id` – Override league ID.
  - `--entry-ids` – Comma-separated entry IDs to sync history for.
- **`events`** – List gameweeks from DB.
- **`standings`** – List league standings from DB (`--league-id` or `FPL_LEAGUE_ID`).
- **`players-add <entry_id> <name>`** – Add a league player (FPL entry ID + display name). Optional `--initial-balance`.
- **`players-list`** – List league players and their betting balance.
- **`balance-show`** – Show balance for `--entry-id` or `--player-id`.
- **`balance-add <delta>`** – Add (or subtract) amount. Use `--entry-id` or `--player-id`.
- **`balance-set <balance>`** – Set absolute balance. Use `--entry-id` or `--player-id`.

Example:

```bash
export FPL_LEAGUE_ID=12345
python -m fantasy sync
python -m fantasy standings
python -m fantasy players-add 98765 "Alice" --initial-balance 100
python -m fantasy balance-add -10 --entry-id 98765
```

## Data and schema

- **FPL data**: Stored in DuckDB (teams, elements, element_types, events, fixtures, league_standings, entry_history). Populated by `sync`.
- **League players**: `league_players` (id, fpl_entry_id, display_name). One row per league member.
- **Betting balances**: `betting_balances` (league_player_id, balance, updated_at). One row per league player; balance is a single current value.

## Change spec (OpenSpec)

The behaviour and implementation are specified in:

- `openspec/changes/fpl-data-fetch-and-betting-balances/`
  - **proposal.md** – Why and what (FPL data fetch + league betting balances).
  - **design.md** – Decisions (DuckDB, sync order, schema).
  - **specs/fpl-data-fetch/spec.md** – Requirements for FPL API fetch and query API.
  - **specs/league-betting-balances/spec.md** – Requirements for league players and balances.
  - **tasks.md** – Implementation checklist.

## API (Python)

Use the same modules from code:

```python
from fantasy.db import get_connection, init_db
from fantasy.fpl_client import fetch_bootstrap_static, fetch_league_standings, FPLClientError
from fantasy.sync import full_sync, get_events_as_dicts, get_league_standings
from fantasy.league import add_league_player, list_league_players, add_balance_delta, set_balance, get_balance, LeagueError
```

Interface and UI can be added later on top of this data layer.
