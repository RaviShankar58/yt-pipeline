"""Verify: an independent Claude fact-check of every claim -> claims.verified.json + verify_report.md

    python -m pipeline.stages.verify <run_id>                  # check all claims
    python -m pipeline.stages.verify <run_id> --second-opinion # also ask Gemini about weak/false ones
    python -m pipeline.stages.verify <run_id> --plant 4        # test: hide 4 wrong claims, see if they're caught

Claims go to Claude in small batches (several in parallel). Each claim carries the passage
our pipeline found on its source page; Claude opens pages and searches the web itself when
that isn't enough. Verdicts: verified / weak / false. Only verified claims may be used in
scripts; weak ones are flagged to the owner; false ones are dropped.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from pipeline import config
from pipeline.common import prompts
from pipeline.common.llm import LLMError, ask_claude, ask_gemini
from pipeline.common.runs import IST, Run, now_ist, open_run
from pipeline.stages.research import QUOTE_FOUND, QUOTE_PARTIAL, load_excerpt

VERDICTS = ["verified", "weak", "false"]
RESULT_FIELDS = {
    "id": {"type": "string"},
    "verdict": {"type": "string", "enum": VERDICTS},
    "reason": {"type": "string"},
    "evidence_url": {"type": "string"},
    "evidence_quote": {"type": "string"},
    "corrected_claim": {"type": "string"},
    "source_quality": {"type": "string"},
    "opened_page": {"type": "boolean"},
}
VERIFY_SCHEMA = {
    "type": "object",
    "properties": {"results": {"type": "array", "items": {
        "type": "object", "properties": RESULT_FIELDS,
        "required": list(RESULT_FIELDS), "additionalProperties": False}}},
    "required": ["results"],
    "additionalProperties": False,
}


def _claim_block(run: Run, c: dict) -> str:
    lines = [f"### {c['id']}", f"Claim: {c['claim']}",
             f"Researcher's source: {c['source_url']} ({c.get('publisher') or 'publisher unknown'}, "
             f"{c.get('source_date') or 'date unknown'})",
             f"Researcher's quote: \"{c['quote']}\""]
    pre = c.get("precheck", {})
    score, excerpt = load_excerpt(run, c)
    if score >= QUOTE_PARTIAL and excerpt:
        note = "the quote was found" if score >= QUOTE_FOUND else f"only a partial match ({score}%) for the quote"
        lines.append(f"Page excerpt (fetched by our pipeline from the source URL; {note}):\n<<<\n{excerpt}\n>>>")
    elif pre.get("page") == "ok":
        lines.append(f"Note: our pipeline read the page but did NOT find the quoted text (best match {score}%).")
    else:
        lines.append(f"Note: our pipeline could not read the page ({pre.get('page', 'unknown')}). Open it yourself "
                     "or find another source.")
    return "\n".join(lines)


def _batches(claims: list[dict], size: int) -> list[list[dict]]:
    """Keep claims from the same source together, so a page is opened once."""
    groups: dict[str, list[dict]] = {}
    for c in claims:
        groups.setdefault(c["source_url"], []).append(c)
    batches: list[list[dict]] = []
    for g in sorted(groups.values(), key=len, reverse=True):
        for i in range(0, len(g), size):
            part = g[i:i + size]
            for b in batches:
                if len(b) + len(part) <= size:
                    b.extend(part)
                    break
            else:
                batches.append(list(part))
    return batches


def _check_batch(run: Run, batch: list[dict], stage: str) -> dict[str, dict]:
    system = prompts.load("verifier", TODAY=f"{datetime.now(IST):%Y-%m-%d}")
    prompt = (f"Check these {len(batch)} claims.\n\n" + "\n\n".join(_claim_block(run, c) for c in batch))
    out: dict[str, dict] = {}
    for attempt in (1, 2):
        todo = [c for c in batch if c["id"] not in out]
        if not todo:
            break
        if attempt == 2:
            prompt = (f"Check these {len(todo)} claims.\n\n" + "\n\n".join(_claim_block(run, c) for c in todo))
        try:
            r = ask_claude(prompt, system=system, schema=VERIFY_SCHEMA, web=True, stage=stage, run=run)
            for res in r.data["results"]:
                if res["id"] in {c["id"] for c in todo}:
                    out[res["id"]] = res
        except LLMError as e:
            print(f"    ! batch attempt {attempt} failed: {str(e)[:200]}")
    for c in batch:
        out.setdefault(c["id"], {"id": c["id"], "verdict": "weak", "reason": "NOT CHECKED: the fact-checker "
                                 "returned no result for this claim.", "evidence_url": "", "evidence_quote": "",
                                 "corrected_claim": "", "source_quality": "", "opened_page": False,
                                 "not_checked": True})
    return out


def verify_claims(run: Run, claims: list[dict], *, stage: str = "verify", batch_size: int = 7,
                  workers: int = 3) -> list[dict]:
    batches = _batches(claims, batch_size)
    print(f"  Fact-checking {len(claims)} claims with Claude ({len(batches)} batches, {workers} at a time)...")
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(lambda b: _check_batch(run, b, stage), batches):
            results.update(res)
    checked = []
    for c in claims:
        v = results[c["id"]]
        checked.append({**c, "verification": {k: v[k] for k in v if k != "id"}, "usable": v["verdict"] == "verified"})
    return checked


def second_opinion(run: Run, claims: list[dict]) -> None:
    """Ask Gemini (a different model family) to re-check claims Claude marked weak or false."""
    doubtful = [c for c in claims if c["verification"]["verdict"] != "verified"]
    if not doubtful:
        return
    print(f"  Second opinion from Gemini on {len(doubtful)} weak/false claims...")
    schema = {"type": "object", "properties": {"results": {"type": "array", "items": {
        "type": "object", "properties": {k: RESULT_FIELDS[k] for k in ("id", "verdict", "reason", "evidence_url")},
        "required": ["id", "verdict", "reason", "evidence_url"]}}}, "required": ["results"]}
    prompt = ("Independently fact-check each claim below using web search. Compare every number, date, name and "
              "period. Verdict verified / weak / false, with a one-sentence reason and the URL you relied on.\n\n"
              + "\n".join(f"- {c['id']}: {c['claim']}" for c in doubtful))
    try:
        r = ask_gemini(prompt, system="You are a strict fact-checker.", search=True, schema=schema,
                       stage="verify_second_opinion", run=run)
        by_id = {x["id"]: x for x in r.data["results"]}
        for c in doubtful:
            if c["id"] in by_id:
                c["second_opinion"] = {k: v for k, v in by_id[c["id"]].items() if k != "id"}
    except Exception as e:  # noqa: BLE001 — optional step
        print(f"  ! second opinion failed: {e}")


def counts(claims: list[dict]) -> dict[str, int]:
    return {v: sum(c["verification"]["verdict"] == v for c in claims) for v in VERDICTS}


def verify(run: Run, *, use_second_opinion: bool = False) -> list[dict]:
    claims = run.read_json("claims.json")
    run.set_stage("verify", "running")
    try:
        checked = verify_claims(run, claims)
    except Exception as e:
        run.set_stage("verify", "failed", error=str(e)[:500])
        raise
    if use_second_opinion:
        second_opinion(run, checked)
    run.write_json("claims.verified.json", checked)
    run.write_file("verify_report.md", report_md(run, checked))
    n = counts(checked)
    not_checked = sum(bool(c["verification"].get("not_checked")) for c in checked)
    run.set_stage("verify", "done", **n, not_checked=not_checked)
    print(f"  ✅ verified {n['verified']}   ⚠️ weak {n['weak']}   ❌ false {n['false']}"
          + (f"   (not checked: {not_checked})" if not_checked else ""))
    return checked


def report_md(run: Run, claims: list[dict]) -> str:
    n = counts(claims)
    topic = run.read_json("topic.json") if run.file("topic.json").exists() else {"title": run.id}
    out = [f"# Fact-check: {topic['title']}", "",
           f"✅ **{n['verified']} verified** · ⚠️ **{n['weak']} weak** · ❌ **{n['false']} false** "
           f"(checked {now_ist()[:16].replace('T', ' ')} by Claude)", ""]
    for verdict, title in (("false", "❌ False: dropped"), ("weak", "⚠️ Weak: don't use unless fixed"),
                           ("verified", "✅ Verified")):
        group = [c for c in claims if c["verification"]["verdict"] == verdict]
        if not group:
            continue
        out += [f"## {title} ({len(group)})", ""]
        for c in group:
            v = c["verification"]
            out.append(f"- **{c['id']}** {c['claim']}  ")
            out.append(f"  _{v['reason']}_  ")
            if v.get("corrected_claim"):
                out.append(f"  ➜ Correct version: {v['corrected_claim']}  ")
            if v.get("evidence_url"):
                out.append(f"  Evidence: [{_domain(v['evidence_url'])}]({v['evidence_url']})"
                           + (f": \"{v['evidence_quote'][:220]}\"" if v.get("evidence_quote") else ""))
            if c.get("second_opinion"):
                so = c["second_opinion"]
                out.append(f"  Gemini's second opinion: **{so['verdict']}**: {so['reason']}")
        out.append("")
    return "\n".join(out)


def _domain(url: str) -> str:
    return re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", url)


# =============================================================================
# Planted-error test (phases.md: "the verifier catches every wrong claim we plant")
# =============================================================================
FALSIFY_SCHEMA = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {
        "type": "object",
        "properties": {"id": {"type": "string"}, "falsified_claim": {"type": "string"},
                       "what_changed": {"type": "string"}},
        "required": ["id", "falsified_claim", "what_changed"]}}},
    "required": ["items"],
}


def plant_test(run: Run, n: int = 4, seed: int | None = None) -> dict:
    """Make n true claims subtly wrong, mix them with the untouched true claims, and re-run the fact-check."""
    verified = [c for c in run.read_json("claims.verified.json") if c["verification"]["verdict"] == "verified"]
    if len(verified) < n + 2:
        raise SystemExit(f"Need at least {n + 2} verified claims to run the test; this pack has {len(verified)}.")
    rng = random.Random(seed)
    with_numbers = [c for c in verified if re.search(r"\d", c["claim"])]
    pool = with_numbers if len(with_numbers) >= n else verified
    targets = rng.sample(pool, n)
    prompt = ("For a fact-checker test, rewrite each true claim below so it becomes subtly FALSE but still "
              "plausible. Make exactly one change per claim, and vary the kind of change across claims: change a "
              "number by 10–40%, shift a year or quarter, swap the company or person, flip a direction (rise → "
              "fall), or change the unit (crore → lakh). Keep the wording otherwise identical.\n\n"
              + "\n".join(f"- {c['id']}: {c['claim']}" for c in targets))
    r = ask_gemini(prompt, system="You write test cases for fact-checkers.", search=False,
                   schema=FALSIFY_SCHEMA, stage="plant_test_make", run=run)
    planted = {x["id"]: x for x in r.data["items"] if x["id"] in {c["id"] for c in targets}}
    planted = {k: v for k, v in planted.items()
               if v["falsified_claim"].strip() != next(c["claim"] for c in targets if c["id"] == k).strip()}

    test_claims = []
    for c in verified:
        base = {k: v for k, v in c.items() if k not in ("verification", "usable", "second_opinion")}
        if c["id"] in planted:
            base["claim"] = planted[c["id"]]["falsified_claim"]
        test_claims.append(base)

    print(f"  Planted {len(planted)} wrong claims among {len(test_claims)} (the rest are true controls).")
    checked = verify_claims(run, test_claims, stage="verify_plant_test")
    rows, caught, partial, missed, false_alarms = [], 0, 0, 0, 0
    for c in checked:
        v = c["verification"]["verdict"]
        if c["id"] in planted:
            outcome = {"false": "caught", "weak": "flagged weak"}.get(v, "MISSED")
            caught += v == "false"
            partial += v == "weak"
            missed += v == "verified"
            rows.append((c["id"], "planted", planted[c["id"]]["what_changed"], c["claim"], v, outcome,
                         c["verification"]["reason"]))
        elif v != "verified":
            false_alarms += 1
            rows.append((c["id"], "control", "", c["claim"], v, "false alarm", c["verification"]["reason"]))

    result = {"at": now_ist(), "planted": len(planted), "caught": caught, "flagged_weak": partial,
              "missed": missed, "controls": len(test_claims) - len(planted), "false_alarms": false_alarms}
    test_dir = run.path / "plant_test"
    test_dir.mkdir(exist_ok=True)
    stamp = f"{datetime.now(IST):%Y%m%d-%H%M}"
    (test_dir / f"claims_{stamp}.json").write_text(json.dumps(
        {"planted": planted, "checked": checked}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Planted-error test ({stamp})", "",
          f"- Planted wrong claims: **{len(planted)}** → caught as false **{caught}**, flagged weak **{partial}**, "
          f"**missed {missed}**",
          f"- True controls: {result['controls']} → false alarms: {false_alarms}", "",
          "| Id | Type | What was changed | Claim as tested | Verdict | Outcome | Checker's reason |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {' | '.join(str(x).replace('|', '/') for x in row)} |" for row in rows]
    (test_dir / f"report_{stamp}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    run.set_stage("plant_test", "done", **{k: v for k, v in result.items() if k != "at"})
    print(f"  Planted {len(planted)}: caught {caught}, flagged weak {partial}, MISSED {missed}. "
          f"False alarms on true claims: {false_alarms}/{result['controls']}")
    print(f"  Report: {(test_dir / f'report_{stamp}.md').relative_to(config.ROOT)}")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--second-opinion", action="store_true", help="ask Gemini to re-check weak/false claims")
    ap.add_argument("--plant", type=int, metavar="N", help="planted-error test with N wrong claims")
    ap.add_argument("--seed", type=int)
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.plant:
        plant_test(run, args.plant, args.seed)
    else:
        verify(run, use_second_opinion=args.second_opinion)
        print(f"  Saved {run.path.relative_to(config.ROOT)}/verify_report.md")


if __name__ == "__main__":
    main()
