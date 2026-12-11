from __future__ import annotations

import json
import re
from typing import Any

import jsonschema


def extract_json(text: str) -> Any:
    """Parse JSON from a model's text answer, tolerating ```json fences and prose around it."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Fall back to the outermost {...} or [...] block.
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start, end = text.find(open_c), text.rfind(close_c)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError("No valid JSON found in model output")


def validate(data: Any, schema: dict) -> None:
    jsonschema.validate(data, schema)
