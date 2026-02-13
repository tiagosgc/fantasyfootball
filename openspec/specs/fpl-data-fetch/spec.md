# FPL data fetch

## Purpose

Fetch and persist Fantasy Premier League data (bootstrap-static, fixtures, league standings, entry history) and expose a minimal Python API to run sync and query data.

## Requirements

### Requirement: Fetch bootstrap-static data from FPL API

The system SHALL fetch and persist data from `https://fantasy.premierleague.com/api/bootstrap-static/`. Persisted entities SHALL include: game settings (if needed for schema), teams (Premier League clubs), elements (players), element_types (positions), and events (gameweeks).

#### Scenario: Successful bootstrap-static sync

- **WHEN** sync is triggered for bootstrap-static
- **THEN** the client GETs the bootstrap-static URL, parses JSON, and writes teams, elements, element_types, and events into the database (upsert or replace by ID)

#### Scenario: API unreachable

- **WHEN** bootstrap-static request fails (timeout, 5xx, or non-JSON)
- **THEN** the system SHALL surface an error (exception or result type) and SHALL NOT overwrite existing DB data with partial or empty data

---

### Requirement: Fetch fixtures from FPL API

The system SHALL fetch and persist data from `https://fantasy.premierleague.com/api/fixtures/`. Each fixture SHALL be stored with at least: id, event (gameweek), team_h, team_a, kickoff_time, finished, team_h_score, team_a_score, and any identifiers needed to join to teams/events.

#### Scenario: Successful fixtures sync

- **WHEN** sync is triggered for fixtures
- **THEN** the client GETs the fixtures URL, parses JSON, and upserts fixtures into the database keyed by fixture id

#### Scenario: Fixtures API error

- **WHEN** fixtures request fails
- **THEN** the system SHALL surface an error and SHALL NOT clear or corrupt existing fixture rows

---

### Requirement: Fetch league standings for a given league ID

The system SHALL support fetching classic league standings from `https://fantasy.premierleague.com/api/league/<league_id>/standings/` (or equivalent endpoint). Persisted data SHALL include entry IDs, ranks, and total points so league players can be identified for betting balances.

#### Scenario: Successful league standings sync

- **WHEN** sync is triggered for a configured league ID
- **THEN** the client GETs the league standings URL, parses JSON, and upserts standings/entries into the database for that league

#### Scenario: Invalid or missing league ID

- **WHEN** league ID is missing or the API returns 404/error
- **THEN** the system SHALL surface an error and SHALL NOT insert empty or invalid standings

---

### Requirement: Fetch entry (manager) history for a given entry ID

The system SHALL support fetching entry summary and history from the FPL API (e.g. `entry/{id}/` and `entry/{id}/history/`) so that per-gameweek points and ranks can be stored or queried.

#### Scenario: Successful entry history sync

- **WHEN** sync is triggered for a given entry ID
- **THEN** the client GETs the entry and history URLs, parses JSON, and persists entry info and history rows (e.g. by entry_id and event/gameweek)

#### Scenario: Entry not found

- **WHEN** entry ID is invalid or API returns 404
- **THEN** the system SHALL surface an error and SHALL NOT insert placeholder or null entry data

---

### Requirement: Expose a minimal Python API to run sync and query data

The system SHALL expose a programmatic way (e.g. Python functions or a small CLI) to: (1) run full or partial sync (bootstrap-static, fixtures, league standings, entry history), and (2) query synced data (e.g. list gameweeks, teams, fixtures, league standings).

#### Scenario: Trigger full sync

- **WHEN** the caller invokes "full sync" (or equivalent) with valid config (e.g. league ID, optional entry IDs)
- **THEN** bootstrap-static, fixtures, and league standings (and optionally entry history for configured entries) are synced in a sensible order (bootstrap before fixtures/standings)

#### Scenario: Query synced gameweeks

- **WHEN** the caller queries for gameweeks (events)
- **THEN** the system returns persisted events from the database (e.g. id, name, deadline, finished)

#### Scenario: Query league standings

- **WHEN** the caller queries league standings for a stored league ID
- **THEN** the system returns persisted standings (entry_id, rank, total points, etc.) from the database
