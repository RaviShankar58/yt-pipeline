"""Script: verified claims -> script.json (scenes with narration, captions text, visuals, metadata).

    python -m pipeline.stages.script <run_id>

Four steps (a "writers' room"):
  1. Draft:    Claude writes the Short from VERIFIED claims only, following prompts/style_guide.md.
  2. Critique: Gemini (a different model) reviews it as a young viewer and a tough editor:
               scores, where viewers would swipe away, concrete fixes.
  3. Revise:   Claude revises ONCE, using the critique and the automatic checks.
  4. Complete: Claude, as the final editor, fills gaps: does it explain the headline, is every line a
               complete thought that follows from the one before, are the example numbers consistent,
               is the voice text punctuated for natural pauses (prompts/script_complete.md).
Then the automatic checks run again; if anything fails, Claude gets one fix round.
apply_feedback() applies the owner's note (Telegram ✏️ or a rejected video) the same way, once.

Automatic checks (code, no AI):
  - every real-world number must match a cited verified claim (correct rounding allowed,
    lakh/crore aware);
  - every "maan lijiye" example must list its math in example_math, and the math must be right;
  - length: no fixed target; flagged only below ~38 s or above ~100 s.
If the critique fails (quota, error), the draft goes straight to the checks.
"""
from __future__ import annotations

import argparse
import ast
import json
import operator
import re
from datetime import datetime

from pipeline import config
from pipeline.common import prompts
from pipeline.common.llm import ask_claude, ask_gemini
from pipeline.common.runs import IST, Run, now_ist, open_run
from pipeline.stages import outro

WORDS_PER_SECOND = 2.9          # measured on Short #1 (Sarvam anand_hi_news, pace 1.05)
WORDS_MIN, WORDS_MAX = 110, 290  # ~38 s to ~100 s: length follows the depth the topic needs

SCENE_PROPS = {
    "id": {"type": "string"},
    "role": {"type": "string", "enum": ["hook", "what", "why", "meaning", "close"]},
    "speaker": {"type": "string", "enum": ["asker", "explainer"]},
    "narration_tts": {"type": "string"},
    "narration_roman": {"type": "string"},
    "on_screen": {"type": "string"},
    "highlight": {"type": "string"},
    "visual": {
        "type": "object",
        "properties": {
            "type": {"type": "string", "enum": ["stock", "number", "text"]},
            "stock_query": {"type": "string"},
            "number": {"type": "string"},
            "number_label": {"type": "string"},
        },
        "required": ["type", "stock_query", "number", "number_label"],
        "additionalProperties": False,
    },
    "claim_ids": {"type": "array", "items": {"type": "string"}},
    "example_math": {"type": "array", "items": {
        "type": "object",
        "properties": {"expression": {"type": "string"}, "result": {"type": "string"}},
        "required": ["expression", "result"], "additionalProperties": False}},
}
SCRIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "title_options": {"type": "array", "items": {"type": "string"}},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "scenes": {"type": "array", "items": {"type": "object", "properties": SCENE_PROPS,
                                              "required": list(SCENE_PROPS), "additionalProperties": False}},
    },
    "required": ["title", "title_options", "description", "tags", "hashtags", "scenes"],
    "additionalProperties": False,
}
COMPLETE_SCHEMA = {**SCRIPT_SCHEMA,
                   "properties": {**SCRIPT_SCHEMA["properties"], "editor_notes": {"type": "array", "items": {"type": "string"}}},
                   "required": SCRIPT_SCHEMA["required"] + ["editor_notes"]}
SCORE_KEYS = ["hook", "clarity", "hinglish", "pace", "focus", "ending"]
_NOTE = {"type": "object", "properties": {"scene": {"type": "string"}, "problem": {"type": "string"},
                                          "suggestion": {"type": "string"}},
         "required": ["scene", "problem", "suggestion"]}
