# Research: Idea gaps, assumptions, and opportunity analysis

## Core idea (validated)

> Share travel reels in Telegram → bot understands them → asks budget/prefs → plans weekend outings for a couple.

This is strong because it meets users **where inspiration already lives** (Telegram forwards) and solves a real conversion gap (inspiration → logistics + two-person agreement).

## Critical gaps in the raw idea

### G1 — “Analyse reels” is underspecified

| Issue | Why it matters | Product decision |
|-------|----------------|------------------|
| Reels arrive as **files**, **links**, or **screenshots** | Links often fail without scraping | Prefer file+caption; graceful URL fallback |
| Video understanding is expensive/noisy | Wrong place ruins trust | Frame sample + confirmation UI |
| Place may be aesthetic-only (no name) | Still useful as vibe | Allow vibe-only items |
| Multiple places in one reel | Over-extraction | Cap top-k places; ask if ambiguous |

**Task gap:** Need golden fixtures of sample reels (with expected JSON) before trusting extraction.

### G2 — Couple dynamics ignored

A single “user preference” model fails couples:

- Partner A saves luxury stays; Partner B is thrifty
- One is free this weekend; the other isn’t
- Silent resentment if bot always mirrors the more active sharer

**Must-have:** dual preference vectors + transparent “you vs them” + compromise/alternate modes.

### G3 — Weekend feasibility missing

“Plan a trip to Ladakh” from Bangalore is not a **weekend** outing.

**Must-have:** `home_base` + `max_one_way_hours` + date window. Without these, plans are wishlist fantasy.

### G4 — Budget is multi-dimensional

Budget is not one number:

- Per-person vs total
- Stay vs food vs activities vs transport
- “Under 15k including travel” vs “stay only”

**MVP:** total household budget for the outing + cost_band filters; refine in dialogue.

### G5 — Cold start

Empty profile → weak plans. Need onboarding:

1. Home base
2. Rough monthly/weekend budget
3. 3 vibe chips (beach / hills / city / heritage / food / nature)
4. Optional: “forward 3 reels you both loved”

### G6 — Inspiration without commitment

People share reels months before they can travel. Need:

- Inspiration library (not only “plan now”)
- `/plan` chooses from library + optional theme filter
- Expiry or season tags (e.g. “snow” not for April beach weekend)

### G7 — Trust & safety

- Hallucinated hotels/prices → always label estimates as approximate
- Never claim real-time availability in MVP
- Private couple data: local DB, no public sharing

### G8 — Operational reality

Telegram bots need a process always running. Couple must accept:

- VPS (~$5/mo) or always-on home PC
- Token + LLM API costs (vision calls on each reel)

### G9 — Success metric undefined

What does “good” mean?

| Metric | MVP target |
|--------|------------|
| Extraction confirmed by user | ≥70% places confirmed or corrected once |
| Plan accepted (chosen option) | Track rate |
| Weekend completed feedback positive | Qualitative |
| Time from first reel batch → plan | <10 minutes interaction |

### G10 — Scope creep magnets

Easy to overbuild: booking, payments, influencer DB, social feed. **MVP stops at plan + next actions list.**

## Assumption log

| # | Assumption | If wrong |
|---|------------|----------|
| A1 | Users will forward **video files**, not only Instagram links | URL path becomes critical path |
| A2 | Couple is OK self-hosting or one partner runs the bot | Need hosted option |
| A3 | English (+ light Hinglish) is enough | Localization work |
| A4 | Weekend = Fri evening–Sun night default | Configurable |
| A5 | Two users only | Family/friends redesign |
| A6 | Multimodal LLM available with vision | Photo-only + manual place entry fallback |

## Competitive / analogous products

| Analogy | Gap TravelBot fills |
|---------|---------------------|
| Instagram Save / Collections | No couple planning, no feasibility |
| Google Travel / Wanderlog | Manual destination; not reel-native |
| ChatGPT “plan a trip” | No shared memory of *your* reels over time |
| Couple apps (Paired etc.) | Not travel-ops focused |

**Wedge:** *Reel-native + couple memory + weekend feasibility inside Telegram.*

## Recommended MVP cut

**In:**

- Pairing, media ingest, extract+confirm, prefs, dialogue, 1–3 plans, SQLite memory

**Out:**

- Live booking, multi-currency perfection, group trips, web UI, Instagram Graph API

**Spike first (before full apply):**

1. Download a Telegram video → frame extract → LLM structured place JSON (1 day)
2. End-to-end bot echo + media save (0.5 day)
3. Fake 5 reels → plan prompt quality eval (0.5 day)
