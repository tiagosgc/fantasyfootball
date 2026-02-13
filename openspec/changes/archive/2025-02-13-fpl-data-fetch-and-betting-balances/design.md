## Context

Greenfield fantasy league tool: no existing codebase for FPL or betting. Public FPL API is read-only, JSON-over-HTTP; no auth required for bootstrap-static, fixtures, league standings, or entry endpoints. We need a local store for synced data and for league-specific betting state (players + balances). Future UI will consume this data.

## Goals / Non-Goals

**Goals:**

- Reliable fetch and persist of FPL bootstrap-static, fixtures, league standings, and entry history.
- Single source of truth for “league players” and their betting balance.
- Use one database (DuckDB or Postgres) for both FPL and betting data; simple schema and Python API.

**Non-Goals:**

- Full bet history, odds, or bet lifecycle (place/settle/cancel) in this change.
- Authentication or multi-tenancy; single league/config is enough for now.
- Real-time or streaming sync; on-demand sync is sufficient.

## Decisions

### Database: DuckDB

- **Choice**: DuckDB as the default store (single file, e.g. `fantasy.duckdb`).
- **Rationale**: No server, easy to version/backup, excellent Python support, SQL and analytics-friendly. Fits “local tool” and future UI that may run on same machine.
- **Alternative**: Postgres for multi-user or remote access; can add later behind an abstraction (e.g. repository or connection factory) if needed.

### FPL API client

- **Choice**: Thin Python client using `requests` (or `httpx`) that GETs known endpoints and returns parsed JSON. No SDK dependency; endpoints are stable and documented by community.
- **Endpoints**: `bootstrap-static`, `fixtures`, `league/{id}/standings`, `entry/{id}`, `entry/{id}/history`. Base URL configurable (default `https://fantasy.premierleague.com/api`).
- **Error handling**: On non-2xx or parse error, raise or return a typed error; do not overwrite DB with empty/partial payloads.

### Sync order and idempotency

- **Choice**: Sync bootstrap-static first (teams, elements, events), then fixtures, then league standings, then entry history. Use upsert-by-ID so re-runs are idempotent.
- **Rationale**: Fixtures and standings reference team IDs and event IDs; entries reference events. Avoids FK or logical ordering issues.

### League players and betting balance schema

- **Choice**: Two concepts: (1) `league_players`: id (PK), fpl_entry_id (unique), display_name, created_at; (2) `betting_balances`: league_player_id (FK), balance (numeric), updated_at. One row per league player in each table; balance updates in place.
- **Rationale**: Keeps FPL “entry” (from API) separate from “league player” (our entity). Betting balance is a single current value; no ledger in this change.

### Initial balance

- **Choice**: Configurable default (e.g. 0 or 100) when adding a league player; stored in config or as a constant.
- **Rationale**: Spec says “configurable”; avoids hardcoding and allows “start with 100 points” leagues.

## Risks / Trade-offs

- **[FPL API rate limits / blocking]** → Use a single sync flow, no aggressive polling; optional small delay between entry-history requests if many entries.
- **[DuckDB file lock]** → Single process write; future UI or multiple workers would need a single “sync” process or switch to Postgres.
- **[League ID / entry IDs wrong]** → Validate with API (e.g. 404) and fail fast; do not persist invalid IDs.
- **[Balance precision]** → Store as DECIMAL or equivalent to avoid float rounding; currency can be integer cents or a fixed decimal scale.

## Migration Plan

- New project layout: e.g. `src/` or `fantasy/` for Python package, `scripts/` or `cli` for sync entrypoint, single DuckDB file created on first run.
- No existing data to migrate. Schema created via SQL (DDL) or ORM migrations; initial version can be a single schema file applied on startup if DB empty.
- Rollback: replace DuckDB file from backup or re-sync from API; betting balances are application data so backup/export recommended if critical.

## Open Questions

- Whether to support multiple leagues (multiple league IDs and per-league player lists) in the same DB: can be deferred; single league is enough for first version.
- Export/import of betting balances for backup: can be a follow-up task.
