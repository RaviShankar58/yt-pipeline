"""Verify: an independent Claude fact-check -> claims.verified.json + verify_report.md

Two levels (VERIFY_MODE=cited, the default):
  1. Quick check of every claim (one Claude call, no browsing): the claim against the passage our pipeline found on
     its source page, plus the source's quality and age. Only claims that pass may go into the script.
  2. Full check (Claude browses: searches the web and opens pages) of only the claims the script cites, run by the
     script stage (verify_cited). A failed one gets ONE fix round there. So every fact in a video is fully checked,
     but facts the script never uses aren't.
VERIFY_MODE=all runs the full check on every claim up front (the old way).

    python -m pipeline.stages.verify <run_id>                  # the quick check (or the full check if mode=all)
    python -m pipeline.stages.verify <run_id> --full           # full check of every claim
    python -m pipeline.stages.verify <run_id> --second-opinion # also ask Gemini about weak/false ones
    python -m pipeline.stages.verify <run_id> --plant 4        # test: hide 4 wrong claims, see if they're caught
    python -m pipeline.stages.verify <run_id> --plant 4 --known-bad --controls 5 --model claude-sonnet-5-5
    python -m pipeline.stages.verify <run_id> --plant 4 --reuse 20261213-1530   # same test set again (A/B)

Verdicts: verified / weak / false. Only verified claims may be used in scripts; weak ones are flagged to the owner;
false ones are dropped. Each verification records its level: "screen" (quick) or "full".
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

MODE = config.VERIFY_MODE

VERDICTS = ["verified", "weak", "false"]
UNCHECKED = "unchecked"  # VERIFY_MODE=script: claims are labelled by code; the script's facts are checked later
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
SCREEN_FIELDS = {**{k: RESULT_FIELDS[k] for k in ("id", "verdict", "reason", "source_quality")},
                 "verdict": {"type": "string", "enum": VERDICTS + ["unread"]}}
SCREEN_SCHEMA = {
    "type": "object",
    "properties": {"results": {"type": "array", "items": {
        "type": "object", "properties": SCREEN_FIELDS,
        "required": list(SCREEN_FIELDS), "additionalProperties": False}}},
    "required": ["results"],
    "additionalProperties": False,
}


def usable_for_script(c: dict) -> bool:
    """Verified (quick or full), labelled but not yet checked (script mode: the script's facts are checked later), or
    a quick-checked claim whose page couldn't be read (the full check decides, if the script uses it)."""
    v = c["verification"]
    return (v["verdict"] in ("verified", UNCHECKED)
            or (v.get("unread", False) and v.get("level") == "screen"))


_OPINION = re.compile(r"/(opinion|opinions|commentary|comment|analysis|blog|blogs|editorial|op-ed|perspective)s?/", re.I)


def code_flags(run: Run, c: dict) -> tuple[bool, list[str]]:
    """What our code knows about a claim's source (no model call): (quote found on its page, warning labels)."""
    pre = c.get("precheck", {})
    score = pre["quote_match"] if "quote_match" in pre else load_excerpt(run, c)[0]
    flags = []
    if score < QUOTE_FOUND:
        flags.append("quote not found on its page" if pre.get("page") == "ok" else "page couldn't be read")
    url = c.get("source_url", "")
    if "wikipedia.org" in url:
        flags.append("Wikipedia")
    if _OPINION.search(url) or re.search(r"opinion|analysis|commentary", c.get("publisher") or "", re.I):
        flags.append("opinion or analysis piece")
    m = re.match(r"(\d{4})", c.get("source_date") or "")
    if m and datetime.now(IST).year - int(m.group(1)) >= 3:
        flags.append(f"old source ({m.group(1)})")
    return score >= QUOTE_FOUND, flags


def label_claims(run: Run, claims: list[dict]) -> list[dict]:
    """Script mode: no model call. Each claim gets labels from what our code knows: was the researcher's quote found
    on the source page, is the source Wikipedia or an opinion/analysis page, how old is it. The script writer is told
    to prefer strong facts; the script's facts are checked by Gemini after the revision."""
    out = []
    for c in claims:
        found, flags = code_flags(run, c)
        out.append({**c, "verification": {"verdict": UNCHECKED, "level": "label", "quote_found": found,
                                          "flags": flags, "reason": "; ".join((["quote found on its page"] if found
                                                                               else []) + flags),
                                          "evidence_url": "", "evidence_quote": "", "corrected_claim": "",
                                          "source_quality": "", "opened_page": False},
                    "usable": True})
    return out


def add_corrections(run: Run, res: dict) -> list[str]:
    """Each correct version the script fact check found on a source becomes a usable fact (X1, X2, …) in
    claims.verified.json, so the final edit can cite it. Returns the new ids."""
    claims = run.read_json("claims.verified.json")
    have = {c["id"] for c in claims}
    new_ids = []
    for issue in res.get("issues", []):
        if not (issue.get("correction") and issue.get("source_url")):
            continue
        n = len([i for i in have if i.startswith("X")]) + 1
        cid = f"X{n}"
        have.add(cid)
        issue["fact_id"] = cid
        claims.append({"id": cid, "claim": issue["correction"], "source_url": issue["source_url"],
                       "publisher": _domain(issue["source_url"]), "source_date": "", "quote": "",
                       "verification": {"verdict": "verified", "level": "factcheck", "evidence_url": issue["source_url"],
                                        "reason": f"Correct version found by the script fact check ({issue['line']}: "
                                                  f"{issue['problem']})", "evidence_quote": "", "corrected_claim": "",
                                        "source_quality": "", "opened_page": True},
                       "usable": True})
        new_ids.append(cid)
    if new_ids:
        run.write_json("claims.verified.json", claims)
    return new_ids


def level(c: dict) -> str:
    """"screen" (quick check only) or "full". Claims checked before the two levels existed were all full checks."""
    return c.get("verification", {}).get("level", "full")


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


def _check_batch(run: Run, batch: list[dict], stage: str, model: str, effort: str,
                 prompt_name: str = "verifier") -> dict[str, dict]:
    system = prompts.load(prompt_name, TODAY=f"{datetime.now(IST):%Y-%m-%d}")
    prompt = (f"Check these {len(batch)} claims.\n\n" + "\n\n".join(_claim_block(run, c) for c in batch))
    out: dict[str, dict] = {}
    for attempt in (1, 2):
        todo = [c for c in batch if c["id"] not in out]
        if not todo:
            break
        if attempt == 2:
            prompt = (f"Check these {len(todo)} claims.\n\n" + "\n\n".join(_claim_block(run, c) for c in todo))
        try:
            r = ask_claude(prompt, system=system, schema=VERIFY_SCHEMA, web=True, stage=stage, run=run,
                           model=model, effort=effort)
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
                  workers: int = 3, model: str | None = None, effort: str | None = None,
                  prompt_name: str = "verifier") -> list[dict]:
    """The full check: Claude browses where the excerpt isn't enough."""
    model, effort = model or config.VERIFY_MODEL, effort or config.VERIFY_EFFORT
    batches = _batches(claims, batch_size)
    print(f"  Full fact-check of {len(claims)} claims with {model} ({len(batches)} batches, {workers} at a time)...")
    results: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(lambda b: _check_batch(run, b, stage, model, effort, prompt_name), batches):
            results.update(res)
    checked = []
    for c in claims:
        v = results[c["id"]]
        checked.append({**c, "verification": {**{k: v[k] for k in v if k != "id"}, "level": "full"},
                        "usable": v["verdict"] == "verified"})
    return checked


