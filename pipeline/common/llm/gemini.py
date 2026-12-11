"""Gemini: news scanning and research, on the owner's personal Google account.

    ask_gemini(prompt, system=..., search=True, schema=..., stage="research", run=run)

Backends (GEMINI_BACKEND in .env), with automatic fallback (GEMINI_FALLBACK):
  antigravity_cli  `agy -p` (Antigravity CLI script mode), on the Gemini Pro subscription.
  api              google-genai SDK with a free AI Studio key; Google Search grounding.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time

from pipeline import config
from pipeline.common.costlog import log_call
from pipeline.common.jsonutil import extract_json, validate
from pipeline.common.llm.types import LLMError, LLMResult
from pipeline.common.runs import Run

JSON_INSTRUCTION = (
    "\n\nReturn ONLY a JSON value that matches this JSON Schema, with no prose and no code fences:\n"
)


def ask_gemini(
    prompt: str,
    *,
    system: str,
    search: bool = True,
    schema: dict | None = None,
    stage: str = "adhoc",
    run: Run | None = None,
    timeout_s: int = 900,
    allow_fallback: bool = True,
) -> LLMResult:
    # The free Gemini API has no free Google Search quota on current models, so web research
    # falls back to Claude (with web search) instead. Optional steps pass allow_fallback=False.
    fallback = (config.GEMINI_SEARCH_FALLBACK if search else config.GEMINI_FALLBACK) if allow_fallback else ""
    backends = [config.GEMINI_BACKEND] + ([fallback] if fallback else [])
    errors = []
    for backend in dict.fromkeys(backends):  # de-duplicate, keep order
        try:
            if backend == "claude":
                from pipeline.common.llm.claude import ask_claude
                return ask_claude(prompt, system=system, schema=schema, web=search,
                                  stage=f"{stage}(fallback)", run=run, effort="medium")
            if backend == "antigravity_cli":
                result = _antigravity_cli(prompt, system, search, schema, run, timeout_s)
            elif backend == "api":
                result = _api(prompt, system, search, schema)
            else:
                raise LLMError(f"Unknown Gemini backend {backend!r}")
            if schema is not None:
                validate(result.data, schema)
            log_call(result, stage, run)
            if errors:
                result.raw = {"fallback_from": errors, "raw": result.raw}
            return result
        except Exception as e:  # noqa: BLE001 — try the next backend
            errors.append(f"{backend}: {e}")
    raise LLMError("All Gemini backends failed: " + " | ".join(errors))


# --------------------------------------------------------------------------
# Backend: Antigravity CLI script mode (Gemini Pro subscription)
# --------------------------------------------------------------------------
def _antigravity_cli(prompt, system, search, schema, run, timeout_s) -> LLMResult:
    exe = shutil.which("agy")
    if not exe:
        raise LLMError("Antigravity CLI (agy) not installed or not on PATH")
    full_prompt = f"{system}\n\n{prompt}"
    if search:
        full_prompt += "\n\nSearch the web for current facts. Do not create or edit any files."
    else:
        full_prompt += "\n\nDo not search the web; answer from the text given. Do not create or edit any files."
    cmd = [exe, "-p", full_prompt, "--output-format", "json", "--print-timeout", f"{timeout_s}s"]
    if schema is not None:
        cmd += ["--json-schema", json.dumps(schema)]
    if config.GEMINI_CLI_MODEL:
        cmd += ["--model", config.GEMINI_CLI_MODEL]
    cwd = str(run.path) if run else tempfile.mkdtemp(prefix="gemini-call-")
    start = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout_s + 60)
    duration = time.monotonic() - start
    if proc.returncode != 0:
        raise LLMError(f"agy exit {proc.returncode}: {proc.stderr[-500:] or proc.stdout[-500:]}")
    # Output shape (agy 1.5): {conversation_id, status, response, duration_seconds, num_turns,
    #                          usage: {input_tokens, output_tokens, thinking_tokens, cache_read_tokens}}
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise LLMError(f"agy returned non-JSON: {proc.stdout[-500:]}") from e
    if out.get("status") != "SUCCESS":
        raise LLMError(f"agy status {out.get('status')}: {str(out.get('response'))[:500]}")
    text = out.get("response") or ""
    usage = out.get("usage") or {}
    data = None
    if schema is not None:
        data = out.get("structured_output") or extract_json(text)
    return LLMResult(
        provider="gemini",
        backend="antigravity_cli",
        model=config.GEMINI_CLI_MODEL or "agy-default",
        text=text,
        data=data,
        sources=[{"url": u, "title": ""} for u in _urls(text)],
        input_tokens=int(usage.get("input_tokens", 0) or 0),
        output_tokens=int(usage.get("output_tokens", 0) or 0) + int(usage.get("thinking_tokens", 0) or 0),
        cache_read_tokens=int(usage.get("cache_read_tokens", 0) or 0),
        billed_usd=0.0,  # covered by the Gemini Pro subscription
        duration_s=round(duration, 1),
        raw=out,
    )


def antigravity_quota() -> dict[str, float] | None:
    """Remaining share (0..1) of the Gemini Pro weekly and 5-hour limits, from `agy usage`."""
    exe = shutil.which("agy")
    if not exe:
        return None
    try:
        out = json.loads(subprocess.run([exe, "usage", "--json"], capture_output=True, text=True, timeout=60).stdout)
        buckets = [b for g in out["command"]["data"]["groups"] for b in g["buckets"]]
        return {b["window"]: float(b["remaining_fraction"]) for b in buckets}
    except Exception:  # noqa: BLE001
        return None


def _urls(text: str) -> list[str]:
    import re
    return list(dict.fromkeys(re.findall(r"https?://[^\s)\]>\"']+", text)))


def resolve_redirect(url: str, timeout: int = 15) -> str:
    """Gemini search links are Google redirect URLs (vertexaisearch...grounding-api-redirect).
    Follow them to the real source page so the fact-checker can open and quote it."""
    if "grounding-api-redirect" not in url:
        return url
    import requests
    try:
        r = requests.head(url, allow_redirects=True, timeout=timeout)
        return r.url or url
    except requests.RequestException:
        return url


# --------------------------------------------------------------------------
# Backend: Gemini API free tier (google-genai)
# --------------------------------------------------------------------------
def _api(prompt, system, search, schema) -> LLMResult:
    from google import genai
    from google.genai import types

    key = config.env("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY is empty in .env")
    client = genai.Client(api_key=key)
    cfg = types.GenerateContentConfig(system_instruction=system)
    contents = prompt
    if search:
        cfg.tools = [types.Tool(google_search=types.GoogleSearch())]
        if schema is not None:  # grounding + strict JSON mode don't mix: ask for JSON in the prompt
            contents = prompt + JSON_INSTRUCTION + json.dumps(schema)
    elif schema is not None:
        cfg.response_mime_type = "application/json"
        cfg.response_json_schema = schema

    start = time.monotonic()
    resp = client.models.generate_content(model=config.GEMINI_API_MODEL, contents=contents, config=cfg)
    duration = time.monotonic() - start
    text = resp.text or ""
    sources = []
    try:
        for chunk in resp.candidates[0].grounding_metadata.grounding_chunks or []:
            if chunk.web:
                sources.append({"url": chunk.web.uri, "title": chunk.web.title})
    except (AttributeError, IndexError, TypeError):
        pass
    um = resp.usage_metadata
    return LLMResult(
        provider="gemini",
        backend="api",
        model=config.GEMINI_API_MODEL,
        text=text,
        data=extract_json(text) if schema is not None else None,
        sources=sources,
        input_tokens=(um.prompt_token_count or 0) if um else 0,
        output_tokens=(um.candidates_token_count or 0) if um else 0,
        billed_usd=0.0,  # free tier
        duration_s=round(duration, 1),
        raw=resp,
    )
