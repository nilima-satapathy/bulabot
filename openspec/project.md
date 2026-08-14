# TravelBot (Couple Weekend Planner)

**Problem:** Couples share travel, stay, and holiday reels on Telegram but never convert inspiration into a real weekend plan. Preferences, budget, and “where can we actually go?” stay scattered across chats and mental notes.

**Product:** A Telegram bot that:
1. Accepts reels / videos / links / photos from both partners
2. Extracts places, vibes, activities, and practical signals (budget tier, travel style)
3. Builds a shared preference memory for the couple
4. Asks clarifying questions (budget, dates, must-haves, deal-breakers)
5. Produces feasible weekend outing plans with options, tradeoffs, and next steps

**Users:** A couple (exactly two partners in MVP) who both talk to the same bot in a shared group chat and/or private DMs linked as a household.

**Stack (MVP target):**
- Python 3.11+
- `python-telegram-bot` (or aiogram) for Telegram
- OpenAI-compatible multimodal LLM (SpaceXAI / Groq / OpenAI) for vision + planning
- SQLite for local persistence (couple profiles, reels, trips)
- Optional: Whisper/faster-whisper for audio transcripts from reels
- Pytest for unit + conversation flow tests; Promptfoo for planning quality evals

**Non-goals (MVP):** Full booking/checkout, multi-couple SaaS, Instagram official API scraping, native mobile app.

**Privacy stance:** Couple travel data is personal. Prefer self-hosted / single-tenant; secrets via env; no public multi-tenant storage in MVP.