def screen_claims(run: Run, claims: list[dict], *, stage: str = "verify_screen", batch_size: int = 30,
                  model: str | None = None, effort: str | None = None) -> list[dict]:
    """The quick check: no browsing, one call per 30 claims. Judged from the excerpt and the source alone."""
    model, effort = model or config.SCREEN_MODEL, effort or config.SCREEN_EFFORT
    system = prompts.load("fact_screen", TODAY=f"{datetime.now(IST):%Y-%m-%d}")
    print(f"  Quick fact-check of {len(claims)} claims with {model} (no browsing)...")
    results: dict[str, dict] = {}
    for i in range(0, len(claims), batch_size):
        batch = claims[i:i + batch_size]
        prompt = f"Screen these {len(batch)} claims.\n\n" + "\n\n".join(_claim_block(run, c) for c in batch)
        try:
            r = ask_claude(prompt, system=system, schema=SCREEN_SCHEMA, stage=stage, run=run, model=model,
                           effort=effort)
            results.update({x["id"]: x for x in r.data["results"]})
        except LLMError as e:
            print(f"    ! quick check failed: {str(e)[:200]}")
    checked = []
    for c in claims:
        v = results.get(c["id"]) or {"verdict": "weak", "reason": "NOT CHECKED: the quick check returned no result.",
                                     "source_quality": "", "not_checked": True}
        if v["verdict"] == "unread":  # stored as weak (never shown as verified), but the script may use it
            v = {**v, "verdict": "weak", "unread": True}
        checked.append({**c, "verification": {**{k: v[k] for k in v if k != "id"}, "level": "screen",
                                              "evidence_url": "", "evidence_quote": "", "corrected_claim": "",
                                              "opened_page": False},
                        "usable": v["verdict"] == "verified"})
    return checked


