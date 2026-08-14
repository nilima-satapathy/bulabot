## 1. Project scaffold

- [ ] 1.1 Create Python package layout (`src/travelbot/`, `tests/`, `evals/`, `data/`, `.env.example`, `pyproject.toml` or `requirements.txt`)
- [ ] 1.2 Add dependencies: `python-telegram-bot`, `httpx`, `pydantic`, `sqlalchemy`/`aiosqlite`, `python-dotenv`, optional `openai` SDK
- [ ] 1.3 Add config module loading `TELEGRAM_BOT_TOKEN`, `LLM_*` from env; fail-fast on missing secrets
- [ ] 1.4 Add README with setup (BotFather token, run instructions) and privacy notes
- [ ] 1.5 Add `.gitignore` for `.env`, `data/*.db`, temp media, `__pycache__`

## 2. Memory store (SQLite)

- [ ] 2.1 Define SQLAlchemy models: User, Household, Membership, InspirationItem, PreferenceProfile, PlanningSession, TripPlan, Feedback
- [ ] 2.2 Implement DB init/migrate bootstrap and repository helpers
- [ ] 2.3 Unit tests: create household, membership constraints (max 2), isolation between households
- [ ] 2.4 Unit tests: inspiration status transitions and plan history persistence

## 3. Telegram ingress

- [ ] 3.1 Bot app entrypoint with long polling and command handlers skeleton
- [ ] 3.2 Implement `/start`, `/help`, `/cancel`
- [ ] 3.3 Implement `/couple create|join|link_group` with invite codes
- [ ] 3.4 Accept video/photo/text messages; download media to temp; attach to household
- [ ] 3.5 Integration-style tests with mocked Telegram updates for pairing and media save

## 4. Reel intelligence

- [ ] 4.1 Frame extraction utility (ffmpeg or Pillow on key frames) + temp cleanup
- [ ] 4.2 Define Pydantic extraction schema (places, vibes, activities, cost_band, confidence, open_questions)
- [ ] 4.3 LLM client: multimodal analyze(frames/caption) → validated JSON with retries
- [ ] 4.4 Confirmation UX: confirm / edit place / discard buttons or replies
- [ ] 4.5 Duplicate detection via `file_unique_id`
- [ ] 4.6 URL/message best-effort path + “please forward the file” fallback
- [ ] 4.7 Golden fixture tests: 5–10 sample caption/frame descriptions → expected fields (deterministic mocks for CI)

## 5. Preference profile

- [ ] 5.1 `/prefs` show and set dialogue (home_base, budget, styles, max_one_way_hours, deal_breakers, notes)
- [ ] 5.2 Soft signal counters updated on inspiration confirm
- [ ] 5.3 Dual-partner divergence summary helper
- [ ] 5.4 Unit tests for explicit override vs soft signals and deal-breaker list

## 6. Planning dialogue

- [ ] 6.1 Planning session FSM (`gathering` → `ready_to_generate` → `generated` / `cancelled`)
- [ ] 6.2 Slot priority: home_base → date_window → budget → constraints → inspiration scope
- [ ] 6.3 Natural language `/plan` trigger + structured answers
- [ ] 6.4 Refine path (“cheaper”, “closer”, “more adventure”) updates slots and regenerates
- [ ] 6.5 Conversation flow tests (mocked) for incomplete profile, cancel, full path

## 7. Trip planner

- [ ] 7.1 Planner prompt + schema for 1–3 options with required fields
- [ ] 7.2 Feasibility heuristic from home_base + max_one_way_hours (city table or geocoder)
- [ ] 7.3 Budget alignment and approximate labeling
- [ ] 7.4 Conflict-aware option labeling when partners diverge
- [ ] 7.5 Choose option → status `chosen`; list history `/plans`
- [ ] 7.6 Schema validation + retry on malformed LLM output
- [ ] 7.7 Promptfoo or pytest golden evals: 10 planning cases with pass criteria (has feasibility, cites reels when present, respects deal-breakers)

## 8. Feedback loop

- [ ] 8.1 Mark plan `done` / `abandoned`
- [ ] 8.2 Capture rating + free-text feedback
- [ ] 8.3 Inject recent positive feedback tags into future planner context

## 9. Quality gates & ops

- [ ] 9.1 Pytest suite green for unit + dialogue mocks
- [ ] 9.2 Manual dogfood checklist: pair two accounts, share 3 reels, set prefs, generate plan
- [ ] 9.3 Document cost estimates (LLM per reel, per plan) and runbook
- [ ] 9.4 Optional: simple Dockerfile / systemd unit for VPS deploy

## 10. Spikes (do before or in parallel with 4–7 if unknowns block)

- [ ] 10.1 Spike: real Telegram video → frames → multimodal JSON on 2 sample reels (document latency/cost)
- [ ] 10.2 Spike: India city distance heuristic good enough for weekend filter (decide geocoder vs static CSV)
- [ ] 10.3 Decide defaults with user: currency, home country, Hinglish tone, surprise mode in/out of MVP