CRITIQUE_SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {"type": "object", "properties": {k: {"type": "integer"} for k in SCORE_KEYS},
                   "required": SCORE_KEYS},
        "swipe_away": {"type": "object", "properties": {"scene": {"type": "string"}, "why": {"type": "string"}},
                       "required": ["scene", "why"]},
        "top_changes": {"type": "array", "items": {"type": "string"}},
        "line_notes": {"type": "array", "items": _NOTE},
        "tts_mismatches": {"type": "array", "items": _NOTE},
        "rule_flags": {"type": "array", "items": _NOTE},
        "verdict": {"type": "string"},
    },
    "required": ["scores", "swipe_away", "top_changes", "line_notes", "tts_mismatches", "rule_flags", "verdict"],
}


# ---------- facts ----------

def facts_block(claims: list[dict]) -> str:
    out = []
    for c in claims:
        v = c["verification"]
        line = f"- **{c['id']}** {c['claim']} (source: {c.get('publisher') or c['source_url']}, {c.get('source_date', '')})"
        if v.get("reason"):
            line += f"\n  Checker's note: {v['reason']}"
        out.append(line)
    return "\n".join(out)


# ---------- number check ----------

_UNITS = [("lakh crore", 1e12), ("lakh cr", 1e12), ("trillion", 1e12), ("billion", 1e9), ("million", 1e6),
          ("crore", 1e7), ("cr", 1e7), ("lakh", 1e5), ("lac", 1e5), ("hazaar", 1e3), ("hazar", 1e3),
          ("thousand", 1e3), ("k", 1e3)]
_NUM_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)(\s*(?:" + "|".join(re.escape(u) for u, _ in _UNITS) + r")\b)?",
                     re.IGNORECASE)


def parse_numbers(text: str) -> list[dict]:
    """Numbers in text with their Indian/English multiplier: '₹1.42 lakh' -> 142000 (tolerance 500)."""
    out = []
    for m in _NUM_RE.finditer(text):
        raw = m.group(1).replace(",", "").rstrip(".")
        if not raw:
            continue
        unit = (m.group(2) or "").strip().lower()
        mult = dict(_UNITS).get(unit, 1.0)
        base = float(raw)
        if "." in raw:
            tol = 0.5 * 10 ** -len(raw.split(".")[1])
        else:
            tol = 0.5 * 10 ** (len(raw) - len(raw.rstrip("0")))
        value = base * mult
        # rounding allowed to the precision written, but never more than 2% of the value
        out.append({"text": m.group(0).strip(), "raw": base, "value": value,
                    "tol": min(tol * mult, abs(value) * 0.02), "has_unit": bool(unit)})
    return out


def _matches(n: dict, pool: list[dict]) -> bool:
    for p in pool:
        if abs(n["value"] - p["value"]) <= n["tol"] + 1e-9:
            return True
        if not n["has_unit"] and abs(n["raw"] - p["raw"]) <= n["tol"] + 1e-9:
            return True
    return False


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def safe_eval(expr: str) -> float:
    """Evaluate plain arithmetic (numbers, + - * / **, brackets). Anything else raises ValueError."""
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):  # for EMI / compounding maths
            base, exp = ev(node.left), ev(node.right)
            if abs(exp) > 1000:
                raise ValueError("exponent too large")
            return base ** exp
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return -ev(node.operand) if isinstance(node.op, ast.USub) else ev(node.operand)
        raise ValueError("only numbers and + - * / are allowed")
    clean = expr.replace(",", "").replace("₹", "").replace("×", "*").replace("÷", "/").replace("−", "-")
    return ev(ast.parse(clean, mode="eval"))


_EXAMPLE_WORDS = re.compile(r"\b(maan|maaniye|maano|agar|example|misaal)\b", re.IGNORECASE)


