## Why

Couples constantly save and forward travel reels — hotels, hikes, cafés, beach towns — but inspiration dies in the chat. Turning “that looks cute” into a weekend plan requires place extraction, two people’s budgets and tastes, feasibility from home, and negotiation when preferences diverge. **TravelBot** is the shared Telegram co-planner that watches what you both share, remembers what you like, asks the right questions, and turns reels into realistic weekend outings.

## What Changes

- **New product:** TravelBot — a Telegram bot for a two-person household.
- **Reel / media ingest:** Accept Telegram video, photo, captions, and public share links (Instagram/YouTube/TikTok when resolvable); store as inspiration items.
- **AI place & vibe analysis:** Multimodal extraction of destination/place candidates, activity tags, vibe (romantic, adventure, chill, foodie…), cost signals, and confidence.
- **Couple preference engine:** Merge both partners’ signals + explicit answers (budget, travel style, constraints) into a household profile.
- **Interactive planning dialogue:** Bot asks budget, date window, non-negotiables, energy level, transport preference; supports free-text comments.
- **Weekend plan generation:** 1–3 ranked outing options with day-level sketch, rough cost bands, travel-time feasibility, and “why this fits your reels.”
- **Couple pairing:** Link two Telegram users into one household (invite code or shared group).
- **Memory:** History of saved reels, past plans, and post-trip feedback for better next plans.
- **Gaps closed in design (not code yet):** Feasibility-from-home-base, conflict resolution when partners disagree, reel ambiguity, link-vs-file media, privacy.

## Capabilities

### New Capabilities

- `telegram-ingress`: Bot commands, message/media receive, couple pairing, chat context (DM vs group).
- `reel-intelligence`: Analyze media/links/captions into structured place/vibe/activity signals with confidence and source provenance.
- `preference-profile`: Capture and update household preferences (budget, styles, constraints, free-text comments).
- `planning-dialogue`: Multi-turn conversation that gathers missing trip inputs and confirms choices.
- `trip-planner`: Generate ranked weekend plans from reels + prefs + feasibility constraints.
- `memory-store`: Persist households, users, inspiration items, plans, and feedback.

### Modified Capabilities

- *(none — greenfield)*

## Impact

- **New repo:** `C:\Users\admin\Code\travelbot`
- **External systems:** Telegram Bot API; multimodal LLM API; optional map/geocoding API for distance/feasibility
- **Dependencies:** Python 3.11+, Telegram bot library, httpx, SQLite, LLM SDK, media tooling (ffmpeg for frame extract optional)
- **Secrets:** `TELEGRAM_BOT_TOKEN`, `LLM_API_KEY` (and optional maps key) via env — never committed
- **QA:** Pytest conversation/unit tests; golden fixtures for reel extraction; Promptfoo/DeepEval for plan quality
- **Out of scope for MVP:** Payment/booking, multi-couple tenancy, automatic Instagram login scraping, calendar write, flight APIs (v2)