def verify_cited(run: Run, ids: list[str], *, stage: str = "verify_cited") -> list[str]:
    """Full check of the cited claims that only had the quick check; results go into claims.verified.json.
    Returns the cited ids that are not verified (failed now, or before)."""
    claims = run.read_json("claims.verified.json")
    wanted = set(ids)
    todo = [c for c in claims if c["id"] in wanted and level(c) != "full"]
    if todo:
        base = [{k: v for k, v in c.items() if k not in ("verification", "usable", "second_opinion")} for c in todo]
        done = {c["id"]: c for c in verify_claims(run, base, stage=stage)}
        claims = [{**done[c["id"]], "screen": c["verification"]} if c["id"] in done else c for c in claims]
        run.write_json("claims.verified.json", claims)
        run.write_file("verify_report.md", report_md(run, claims))
    failed = [c["id"] for c in claims if c["id"] in wanted and c["verification"]["verdict"] != "verified"]
    prev = run.status().get("stages", {}).get(stage, {})
    run.set_stage(stage, "done", checked=prev.get("checked", 0) + len(todo), cited=len(wanted),
                  failed=sorted(set(prev.get("failed", [])) | set(failed)))
    if todo:
        print(f"  Full check of {len(todo)} cited claim(s): "
              + (f"failed {', '.join(failed)}" if failed else "all verified"))
    return failed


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


SCRIPT_CHECK_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ok", "issues"]},
        "facts_checked": {"type": "integer"},
        "issues": {"type": "array", "items": {"type": "object", "properties": {
            "line": {"type": "string"}, "words": {"type": "string"},
            "kind": {"type": "string", "enum": ["wrong", "outdated", "unconfirmed", "misleading"]},
            "problem": {"type": "string"}, "correction": {"type": "string"}, "source_url": {"type": "string"}},
            "required": ["line", "words", "kind", "problem", "correction", "source_url"]}},
    },
    "required": ["verdict", "facts_checked", "issues"],
}


def _claims_by_id(run: Run) -> dict[str, dict]:
    name = "claims.verified.json" if run.file("claims.verified.json").exists() else "claims.json"
    return {c["id"]: c for c in run.read_json(name)}


def script_lines_text(script: dict, claims: dict[str, dict], run: Run | None = None) -> str:
    """The script for the fact-checker: each line with the facts (and sources) the writer relied on, and the warning
    labels our code found for their sources."""
    names = {"asker": "asker", "explainer": "narrator"}
    rows = []
    for s in script["scenes"]:
        rows.append(f"{s['id']} ({names.get(s.get('speaker'), s.get('speaker', ''))}): \"{s['narration_roman']}\"")
        for i in s.get("claim_ids", []):
            c = claims.get(i)
            if c:
                flags = c.get("verification", {}).get("flags")
                if flags is None and run is not None and c.get("source_url"):
                    flags = code_flags(run, c)[1]
                rows.append(f"  Fact {i}: {c['claim']} (source: {c['source_url']}, {c.get('publisher') or '?'}, "
                            f"{c.get('source_date') or 'date unknown'}; quote: \"{c.get('quote', '')[:300]}\")"
                            + (f"\n    ⚠ {', '.join(flags)}" if flags else ""))
    if script.get("example_math"):
        rows.append("\nExample math (hypothetical, not facts): " + json.dumps(script["example_math"], ensure_ascii=False))
    return "\n".join(rows)


