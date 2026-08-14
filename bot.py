"""
BulaBot — Telegram weekend travel planner.

Switch AI with LLM_PROVIDER in .env:
  gemini | openai | groq | grok | custom

Setup:
  1. Copy .env.example → .env
  2. TELEGRAM_BOT_TOKEN from @BotFather
  3. Set LLM_PROVIDER + matching API key
  4. pip install -r requirements.txt
  5. python bot.py
"""

from __future__ import annotations

import asyncio
import base64
import io
import logging
import os
import re
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

# Quiet httpx so bot tokens don't spam the console
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("bulabot")

# ---------------------------------------------------------------------------
# Config — pick provider in .env: gemini | openai | groq | grok | custom
# ---------------------------------------------------------------------------

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
if LLM_PROVIDER == "xai":
    LLM_PROVIDER = "grok"

# Gemini — https://aistudio.google.com/apikey
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

# OpenAI — https://platform.openai.com/api-keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()

# Groq (often free tier, fast) — https://console.groq.com/keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()

# Grok / xAI — https://console.x.ai
XAI_API_KEY = os.getenv("XAI_API_KEY", "").strip()
XAI_MODEL = os.getenv("XAI_MODEL", "grok-4.3").strip()
XAI_BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1").strip()

# Custom OpenAI-compatible (any provider)
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()

# Comma-separated Telegram user IDs allowed to use the bot (private allowlist).
_raw_allowed = os.getenv("ALLOWED_USER_IDS", "").strip()
ALLOWED_USER_IDS: set[int] = set()
if _raw_allowed:
    for part in _raw_allowed.split(","):
        part = part.strip()
        if part.isdigit() or (part.startswith("-") and part[1:].isdigit()):
            ALLOWED_USER_IDS.add(int(part))

MAX_HISTORY_TURNS = 12

SYSTEM_PROMPT = """You are BulaBot, a friendly weekend travel planner on Telegram.

Help plan weekend trips from ideas, reel captions, and photos.

Rules:
- Be concise (Telegram-friendly). Prefer short bullets.
- When you need more info, ask ALL clarifying questions in ONE message (not one-by-one).
  Put them as a numbered list so they can be answered in one reply.
  Typical full set (skip any already known):
  1) Home city
  2) Budget (total)
  3) Dates / this weekend?
  4) Max one-way travel time (hours)
  5) Preferred vibe (beach / hills / city / heritage / food / chill / adventure)
  6) Transport OK (car / train / flight / bus)
  7) Deal-breakers or other notes
- When they share a place/reel idea: first extract place, vibe tags, cost band
  (budget/mid/luxury/unknown), weekend-feasible? — then ask the full question list above
  for anything still missing.
- Never invent live hotel prices or availability. Label costs as approximate.
- If media is unclear, say so once, and still include the full question list.
"""

_PLACEHOLDER_SNIPPETS = (
    "your-telegram-bot-token-here",
    "your-xai-api-key-here",
    "your-gemini-api-key-here",
    "your-openai-api-key-here",
    "your-groq-api-key-here",
    "paste-",
    "changeme",
    "xxx",
)

# Providers that use OpenAI-compatible chat API
_OPENAI_COMPAT = frozenset({"openai", "groq", "grok", "custom"})


def _looks_like_placeholder(value: str) -> bool:
    lower = value.lower().strip()
    if not lower:
        return True
    return any(s in lower for s in _PLACEHOLDER_SNIPPETS)


def _provider_credentials() -> tuple[str, str, str]:
    """Return (api_key, base_url, model) for the active provider."""
    if LLM_PROVIDER == "gemini":
        return GEMINI_API_KEY, "", GEMINI_MODEL
    if LLM_PROVIDER == "openai":
        return OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
    if LLM_PROVIDER == "groq":
        return GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL
    if LLM_PROVIDER == "grok":
        return XAI_API_KEY, XAI_BASE_URL, XAI_MODEL
    if LLM_PROVIDER == "custom":
        return LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
    return "", "", ""


def provider_label() -> str:
    _, _, model = _provider_credentials()
    return f"{LLM_PROVIDER} / {model}"


