"""Claude: fact-checking and scripts. One entry point, two backends (claude-options.md).

    ask_claude(prompt, system=..., schema=..., web=True, stage="verify", run=run)

Backends (CLAUDE_BACKEND in .env):
  claude_code    runs `claude -p` (Claude Code script mode) with whatever account
                 Claude Code is logged into. Options C (current) and B.
  anthropic_api  Anthropic Python SDK with personal credentials. Option A.

Both return the same LLMResult and validate against the same JSON schema, so
stages never care which backend ran.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from pipeline import config
from pipeline.common.costlog import api_equivalent_usd, log_call
from pipeline.common.jsonutil import extract_json, validate
from pipeline.common.llm.types import LLMError, LLMResult
from pipeline.common.runs import Run


def ask_claude(
    prompt: str,
    *,
    system: str,
    schema: dict | None = None,
    web: bool = False,
    read_files: bool = False,
    stage: str = "adhoc",
    run: Run | None = None,
    model: str | None = None,
    effort: str | None = None,
    timeout_s: int = 1800,
) -> LLMResult:
    """Ask Claude. `web=True` lets it search the web and open pages (needed for fact-checks). `read_files=True`
    lets it open files in the run folder (e.g. frames to look at in the visual check; claude_code backend only)."""
    backend = config.CLAUDE_BACKEND
    model = model or config.claude_model(stage)
    effort = effort or config.CLAUDE_EFFORT
    if backend == "claude_code":
        result = _claude_code(prompt, system, schema, web, model, effort, run, timeout_s, read_files)
    elif backend == "anthropic_api":
        result = _anthropic_api(prompt, system, schema, web, model, effort, timeout_s)
    else:
        raise LLMError(f"Unknown CLAUDE_BACKEND={backend!r} (use claude_code or anthropic_api)")
    if schema is not None:
        validate(result.data, schema)
    log_call(result, stage, run)
    return result


# --------------------------------------------------------------------------
# Backend: Claude Code script mode (options B and C)
# --------------------------------------------------------------------------
def _claude_code(prompt, system, schema, web, model, effort, run, timeout_s, read_files=False) -> LLMResult:
    exe = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    tools = ",".join([*(["WebSearch", "WebFetch"] if web else []), *(["Read"] if read_files else [])])
    cmd = [
        exe, "-p",
        "--output-format", "json",
        "--model", model,
        "--effort", effort,
        "--system-prompt", system,
        "--tools", tools,                  # only these built-in tools exist in the session
        "--safe-mode",                     # ignore CLAUDE.md, plugins, hooks, custom agents
        "--strict-mcp-config",             # no MCP servers / connectors
        "--no-session-persistence",
        "--permission-prompts", "none",    # anything not allowed is denied, never waits
    ]
    if tools:
        cmd += ["--allowedTools", tools]
    if schema is not None:
        cmd += ["--json-schema", json.dumps(schema)]

    # Allow launching from inside another Claude Code session (e.g. self-tests run
    # from this chat). Under launchd this variable isn't set anyway.
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    # Run in an empty working folder (or the run folder) so no project files leak in.
    cwd = str(run.path) if run else tempfile.mkdtemp(prefix="claude-call-")

    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                              env=env, cwd=cwd, timeout=timeout_s)
    except subprocess.TimeoutExpired as e:
        raise LLMError(f"claude -p timed out after {timeout_s}s") from e
    duration = time.monotonic() - start

    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise LLMError(f"claude -p returned non-JSON (exit {proc.returncode}): "
                       f"{proc.stdout[-500:]} {proc.stderr[-500:]}") from e
    if out.get("is_error") or out.get("subtype") != "success":
        raise LLMError(f"claude -p failed: subtype={out.get('subtype')} "
                       f"api_error={out.get('api_error_status')} result={str(out.get('result'))[:500]}")

    # modelUsage totals every turn and every helper model; `usage` may cover only the last turn.
    usage = out.get("usage", {})
    model_usage = out.get("modelUsage") or {}
    if model_usage:
        usage = {
            "input_tokens": sum(m.get("inputTokens", 0) for m in model_usage.values()),
            "output_tokens": sum(m.get("outputTokens", 0) for m in model_usage.values()),
            "cache_read_input_tokens": sum(m.get("cacheReadInputTokens", 0) for m in model_usage.values()),
            "cache_creation_input_tokens": sum(m.get("cacheCreationInputTokens", 0) for m in model_usage.values()),
        }
    data = None
    if schema is not None:
        data = out.get("structured_output")
        if data is None:
            data = extract_json(out.get("result", ""))
    return LLMResult(
        provider="claude",
        backend="claude_code",
        model=model,
        text=out.get("result", ""),
        data=data,
        input_tokens=usage.get("input_tokens", 0),
        output_tokens=usage.get("output_tokens", 0),
        cache_read_tokens=usage.get("cache_read_input_tokens", 0),
        cache_write_tokens=usage.get("cache_creation_input_tokens", 0),
        billed_usd=0.0,                                   # covered by the subscription
        api_equivalent_usd=out.get("total_cost_usd"),     # list-price equivalent
        duration_s=round(duration, 1),
        raw=out,
    )


# --------------------------------------------------------------------------
# Backend: Anthropic API (option A) — dormant until claude-options.md "Switch to A"
# --------------------------------------------------------------------------
def _anthropic_api(prompt, system, schema, web, model, effort, timeout_s) -> LLMResult:
    import anthropic  # imported here so options B/C don't need credentials

    client = anthropic.Anthropic(timeout=timeout_s)  # reads ANTHROPIC_API_KEY or `ant auth login`
    tools = []
    if web:
        tools = [
            {"type": "web_search_20260318", "name": "web_search", "max_uses": 20},
            {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 30},
        ]
    output_config: dict = {"effort": effort}
    if schema is not None:
        output_config["format"] = {"type": "json_schema", "schema": schema}

    messages: list = [{"role": "user", "content": prompt}]
    totals = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    start = time.monotonic()
    for _ in range(10):  # server tools may pause long turns; resume up to 10 times
        kwargs = dict(
            model=model,
            max_tokens=64000,
            system=system,
            messages=messages,
            output_config=output_config,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",          # retry on a fallback model if a request is declined
        )
        if tools:
            kwargs["tools"] = tools
        with client.beta.messages.stream(**kwargs) as stream:
            response = stream.get_final_message()
        u = response.usage
        totals["input"] += u.input_tokens or 0
        totals["output"] += u.output_tokens or 0
        totals["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
        totals["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0
        if response.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue
        break
    duration = time.monotonic() - start

    if response.stop_reason == "refusal":
        raise LLMError(f"Claude declined: {getattr(response, 'stop_details', None)}")
    if response.stop_reason == "max_tokens":
        raise LLMError("Claude hit max_tokens before finishing")

    text = "".join(b.text for b in response.content if b.type == "text")
    sources = []
    for b in response.content:
        if b.type == "web_search_tool_result" and isinstance(b.content, list):
            sources += [{"url": r.url, "title": r.title} for r in b.content]
    cost = api_equivalent_usd(model, totals["input"], totals["output"],
                              totals["cache_read"], totals["cache_write"])
    return LLMResult(
        provider="claude",
        backend="anthropic_api",
        model=model,
        text=text,
        data=extract_json(text) if schema is not None else None,
        sources=sources,
        input_tokens=totals["input"],
        output_tokens=totals["output"],
        cache_read_tokens=totals["cache_read"],
        cache_write_tokens=totals["cache_write"],
        billed_usd=cost or 0.0,           # web search/fetch fees not included
        api_equivalent_usd=cost,
        duration_s=round(duration, 1),
        raw=response,
    )
