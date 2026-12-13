"""Research: topic -> research.md + claims.json (every claim with source URL and exact quote).

    python -m pipeline.stages.research <run_id>

Reads topic.json from the run folder (lanes/pack.py creates it). Gemini researches with
web search. Then the pipeline opens every source itself: it saves a text snapshot under
sources/ and checks whether each quote is really on the page (precheck). The fact-checker
(stages/verify.py) uses those snapshots as evidence.

Then ONE gap-fill round (never more): Gemini answers the open questions and re-sources any claim
whose quote wasn't on its (readable) page. Skipped if there's nothing to fill or the Gemini Pro
quota is below GAPFILL_MIN_QUOTA (30%). Pages our downloader can't open are left to the
fact-checker, which drops what it can't confirm.
"""
from __future__ import annotations

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from pipeline import config
from pipeline.common import prompts, webpage
from pipeline.common.llm import ask_gemini
from pipeline.common.llm.gemini import resolve_redirect
from pipeline.common.runs import IST, Run, now_ist, open_run

CLAIM_FIELDS = ["id", "claim", "importance", "source_url", "source_title", "publisher",
                "source_date", "source_type", "quote"]

RESEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "answer_in_one_line": {"type": "string"},
        "summary": {"type": "string"},
        "sections": {
            "type": "array",
            "items": {"type": "object",
                      "properties": {"heading": {"type": "string"}, "notes": {"type": "string"}},
                      "required": ["heading", "notes"]},
        },
        "claims": {
            "type": "array",
            "items": {"type": "object",
                      "properties": {k: {"type": "string"} for k in CLAIM_FIELDS},
                      "required": CLAIM_FIELDS},
        },
        "open_questions": {"type": "array", "items": {"type": "string"}},
        "risk_notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer_in_one_line", "summary", "sections", "claims", "open_questions", "risk_notes"],
}

FORMATS = {
    "short": dict(
        FORMAT="YouTube Short (65–75 seconds, up to 90 if the story needs it; one story told simply)",
        FORMAT_GUIDANCE="- This is a Short: one story. What happened, how or why it works (the key steps), who is "
                        "affected, and what's next. Go deep on the one mechanism rather than wide, and find the "
                        "places involved and one surprising fact for the twist.",
        CLAIM_RANGE="10–16",
    ),
    "long": dict(
        FORMAT="long YouTube explainer (2.5–5 minutes, one story told in chapters)",
        FORMAT_GUIDANCE="- This is a long video in this order: the story opening → background (how it started) → how "
                        "it works or how it unfolded, step by step → the numbers (things we can chart or map) → the "
                        "twist → who is affected and what happens next. "
                        "Cover every part, and find numbers that can become charts (trends over several years, "
                        "shares of a whole, comparisons).",
        CLAIM_RANGE="25–40",
    ),
}
SOURCE_TYPES = {"primary", "regulator", "official_data", "major_news", "other"}
IMPORTANCE = {"core", "supporting", "color"}
QUOTE_FOUND = 85      # quote found on the page (fuzzy score, 0-100)
QUOTE_PARTIAL = 70


def topic_block(topic: dict) -> str:
    lines = [f"Title: {topic['title']}", f"Question: {topic['question']}"]
    if topic.get("angle"):
        lines.append(f"Angle to test (may be wrong; confirm or reject it): {topic['angle']}")
    if topic.get("context"):
        lines.append(f"Context: {topic['context']}")
    if topic.get("places"):
        lines.append("Places involved (first guess): " + ", ".join(topic["places"]))
    if topic.get("hints"):
        lines.append("Likely sources: " + "; ".join(topic["hints"]))
    if topic.get("sources"):
        lines.append("News reports that triggered this topic:")
        lines += [f"- {s.get('source', '')}: {s.get('title', '')}" for s in topic["sources"][:6]]
    return "\n".join(lines)


