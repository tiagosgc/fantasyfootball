## 1. Project and DB setup

- [x] 1.1 Create Python project layout (package dir, pyproject.toml or requirements.txt, optional .env for config)
- [x] 1.2 Add DuckDB and requests (or httpx) dependencies
- [x] 1.3 Define DuckDB schema: tables for teams, elements, element_types, events, fixtures, league_standings/entries, league_players, betting_balances
- [x] 1.4 Add DB init/connection helper that creates schema if missing

## 2. FPL API client

- [x] 2.1 Implement HTTP client with configurable base URL (default FPL API)
- [x] 2.2 Implement fetch for bootstrap-static; return parsed JSON (teams, elements, element_types, events)
- [x] 2.3 Implement fetch for fixtures; return parsed JSON
- [x] 2.4 Implement fetch for league standings by league ID; return parsed JSON
- [x] 2.5 Implement fetch for entry and entry history by entry ID; return parsed JSON
- [x] 2.6 Add error handling: non-2xx and parse errors raise or return typed error, no partial overwrite of DB

## 3. Sync and persistence

- [x] 3.1 Implement bootstrap-static sync: map API response to DB rows, upsert teams, elements, element_types, events
- [x] 3.2 Implement fixtures sync: upsert fixtures by id
- [x] 3.3 Implement league standings sync for a configured league ID; persist entry/standings data
- [x] 3.4 Implement entry history sync for one or more entry IDs; persist entry info and history
- [x] 3.5 Expose "full sync" (or equivalent) that runs bootstrap → fixtures → league standings → entry history in order

## 4. Query API

- [x] 4.1 Expose function to query gameweeks (events) from DB
- [x] 4.2 Expose function to query league standings from DB for a league ID
- [x] 4.3 Expose functions to query teams, elements, fixtures as needed for UI or scripts

## 5. League players and betting balances

- [x] 5.1 Implement add league player (fpl_entry_id, display_name); enforce unique fpl_entry_id; set initial balance from config
- [x] 5.2 Implement get balance and list league players
- [x] 5.3 Implement update balance: apply delta (add/subtract) for a league player
- [x] 5.4 Implement set absolute balance for a league player; reject update if player not in league_players

## 6. Entrypoint and config

- [x] 6.1 Add sync entrypoint (e.g. `python -m fantasy sync` or script) that accepts optional config (league ID, DB path, API base URL)
- [x] 6.2 Document config (env vars or config file) for league ID, initial balance default, DB path