def check_script(run: Run, script: dict, *, stage: str = "script_factcheck", claims: dict | None = None) -> dict:
    """One fresh Gemini call (Antigravity, with Google Search) checks every fact the script states.
    Returns {"verdict": "ok"|"issues", "facts_checked", "issues": [...], "checker", "at"}. If Gemini fails, the
    Sonnet fallback checks it (Claude tokens only then). Never raises: a failed check is reported as not checked."""
    claims = claims if claims is not None else _claims_by_id(run)
    prompt = prompts.load("script_factcheck", TODAY=f"{datetime.now(IST):%Y-%m-%d}",
                          LINES=script_lines_text(script, claims, run))
    try:
        r = ask_gemini(prompt, system="You are a strict, independent fact-checker. You check every fact with Google "
                       "Search and report only real problems.", search=True, schema=SCRIPT_CHECK_SCHEMA,
                       stage=stage, run=run, timeout_s=900)
        out = dict(r.data)
        out["checker"] = f"{r.provider}/{r.backend}/{r.model}"
    except Exception as e:  # noqa: BLE001 — reported to the owner instead of stopping the video
        print(f"  ! script fact check failed: {str(e)[:200]}")
        out = {"verdict": "not_checked", "facts_checked": 0, "issues": [], "checker": "", "error": str(e)[:300]}
    out["at"] = now_ist()
    return out


def fact_issues_text(res: dict) -> str:
    return "\n".join(f"- {i['line']} ({i['kind']}): \"{i['words']}\": {i['problem']}"
                     + (f" Correct version: {i['correction']}" if i.get("correction") else "")
                     + (f" (source: {i['source_url']})" if i.get("source_url") else "")
                     for i in res.get("issues", []))


def facts_line(run: Run) -> str:
    """One line for the owner: how the facts in the script were checked."""
    if run.file("factcheck.json").exists():
        fc = run.read_json("factcheck.json")
        left = fc.get("left", [])
        if fc.get("verdict") == "not_checked":
            line = "⚠️ Facts NOT checked: the fact check failed (" + fc.get("error", "")[:120] + ")"
        else:
            line = (f"Facts: {fc.get('facts_checked', '?')} checked by Gemini with a fresh Google search; "
                    + ("all correct ✅" if not fc.get("issues") else
                       f"{len(fc['issues'])} problem(s) found" + ("; the final edit fixed them ✅" if not left else "")))
        for later in fc.get("later", []):
            line += f"\nAfter the change ({later.get('why', 'edit')}): " + (
                "facts ok ✅" if later.get("verdict") == "ok" else
                f"⚠️ {len(later.get('issues', []))} fact problem(s): " + "; ".join(
                    f"{i['line']}: {i['problem'][:80]}" for i in later.get("issues", [])[:3]))
        if left:
            line += "\n⚠️ Still in the script after the final edit: " + "; ".join(left[:3])
        return line
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")}
    if any(c["verification"]["verdict"] == UNCHECKED for c in claims.values()):
        return "Facts: not checked yet (the script's facts are checked by Gemini after the revision)"
    script = run.read_json("script.json") if run.file("script.json").exists() else {"scenes": []}
    used = [i for i in dict.fromkeys(i for s in script["scenes"] for i in s.get("claim_ids", [])) if i in claims]
    full_ok = [i for i in used if level(claims[i]) == "full" and claims[i]["verification"]["verdict"] == "verified"]
    bad = [i for i in used if i not in full_ok]
    n = counts(list(claims.values()))
    line = f"Facts in this video: {len(used)}, " + (f"all fully checked ✅" if not bad else
                                                     f"⚠️ NOT confirmed by the full check: {', '.join(bad)}")
    return line + (f"\nResearch: {len(claims)} claims · ✅ {n['verified']} usable · ⚠️ {n['weak']} weak · "
                   f"❌ {n['false']} false (not used)")


