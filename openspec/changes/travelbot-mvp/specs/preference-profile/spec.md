## ADDED Requirements

### Requirement: Household preference profile
The system SHALL maintain one preference profile per household including home base, default budget, budget style, travel styles, allowed transport modes, max one-way travel hours, energy level, dietary notes, deal-breakers, and free-text notes.

#### Scenario: View prefs
- **WHEN** a household member sends `/prefs`
- **THEN** the system displays the current profile fields and how to update them

### Requirement: Explicit preference updates
The system SHALL allow either partner to update preference fields via `/prefs set` dialogue or structured prompts, and MUST record which partner last changed each field when available.

#### Scenario: Set home base
- **WHEN** a partner sets home base to a city name
- **THEN** the system stores home base on the household profile and confirms the update to the user

#### Scenario: Set budget
- **WHEN** a partner sets default weekend budget to a numeric amount with currency
- **THEN** the system stores the amount and uses it as the default slot value in future planning dialogues

### Requirement: Soft signals from confirmed reels
The system SHALL update soft preference counts (vibes, activities, cost bands) when inspiration items are confirmed, without overwriting explicit profile fields.

#### Scenario: Multiple beach reels
- **WHEN** a household confirms three items tagged with vibe `beach`
- **THEN** the soft signal for `beach` increases and appears in preference summaries as inferred interest

### Requirement: Dual-partner visibility
The system SHALL be able to summarize differences between partners when per-partner soft signals or explicit notes diverge.

#### Scenario: Divergent styles
- **WHEN** partner A’s signals strongly favor `luxury` and partner B’s favor `thrifty`
- **THEN** `/prefs` or planning pre-check surfaces both leanings rather than only a single blended label

### Requirement: Deal-breakers hard filter
The system SHALL treat listed deal-breakers as hard constraints for trip planning inputs.

#### Scenario: Deal-breaker present
- **WHEN** the profile lists a deal-breaker such as `no red-eye travel` and a candidate plan would require it
- **THEN** the planner MUST exclude or clearly flag that candidate as violating a deal-breaker