def require_env() -> None:
    problems: list[str] = []

    if not TELEGRAM_BOT_TOKEN or _looks_like_placeholder(TELEGRAM_BOT_TOKEN):
        problems.append(
            "TELEGRAM_BOT_TOKEN missing/placeholder.\n"
            "  @BotFather → /token → paste into .env"
        )
    elif ":" not in TELEGRAM_BOT_TOKEN:
        problems.append("TELEGRAM_BOT_TOKEN format looks wrong (need 123456:AA...).")

    key, base, model = _provider_credentials()
    if LLM_PROVIDER not in ("gemini", "openai", "groq", "grok", "custom"):
        problems.append(
            f"Unknown LLM_PROVIDER={LLM_PROVIDER!r}.\n"
            "  Use one of: gemini | openai | groq | grok | custom"
        )
    elif not key or _looks_like_placeholder(key):
        hints = {
            "gemini": "GEMINI_API_KEY from https://aistudio.google.com/apikey",
            "openai": "OPENAI_API_KEY from https://platform.openai.com/api-keys",
            "groq": "GROQ_API_KEY from https://console.groq.com/keys (free tier)",
            "grok": "XAI_API_KEY from https://console.x.ai (must be Enabled)",
            "custom": "LLM_API_KEY + LLM_BASE_URL + LLM_MODEL for any OpenAI-compatible API",
        }
        problems.append(
            f"API key missing for LLM_PROVIDER={LLM_PROVIDER}.\n"
            f"  Set {hints[LLM_PROVIDER]}"
        )
    elif LLM_PROVIDER == "custom" and (not base or not model):
        problems.append(
            "custom provider needs LLM_BASE_URL and LLM_MODEL in .env\n"
            "  Example: LLM_BASE_URL=https://api.example.com/v1\n"
            "           LLM_MODEL=my-model"
        )

    if not ALLOWED_USER_IDS:
        problems.append(
            "ALLOWED_USER_IDS is empty — anyone who finds your bot can use it and spend your AI credits.\n"
            "  Fix for a private bot:\n"
            "  1. Message the bot: /whoami\n"
            "  2. Put the numeric ID(s) in .env:\n"
            "     ALLOWED_USER_IDS=111111111\n"
            "  3. Restart python bot.py\n"
            "  (To skip this check temporarily for setup only, set ALLOW_OPEN_BOT=1 — not recommended.)"
        )
        if os.getenv("ALLOW_OPEN_BOT", "").strip() in ("1", "true", "yes"):
            problems.pop()
            logger.warning(
                "ALLOW_OPEN_BOT=1 — bot is PUBLIC. Anyone can chat and spend API credits."
            )

    if problems:
        print(
            "\nBulaBot config error — edit .env\n\n"
            + "\n\n".join(f"• {p}" for p in problems)
            + "\n\nSave .env, then:  python bot.py\n",
            file=sys.stderr,
        )
        sys.exit(1)


def is_allowed(user_id: int | None) -> bool:
    """True if user may use the bot. Empty allowlist only when ALLOW_OPEN_BOT is set."""
    if not ALLOWED_USER_IDS:
        return os.getenv("ALLOW_OPEN_BOT", "").strip() in ("1", "true", "yes")
    return user_id is not None and user_id in ALLOWED_USER_IDS


async def reject_if_unauthorized(update: Update) -> bool:
    """
    Return True if the update was rejected (caller should return).
    /whoami is always allowed so you can discover your ID before locking.
    """
    user = update.effective_user
    user_id = user.id if user else None
    text = (update.effective_message.text or "") if update.effective_message else ""
    if text.strip().startswith("/whoami"):
        return False
    if is_allowed(user_id):
        return False

    logger.warning("Blocked unauthorized user_id=%s", user_id)
    if update.effective_message:
        await update.effective_message.reply_text(
            "Sorry, this bot is private for two people only.\n"
            "If you are one of them, ask the owner to add your Telegram ID "
            "(send /whoami to see your ID)."
        )
    return True


# ---------------------------------------------------------------------------
# LLM clients
# ---------------------------------------------------------------------------

_oai_client: OpenAI | None = None
_oai_client_sig: tuple[str, str] | None = None
_gemini_model = None


