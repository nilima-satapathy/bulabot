"""Diagnose XAI/Grok API key without printing the secret."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
import httpx
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)

key = (os.getenv("XAI_API_KEY") or "").strip().strip('"').strip("'")
model = (os.getenv("XAI_MODEL") or "grok-4.3").strip()
base = (os.getenv("XAI_BASE_URL") or "https://api.x.ai/v1").rstrip("/")

print("=== KEY SHAPE (no secret) ===")
print("key_len", len(key))
print("empty", not bool(key))
print("startswith_xai-", key.startswith("xai-"))
print("looks_uuid", bool(re.fullmatch(r"[0-9a-fA-F-]{36}", key)))
print("charset_ok", bool(re.fullmatch(r"[A-Za-z0-9_\-]+", key)) if key else False)
if key:
    print("first4_class", "alpha" if key[0].isalpha() else "digit" if key[0].isdigit() else "other")
print("model", model)
print("base", base)
print("provider", os.getenv("LLM_PROVIDER"))

if not key:
    print("FAIL: XAI_API_KEY empty")
    sys.exit(2)

print("\n=== OPENAI SDK CHAT PROBES ===")
client = OpenAI(api_key=key, base_url=base)
models_try = [model, "grok-4.3", "grok-3-mini", "grok-3", "grok-2-latest", "grok-4"]
any_ok = False
for m in models_try:
    try:
        r = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Reply with OK only"}],
            max_tokens=5,
        )
        text = (r.choices[0].message.content or "")[:40]
        print(f"OK model={m} reply={text!r}")
        any_ok = True
        break
    except Exception as e:  # noqa: BLE001
        msg = str(e).replace(key, "***")
        print(f"FAIL model={m}: {msg[:220]}")

print("\n=== RAW HTTP ===")
try:
    resp = httpx.get(
        f"{base}/models",
        headers={"Authorization": f"Bearer {key}"},
        timeout=30.0,
    )
    body = resp.text.replace(key, "***")[:300]
    print(f"GET /models status={resp.status_code} body={body}")
except Exception as e:  # noqa: BLE001
    print("GET /models error", str(e).replace(key, "***")[:220])

try:
    resp = httpx.post(
        f"{base}/chat/completions",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "grok-3-mini",
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5,
        },
        timeout=30.0,
    )
    body = resp.text.replace(key, "***")[:300]
    print(f"POST /chat/completions status={resp.status_code} body={body}")
except Exception as e:  # noqa: BLE001
    print("POST error", str(e).replace(key, "***")[:220])

print("\n=== VERDICT ===")
if any_ok:
    print("API KEY WORKS. Bot config/model may need alignment.")
    sys.exit(0)

if len(key) == 36 and re.fullmatch(r"[0-9a-fA-F-]+", key):
    print(
        "Key looks like a UUID, NOT a normal xAI API key (usually starts with 'xai-').\n"
        "Create a new API key at https://console.x.ai (API Keys page), not an account id."
    )
elif not key.startswith("xai-"):
    print(
        "Key does not start with 'xai-'. xAI keys from console usually do.\n"
        "Recreate key at https://console.x.ai → API Keys → Create API Key."
    )
else:
    print(
        "Key shape looks plausible but xAI still rejects it.\n"
        "Revoke old key, create NEW key, ensure account has credits, paste full key once."
    )
sys.exit(1)
