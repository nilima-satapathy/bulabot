## ADDED Requirements

### Requirement: Planning session start
The system SHALL start a planning session when a household member sends `/plan` or an equivalent natural-language request to plan a weekend, provided the household is paired and home base is set.

#### Scenario: Plan with complete profile defaults
- **WHEN** a paired user sends `/plan` and required profile defaults exist
- **THEN** the system opens a planning session and asks only for missing slots (e.g. date window if not provided)

#### Scenario: Plan without home base
- **WHEN** a user sends `/plan` but home base is unset
- **THEN** the system asks for home base before continuing the planning dialogue

#### Scenario: Unpaired user
- **WHEN** an unpaired user sends `/plan`
- **THEN** the system refuses and directs them to `/couple`

### Requirement: Slot filling
The system SHALL collect at least: date window, budget (or confirm default), vibe/theme focus (optional multi-select from reels), constraints/comments, and transport preference if not in profile.

#### Scenario: One question at a time
- **WHEN** multiple slots are missing
- **THEN** the system asks for the next highest-priority missing slot rather than dumping all questions in one unreadable message (unless using a compact form explicitly)

#### Scenario: Free-text comments
- **WHEN** a user provides free-text preferences such as “no early mornings, want good coffee”
- **THEN** the system stores the text on the planning session as constraints and includes it in planner context

### Requirement: Inspiration selection for the plan
The system SHALL allow the user to plan from all confirmed reels, a subset, or a theme cluster derived from vibes/places.

#### Scenario: Use all reels
- **WHEN** the user chooses to use all confirmed inspiration
- **THEN** the planning session references the full confirmed set as input

#### Scenario: Empty inspiration library
- **WHEN** the household has zero confirmed inspiration items
- **THEN** the system still allows planning from explicit prefs only and warns that reel-matching will be weak

### Requirement: Session state machine
The system SHALL track planning session state (`gathering`, `ready_to_generate`, `generated`, `cancelled`) and MUST ignore off-topic messages by re-prompting the active slot or offering `/cancel`.

#### Scenario: Off-topic during gathering
- **WHEN** a user sends unrelated text during slot gathering
- **THEN** the system re-asks the current slot or offers to cancel, without corrupting stored slot values

### Requirement: Regenerate and refine
After plans are shown, the system SHALL allow the user to request regeneration with modified constraints (cheaper, closer, more adventure, etc.) within the same session.

#### Scenario: Make it cheaper
- **WHEN** the user replies that options are too expensive
- **THEN** the system updates the budget or cost constraint and regenerates options