def counts(claims: list[dict]) -> dict[str, int]:
    return {v: sum(c["verification"]["verdict"] == v for c in claims) for v in VERDICTS + [UNCHECKED]}


def verify(run: Run, *, use_second_opinion: bool = False, full: bool = False) -> list[dict]:
    claims = run.read_json("claims.json")
    full = full or MODE == "all"
    if MODE == "script" and not full:
        labelled = label_claims(run, claims)
        run.write_json("claims.verified.json", labelled)
        run.write_file("verify_report.md", report_md(run, labelled))
        weak = sum(bool(c["verification"]["flags"]) for c in labelled)
        run.set_stage("verify", "done", level="label", claims=len(labelled), flagged=weak)
        print(f"  Facts labelled by code (no model call): {len(labelled)} claims, {weak} with a warning label. "
              "The script's facts get one Gemini check after the revision.")
        return labelled
    run.set_stage("verify", "running")
    try:
        checked = verify_claims(run, claims) if full else screen_claims(run, claims)
    except Exception as e:
        run.set_stage("verify", "failed", error=str(e)[:500])
        raise
    if use_second_opinion:
        second_opinion(run, checked)
    run.write_json("claims.verified.json", checked)
    run.write_file("verify_report.md", report_md(run, checked))
    n = counts(checked)
    not_checked = sum(bool(c["verification"].get("not_checked")) for c in checked)
    unread = sum(bool(c["verification"].get("unread")) for c in checked)
    run.set_stage("verify", "done", **n, not_checked=not_checked, unread=unread, level="full" if full else "screen")
    print(f"  {'Full' if full else 'Quick'} check: ✅ verified {n['verified']}   ⚠️ weak {n['weak']}"
          + (f" (of them {unread} unread: usable, the full check decides)" if unread else "")
          + f"   ❌ false {n['false']}"
          + (f"   (not checked: {not_checked})" if not_checked else ""))
    return checked


def report_md(run: Run, claims: list[dict]) -> str:
    n = counts(claims)
    topic = run.read_json("topic.json") if run.file("topic.json").exists() else {"title": run.id}
    nfull = sum(level(c) == "full" for c in claims)
    out = [f"# Fact-check: {topic['title']}", "",
           f"✅ **{n['verified']} verified** · ⚠️ **{n['weak']} weak** · ❌ **{n['false']} false** "
           f"(checked {now_ist()[:16].replace('T', ' ')} by Claude)", "",
           f"{nfull} of {len(claims)} claims had the **full check** (Claude browsed to confirm them); the rest had only "
           "the **quick check** (the claim against its source page's text, no browsing). Every fact the script uses "
           "gets the full check.", ""]
    if n[UNCHECKED]:
        out[2] = (f"{len(claims)} researched claims, **labelled by code** (no model call). Every fact the script uses is "
                  "checked by Gemini with a fresh Google search after the script's revision (`factcheck.json`).")
    for verdict, title in (("false", "❌ False: dropped"), ("weak", "⚠️ Weak: don't use unless fixed"),
                           (UNCHECKED, "🔹 Researched (labels by code; checked on the script)"),
                           ("verified", "✅ Verified")):
        group = [c for c in claims if c["verification"]["verdict"] == verdict]
        if not group:
            continue
        out += [f"## {title} ({len(group)})", ""]
        for c in group:
            v = c["verification"]
            lvl = {"full": "full check", "screen": "quick check", "label": "labels only",
                   "factcheck": "found by the script fact check"}.get(level(c), level(c))
            out.append(f"- **{c['id']}** {c['claim']} ({lvl})  ")
            out.append(f"  _{v['reason']}_  ")
            if c.get("screen"):
                out.append(f"  Quick check said **{c['screen']['verdict']}**: {c['screen']['reason']}  ")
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


def _strip(c: dict) -> dict:
    return {k: v for k, v in c.items() if k not in ("verification", "usable", "second_opinion", "screen")}