def number_check(script: dict, claims_by_id: dict[str, dict]) -> list[str]:
    """Every real-world number must match a cited verified claim; example numbers must come from
    the scene's checked example_math."""
    problems = []
    prev_example = False
    for s in script["scenes"]:
        cited = [claims_by_id[i] for i in s["claim_ids"] if i in claims_by_id]
        unknown = [i for i in s["claim_ids"] if i not in claims_by_id]
        if unknown:
            problems.append(f"{s['id']}: cites unknown or unverified claim ids {unknown}")
        pool = [n for c in cited for n in parse_numbers(c["claim"] + " " + c.get("quote", ""))]
        maths = s.get("example_math") or []
        for m in maths:
            try:
                got = safe_eval(m["expression"])
            except (ValueError, SyntaxError, ZeroDivisionError) as e:
                problems.append(f"{s['id']}: example_math '{m['expression']}' can't be checked ({e})")
                continue
            want = parse_numbers(m["result"])
            if not want or abs(got - want[0]["value"]) > max(abs(got) * 0.005, 0.01):
                problems.append(f"{s['id']}: example math is wrong: {m['expression']} = {got:g}, not {m['result']}")
            pool += parse_numbers(re.sub(r"[*/()+]", " ", m["expression"]) + " " + m["result"])
            pool.append({"value": got, "raw": got})
        # an example scene must say it's an example, unless it continues the previous example
        # (a short interjection by the asker in between doesn't end the example)
        if maths and not prev_example and not _EXAMPLE_WORDS.search(s["narration_roman"]):
            problems.append(f"{s['id']}: has example math but doesn't say it's an example ('maan lo' / 'maan lijiye' / 'agar')")
        if maths:
            prev_example = True
        elif s.get("speaker") != "asker":
            prev_example = False
        shown = s["narration_roman"] + " | " + s["on_screen"] + " | " + s["visual"].get("number", "")
        for n in parse_numbers(shown):
            if not _matches(n, pool):
                where = f"its cited claims {s['claim_ids']}" + (" or its example_math" if maths else "")
                problems.append(f"{s['id']}: number '{n['text']}' doesn't match {where}")
    return problems


def length_check(script: dict) -> tuple[int, float, list[str]]:
    words = sum(len(s["narration_roman"].split()) for s in script["scenes"])
    seconds = words / WORDS_PER_SECOND
    problems = []
    if words < WORDS_MIN:
        problems.append(f"Too short: {words} words (~{seconds:.0f}s). The headline needs a fuller explanation "
                        f"(what, why, example, what it means): at least {WORDS_MIN} words.")
    elif words > WORDS_MAX:
        problems.append(f"Too long: {words} words (~{seconds:.0f}s). Max about 100 seconds ({WORDS_MAX} words): "
                        "cut padding and side details.")
    return words, seconds, problems


def all_checks(script: dict, by_id: dict[str, dict]) -> tuple[list[str], int, float]:
    words, seconds, length_problems = length_check(script)
    return number_check(script, by_id) + length_problems, words, seconds


# ---------- the three steps ----------

def _draft_table(script: dict) -> str:
    rows = [f"Title: {script['title']}", ""]
    for s in script["scenes"]:
        who = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}.get(s.get("speaker", ""), "?")
        rows.append(f"{s['id']} [{s['role']}] {who} (~{len(s['narration_roman'].split()) / WORDS_PER_SECOND:.0f}s)\n"
                    f"  Caption: {s['narration_roman']}\n  Voice: {s['narration_tts']}\n"
                    f"  On screen: {s['on_screen']}   Facts used: {', '.join(s['claim_ids']) or '-'}"
                    + (f"\n  Example math: {'; '.join(m['expression'] + ' = ' + m['result'] for m in s['example_math'])}"
                       if s.get("example_math") else ""))
    return "\n".join(rows)


def critique(run: Run, script: dict, topic_text: str, facts: str, style: str) -> dict | None:
    words, seconds, _ = length_check(script)
    prompt = prompts.load("script_critic", STYLE_GUIDE=style, TOPIC=topic_text, FACTS=facts,
                          SECONDS=f"{seconds:.0f}", WORDS=words, DRAFT=_draft_table(script))
    try:
        r = ask_gemini(prompt, system="You review YouTube Shorts scripts honestly and specifically.",
                       search=False, schema=CRITIQUE_SCHEMA, stage="script_critique", run=run, timeout_s=600)
    except Exception as e:  # noqa: BLE001 — optional step
        print(f"  ! critique skipped: {str(e)[:200]}")
        return None
    c = r.data
    c["_backend"] = r.backend
    return c