GAPFILL_SCHEMA = {
    "type": "object",
    "properties": {
        "claims": {"type": "array", "items": {
            "type": "object",
            "properties": {**{k: {"type": "string"} for k in CLAIM_FIELDS}, "replaces": {"type": "string"}},
            "required": CLAIM_FIELDS + ["replaces"]}},
        "still_open": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["claims", "still_open"],
}
GAPFILL_MIN_QUOTA = float(config.env("GAPFILL_MIN_QUOTA", "0.30"))  # skip if Gemini Pro quota is below 30%


def gap_fill(run: Run, topic: dict, data: dict, claims: list[dict]) -> dict:
    """ONE follow-up round (never repeated): answer open questions and re-source claims whose quote
    wasn't on a readable page. Unreadable pages are left to the fact-checker. Optional: any problem
    (low quota, error) just skips it."""
    from pipeline.common.llm.gemini import antigravity_quota

    missing = [c for c in claims if c["precheck"]["page"] == "ok" and c["precheck"]["quote_match"] < QUOTE_PARTIAL]
    questions = data.get("open_questions", [])
    info = {"ran": False, "targets": {"quotes_not_found": [c["id"] for c in missing], "open_questions": len(questions)}}
    if not missing and not questions:
        info["reason"] = "nothing to fill"
        return info
    if config.GEMINI_BACKEND == "antigravity_cli":
        q = antigravity_quota()
        if q and min(q.values()) < GAPFILL_MIN_QUOTA:
            info["reason"] = f"skipped: Gemini quota low ({', '.join(f'{k} {v:.0%}' for k, v in q.items())})"
            print(f"  Gap-fill {info['reason']}")
            return info
    gaps = []
    for c in missing:
        gaps.append(f"- {c['id']}: quote NOT found on its page. Claim: {c['claim']} | page: {c['source_url']} | "
                    f"quote given: \"{c['quote']}\"")
    gaps += [f"- Open question: {q}" for q in questions]
    existing = "\n".join(f"- {c['id']}: {c['claim']}" for c in claims)
    max_new = 6 if topic["kind"] == "short" else 12
    prompt = prompts.load("researcher_gapfill", TODAY=f"{datetime.now(IST):%Y-%m-%d}", TOPIC_BLOCK=topic_block(topic),
                          EXISTING=existing, GAPS="\n".join(gaps), MAX_NEW=max_new)
    print(f"  Gap-fill round: {len(missing)} quote(s) not found, {len(questions)} open question(s)...")
    try:
        r = ask_gemini(prompt, system="You are a meticulous business researcher who always cites exact sources.",
                       search=True, schema=GAPFILL_SCHEMA, stage="research_gapfill", run=run,
                       timeout_s=900, allow_fallback=False)
    except Exception as e:  # noqa: BLE001 — optional step
        info["reason"] = f"skipped: {str(e)[:200]}"
        print(f"  Gap-fill {info['reason']}")
        return info
    by_id = {c["id"]: c for c in claims}
    next_n = max(int(c["id"][1:]) for c in claims) + 1 if claims else 1
    added, replaced = [], []
    for raw in r.data["claims"][:max_new]:
        target = raw.get("replaces", "").strip()
        new = _clean_claim(raw, 0)
        new["gapfill"] = True
        if target in by_id:
            new["id"] = target
            by_id[target].clear()
            by_id[target].update(new)
            replaced.append(target)
        else:
            new["id"] = f"C{next_n}"
            next_n += 1
            claims.append(new)
            added.append(new["id"])
    precheck(run, claims)
    data["open_questions"] = r.data["still_open"]
    info.update(ran=True, added=added, replaced=replaced, still_open=len(r.data["still_open"]),
                duration_s=r.duration_s)
    print(f"  Gap-fill: {len(added)} claim(s) added, {len(replaced)} re-sourced, "
          f"{len(r.data['still_open'])} question(s) still open")
    return info


def research(run: Run) -> dict:
    topic = run.read_json("topic.json")
    fmt = FORMATS[topic["kind"]]
    prompt = prompts.load("researcher", TODAY=f"{datetime.now(IST):%Y-%m-%d}",
                          TOPIC_BLOCK=topic_block(topic), **fmt)
    run.set_stage("research", "running")
    print(f"  Researching with Gemini (web search): {topic['title']}")
    try:
        r = ask_gemini(prompt, system="You are a meticulous business researcher who always cites exact sources.",
                       search=True, schema=RESEARCH_SCHEMA, stage="research", run=run, timeout_s=1500)
    except Exception as e:
        run.set_stage("research", "failed", error=str(e)[:500])
        raise
    data = r.data
    claims = [_clean_claim(c, i) for i, c in enumerate(data["claims"], 1)]
    print(f"  {len(claims)} claims from {r.backend} in {r.duration_s}s. Opening every source...")
    precheck(run, claims)
    data["gapfill"] = gap_fill(run, topic, data, claims)  # one round only, never a loop
    data["claims"] = claims
    data.update(topic=topic, created=now_ist(), backend=r.backend, model=r.model)
    run.write_json("research.json", data)
    run.write_json("claims.json", claims)
    run.write_file("research.md", research_md(topic, data))
    found = sum(c["precheck"]["quote_match"] >= QUOTE_FOUND for c in claims)
    run.set_stage("research", "done", claims=len(claims), quotes_found=found, backend=r.backend)
    print(f"  Quotes found on the source page: {found}/{len(claims)}")
    return data


def _clean_claim(c: dict, n: int) -> dict:
    c = {k: (c.get(k) or "").strip() for k in CLAIM_FIELDS}
    c["id"] = f"C{n}"  # renumber: models sometimes repeat or skip ids
    c["source_type"] = c["source_type"] if c["source_type"] in SOURCE_TYPES else "other"
    c["importance"] = c["importance"] if c["importance"] in IMPORTANCE else "supporting"
    c["quote"] = c["quote"].strip("\"'“”‘’ ")
    c["source_url"] = resolve_redirect(c["source_url"])
    return c


def precheck(run: Run, claims: list[dict]) -> None:
    """Open every source once, save a text snapshot, and look for each claim's quote.
    Pages already saved in this run (sources.json) are reused, not downloaded again."""
    import json
    idx_path = run.path / "sources.json"
    index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}
    (run.path / "sources").mkdir(exist_ok=True)
    urls = list(dict.fromkeys(c["source_url"] for c in claims
                              if c["source_url"].startswith("http") and c["source_url"] not in index))
    with ThreadPoolExecutor(max_workers=6) as pool:
        for url, p in zip(urls, pool.map(webpage.fetch, urls)):
            if p.ok:
                (run.path / "sources" / f"{p.key}.txt").write_text(p.text, encoding="utf-8")
            index[url] = {"key": p.key, "ok": p.ok, "status": p.status, "kind": p.kind,
                          "final_url": p.final_url, "error": p.error, "chars": len(p.text), "fetched": now_ist()}
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in claims:
        meta = index.get(c["source_url"])
        if not meta:
            c["precheck"] = {"page": "no valid URL", "quote_match": 0}
        elif not meta["ok"]:
            c["precheck"] = {"page": meta["error"] or "unreadable", "quote_match": 0}
        else:
            text = (run.path / "sources" / f"{meta['key']}.txt").read_text(encoding="utf-8")
            score, _ = webpage.find_quote(c["quote"], text)
            c["precheck"] = {"page": "ok", "quote_match": score}


