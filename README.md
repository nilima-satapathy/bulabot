# BulaBot

Telegram travel planner that turns shared **reels, photos, and captions** into a weekend trip you can actually take.

Forward a reel or drop a photo. BulaBot extracts place, vibe, and cost band, asks the missing questions once (budget, dates, travel time), then sketches a plan.

**Python · Telegram Bot API · multimodal LLM · Pytest**

[![CI](https://github.com/nilima-satapathy/bulabot/actions/workflows/ci.yml/badge.svg)](https://github.com/nilima-satapathy/bulabot/actions/workflows/ci.yml)

---

## What it does

```text
Forward a reel / send a photo / type an idea
        ↓
Sample frames + read caption → temp notes
        ↓
LLM extracts place, vibe, cost band
        ↓
Ask remaining questions in ONE message
        ↓
Weekend plan that fits budget and travel time
```

| Feature | How |
|---------|-----|
| Chat planning | Type any message |
| Reel analysis | Forward a video — caption + sampled frames |
| Photo / screenshot | Send an image (+ optional caption) |
| Allowlist | Optional `ALLOWED_USER_IDS` so the bot stays private |
| Multi-provider AI | Gemini · Groq · OpenAI · Grok · any OpenAI-compatible API |
| Reset | `/clear` or `/start` |

This is a **multimodal product**, not a chatbot demo: video/photo ingress, structured notes, provider fallbacks, and tests on the reel path.

---

## Quick start

### 1. Create a Telegram bot token

1. Open Telegram and chat with [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the HTTP API token

### 2. Get an AI key

Pick one provider and set `LLM_PROVIDER` in `.env`:

| Provider | Key |
|----------|-----|
| Gemini (default, vision) | [Google AI Studio](https://aistudio.google.com/apikey) |
| Groq (fast, free tier) | [console.groq.com/keys](https://console.groq.com/keys) |
| OpenAI | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| Grok / xAI | [console.x.ai](https://console.x.ai) |

### 3. Install and run

```powershell
git clone https://github.com/nilima-satapathy/bulabot.git
cd bulabot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
```

Edit `.env`:

```env
TELEGRAM_BOT_TOKEN=paste-botfather-token
LLM_PROVIDER=gemini
GEMINI_API_KEY=paste-gemini-key
ALLOWED_USER_IDS=your-telegram-numeric-id
```

```powershell
pytest tests/ -q
python bot.py
```

Open the bot in Telegram and send `/start`. Use `/whoami` to get your numeric id for the allowlist.

### macOS / Linux

```bash
git clone https://github.com/nilima-satapathy/bulabot.git
cd bulabot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
pytest tests/ -q
python bot.py
```

---

## Commands

| Command | Action |
|---------|--------|
| `/start` | Intro + reset chat |
| `/help` | How to use (and how to save API cost) |
| `/clear` | Clear memory and last reel notes |
| `/provider` | Show the active AI provider |
| `/whoami` | Your Telegram user id (for the allowlist) |

---

## Safety

- Secrets live in `.env` only (gitignored). Never commit tokens.
- Keep `ALLOWED_USER_IDS` set. An open bot will spend your AI credits.
- Do not post the live Telegram handle if the bot is private or on a free-tier key.

---

## Tests

```powershell
pytest tests/ -q
```

Reel extraction tests do not call a live LLM. The end-to-end frame-sample test skips if `ffmpeg` is not installed.

---

## Stack

`python-telegram-bot` · `openai` (OpenAI-compatible clients) · Gemini · Pillow · OpenCV (frame fallback) · Pytest

Planned with [OpenSpec](https://openspec.dev/).

---

## Author

**Nilima Satapathy** — AI Test Engineer / SDET  
[GitHub](https://github.com/nilima-satapathy) · [Portfolio](https://portfolio-gamma-three-dr2ocwjp91.vercel.app/)