def _critique_text(c: dict) -> str:
    lines = ["Scores (1-5): " + ", ".join(f"{k} {c['scores'].get(k, '?')}" for k in SCORE_KEYS),
             f"Would swipe away at {c['swipe_away']['scene']}: {c['swipe_away']['why']}",
             "Top changes:", *[f"{i}. {t}" for i, t in enumerate(c["top_changes"], 1)]]
    for title, key in (("Line notes", "line_notes"), ("Voice/caption mismatches", "tts_mismatches"),
                       ("Rule flags", "rule_flags")):
        if c.get(key):
            lines.append(f"{title}:")
            lines += [f"- {n['scene']}: {n['problem']} → {n['suggestion']}" for n in c[key]]
    lines.append(f"Verdict: {c['verdict']}")
    return "\n".join(lines)


def _context(run: Run) -> dict:
    topic = run.read_json("topic.json")
    claims = [c for c in run.read_json("claims.verified.json") if c["verification"]["verdict"] == "verified"]
    if len(claims) < 4:
        raise SystemExit(f"Only {len(claims)} verified claims: not enough for a script.")
    research = run.read_json("research.json")
    topic_text = f"{topic['title']}\nQuestion: {topic['question']}\nAnswer in one line: {research['answer_in_one_line']}"
    if research.get("risk_notes"):
        topic_text += "\nRisk notes: " + " | ".join(research["risk_notes"])
    facts = facts_block(claims)
    style = prompts.load("style_guide", ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER)
    example = prompts.load("examples/short_gold_loan")
    system = prompts.load("script_short", TODAY=f"{datetime.now(IST):%Y-%m-%d}", STYLE_GUIDE=style,
                          EXAMPLE=example, TOPIC=topic_text, FACTS=facts, ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER)
    headlines = [f"- {topic['title']}"] + [f"- {x['title']} ({x.get('publisher') or x['source']})"
                                           for x in topic.get("sources", [])[:4]]
    return {"by_id": {c["id"]: c for c in claims}, "topic_text": topic_text, "facts": facts, "style": style,
            "system": system, "headlines": "\n".join(headlines)}


def _clean(script: dict) -> dict:
    """Captions never carry the voice's pause marks; the hook is always the asker's."""
    for sc in script["scenes"]:
        sc["narration_roman"] = re.sub(r"\s*\|\|\s*", " ", sc["narration_roman"]).strip()
    if script["scenes"] and script["scenes"][0].get("speaker") != "asker":
        script["scenes"][0]["speaker"] = "asker"
    return script


def _complete(run: Run, script: dict, ctx: dict, stage: str = "script_complete") -> dict:
    """The final editor's gap-filling pass (prompts/script_complete.md)."""
    body = prompts.load("script_complete", SCRIPT=json.dumps(script, ensure_ascii=False), HEADLINES=ctx["headlines"],
                        ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER)
    try:
        out = ask_claude(body, system=ctx["system"], schema=COMPLETE_SCHEMA, stage=stage, run=run).data
    except Exception as e:  # noqa: BLE001 — keep the revised script if the editor pass fails
        print(f"  ! completeness pass skipped: {str(e)[:200]}")
        return script
    notes = out.pop("editor_notes", [])
    run.write_json("script_editor_notes.json", notes)
    print("      editor: " + ("; ".join(notes[:4]) if notes else "no changes"))
    return out


def _fix_round(run: Run, script: dict, problems: list[str], ctx: dict) -> dict:
    print(f"  Checks found {len(problems)} issue(s); one fix round...")
    fix = ("Here is your script:\n" + json.dumps(script, ensure_ascii=False)
           + "\n\nThe automatic checks found these problems:\n" + "\n".join(f"- {p}" for p in problems)
           + "\n\nFix only these. Each real-world number must come from a cited verified fact (cite the right "
             "claim ids, round correctly, or drop the number); each example calculation must be listed in "
             f"example_math and be correct; stay between {WORDS_MIN} and {WORDS_MAX} words. Return the full corrected script.")
    return ask_claude(fix, system=ctx["system"], schema=SCRIPT_SCHEMA, stage="script_fix", run=run).data