def load_excerpt(run: Run, claim: dict) -> tuple[int, str]:
    """(score, passage) from the saved snapshot of the claim's source page."""
    import json
    idx = json.loads((run.path / "sources.json").read_text(encoding="utf-8")) if (run.path / "sources.json").exists() else {}
    meta = idx.get(claim["source_url"])
    if not meta or not meta["ok"]:
        return 0, ""
    text = (run.path / "sources" / f"{meta['key']}.txt").read_text(encoding="utf-8")
    return webpage.find_quote(claim["quote"], text)


def research_md(topic: dict, data: dict) -> str:
    out = [f"# Research: {topic['title']}", "",
           f"**Question:** {topic['question']}  ",
           f"**Answer in one line:** {data['answer_in_one_line']}", "",
           "## Summary", data["summary"], ""]
    for s in data["sections"]:
        out += [f"## {s['heading']}", s["notes"], ""]
    out += ["## Claims", "",
            "| Id | Claim | Source | Quote on page? |", "|---|---|---|---|"]
    for c in data["claims"]:
        m = c["precheck"]["quote_match"]
        mark = "✅" if m >= QUOTE_FOUND else ("〰️ partly" if m >= QUOTE_PARTIAL else
                                             ("❓ not found" if c["precheck"]["page"] == "ok" else "🚫 page unreadable"))
        pub = c["publisher"] or re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", c["source_url"])
        out.append(f"| {c['id']} | {c['claim']} | [{pub}]({c['source_url']}) {c['source_date']} | {mark} |")
    if data["open_questions"]:
        out += ["", "## Open questions", *[f"- {q}" for q in data["open_questions"]]]
    if data["risk_notes"]:
        out += ["", "## Risk notes", *[f"- {q}" for q in data["risk_notes"]]]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    args = ap.parse_args()
    run = open_run(args.run_id)
    research(run)
    print(f"  Saved {run.path.relative_to(config.ROOT)}/research.md")


if __name__ == "__main__":
    main()
