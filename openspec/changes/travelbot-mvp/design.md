## Context

A couple (two Telegram users) shares travel, stay, and holiday **reels** with each other. Inspiration is rich; conversion to a **weekend outing** is not: place names are buried in video, budgets differ, one partner is more spontaneous, home-base feasibility is ignored, and “let’s go this weekend” dies in unread messages.

TravelBot sits **in Telegram** (where the reels already live) as a third participant: it ingests shared media, builds a household preference memory, asks clarifying questions, and proposes ranked weekend plans.

**Stakeholders:** the couple (primary users); bot operator (self-host or single-tenant deploy).

**Hard constraints:**

- Telegram Bot API media limits and download rules
- Instagram/TikTok official APIs are hostile for “watch any reel” — prefer user-forwarded **files** and captions; treat public URLs as best-effort
- Multimodal LLM cost and latency on video
- Personal couple data → privacy by default (SQLite single-tenant MVP)

## Goals / Non-Goals

**Goals:**

1. Accept inspiration from both partners (video, photo, caption, link) into a shared household inbox.
2. Extract structured **place / vibe / activity / cost-band** signals with confidence and provenance.
3. Maintain a **couple preference profile** (budget, styles, constraints, free-text).
4. Run a light multi-turn **planning dialogue** before generating plans.
5. Produce **1–3 ranked weekend plans** with day sketch, rough cost, feasibility flags, and “why this matches your reels.”
6. Pair exactly two Telegram users into one household.
7. Persist history for better future plans and simple post-trip feedback.

**Non-Goals (MVP):**

- Booking/payment, calendar write, flight/hotel live inventory
- Multi-couple SaaS, web dashboard, native mobile app
- Guaranteed Instagram/TikTok full-resolution fetch without user download
- Perfect place ID resolution for every influencer reel
- Group trips beyond the couple (friends join later)

## Architecture

```
                         ┌──────────────────────┐
  Partner A ──msg/media─▶│                      │
                         │   Telegram Bot API   │
  Partner B ──msg/media─▶│   (webhook/poll)     │
                         └──────────┬───────────┘
                                    │
                                    v
                         ┌──────────────────────┐
                         │  telegram-ingress    │
                         │  auth, pairing, cmds │
                         └──────────┬───────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              v                     v                     v
     ┌────────────────┐   ┌─────────────────┐   ┌─────────────────┐
     │ reel-intel     │   │ planning-       │   │ preference-     │
     │ frames+caption │   │ dialogue FSM    │   │ profile         │
     │ + optional ASR │   │                 │   │                 │
     └───────┬────────┘   └────────┬────────┘   └────────┬────────┘
             │                     │                     │
             └─────────────────────┼─────────────────────┘
                                   v
                         ┌──────────────────────┐
                         │  trip-planner (LLM)  │
                         │  + feasibility rules │
                         └──────────┬───────────┘
                                    │
                                    v
                         ┌──────────────────────┐
                         │  memory-store (SQLite)│
                         │  household, reels,    │
                         │  plans, feedback      │
                         └──────────────────────┘
```

### Conversation lifecycle

```
  /start → create user
       → /couple (invite code) OR join household group
            │
            v
  [idle] ──share reel──▶ analyze ──▶ confirm place/vibe ──▶ [saved]
            │
            ├── /plan or “plan weekend” ──▶ dialogue gaps
            │         budget? dates? energy? transport? notes?
            │                    │
            │                    v
            │              generate 1–3 options
            │                    │
            │         pick / refine / regenerate
            │                    │
            └── /feedback after trip ──▶ update profile weights
```

## Decisions

### D1 — Language: Python 3.11+

- **Choice:** Python for Telegram ecosystem maturity, multimodal SDK ease, and alignment with the local QA harness (Pytest, Promptfoo, DeepEval).
- **Alternatives:** TypeScript/Node (also fine for Telegram); Go (less LLM ergonomics).

### D2 — Bot framework: `python-telegram-bot` v21+ (async)

- **Choice:** Mature, good media helpers, ConversationHandler or custom FSM.
- **Alternatives:** aiogram 3 (also strong); Telethon userbot (avoid — ToS risk; use Bot API only).

### D3 — Deploy mode: long polling for MVP, webhook ready

- **Choice:** Long polling for laptop/VPS zero-cert setup; abstract update handler so webhook is a config flip.
- **Why:** Couple MVP should run with `python -m travelbot` and a token.

### D4 — Couple model: household of two users

- **Choice:** `Household` with `partner_a_id`, `partner_b_id`, invite code `XXXX-XXXX`, optional shared Telegram group `chat_id`.
- **UX:** Either partner `/couple create` → shares code; other `/couple join CODE`. Media in group auto-tags household if both are members.
- **Alternatives:** Group-only (harder private prefs); infinite members (out of MVP).

### D5 — Reel intelligence pipeline

```
 media/link
    │
    ├─ video file → sample N frames (ffmpeg) + caption + optional audio transcript
    ├─ photo → image + caption
    └─ URL → metadata/oEmbed best-effort + user-pasted text; ask user to forward file if weak
    │
    v
 multimodal LLM structured JSON:
 {
   places: [{name, region, country, confidence}],
   activities: [],
   vibes: [],          // romantic, adventure, foodie, chill, luxury, budget, nature...
   stay_type: [],      // hotel, airbnb, camping, resort...
   cost_band: "low|mid|high|unknown",
   season_hints: [],
   summary: "...",
   open_questions: []
 }
```

