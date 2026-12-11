"""Self-tests for each external connection.

    python -m pipeline.selftest claude      # tiny fact-check on the active Claude backend
    python -m pipeline.selftest gemini      # tiny grounded research question
    python -m pipeline.selftest telegram    # finds your chat id, sends a test message
    python -m pipeline.selftest keys        # which .env keys are filled (never prints values)
    python -m pipeline.selftest all
"""
from __future__ import annotations

import sys

import requests

from pipeline import config
from pipeline.config import USD_TO_INR

FACT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["verified", "weak", "false"]},
        "correct_fact": {"type": "string"},
        "source_url": {"type": "string"},
        "quote": {"type": "string"},
    },
    "required": ["verdict", "correct_fact", "source_url", "quote"],
    "additionalProperties": False,
}


def test_claude() -> None:
    from pipeline.common.llm import ask_claude

    print(f"Claude backend: {config.CLAUDE_BACKEND}  model: {config.CLAUDE_MODEL}")
    r = ask_claude(
        "Claim: 'The Reserve Bank of India was established on 1 April 1935.'\n"
        "Check this claim against an authoritative web source (prefer rbi.org.in). "
        "Open the source page and quote the sentence that supports or contradicts it.",
        system="You are a meticulous fact-checker. Use web search and fetch the source page "
               "before deciding. Never rely on memory alone.",
        schema=FACT_SCHEMA,
        web=True,
        stage="selftest",
        effort="low",
    )
    d = r.data
    print(f"  verdict: {d['verdict']}  ({d['correct_fact']})")
    print(f"  source:  {d['source_url']}")
    print(f"  quote:   {d['quote'][:160]}")
    eq = r.api_equivalent_usd or 0
    print(f"  tokens in/out: {r.input_tokens + r.cache_read_tokens + r.cache_write_tokens}/{r.output_tokens}"
          f"  time: {r.duration_s}s  billed: ₹{r.billed_usd*USD_TO_INR:.2f}"
          f"  option-A equivalent: ₹{eq*USD_TO_INR:.2f}")
    print("  ✅ Claude OK")


def test_gemini() -> None:
    from pipeline.common.llm import ask_gemini

    print(f"Gemini backend: {config.GEMINI_BACKEND} (fallback: {config.GEMINI_FALLBACK or 'none'})")
    r = ask_gemini(
        "What is the Reserve Bank of India's current repo rate, and when was it last changed? "
        "Answer in two short sentences and name your source.",
        system="You are a research assistant. Always search the web for current facts.",
        search=True,
        stage="selftest",
    )
    from pipeline.common.llm.gemini import resolve_redirect

    print(f"  backend used: {r.backend}  model: {r.model}  time: {r.duration_s}s")
    print(f"  answer: {r.text.strip()[:300]}")
    for s in r.sources[:3]:
        print(f"  source: {s.get('title') or ''} {resolve_redirect(s.get('url', ''))}")
    print("  ✅ Gemini OK")


def test_gemini_api() -> None:
    """Test the free-API backup (used for tasks WITHOUT web search; its free tier has no search quota)."""
    from pipeline import config as c
    from pipeline.common.llm import ask_gemini
    saved = (c.GEMINI_BACKEND, c.GEMINI_FALLBACK)
    c.GEMINI_BACKEND, c.GEMINI_FALLBACK = "api", ""
    try:
        r = ask_gemini("Rank these 3 headlines by curiosity for Indian viewers, most curious first, "
                       "as a numbered list: (a) Sensex closes flat (b) Why IPL teams lose money but owners still "
                       "get rich (c) Company X announces quarterly results.",
                       system="Be brief.", search=False, stage="selftest")
        print(f"  model: {r.model}  time: {r.duration_s}s\n  {r.text.strip()[:200]}")
        print("  ✅ Gemini free API OK (no-search tasks)")
    finally:
        c.GEMINI_BACKEND, c.GEMINI_FALLBACK = saved


def test_telegram() -> None:
    token = config.env("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is empty in .env")
    api = f"https://api.telegram.org/bot{token}"
    me = requests.get(f"{api}/getMe", timeout=20).json()
    if not me.get("ok"):
        raise SystemExit(f"Bot token rejected: {me}")
    print(f"  bot: @{me['result']['username']}")
    chat_id = config.env("TELEGRAM_CHAT_ID")
    if not chat_id:
        updates = requests.get(f"{api}/getUpdates", timeout=20).json().get("result", [])
        chats = {u["message"]["chat"]["id"] for u in updates if "message" in u}
        if not chats:
            raise SystemExit("  Send any message (e.g. 'hi') to your bot in Telegram, then run this again.")
        chat_id = str(chats.pop())
        _set_env("TELEGRAM_CHAT_ID", chat_id)
        print(f"  saved TELEGRAM_CHAT_ID to .env")
    r = requests.post(f"{api}/sendMessage", timeout=20,
                      json={"chat_id": chat_id, "text": "✅ Simplified By Ravi pipeline: Telegram test OK"}).json()
    if not r.get("ok"):
        raise SystemExit(f"  sendMessage failed: {r}")
    print("  ✅ Telegram OK — check your phone")


def test_keys() -> None:
    names = ["GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "PEXELS_API_KEY",
             "PIXABAY_API_KEY", "SARVAM_API_KEY", "ANTHROPIC_API_KEY"]
    for n in names:
        print(f"  {n:22} {'set' if config.env(n) else '—'}")
    print(f"  {'YouTube client secret':22} {'found' if config.YOUTUBE_CLIENT_SECRET.exists() else '—'}")
    print(f"  {'YouTube sign-in token':22} {'found' if config.YOUTUBE_TOKEN.exists() else '—'}")


def _set_env(name: str, value: str) -> None:
    env_path = config.ROOT / ".env"
    lines = env_path.read_text().splitlines()
    out, done = [], False
    for line in lines:
        if line.split("=", 1)[0].strip() == name:
            out.append(f"{name}={value}")
            done = True
        else:
            out.append(line)
    if not done:
        out.append(f"{name}={value}")
    env_path.write_text("\n".join(out) + "\n")


def test_pixabay() -> None:
    key = config.env("PIXABAY_API_KEY")
    if not key:
        raise SystemExit("PIXABAY_API_KEY is empty in .env")
    for kind, url in (("images", "https://pixabay.com/api/"), ("videos", "https://pixabay.com/api/videos/")):
        r = requests.get(url, params={"key": key, "q": "india business", "per_page": 3}, timeout=20)
        r.raise_for_status()
        print(f"  {kind}: {r.json().get('totalHits')} results")
    print("  ✅ Pixabay OK (one key covers images and videos)")


TESTS = {"keys": test_keys, "claude": test_claude, "gemini": test_gemini, "gemini_api": test_gemini_api,
         "telegram": test_telegram, "pixabay": test_pixabay}

if __name__ == "__main__":
    which = sys.argv[1:] or ["keys"]
    if which == ["all"]:
        which = list(TESTS)
    failed = []
    for name in which:
        print(f"\n== {name} ==")
        try:
            TESTS[name]()
        except SystemExit as e:
            print(e)
            failed.append(name)
        except Exception as e:  # noqa: BLE001
            print(f"  ❌ {type(e).__name__}: {e}")
            failed.append(name)
    sys.exit(1 if failed else 0)
