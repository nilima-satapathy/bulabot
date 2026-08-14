## ADDED Requirements

### Requirement: Persist core entities
The system SHALL persist users, households, memberships, inspiration items, preference profiles, planning sessions, trip plans, and feedback in a durable store (SQLite for MVP).

#### Scenario: Restart retains data
- **WHEN** the bot process restarts
- **THEN** previously paired households, confirmed reels, and chosen plans remain available

### Requirement: Inspiration item lifecycle
The system SHALL support inspiration statuses at least: `pending_analysis`, `needs_confirmation`, `confirmed`, `discarded`.

#### Scenario: Status transitions
- **WHEN** analysis completes successfully
- **THEN** status becomes `needs_confirmation` until the user confirms or discards

### Requirement: Trip plan history
The system SHALL retain generated and chosen plans with timestamps and status (`draft`, `chosen`, `done`, `abandoned`).

#### Scenario: List recent plans
- **WHEN** a user requests plan history (e.g. `/plans`)
- **THEN** the system lists recent plans with status and titles

### Requirement: Post-trip feedback
The system SHALL accept optional feedback after a trip (`done`) including rating and free text, and MUST store it linked to the plan for future preference weighting.

#### Scenario: Positive feedback
- **WHEN** a user marks a chosen plan done with a high rating and comments “loved the quiet stay”
- **THEN** the feedback is stored and available to future planning context

### Requirement: Data isolation
The system SHALL ensure one household cannot read another household’s inspiration, prefs, or plans.

#### Scenario: Cross-household access denied
- **WHEN** a user attempts to reference an inspiration id from another household
- **THEN** the system denies access and does not leak existence details beyond a generic not-found

### Requirement: Secrets not in database
The system MUST NOT store API tokens or LLM keys in the application database; secrets SHALL come from environment configuration.

#### Scenario: Config load
- **WHEN** the bot starts
- **THEN** it loads Telegram and LLM credentials from environment variables and fails fast with a clear error if required secrets are missing
