## ADDED Requirements

### Requirement: Ranked weekend options
The system SHALL generate between 1 and 3 distinct weekend outing options from planning session inputs, ranked by fit to preferences and confirmed inspiration.

#### Scenario: Happy path generation
- **WHEN** a planning session has all required slots filled and generation is requested
- **THEN** the system returns 1–3 options each containing title, destination summary, match reasons, day sketch, cost band, feasibility note, risks, and next actions

### Requirement: Cite inspiration
Each option MUST cite at least one supporting signal when confirmed inspiration exists (reel summary, place, or vibe tags).

#### Scenario: Options reference reels
- **WHEN** the household has confirmed beach reels and a beach option is proposed
- **THEN** the option match reasons reference those inspiration items or their tags

### Requirement: Feasibility filtering
The system SHALL estimate whether each option is feasible as a weekend trip given home base and max one-way hours, and MUST flag or deprioritize options that exceed the limit.

#### Scenario: Far destination
- **WHEN** a candidate destination exceeds max one-way travel hours from home base
- **THEN** the option is either excluded or shown with an explicit “not a pure weekend” warning

### Requirement: Budget alignment
The system SHALL align option cost bands with the session budget and MUST label estimates as approximate (not live prices).

#### Scenario: Over-budget luxury
- **WHEN** session budget is low and a luxury-only option is considered
- **THEN** the system prefers mid/low alternatives or clearly marks the luxury option as above budget

### Requirement: Conflict-aware alternatives
When partner preferences diverge, the system SHALL include at least one compromise-oriented option or explicitly label options as favoring one partner’s style.

#### Scenario: Beach vs hills
- **WHEN** soft signals show partner A prefers beach and partner B prefers hills
- **THEN** the option set includes either a compromise destination/theme or labeled A-leaning and B-leaning options

### Requirement: Choose option
The system SHALL allow the household to mark one option as `chosen` for the session.

#### Scenario: Select option 2
- **WHEN** a user selects option 2
- **THEN** the system stores plan status `chosen` and confirms the choice to the household

### Requirement: Deterministic structure validation
The system SHALL validate planner LLM output against a schema and MUST retry or fail gracefully with a user-visible error if validation fails after retries.

#### Scenario: Malformed model output
- **WHEN** the model returns invalid structure
- **THEN** the system retries up to a configured limit and on final failure informs the user without crashing the bot process