def get_openai_compat_client() -> OpenAI:
    """Shared client for openai / groq / grok / custom."""
    global _oai_client, _oai_client_sig
    key, base, _model = _provider_credentials()
    sig = (key, base)
    if _oai_client is None or _oai_client_sig != sig:
        _oai_client = OpenAI(api_key=key, base_url=base)
        _oai_client_sig = sig
    return _oai_client


def get_gemini_model():
    global _gemini_model
    if _gemini_model is None:
        import google.generativeai as genai

        genai.configure(api_key=GEMINI_API_KEY)
        _gemini_model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT,
        )
    return _gemini_model


def _history(context: ContextTypes.DEFAULT_TYPE) -> list[dict]:
    hist = context.chat_data.setdefault("messages", [])
    if len(hist) > MAX_HISTORY_TURNS * 2:
        context.chat_data["messages"] = hist[-(MAX_HISTORY_TURNS * 2) :]
    return context.chat_data["messages"]


def _friendly_api_error(exc: Exception) -> str:
    text = str(exc).lower()
    raw = str(exc)
    if "disabled" in text and "api key" in text:
        return (
            "⚠️ API key is DISABLED in the provider console.\n"
            f"Provider: {LLM_PROVIDER}\n"
            "Enable the key (or create a new enabled key), update .env, restart."
        )
    if (
        "incorrect api key" in text
        or "invalid api key" in text
        or "authentication" in text
        or ("invalid-argument" in text and "api key" in text)
        or "401" in text
    ):
        return (
            f"⚠️ API key rejected for provider *{LLM_PROVIDER}*.\n\n"
            "Check .env key for that provider, no quotes/spaces.\n"
            "Switch provider with LLM_PROVIDER=gemini|openai|groq|grok|custom"
        )
    if any(
        k in text
        for k in (
            "quota",
            "rate limit",
            "resource_exhausted",
            "429",
            "insufficient",
            "billing",
            "credit",
        )
    ):
        return (
            f"⚠️ Quota / rate limit / billing issue ({LLM_PROVIDER}).\n"
            "Tips: use text captions not videos; switch provider in .env;\n"
            "or wait for free-tier reset / add credits."
        )
    safe = raw
    safe = re.sub(r"xai-[A-Za-z0-9_\-]+", "xai-***", safe)
    safe = re.sub(r"sk-[A-Za-z0-9_\-]+", "sk-***", safe)
    safe = re.sub(r"gsk_[A-Za-z0-9_\-]+", "gsk_***", safe)
    return f"Sorry, AI error ({LLM_PROVIDER}): {safe[:400]}"


def _compress_image(path: Path, max_side: int = 1024, quality: int = 75) -> bytes:
    with Image.open(path) as img:
        img = img.convert("RGB")
        w, h = img.size
        scale = min(1.0, max_side / max(w, h))
        if scale < 1.0:
            img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue()


def _chat_openai_compat(messages: list[dict], image_jpeg: bytes | None = None) -> str:
    """OpenAI-compatible chat (OpenAI, Groq, Grok, custom)."""
    client = get_openai_compat_client()
    _key, _base, model = _provider_credentials()
    api_messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    if image_jpeg is None:
        api_messages.extend(messages)
    else:
        # Groq free models often lack vision — fall back to caption-only
        if LLM_PROVIDER == "groq":
            last = ""
            if messages and messages[-1]["role"] == "user":
                last = str(messages[-1]["content"])
            api_messages.extend(messages[:-1] if messages else [])
            api_messages.append(
                {
                    "role": "user",
                    "content": (
                        last
                        + "\n\n[User also sent a photo; this provider has no vision. "
                        "Ask them for place name/caption if needed.]"
                    ),
                }
            )
        else:
            api_messages.extend(messages[:-1] if messages else [])
            last_text = ""
            if messages and messages[-1]["role"] == "user":
                content = messages[-1]["content"]
                last_text = content if isinstance(content, str) else str(content)
            b64 = base64.standard_b64encode(image_jpeg).decode("ascii")
            api_messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": last_text
                            or "Analyse this travel photo for place/vibe/weekend fit.",
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                        },
                    ],
                }
            )

    resp = client.chat.completions.create(
        model=model,
        messages=api_messages,
        temperature=0.6,
        max_tokens=700,
    )
    return (resp.choices[0].message.content or "").strip() or "(empty reply)"


