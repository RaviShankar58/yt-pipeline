"""Token/cost logging.

Every model call is appended to runs/_ledger.jsonl (and to the run's status.json
when a run is given). For Claude calls we also record what the call *would* cost
on the Anthropic API, so switching to option A can be budgeted
(see claude-options.md). `python -m pipeline.common.costlog` prints the month;
`--per-video` prints the average option-A cost per Short / long video.
"""
from __future__ import annotations

import json
import threading
from collections import defaultdict
from datetime import datetime
from typing import TYPE_CHECKING

from pipeline.config import API_PRICES_PER_MTOK, RUNS_DIR, USD_TO_INR
from pipeline.common.runs import IST, now_ist

if TYPE_CHECKING:
    from pipeline.common.llm.types import LLMResult
    from pipeline.common.runs import Run

LEDGER = RUNS_DIR / "_ledger.jsonl"
_LOCK = threading.Lock()


def api_equivalent_usd(model: str, input_tokens: int, output_tokens: int,
                       cache_read_tokens: int = 0, cache_write_tokens: int = 0) -> float | None:
    prices = API_PRICES_PER_MTOK.get(model)
    if not prices:
        return None
    pin, pout = prices
    return round(
        (input_tokens * pin + cache_write_tokens * pin * 1.25 + cache_read_tokens * pin * 0.1
         + output_tokens * pout) / 1_000_000,
        5,
    )


def log_call(result: "LLMResult", stage: str, run: "Run | None" = None) -> dict:
    record = {
        "at": now_ist(),
        "run": run.id if run else None,
        "stage": stage,
        "provider": result.provider,
        "backend": result.backend,
        "model": result.model,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "cache_read_tokens": result.cache_read_tokens,
        "cache_write_tokens": result.cache_write_tokens,
        "billed_usd": result.billed_usd,          # what we actually pay (0 on subscriptions)
        "api_equivalent_usd": result.api_equivalent_usd,
        "duration_s": result.duration_s,
    }
    RUNS_DIR.mkdir(exist_ok=True)
    with _LOCK, LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    if run:
        run.add_usage(record)
    return record


def month_summary(month: str | None = None) -> dict:
    month = month or datetime.now(IST).strftime("%Y-%m")
    totals: dict = defaultdict(lambda: {"calls": 0, "billed_usd": 0.0, "api_equivalent_usd": 0.0})
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r["at"].startswith(month):
                continue
            t = totals[f'{r["provider"]}/{r["backend"]}']
            t["calls"] += 1
            t["billed_usd"] += r.get("billed_usd") or 0
            t["api_equivalent_usd"] += r.get("api_equivalent_usd") or 0
    return {"month": month, "by_backend": dict(totals)}


def per_kind_summary() -> dict:
    """Average option-A (API) cost per finished run, by kind (short / long), split by stage."""
    out: dict = {}
    for st_path in RUNS_DIR.glob("*/status.json"):
        if "__" in st_path.parent.name:  # archives and test copies aren't videos
            continue
        st = json.loads(st_path.read_text(encoding="utf-8"))
        kind = st.get("kind")
        if kind not in ("short", "long") or st.get("stages", {}).get("verify", {}).get("state") != "done":
            continue
        k = out.setdefault(kind, {"runs": 0, "by_stage": defaultdict(float), "total": 0.0})
        k["runs"] += 1
        for c in st.get("llm_calls", []):
            if "plant_" in c["stage"]:
                continue  # tests aren't part of a normal video
            k["by_stage"][c["stage"]] += c.get("api_equivalent_usd") or 0
            k["total"] += c.get("api_equivalent_usd") or 0
    return out


if __name__ == "__main__":
    import sys
    if "--per-video" in sys.argv:
        for kind, k in per_kind_summary().items():
            n = k["runs"]
            print(f"{kind}: {n} finished run(s), average option-A cost ₹{k['total'] / n * USD_TO_INR:.1f} per video")
            for stage, usd in sorted(k["by_stage"].items()):
                print(f"    {stage:28} ₹{usd / n * USD_TO_INR:7.1f}")
        sys.exit(0)
    s = month_summary()
    print(f"Month {s['month']}")
    for k, t in s["by_backend"].items():
        print(f"  {k:32} calls={t['calls']:4}  billed=₹{t['billed_usd']*USD_TO_INR:8.0f}"
              f"  option-A equivalent=₹{t['api_equivalent_usd']*USD_TO_INR:8.0f}")
