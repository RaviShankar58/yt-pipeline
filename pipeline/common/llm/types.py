from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult:
    provider: str                 # "claude" | "gemini"
    backend: str                  # claude_code | anthropic_api | antigravity_cli | api
    model: str
    text: str                     # final text answer
    data: Any = None              # parsed JSON when a schema was requested
    sources: list[dict] = field(default_factory=list)  # [{"url","title"}] when the backend reports them
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    billed_usd: float = 0.0       # what we actually pay
    api_equivalent_usd: float | None = None  # what it would cost on the pay-per-use API
    duration_s: float = 0.0
    raw: Any = None