def _chat_gemini(messages: list[dict], image_path: Path | None = None) -> str:
    import google.generativeai as genai

    model = get_gemini_model()
    if image_path is not None:
        prompt = ""
        if messages and messages[-1]["role"] == "user":
            prompt = messages[-1]["content"]
        uploaded = genai.upload_file(str(image_path))
        response = model.generate_content([prompt, uploaded])
        return (response.text or "").strip() or "(empty reply)"

    chat = model.start_chat(history=[])
    for m in messages[:-1]:
        if m["role"] == "user":
            chat.send_message(m["content"])
    last = messages[-1]["content"] if messages else "Hello"
    response = chat.send_message(last)
    return (response.text or "").strip() or "(empty reply)"


def llm_complete(
    context: ContextTypes.DEFAULT_TYPE,
    user_text: str,
    *,
    image_bytes: bytes | None = None,
    image_path: Path | None = None,
) -> str:
    hist = _history(context)
    hist.append({"role": "user", "content": user_text})

    try:
        if LLM_PROVIDER == "gemini":
            reply = _chat_gemini(hist, image_path=image_path)
        elif LLM_PROVIDER in _OPENAI_COMPAT:
            reply = _chat_openai_compat(hist, image_jpeg=image_bytes)
        else:
            reply = f"Unknown provider: {LLM_PROVIDER}"
    except Exception as exc:  # noqa: BLE001
        logger.exception("LLM error")
        if hist and hist[-1]["role"] == "user":
            hist.pop()
        return _friendly_api_error(exc)

    hist.append({"role": "assistant", "content": reply})
    return reply


async def llm_reply(
    context: ContextTypes.DEFAULT_TYPE,
    user_text: str,
    *,
    image_bytes: bytes | None = None,
    image_path: Path | None = None,
) -> str:
    return await asyncio.to_thread(
        llm_complete,
        context,
        user_text,
        image_bytes=image_bytes,
        image_path=image_path,
    )


