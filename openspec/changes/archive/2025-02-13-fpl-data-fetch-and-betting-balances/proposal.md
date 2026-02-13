## Why

League managers need a single place to pull Fantasy Premier League (FPL) data and track in-league betting (e.g. side bets between friends). Right now there is no shared data layer or betting ledger; building one will enable a future UI and consistent gameweek/squad/standings data.

## What Changes

- **FPL data fetching**: Python client and sync that pulls from the public Fantasy Premier League API (`https://fantasy.premierleague.com/api/`) and persists core entities (gameweeks, teams, players/elements, fixtures, league standings, entry history).
- **League betting balances**: Store a list of league players (FPL entry IDs + display names) and per-player betting balance. Support initial balance and balance updates (e.g. settle bets). No full bet history or odds in this change.
- **Storage**: Use a local database (DuckDB or Postgres) for all persisted data; schema and migrations as needed.

## Capabilities

### New Capabilities

- `fpl-data-fetch`: Fetch and persist bootstrap-static (teams, elements, events), fixtures, and league/entry data from the FPL API. Expose a minimal Python API to trigger sync and query synced data.
- `league-betting-balances`: Manage a list of league players (linked to FPL entry IDs) and each player’s betting balance (single current balance, with ability to add/update).

### Modified Capabilities

- _(none)_

## Impact

- New Python package or module for FPL API client and sync.
- New DB schema (DuckDB or Postgres): tables for gameweeks, teams, elements, fixtures, leagues, entries, league_players, betting_balances.
- No changes to existing services; this is greenfield. Optional env/config for API base URL and DB path/connection.