def _tokens_since(run: Run, stage: str, since: str) -> dict:
    from pipeline.common.costlog import LEDGER
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()]
    rows = [r for r in rows if r.get("run") == run.id and r.get("stage") == stage and r.get("at", "") >= since]
    return {"calls": len(rows),
            "tokens_in": sum(r["input_tokens"] + r["cache_write_tokens"] + r["cache_read_tokens"] for r in rows),
            "tokens_out": sum(r["output_tokens"] for r in rows),
            "api_equivalent_usd": round(sum(r.get("api_equivalent_usd") or 0 for r in rows), 2)}


def _make_test_set(run: Run, n: int, seed: int | None, controls: int | None, known_bad: bool) -> list[dict]:
    """Planted wrong claims + true controls (+ claims an earlier FULL check flagged weak/false, if known_bad)."""
    all_claims = run.read_json("claims.verified.json")
    verified = [c for c in all_claims if c["verification"]["verdict"] == "verified"]
    verified.sort(key=lambda c: level(c) != "full")  # fully checked claims make the best controls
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
    test = []
    for c in targets:
        if c["id"] in planted:
            test.append({**_strip(c), "claim": planted[c["id"]]["falsified_claim"],
                         "_role": "planted", "_what": planted[c["id"]]["what_changed"]})
    ctrl = [c for c in verified if c["id"] not in planted]
    for c in (ctrl[:controls] if controls is not None else ctrl):
        test.append({**_strip(c), "_role": "control", "_what": ""})
    if known_bad:
        for c in all_claims:
            v = c["verification"]
            if level(c) == "full" and v["verdict"] != "verified" and not v.get("not_checked"):
                test.append({**_strip(c), "_role": "known_bad", "_what": f"earlier full check: {v['verdict']}"})
    return test


