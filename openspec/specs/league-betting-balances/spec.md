# League betting balances

## Purpose

Store league players linked to FPL entry IDs and maintain a single betting balance per player, with support for add/set updates.

## Requirements

### Requirement: Store league players linked to FPL entry IDs

The system SHALL store a list of league players. Each league player SHALL have an FPL entry ID (integer from FPL API) and a display name. The same entry ID SHALL NOT appear more than once in the league players list.

#### Scenario: Add a league player

- **WHEN** a league player is added with a valid FPL entry ID and display name
- **THEN** the system persists the player and SHALL allow querying that player by entry ID or display name

#### Scenario: Reject duplicate entry ID

- **WHEN** a league player is added with an FPL entry ID that already exists in the league
- **THEN** the system SHALL reject the operation (e.g. unique constraint or explicit check) and SHALL NOT create a second row for the same entry ID

---

### Requirement: Maintain a single betting balance per league player

The system SHALL maintain one current betting balance per league player. Balance SHALL be a numeric value (e.g. decimal or integer currency units). New league players SHALL get an initial balance (configurable, e.g. 0 or a league default).

#### Scenario: Initial balance for new player

- **WHEN** a new league player is added
- **THEN** the system SHALL set that player's betting balance to the configured initial value (e.g. 0 or 100)

#### Scenario: Query current balance

- **WHEN** the caller requests the balance for a league player (by entry ID or internal id)
- **THEN** the system returns that player's current betting balance

---

### Requirement: Update betting balance (add or set)

The system SHALL allow updating a league player's betting balance: either by applying a delta (add/subtract) or by setting an absolute value. Updates SHALL be persisted immediately.

#### Scenario: Add delta to balance

- **WHEN** the caller applies a delta (e.g. +10 or -5) to a league player's balance
- **THEN** the system SHALL update the stored balance by that amount and return or persist the new balance

#### Scenario: Set absolute balance

- **WHEN** the caller sets a league player's balance to an absolute value (e.g. "reset to 100")
- **THEN** the system SHALL set that player's balance to the given value and persist it

#### Scenario: Update for non-existent player

- **WHEN** the caller attempts to update balance for an entry ID that is not in the league players list
- **THEN** the system SHALL reject the operation (e.g. raise error or return failure) and SHALL NOT create a new player or balance row