def _save(run: Run, script: dict, problems: list[str], words: int, seconds: float, crit: dict | None) -> None:
    scores = crit["scores"] if crit else script.get("meta", {}).get("critic_scores_draft", {})
    script["meta"] = {"words": words, "est_seconds": round(seconds), "checks": problems or "ok",
                      "critic_scores_draft": scores}
    run.write_json("script.json", script)
    run.write_json("script_check.json", {"problems": problems, "words": words, "est_seconds": round(seconds),
                                         "critic_scores_draft": scores,
                                         "critic_verdict": crit["verdict"] if crit else ""})


def write_script(run: Run) -> dict:
    ctx = _context(run)
    by_id, system = ctx["by_id"], ctx["system"]
    run.set_stage("script", "running")

    # 1. Draft (Claude)
    print("  1/4 Draft (Claude)...")
    draft = ask_claude("Write the Short now.", system=system, schema=SCRIPT_SCHEMA, stage="script", run=run).data
    run.write_json("script.draft.json", draft)
    problems, words, seconds = all_checks(draft, by_id)
    print(f"      {len(draft['scenes'])} scenes, {words} words (~{seconds:.0f}s), {len(problems)} check issue(s)")

    # 2. Critique (Gemini)
    print("  2/4 Critique (Gemini)...")
    crit = critique(run, draft, ctx["topic_text"], ctx["facts"], ctx["style"])
    if crit:
        run.write_json("script_critique.json", crit)
        print("      " + ", ".join(f"{k} {crit['scores'].get(k, '?')}" for k in SCORE_KEYS)
              + f" | swipe at {crit['swipe_away']['scene']}")

    # 3. Revise once (Claude), using the critique and the check results
    script = draft
    if crit or problems:
        print("  3/4 Revise (Claude)...")
        rev = prompts.load("script_revise", DRAFT=json.dumps(draft, ensure_ascii=False),
                           CRITIQUE=_critique_text(crit) if crit else "(no critique: the editor was unavailable)",
                           CHECKS="\n".join(f"- {p}" for p in problems) or "- all passed")
        script = ask_claude(rev, system=system, schema=SCRIPT_SCHEMA, stage="script_revise", run=run).data

    # 4. Complete (Claude as final editor): gaps, complete lines, consistent example, pauses for the voice
    print("  4/4 Complete (Claude, final editor)...")
    script = _complete(run, script, ctx)
    problems, words, seconds = all_checks(script, by_id)

    # One fix round if the final checks still fail
    if problems:
        script = _fix_round(run, script, problems, ctx)
        problems, words, seconds = all_checks(script, by_id)

    script = _clean(script)
    script["outro"] = outro.pick(run)  # "samjha?" -> "haan" -> subscribe line (random, no repeats)
    _save(run, script, problems, words, seconds, crit)
    run.set_stage("script", "done", scenes=len(script["scenes"]), words=words, est_seconds=round(seconds),
                  check_problems=len(problems), critiqued=bool(crit))
    print(f"  Script: {len(script['scenes'])} scenes, {words} words (~{seconds:.0f}s). "
          f"Checks: {'ok' if not problems else problems}")
    return script


def apply_feedback(run: Run, note: str, stage: str = "script_feedback") -> dict:
    """Apply the owner's note to the current script once (Telegram ✏️, or a rejected video), then the checks
    and at most one fix round. The previous version is kept as script.before_feedback.json."""
    ctx = _context(run)
    current = run.read_json("script.json")
    run.write_json("script.before_feedback.json", current)
    keep_outro, keep_meta = current.pop("outro", []), current.pop("meta", {})
    body = ("Here is the current script (JSON):\n" + json.dumps(current, ensure_ascii=False)
            + "\n\nThe channel owner reviewed it and asks for this change:\n\"\"\"\n" + note.strip() + "\n\"\"\"\n\n"
            "Apply the owner's request faithfully, but never break the hard rules (only verified facts, no advice). "
            "Change only what the request needs, and keep the rest. Then make sure every line is still complete, "
            "connected and punctuated for the voice. In `editor_notes`, list what you changed.")
    out = ask_claude(body, system=ctx["system"], schema=COMPLETE_SCHEMA, stage=stage, run=run).data
    notes = out.pop("editor_notes", [])
    run.write_json("script_feedback_notes.json", {"note": note, "changes": notes})
    problems, words, seconds = all_checks(out, ctx["by_id"])
    if problems:
        out = _fix_round(run, out, problems, ctx)
        problems, words, seconds = all_checks(out, ctx["by_id"])
    out = _clean(out)
    out["outro"] = keep_outro
    out["meta"] = keep_meta
    _save(run, out, problems, words, seconds, None)
    print(f"  Feedback applied: {'; '.join(notes[:4]) or 'no changes'} ({words} words, ~{seconds:.0f}s)")
    return out


