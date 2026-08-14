## ADDED Requirements

### Requirement: Bot bootstrap and identity
The system SHALL expose a Telegram bot that responds to `/start` with a short product intro and next-step commands (`/couple`, `/prefs`, `/plan`, `/help`).

#### Scenario: First /start
- **WHEN** a user sends `/start` for the first time
- **THEN** the system creates a user record keyed by Telegram user id and replies with intro text and available commands

#### Scenario: Repeat /start
- **WHEN** an existing user sends `/start`
- **THEN** the system does not duplicate the user and replies with status (paired or not) plus commands

### Requirement: Couple household pairing
The system SHALL allow exactly two Telegram users to form a household via invite code.

#### Scenario: Create household
- **WHEN** an unpaired user sends `/couple create`
- **THEN** the system creates a household, assigns the user as partner A, and returns a human-shareable invite code

#### Scenario: Join household
- **WHEN** an unpaired user sends `/couple join <code>` with a valid open code
- **THEN** the system assigns them as partner B, closes the code to further joins, and notifies both partners that the household is ready

#### Scenario: Invalid or full household
- **WHEN** a user attempts to join with an invalid code or a household that already has two members
- **THEN** the system rejects the join with a clear error and does not modify membership

### Requirement: Media and text ingest
The system SHALL accept video, photo, and text messages (including captions and URLs) from household members and associate them with the household as inspiration candidates.

#### Scenario: Video with caption from paired user
- **WHEN** a paired user sends a video with a caption
- **THEN** the system acknowledges receipt, stores the media reference and caption, and queues analysis

#### Scenario: Unpaired user sends media
- **WHEN** an unpaired user sends a video or photo
- **THEN** the system asks them to complete `/couple` pairing before saving inspiration (or saves to personal staging if implemented — MVP: require pairing)

### Requirement: Shared group association
The system SHALL allow an optional Telegram group chat to be linked to a household so messages in that group are attributed to the household when sent by a member.

#### Scenario: Link group
- **WHEN** a household member runs `/couple link_group` inside a group where the bot is present
- **THEN** the system stores the group chat id on the household and confirms linkage

### Requirement: Command surface
The system SHALL support at least: `/start`, `/help`, `/couple`, `/prefs`, `/plan`, `/reels`, `/cancel`.

#### Scenario: Help lists commands
- **WHEN** a user sends `/help`
- **THEN** the system replies with a brief description of each command

### Requirement: Cancel active dialogue
The system SHALL cancel any in-progress planning or preference dialogue when the user sends `/cancel`.

#### Scenario: Cancel mid-plan
- **WHEN** a user is in a planning dialogue and sends `/cancel`
- **THEN** the system clears the active session state and confirms cancellation without generating a plan