async def send_long(update: Update, text: str) -> None:
    if len(text) <= 4000:
        await update.effective_message.reply_text(text)
        return
    for i in range(0, len(text), 4000):
        await update.effective_message.reply_text(text[i : i + 4000])


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Always available — helps you fill ALLOWED_USER_IDS."""
    user = update.effective_user
    if not user:
        return
    allowed = is_allowed(user.id)
    status = "ALLOWED ✅" if allowed else "NOT in allowlist yet ⚠️"
    await update.effective_message.reply_text(
        f"Your Telegram user id: `{user.id}`\n"
        f"Name: {user.full_name}\n"
        f"Access: {status}\n\n"
        "Owner: add this id to `.env`:\n"
        f"`ALLOWED_USER_IDS={user.id}`\n"
        "Then restart the bot.",
        parse_mode="Markdown",
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await reject_if_unauthorized(update):
        return
    context.chat_data.pop("messages", None)
    n = len(ALLOWED_USER_IDS)
    lock = f"Private bot ({n} allowed users)" if ALLOWED_USER_IDS else "OPEN bot"
    text = (
        f"Hi! I'm *BulaBot* 🧳\n"
        f"AI engine: *{provider_label()}*\n"
        f"Access: *{lock}*\n\n"
        "Share trip ideas, reel *captions*, place names, or a *photo/screenshot*.\n"
        "I'll help plan weekend outings with budget & preferences.\n\n"
        "*Commands*\n"
        "/start — reset\n"
        "/help — tips (save API cost)\n"
        "/clear — clear memory\n"
        "/provider — which AI is active\n"
        "/whoami — your Telegram id (for allowlist)\n\n"
        "Try: _We are in Bangalore, budget 15k, beach this weekend_"
    )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await reject_if_unauthorized(update):
        return
    text = (
        "*How to use*\n\n"
        "1. Tell home city + budget once.\n"
        "2. Forward a *reel/video* — I read the *caption*, sample *frames*, "
        "write a temp markdown notes file, then analyse it.\n"
        "3. Reply with *all* your answers in one message when I ask the question list.\n"
        "4. Or send a photo/screenshot / plain text ideas.\n\n"
        "*Privacy:* only users listed in `ALLOWED_USER_IDS` can use this bot.\n"
        "Send /whoami to see your Telegram id.\n\n"
        "/clear — reset chat + last reel notes"
    )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await reject_if_unauthorized(update):
        return
    context.chat_data.pop("messages", None)
    context.chat_data.pop("reel_md_path", None)
    context.chat_data.pop("reel_id", None)
    context.chat_data.pop("reel_caption", None)
    await update.effective_message.reply_text(
        "Memory cleared (chat + last reel MD context). Send a new message."
    )


async def provider_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await reject_if_unauthorized(update):
        return
    await update.effective_message.reply_text(
        f"Active AI: {provider_label()}\n"
        f"Allowed users: {len(ALLOWED_USER_IDS) or 'OPEN'}\n\n"
        "Switch in .env with LLM_PROVIDER=gemini|openai|groq|grok|custom\n"
        "Then restart: python bot.py"
    )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if await reject_if_unauthorized(update):
        return
    if not update.effective_message or not update.effective_message.text:
        return
    user_text = update.effective_message.text.strip()
    if not user_text:
        return
    await update.effective_chat.send_action("typing")

    # If a reel MD was built earlier, answer from that file
    md_path = context.chat_data.get("reel_md_path")
    if md_path and Path(md_path).is_file():
        try:
            from reel_pipeline import analyse_md_with_llm

            reply = await asyncio.to_thread(
                analyse_md_with_llm,
                md_path,
                user_text,
            )
            # Keep chat history loosely in sync
            hist = context.chat_data.setdefault("messages", [])
            hist.append({"role": "user", "content": user_text})
            hist.append({"role": "assistant", "content": reply})
        except Exception as exc:  # noqa: BLE001
            logger.exception("reel MD analyse failed")
            reply = (
                f"Could not analyse the saved reel notes ({exc}). "
                "Falling back to normal chat…"
            )
            reply = reply + "\n\n" + await llm_reply(context, user_text)
    else:
        reply = await llm_reply(context, user_text)

    await send_long(update, reply)


async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Analyse a compressed photo/screenshot (not full reel video)."""
    if await reject_if_unauthorized(update):
        return
    if not update.effective_message or not update.effective_message.photo:
        return

    # Use mid-size frame (not always the largest) to cut upload/token cost
    sizes = update.effective_message.photo
    photo = sizes[-2] if len(sizes) >= 2 else sizes[-1]
    caption = (update.effective_message.caption or "").strip()
    await update.effective_chat.send_action("typing")

    tg_file = await context.bot.get_file(photo.file_id)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "photo.jpg"
        await tg_file.download_to_drive(custom_path=str(path))
        jpeg = await asyncio.to_thread(_compress_image, path)

        prompt = (
            "User shared a travel photo/screenshot"
            + (f". Caption: {caption}" if caption else "")
            + ". Extract: likely place, vibe tags, activities, cost band, "
            "weekend feasibility. Then ask ALL planning questions in ONE message "
            "as a numbered list (home city, budget, dates, max travel hours, "
            "vibe, transport, deal-breakers) — skip only what is already clear. "
            "Be concise."
        )

        if LLM_PROVIDER == "gemini":
            comp_path = Path(tmp) / "small.jpg"
            comp_path.write_bytes(jpeg)
            reply = await llm_reply(context, prompt, image_path=comp_path)
        else:
            reply = await llm_reply(context, prompt, image_bytes=jpeg)

    await send_long(update, reply)