def plant_test(run: Run, n: int = 4, seed: int | None = None, *, controls: int | None = None,
               known_bad: bool = False, reuse: str = "", model: str | None = None, effort: str | None = None,
               prompt_name: str = "verifier", screen: bool = False) -> dict:
    """Make n true claims subtly wrong, mix them with true controls (and, with known_bad, the claims an earlier full
    check flagged), and run the fact-check on them. `reuse` re-runs an earlier test set (to compare settings);
    `screen` tests the quick check instead of the full one."""
    test_dir = run.path / "plant_test"
    test_dir.mkdir(exist_ok=True)
    if reuse:
        test = json.loads((test_dir / f"claims_{reuse}.json").read_text())["test_set"]
    else:
        test = _make_test_set(run, n, seed, controls, known_bad)
    roles = {c["id"]: (c["_role"], c["_what"]) for c in test}
    claims = [{k: v for k, v in c.items() if not k.startswith("_")} for c in test]
    stage = "verify_plant_screen" if screen else "verify_plant_test"
    who = f"{model or (config.SCREEN_MODEL if screen else config.VERIFY_MODEL)}, " + \
          f"{effort or (config.SCREEN_EFFORT if screen else config.VERIFY_EFFORT)} effort, " + \
          ("quick check" if screen else f"prompt {prompt_name}")
    count = {r: sum(x[0] == r for x in roles.values()) for r in ("planted", "control", "known_bad")}
    print(f"  Test set: {count['planted']} planted wrong, {count['control']} true controls, "
          f"{count['known_bad']} flagged by an earlier full check. Checker: {who}")
    since = now_ist()
    checked = (screen_claims(run, claims, stage=stage, model=model, effort=effort) if screen else
               verify_claims(run, claims, stage=stage, model=model, effort=effort, prompt_name=prompt_name))
    rows, res = [], {"caught": 0, "flagged_weak": 0, "missed": 0, "false_alarms": 0, "known_bad_kept": 0,
                     "known_bad_missed": 0}
    for c in checked:
        v = c["verification"]["verdict"]
        role, what = roles[c["id"]]
        if role == "planted":
            outcome = {"false": "caught", "weak": "flagged weak"}.get(v, "MISSED")
            res["caught"] += v == "false"
            res["flagged_weak"] += v == "weak"
            res["missed"] += v == "verified"
        elif role == "known_bad":
            outcome = "still flagged" if v != "verified" else "MISSED (passed now)"
            res["known_bad_kept"] += v != "verified"
            res["known_bad_missed"] += v == "verified"
        else:
            outcome = "ok" if v == "verified" else "false alarm"
            res["false_alarms"] += v != "verified"
        if outcome != "ok":
            rows.append((c["id"], role, what, c["claim"], v, outcome, c["verification"]["reason"]))
    usage = _tokens_since(run, stage, since)
    result = {"at": now_ist(), "checker": who, **count, **res, **usage,
              "tokens_per_claim": round((usage["tokens_in"] + usage["tokens_out"]) / max(1, len(claims)))}
    tag = "screen" if screen else re.sub(r"^claude-|-\d.*$", "", model or config.VERIFY_MODEL)
    stamp = f"{reuse}_{tag}_{datetime.now(IST):%H%M}" if reuse else f"{datetime.now(IST):%Y%m%d-%H%M}"
    (test_dir / f"claims_{stamp}.json").write_text(json.dumps(
        {"test_set": test, "checked": checked, "result": result}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Planted-error test ({stamp})", "", f"Checker: {who}", "",
          f"- Planted wrong claims: **{count['planted']}** → caught as false **{res['caught']}**, flagged weak "
          f"**{res['flagged_weak']}**, **missed {res['missed']}**",
          f"- Claims an earlier full check flagged: {count['known_bad']} → still flagged **{res['known_bad_kept']}**, "
          f"**passed now {res['known_bad_missed']}**",
          f"- True controls: {count['control']} → false alarms: {res['false_alarms']}",
          f"- Tokens: {usage['tokens_in']:,} in, {usage['tokens_out']:,} out "
          f"(~{result['tokens_per_claim']:,} per claim; ${usage['api_equivalent_usd']} at API prices)", "",
          "| Id | Type | What was changed | Claim as tested | Verdict | Outcome | Checker's reason |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {' | '.join(str(x).replace('|', '/') for x in row)} |" for row in rows]
    (test_dir / f"report_{stamp}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    run.set_stage(stage, "done", **{k: v for k, v in result.items() if k != "at"})
    print(f"  Planted {count['planted']}: caught {res['caught']}, flagged weak {res['flagged_weak']}, "
          f"MISSED {res['missed']}. Known-bad {count['known_bad']}: still flagged {res['known_bad_kept']}. "
          f"False alarms: {res['false_alarms']}/{count['control']}. ~{result['tokens_per_claim']:,} tokens per claim.")
    print(f"  Report: {(test_dir / f'report_{stamp}.md').relative_to(config.ROOT)}  (test set id: {stamp})")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--full", action="store_true", help="full check of every claim (instead of the quick check)")
    ap.add_argument("--second-opinion", action="store_true", help="ask Gemini to re-check weak/false claims")
    ap.add_argument("--plant", type=int, metavar="N", help="planted-error test with N wrong claims")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--controls", type=int, help="plant test: at most this many true controls")
    ap.add_argument("--known-bad", action="store_true", help="plant test: add the claims an earlier full check flagged")
    ap.add_argument("--reuse", default="", help="plant test: re-run an earlier test set (its id)")
    ap.add_argument("--model", help="plant test: the checker's model")
    ap.add_argument("--effort", help="plant test: the checker's effort")
    ap.add_argument("--prompt", default="verifier", help="plant test: the checker's prompt (prompts/<name>.md)")
    ap.add_argument("--screen", action="store_true", help="plant test: test the quick check")
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.plant or args.reuse:
        plant_test(run, args.plant or 0, args.seed, controls=args.controls, known_bad=args.known_bad,
                   reuse=args.reuse, model=args.model, effort=args.effort, prompt_name=args.prompt,
                   screen=args.screen)
    else:
        verify(run, use_second_opinion=args.second_opinion, full=args.full)
        print(f"  Saved {run.path.relative_to(config.ROOT)}/verify_report.md")


if __name__ == "__main__":
    main()
