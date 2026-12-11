"""Central settings. Everything configurable lives in .env (see .env.example)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)  # .env wins over the shell (a terminal may set CLAUDE_EFFORT etc.)

RUNS_DIR = ROOT / "runs"
PROMPTS_DIR = ROOT / "prompts"
ASSETS_DIR = ROOT / "assets"
SECRETS_DIR = ROOT / "secrets"
VIDEO_DIR = ROOT / "video"


def env(name: str, default: str = "") -> str:
    """Read a setting, dropping inline comments and whitespace."""
    value = os.getenv(name, default) or default
    return value.split(" #")[0].strip()


def env_bool(name: str, default: bool = False) -> bool:
    return env(name, str(default)).lower() in {"1", "true", "yes", "on"}


def path_setting(name: str, default: str) -> Path:
    p = Path(env(name, default))
    return p if p.is_absolute() else ROOT / p


# Claude — fact-checking and scripts (claude-options.md)
CLAUDE_BACKEND = env("CLAUDE_BACKEND", "claude_code")
CLAUDE_MODEL = env("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = env("CLAUDE_EFFORT", "high")

# Gemini — news scanning and research
GEMINI_BACKEND = env("GEMINI_BACKEND", "antigravity_cli")
GEMINI_FALLBACK = env("GEMINI_FALLBACK", "api")                 # for tasks without web search
GEMINI_SEARCH_FALLBACK = env("GEMINI_SEARCH_FALLBACK", "claude")  # for web research
GEMINI_CLI_MODEL = env("GEMINI_CLI_MODEL", "")
GEMINI_API_MODEL = env("GEMINI_API_MODEL", "gemini-3.5-flash-lite")

SCHEDULER_ENABLED = env_bool("SCHEDULER_ENABLED", True)

YOUTUBE_CLIENT_SECRET = path_setting("YOUTUBE_CLIENT_SECRET", "secrets/client_secret.json")
YOUTUBE_TOKEN = path_setting("YOUTUBE_TOKEN", "secrets/youtube_token.json")

# API prices (USD per million tokens) used to estimate what a run would cost
# under option A. Update if pricing changes.
API_PRICES_PER_MTOK = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
USD_TO_INR = float(env("USD_TO_INR", "88"))