async def on_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Reel pipeline:
      caption → download video → sample frames → temp .md → LLM reads MD → answer
    Follow-up questions reuse the same MD via chat_data['reel_md_path'].
    """
    if await reject_if_unauthorized(update):
        return
    msg = update.effective_message
    if not msg:
        return

    caption = (msg.caption or "").strip()
    video = msg.video or msg.animation
    doc = msg.document
    file_id = None
    file_name = "reel.mp4"
    if video:
        file_id = video.file_id
        file_name = getattr(video, "file_name", None) or "reel.mp4"
    elif doc and (doc.mime_type or "").startswith("video"):
        file_id = doc.file_id
        file_name = doc.file_name or "reel.mp4"

    if not file_id:
        await msg.reply_text("I couldn't find a video in that message.")
        return

    # Telegram bots max file download ~20MB
    file_size = getattr(video, "file_size", None) or getattr(doc, "file_size", None) or 0
    if file_size and file_size > 19 * 1024 * 1024:
        await msg.reply_text(
            "This reel is too large for Telegram bot download (>20MB).\n"
            "Please send a shorter clip, a screenshot, or the caption + place name."
        )
        return

    await msg.reply_text(
        "🎬 Got your reel. Extracting caption + frames into a temp notes file…"
    )
    await update.effective_chat.send_action("typing")

    try:
        from reel_pipeline import (
            analyse_md_with_llm,
            cleanup_old_temp,
            process_reel_to_md,
        )

        await asyncio.to_thread(cleanup_old_temp)

        with tempfile.TemporaryDirectory(prefix="tg_reel_") as tmp:
            tmp_path = Path(tmp)
            video_path = tmp_path / file_name
            tg_file = await context.bot.get_file(file_id)
            await tg_file.download_to_drive(custom_path=str(video_path))

            bundle = await asyncio.to_thread(
                process_reel_to_md,
                video_path,
                caption,
            )

            # Keep MD outside the temp download dir (pipeline already wrote to data/temp_reels)
            context.chat_data["reel_md_path"] = str(bundle.md_path)
            context.chat_data["reel_id"] = bundle.reel_id
            context.chat_data["reel_caption"] = caption

            question = (
                "Analyse this travel reel from the markdown dump. "
                "Extract: place/destination, vibe tags, activities, stay type, "
                "cost band (budget/mid/luxury/unknown), weekend feasibility. "
                "Then ask ALL planning questions in ONE message as a numbered list "
                "(home city, total budget for couple, dates/this weekend, "
                "max one-way hours, preferred vibe, transport OK, deal-breakers/notes). "
                "Skip only items already answered in the reel/caption. Do not drip questions."
            )
            if caption:
                question += f"\nCaption was: {caption}"

            reply = await asyncio.to_thread(
                analyse_md_with_llm,
                bundle.md_path,
                question,
            )

        hist = context.chat_data.setdefault("messages", [])
        hist.append(
            {
                "role": "user",
                "content": f"[Shared reel] caption={caption!r} frames={len(bundle.frames)}",
            }
        )
        hist.append({"role": "assistant", "content": reply})

        header = (
            f"✅ Saved temp notes (`{bundle.reel_id}`, {len(bundle.frames)} frames).\n"
            f"Caption: {caption[:120] if caption else '(none)'}\n\n"
        )
        await send_long(update, header + reply)
        await msg.reply_text(
            "Ask me anything about this reel next "
            "(budget, weekend fit, similar places…). "
            "I will use the saved notes until /clear."
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("reel pipeline failed")
        # Graceful fallback: caption-only
        if caption:
            prompt = (
                "User shared a travel reel. Frame extraction failed "
                f"({exc}). Caption only:\n{caption}\n\n"
                "Extract place/vibe/cost band/weekend fit; ask if unclear."
            )
            reply = await llm_reply(context, prompt)
            await send_long(update, "⚠️ Could not process video frames; using caption only.\n\n" + reply)
        else:
            await msg.reply_text(
                f"Sorry, could not process that reel: {exc}\n"
                "Try a shorter video, or send caption + place name as text."
            )


def main() -> None:
    require_env()
    logger.info("LLM %s", provider_label())
    if ALLOWED_USER_IDS:
        logger.info("Private mode: %d allowed user id(s)", len(ALLOWED_USER_IDS))
    else:
        logger.warning("Bot is OPEN (ALLOW_OPEN_BOT) — not couple-locked")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("whoami", whoami))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("clear", clear_cmd))
    app.add_handler(CommandHandler("provider", provider_cmd))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.add_handler(
        MessageHandler(
            filters.VIDEO | filters.ANIMATION | filters.Document.VIDEO,
            on_video,
        )
    )
    app.add_handler(
        MessageHandler(filters.Document.ALL & ~filters.Document.VIDEO, on_video)
    )
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    logger.info("TravelBot starting (long polling)…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