- **Choice:** Frame sampling (e.g. 4–8 frames) over full-video upload to control cost/latency.
- **Choice:** Structured output schema validation (Pydantic) before persist.
- **Fallback:** Low confidence → bot asks “Is this Goa or Gokarna?” with buttons.

### D6 — LLM provider: OpenAI-compatible multimodal via env

- **Choice:** SpaceXAI / OpenAI / Groq-compatible base URL + model name in env (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`). Vision-capable model required for reels.
- **Planning model:** same or cheaper text model for itinerary synthesis.
- **Never hardcode keys.**

### D7 — Preference profile shape

```yaml
household_prefs:
  home_base: { city, lat?, lon?, country }
  default_budget_inr: 15000          # or multi-currency later
  budget_style: thrifty|balanced|splash
  travel_styles: [nature, food, heritage, beach, city]
  transport_ok: [car, train, flight_short, bus]
  max_one_way_hours: 6               # weekend feasibility
  energy: low|medium|high
  dietary: []
  deal_breakers: []
  notes: free text
  partner_weights:                   # soft conflict signals
    partner_a: { styles: {...} }
    partner_b: { styles: {...} }
```

- Explicit answers override reel-inferred signals.
- Reel signals accumulate as **soft counts**; decay optional later.

### D8 — Planning dialogue FSM

Required slots before plan generation:

| Slot | Source |
|------|--------|
| date_window | user (“this weekend”, dates) |
| budget | user or profile default |
| party | couple default 2 |
| home_base | profile |
| vibe_focus | reels cluster + user pick |
| constraints | free text |

- Missing slots → one question at a time (or compact form message).
- Cancel anytime with `/cancel`.

### D9 — Trip plan output contract

Each option MUST include:

- title, destination summary
- match_score + reasons (reel IDs / tags)
- feasibility: distance/time band from home_base (heuristic if no maps key)
- day_plan: Fri/Sat/Sun or Sat/Sun bullets
- cost_band estimate
- open_risks (“monsoon”, “advance booking needed”)
- next_actions (book stay, check trains — no deep links required in MVP)

### D10 — Persistence: SQLite + SQLAlchemy/aiosqlite

- Single file `data/travelbot.db` for couple self-host.
- Tables: users, households, household_members, inspiration_items, preference_profiles, planning_sessions, trip_plans, feedback.

### D11 — Feasibility without paid maps (MVP)

- Heuristic: city-level geocoding (Nominatim with rate limits, or static city CSV for India-first if preferred).
- Rule: `max_one_way_hours` filters options; soft-warn if over.
- Optional Google/Mapbox key later for real ETAs.

### D12 — Conflict resolution (lightweight)

When partner style vectors diverge:

1. Surface both: “You lean beach; they lean hills.”
2. Offer modes: **compromise**, **alternate weekends**, **surprise one partner**.
3. Never silently average into a bland plan without labeling the tradeoff.

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| Reel has no readable place name | Ask user; store as vibe-only inspiration |
| Instagram link unfetchable | Prompt “Forward the video file to me” |
| LLM hallucinates destination | Confidence threshold + confirmation buttons; never book on raw extract |
| Video analysis cost/latency | Frame sample; queue + “analyzing…” message; cache by file_unique_id |
| Couple fights over bot “taking sides” | Transparent dual-preference display; humor + compromise modes |
| Privacy of location/budget | Local SQLite; redact logs; no third-party analytics in MVP |
| Telegram file size limits | Document limit; accept compressed forwards |
| Weekend plans go stale | Plans store `created_at` + status `draft\|chosen\|done\|abandoned` |
| Home base unknown | Block `/plan` until home_base set (soft onboarding) |

## Migration Plan

1. Greenfield repo — no data migration.
2. Schema version table for future ALTERs.
3. Rollback: stop process; DB file is the state (backup before schema upgrades).

## Open Questions (need your answers before/during apply)

1. **Home region:** India-first (INR, IRCTC mental model) or global?
2. **Primary chat mode:** private DMs only, shared group only, or both?
3. **Currency & budget default?**
4. **Surprise mode** in MVP or v2?
5. **Language:** English only, or Hinglish-friendly replies?
6. **Where will the bot run?** Your PC, a cheap VPS, or serverless?
7. **Do you want post-trip feedback loop in MVP?** (recommended yes)

## Unique features (phased)

### MVP (in this change)

- Shared reel inbox + AI extract + confirm
- Couple pairing + dual preference memory
- Slot-filling planning dialogue
- Ranked weekend options with feasibility + reel citations
- Lightweight preference conflict surface

### v1.1 “delight”

- **Reel moodboards:** cluster saved reels into themes (“Monsoon Western Ghats”, “Quiet heritage stays”)
- **Swipe to shortlist:** both partners 👍/👎 options; only mutual likes become candidates
- **Feasibility score:** “Can we leave Friday 6pm and be back Sunday 9pm?”

### v1.2 “smart couple”

- **Alternate-weekend fairness:** track who picked last; balance beach vs hills
- **Surprise trip mode:** one partner sets constraints; other only sees packing list until reveal
- **Anti-FOMO reality check:** flag luxury-only influencer aesthetics vs budget mid-range alternatives nearby

### v2 “ops”

- Deal radar (optional flight/hotel price watch)
- Calendar hold + packing list from weather
- Multi-city micro-itineraries and friend-join