def script_text(run: Run, script: dict | None = None) -> str:
    """The script as a Telegram message: who says what, the length and the critic's scores."""
    script = script or run.read_json("script.json")
    meta = script.get("meta", {})
    names = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}
    rows = [f"📝 {script['title']}",
            f"~{meta.get('est_seconds', '?')}s · {meta.get('words', '?')} words · {len(script['scenes'])} lines"]
    scores = meta.get("critic_scores_draft") or {}
    if scores:
        rows.append("Critic (draft): " + " · ".join(f"{k} {v}" for k, v in scores.items()))
    if isinstance(meta.get("checks"), list):
        rows.append(f"⚠️ {len(meta['checks'])} check(s) failed: " + "; ".join(meta["checks"][:3]))
    rows.append("")
    for sc in script["scenes"] + script.get("outro", []):
        rows.append(f"{sc['id']} {names.get(sc.get('speaker', 'explainer'), sc.get('speaker', ''))}: {sc['narration_roman']}")
    return "\n".join(rows)


def review_script(run: Run, wait_s: int | None = None) -> dict:
    """Script approval on Telegram: ✅ go ahead, ✏️ send a change (applied once, then it goes ahead),
    ❌ drop the topic. No answer within SCRIPT_REVIEW_MINUTES (60) = it goes ahead as it is."""
    from pipeline.review import telegram

    wait_s = wait_s or int(float(config.env("SCRIPT_REVIEW_MINUTES", "60")) * 60)
    run.set_stage("script_review", "waiting_review")
    print(f"  Script sent to Telegram. Waiting up to {wait_s // 60} min for ✅ / ✏️ / ❌ ...")
    res = telegram.ask_script_approval(script_text(run), wait_s)
    decision, note = res["decision"], res.get("note", "")
    if decision == "timeout":
        telegram.send_text("⏰ No answer on the script, so it goes ahead as it is. The video will come here for approval.")
        state = "auto"
    elif decision == "drop":
        telegram.send_text("❌ Script dropped: no Short from this topic.")
        state = "drop"
    elif decision == "edit" and note:
        telegram.send_text("✏️ Got it, changing the script ...")
        new = apply_feedback(run, note)
        changes = run.read_json("script_feedback_notes.json").get("changes", [])
        telegram.send_long("✏️ Updated script (going ahead with it):\n"
                           + "\n".join(f"• {c}" for c in changes[:8]) + "\n\n" + script_text(run, new))
        state = "edited"
    else:  # approved, or ✏️ without a note
        state = "approve"
    run.set_stage("script_review", state, note=note, decided=now_ist())
    print(f"  Script: {state}" + (f" ({note})" if note else ""))
    return {"decision": state, "note": note}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--check", action="store_true", help="only run the automatic checks on script.json")
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.check:
        by_id = {c["id"]: c for c in run.read_json("claims.verified.json") if c["verification"]["verdict"] == "verified"}
        problems, words, seconds = all_checks(run.read_json("script.json"), by_id)
        print(f"{words} words (~{seconds:.0f}s)")
        print("\n".join(problems) or "All checks passed.")
        return
    s = write_script(run)
    print(f"\n  Title: {s['title']}")
    for sc in s["scenes"]:
        print(f"  {sc['id']} [{sc['role']}] {sc['narration_roman']}")
    print(f"\n  Saved {run.path.relative_to(config.ROOT)}/script.json")


if __name__ == "__main__":
    main()
