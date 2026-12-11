"""Load an agent prompt from prompts/<name>.md and fill {PLACEHOLDERS}.

Plain str.replace (not str.format), so JSON braces in prompts are safe.
"""
from __future__ import annotations

from pipeline.config import PROMPTS_DIR


def load(name: str, **values: object) -> str:
    text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text.strip()
