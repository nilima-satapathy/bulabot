## ADDED Requirements

### Requirement: Structured extraction from media
The system SHALL analyze accepted inspiration media (video frames and/or photos plus caption/text) and produce a structured extraction including places, activities, vibes, stay types, cost band, summary, confidence, and open questions.

#### Scenario: Clear place in caption and visuals
- **WHEN** analysis runs on media whose caption names a place and visuals are consistent
- **THEN** the system produces at least one place candidate with confidence ≥ a configured threshold and a non-empty summary

#### Scenario: Ambiguous place
- **WHEN** analysis cannot identify a place above the confidence threshold
- **THEN** the system marks place as unknown, still extracts vibes/activities when possible, and sets open questions for user confirmation

### Requirement: User confirmation of extraction
The system SHALL present extraction results to the household and allow confirm, edit place name, or discard before the item becomes trusted inspiration.

#### Scenario: Confirm
- **WHEN** a user confirms an extraction
- **THEN** the system marks the inspiration item as confirmed and available for planning

#### Scenario: Correct place name
- **WHEN** a user provides a corrected place name
- **THEN** the system updates the place field, marks the item confirmed, and retains original model output for audit

#### Scenario: Discard
- **WHEN** a user discards an extraction
- **THEN** the system marks the item discarded and excludes it from future planning inputs

### Requirement: Link best-effort handling
When a message contains a URL without downloadable media, the system SHALL attempt lightweight metadata extraction and MUST ask the user to forward the video/photo file if place confidence remains low.

#### Scenario: Bare Instagram URL with weak metadata
- **WHEN** a user sends only a share URL and extraction confidence is low
- **THEN** the system replies requesting a forwarded video/photo file and stores the URL as pending

### Requirement: Provenance and caching
The system SHALL store the Telegram `file_unique_id` (or content hash) and MUST skip re-analysis for identical media already confirmed for the same household unless the user requests re-analyze.

#### Scenario: Duplicate forward
- **WHEN** a household member re-forwards media with the same file unique id already confirmed
- **THEN** the system links to the existing inspiration item and informs the user it is already saved

### Requirement: Privacy of media processing
The system SHALL process media only for the purpose of extraction and planning, MUST NOT log raw media to third-party analytics, and SHALL delete temporary frame files after analysis completes or fails.

#### Scenario: Temp cleanup
- **WHEN** analysis finishes successfully or with error
- **THEN** temporary downloaded files and extracted frames are removed from disk
