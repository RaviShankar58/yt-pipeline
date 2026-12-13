"""Script: verified claims -> script.json (English, v2: lines with narration, caption text, a visual idea per
line, format, opening/ending types, places, hashtags).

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
  - length: 65–75 s by default, up to 90 s when the story needs it (spoken words + pauses); flagged below ~55 s or above 90 s;
  - variety: the opening type must differ from the last 2 videos, the ending type from the last one.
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
from pipeline.common import playbook
from pipeline.common import prompts
from pipeline.common.llm import ask_claude, ask_gemini
from pipeline.common.runs import IST, Run, now_ist, open_run
from pipeline.stages import outro

WORDS_PER_SECOND = 2.3   # only for the per-line hints shown to the critic; the length estimate uses characters
# Characters of voice text per second, measured on the first English Short (2026-12-13, pace 1.12): the narrator
# shubh_en_narration 14.2/s (names and spoken numbers make real scripts slower than the samples' 15.6/s), the asker
# dev_en_conversational 16/s. Re-measure when the voices change (voice.json logs each line's speech time).
CPS = {"explainer": float(config.env("VOICE_CPS", "14.0")), "asker": float(config.env("VOICE_CPS_ASKER", "16.0"))}
SECONDS_MIN, SECONDS_MAX = 55, 80  # Shorts: 65–75 s by default, up to ~80 by the estimate (90 is the hard limit: 10 s buffer)
# pauses the voice step adds (voice.py): between lines ~0.35 s on average, " || " beats 0.5 s
LINE_PAUSE_S, BEAT_S = 0.25, 0.35  # the voice stage's gaps (0.20 same speaker, 0.30 turn, 0.45 before the close)
OPENING_TYPES = ["imagine", "shock_number", "map_zoom", "myth", "question", "character_moment"]
ENDING_TYPES = ["loop", "comment_question", "twist", "answer"]
ROLES = ["opening", "what", "why", "who", "next", "example", "twist", "close"]

SCENE_PROPS = {
    "id": {"type": "string"},
    "role": {"type": "string", "enum": ROLES},
    "speaker": {"type": "string", "enum": ["asker", "explainer"]},
    "narration_tts": {"type": "string"},
    "narration_roman": {"type": "string"},
    "visual_idea": {"type": "string"},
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
        "format": {"type": "string", "enum": ["map", "character", "mixed"]},
        "opening_type": {"type": "string", "enum": OPENING_TYPES},
        "ending_type": {"type": "string", "enum": ENDING_TYPES},
        "comment_question": {"type": "string"},
        "places": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "extra_hashtags": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
        "scenes": {"type": "array", "items": {"type": "object", "properties": SCENE_PROPS,
                                              "required": list(SCENE_PROPS), "additionalProperties": False}},
    },
    "required": ["title", "title_options", "description", "format", "opening_type", "ending_type",
                 "comment_question", "places", "hashtags", "extra_hashtags", "tags", "scenes"],
    "additionalProperties": False,
}
COMPLETE_SCHEMA = {**SCRIPT_SCHEMA,
                   "properties": {**SCRIPT_SCHEMA["properties"], "editor_notes": {"type": "array", "items": {"type": "string"}}},
                   "required": SCRIPT_SCHEMA["required"] + ["editor_notes"]}
SCORE_KEYS = ["hook", "clarity", "language", "pace", "focus", "ending"]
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
        if v.get("verdict") == "unchecked":
            line += ("\n  ⚠ " + ", ".join(v["flags"])) if v.get("flags") else "\n  (quote found on its page)"
        elif v.get("unread"):
            line += "\n  Not confirmed yet (its page couldn't be read): prefer confirmed facts; if you use it, the full check decides."
        elif v.get("reason"):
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


_EXAMPLE_WORDS = re.compile(r"\b(imagine|suppose|say|if|example|picture|maan|agar)\b", re.IGNORECASE)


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
            problems.append(f"{s['id']}: has example math but doesn't say it's hypothetical ('imagine' / 'say' / 'if')")
        if maths:
            prev_example = True
        elif s.get("speaker") != "asker":
            prev_example = False
        shown = s["narration_roman"]  # (numbers on screen come from the lines; the scene plan is checked later)
        for n in parse_numbers(shown):
            if not _matches(n, pool):
                where = f"its cited claims {s['claim_ids']}" + (" or its example_math" if maths else "")
                problems.append(f"{s['id']}: number '{n['text']}' doesn't match {where}")
    return problems


def estimate_seconds(script: dict) -> tuple[int, float]:
    """Voice text at each speaker's measured characters per second, plus the pauses the voice step adds between
    lines and at " || ". Returns (caption words, seconds)."""
    words = sum(len(s["narration_roman"].split()) for s in script["scenes"])
    speech = sum(len(re.sub(r"\s*\|\|\s*", " ", s.get("narration_tts", "")).strip()) / CPS.get(s.get("speaker"), CPS["explainer"])
                 for s in script["scenes"])
    beats = sum(s.get("narration_tts", "").count("||") for s in script["scenes"])
    # the closing lines are spoken slower, with a longer pause before them, and the last picture holds (TAIL_S)
    from pipeline.stages import render, voice
    close = [s for s in script["scenes"] if s.get("role") == "close"] or script["scenes"][-1:]
    close_speech = sum(len(re.sub(r"\s*\|\|\s*", " ", s.get("narration_tts", "")).strip())
                       / CPS.get(s.get("speaker"), CPS["explainer"]) for s in close)
    ending = close_speech * (1 / voice.END_FACTOR - 1) + (voice.END_PAUSE_S - LINE_PAUSE_S) + render.TAIL_S
    return words, speech + len(script["scenes"]) * LINE_PAUSE_S + beats * BEAT_S + ending


def words_target() -> str:
    """'190–220': caption words for the default 65–75 s at the current voice's rate (CPS)."""
    from pipeline.stages import voices

    lo, hi = voices.words_range(CPS["explainer"])
    return f"{lo}–{hi}"


def words_max() -> int:
    """Caption words that fill the 90-second limit at the current voice's rate."""
    from pipeline.stages import voices

    return voices.words_for(CPS["explainer"], voices.MAX_S)


def use_voice_rate(run: Run) -> dict | None:
    """Set the length estimate to the run's voice set (rotation): each set speaks at its own rate."""
    global WORDS_PER_SECOND
    from pipeline.stages import voices

    preset = voices.choose(run)
    if preset:
        CPS.update(preset["cps"])
        WORDS_PER_SECOND = CPS["explainer"] / voices.CHARS_PER_WORD
    return preset


def length_check(script: dict) -> tuple[int, float, list[str]]:
    words, seconds = estimate_seconds(script)
    problems = []
    if seconds < SECONDS_MIN:
        problems.append(f"Too short: {words} words (~{seconds:.0f}s with pauses). The story needs a fuller "
                        f"explanation: aim for 65–75 s (about {words_target()} words).")
    elif seconds > SECONDS_MAX:
        cut = int((seconds - SECONDS_MAX + 2) * WORDS_PER_SECOND)
        problems.append(f"Too long: {words} words (~{seconds:.0f}s with pauses). Keep it under about 80 s (90 s is the hard limit): cut about "
                        f"{cut} words of padding or side details.")
    return words, seconds, problems


def recent_types(run: Run | None = None, n: int = 2) -> tuple[list[str], list[str]]:
    """Opening and ending types of the latest English Shorts (newest first), so the next one varies them."""
    rows = []
    for p in config.RUNS_DIR.glob("*/script.json"):
        if (run is not None and p.parent == run.path) or "__" in p.parent.name:  # archives and test copies
            continue
        try:
            sc = json.loads(p.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if sc.get("opening_type"):
            rows.append((p.stat().st_mtime, sc["opening_type"], sc.get("ending_type", "")))
    rows.sort(reverse=True)
    return [r[1] for r in rows[:n]], [r[2] for r in rows[:1] if r[2]]


def variety_check(script: dict, recent: tuple[list[str], list[str]]) -> list[str]:
    openings, endings = recent
    problems = []
    if script.get("opening_type") in openings:
        problems.append(f"Opening type '{script['opening_type']}' was used by one of the last 2 videos "
                        f"({', '.join(openings)}): use a different opening type and rewrite the opening.")
    if script.get("ending_type") in endings:
        problems.append(f"Ending type '{script['ending_type']}' was used by the previous video: "
                        "use a different ending type and rewrite the ending.")
    return problems


def all_checks(script: dict, by_id: dict[str, dict], recent: tuple[list[str], list[str]] = ([], [])
               ) -> tuple[list[str], int, float]:
    words, seconds, length_problems = length_check(script)
    return number_check(script, by_id) + length_problems + variety_check(script, recent), words, seconds


# ---------- the three steps ----------

def _draft_table(script: dict) -> str:
    rows = [f"Title: {script['title']}",
            f"Format: {script.get('format', '?')} · opening: {script.get('opening_type', '?')} · "
            f"ending: {script.get('ending_type', '?')}", ""]
    for s in script["scenes"]:
        who = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}.get(s.get("speaker", ""), "?")
        rows.append(f"{s['id']} [{s['role']}] {who} (~{len(s['narration_roman'].split()) / WORDS_PER_SECOND:.0f}s)\n"
                    f"  Caption: {s['narration_roman']}\n  Voice: {s['narration_tts']}\n"
                    f"  Visual: {s.get('visual_idea', '')}   Facts used: {', '.join(s['claim_ids']) or '-'}"
                    + (f"\n  Example math: {'; '.join(m['expression'] + ' = ' + m['result'] for m in s['example_math'])}"
                       if s.get("example_math") else ""))
    return "\n".join(rows)


def critique(run: Run, script: dict, topic_text: str, facts: str, style: str) -> dict | None:
    words, seconds, _ = length_check(script)
    prompt = prompts.load("script_critic", STYLE_GUIDE=style, TOPIC=topic_text, FACTS=facts,
                          SECONDS=f"{seconds:.0f}", WORDS=words, DRAFT=_draft_table(script)) + playbook.for_prompt()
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


def verify_mode() -> str:
    return config.VERIFY_MODE


def _context(run: Run) -> dict:
    use_voice_rate(run)
    topic = run.read_json("topic.json")
    from pipeline.stages.verify import usable_for_script
    claims = [c for c in run.read_json("claims.verified.json") if usable_for_script(c)]
    if len(claims) < 4:
        raise SystemExit(f"Only {len(claims)} verified claims: not enough for a script.")
    research = run.read_json("research.json")
    topic_text = f"{topic['title']}\nQuestion: {topic['question']}\nAnswer in one line: {research['answer_in_one_line']}"
    if research.get("risk_notes"):
        topic_text += "\nRisk notes: " + " | ".join(research["risk_notes"])
    facts = facts_block(claims)
    recent = recent_types(run)
    style = prompts.load("style_guide", ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER,
                         RECENT_OPENINGS=", ".join(recent[0]) or "none yet",
                         RECENT_ENDINGS=", ".join(recent[1]) or "none yet")
    example = prompts.load("examples/short_en_map")
    system = prompts.load("script_short", TODAY=f"{datetime.now(IST):%Y-%m-%d}", STYLE_GUIDE=style,
                          CPS=f"{CPS['explainer']:.0f}", WORDS_RANGE=words_target(), WORDS_MAX=words_max(),
                          EXAMPLE=example, TOPIC=topic_text, FACTS=facts, ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER)
    system += playbook.for_prompt()
    headlines = [f"- {topic['title']}"] + [f"- {x['title']} ({x.get('publisher') or x['source']})"
                                           for x in topic.get("sources", [])[:4]]
    return {"by_id": {c["id"]: c for c in claims}, "topic_text": topic_text, "facts": facts, "style": style,
            "system": system, "headlines": "\n".join(headlines), "recent": recent}


def _clean(script: dict) -> dict:
    """Captions never carry the voice's pause marks; hashtags carry no "#"."""
    for sc in script["scenes"]:
        sc["narration_roman"] = re.sub(r"\s*\|\|\s*", " ", sc["narration_roman"]).strip()
    for k in ("hashtags", "extra_hashtags"):
        script[k] = [h.lstrip("#").replace(" ", "") for h in script.get(k, []) if h.strip("# ")]
    return script


def _complete(run: Run, script: dict, ctx: dict, stage: str = "script_complete", fixes: str = "") -> dict:
    """The final editor's gap-filling pass (prompts/script_complete.md). `fixes`: the fact check's findings and the
    automatic checks' problems, fixed in the same pass (no separate fix round)."""
    body = prompts.load("script_complete", WORDS_RANGE=words_target(), WORDS_MAX=words_max(), SCRIPT=json.dumps(script, ensure_ascii=False), HEADLINES=ctx["headlines"],
                        ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER)
    if fixes:
        body += "\n\n## Fix these first (then do the checklist above)\n" + fixes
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
             f"example_math and be correct; about 65–75 seconds ({words_target()} words) unless the story needs more "
             f"to be complete, never over 90 (about {words_max()} words); opening and ending "
             "types different from the recent ones. Return the full corrected script.")
    return ask_claude(fix, system=ctx["system"], schema=SCRIPT_SCHEMA, stage="script_fix", run=run,
                      effort=config.CLAUDE_EFFORT_ROUTINE).data


def _fixes_text(fc: dict, problems: list[str]) -> str:
    """What the final editor must fix: the fact check's findings and the automatic checks' problems."""
    parts = []
    if fc.get("verdict") == "not_checked":
        parts.append("### Fact check\nThe fact check couldn't run this time, so don't add any fact that isn't already "
                     "in the script.")
    elif fc.get("issues"):
        rows = []
        for i in fc["issues"]:
            row = f"- {i['line']} ({i['kind']}): \"{i['words']}\". {i['problem']}"
            if i.get("fact_id"):
                row += f" Correct version, fact {i['fact_id']} (cite this id): {i['correction']}"
            rows.append(row)
        parts.append("### Fact check\nAn independent fact-checker searched Google for every fact in this script and "
                     "found these problems:\n" + "\n".join(rows) + "\n\nFix every one: use the correct version where "
                     "one is given (cite its id), otherwise drop the fact or reword the line so it no longer states it. "
                     "Never keep a flagged fact as it is. Keep the story flowing and every line complete. Don't add any "
                     "fact that isn't already in the script or in this list.")
    if problems:
        parts.append("### Automatic checks\n" + "\n".join(f"- {p}" for p in problems))
    return "\n\n".join(parts)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9%.]+", " ", s.lower()).strip()


def _facts_left(script: dict, fc: dict) -> list[str]:
    """Flagged words that are still in the final script (code check; no model call)."""
    text = {s["id"]: _norm(s["narration_roman"]) for s in script["scenes"]}
    left = []
    for i in fc.get("issues", []):
        w = _norm(i.get("words", ""))
        if len(w) >= 8 and any(w in t for t in text.values()):
            left.append(f"{i['line']}: \"{i['words'][:80]}\" ({i['kind']})")
    return left


def _changed_lines(before: dict, after: dict) -> list[dict]:
    old = {s["id"]: s["narration_roman"] for s in before.get("scenes", [])}
    return [s for s in after["scenes"] if old.get(s["id"]) != s["narration_roman"]
            and (s.get("claim_ids") or re.search(r"\d", s["narration_roman"]))]


def cited_ids(script: dict) -> list[str]:
    return list(dict.fromkeys(i for s in script["scenes"] for i in s.get("claim_ids", [])))


def _refresh_claims(run: Run, ctx: dict) -> None:
    """After a full check, only claims that are still verified count for the script checks."""
    ctx["by_id"] = {c["id"]: c for c in run.read_json("claims.verified.json")
                    if c["verification"]["verdict"] == "verified"}


def check_facts(run: Run, script: dict, ctx: dict, stage: str = "script_factfix") -> dict:
    """Full fact-check (Claude browses) of every fact the script cites that so far had only the quick check. If any
    fail: ONE fix round (Claude rewrites only those lines), then a full check of any newly cited facts, and no further
    round: anything still failing shows up in the script checks for the owner."""
    from pipeline.stages import verify

    failed = verify.verify_cited(run, cited_ids(script))
    _refresh_claims(run, ctx)
    if not failed:
        return script
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")}
    notes = "\n".join(f"- {i}: {claims[i]['claim']}\n  Fact-checker ({claims[i]['verification']['verdict']}): "
                      f"{claims[i]['verification']['reason']}" for i in failed if i in claims)
    print(f"  Fact fix round: {len(failed)} cited fact(s) failed the full check ({', '.join(failed)})...")
    msg = ("Here is the script (JSON):\n" + json.dumps(script, ensure_ascii=False)
           + "\n\nThe full fact-check (with web browsing) did NOT confirm these facts the script cites:\n" + notes
           + "\n\nRewrite only the lines that use them: drop the failed fact, or use another fact from the list that "
             "supports the same point. Never keep a failed fact or a 'corrected' version of it, unless another listed "
             "fact states it. Don't cite the failed ids. Keep everything else, the length and the flow; every line "
             "must still be complete and connected. Return the full script.")
    script = ask_claude(msg, system=ctx["system"], schema=SCRIPT_SCHEMA, stage=stage, run=run,
                        effort=config.CLAUDE_EFFORT_ROUTINE).data
    still = verify.verify_cited(run, cited_ids(script))
    _refresh_claims(run, ctx)
    if still:
        print(f"  ! still not verified after the fact fix round: {', '.join(still)} (shown in the script checks)")
    return script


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
    problems, words, seconds = all_checks(draft, by_id, ctx["recent"])
    print(f"      {draft['format']} · {draft['opening_type']} → {draft['ending_type']} · {len(draft['scenes'])} lines, "
          f"{words} words (~{seconds:.0f}s), {len(problems)} check issue(s)")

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
        rev = prompts.load("script_revise", WORDS_MAX=words_max(), DRAFT=json.dumps(draft, ensure_ascii=False),
                           CRITIQUE=_critique_text(crit) if crit else "(no critique: the editor was unavailable)",
                           CHECKS="\n".join(f"- {p}" for p in problems) or "- all passed")
        script = ask_claude(rev, system=system, schema=SCRIPT_SCHEMA, stage="script_revise", run=run).data

    if verify_mode() == "script":
        # 4. Fact check (one fresh Gemini call with Google Search) + the automatic checks, on the revised script
        from pipeline.stages import verify
        print("  4/5 Fact check (Gemini, fresh Google search) + automatic checks...")
        problems, words, seconds = all_checks(script, ctx["by_id"], ctx["recent"])
        fc = verify.check_script(run, script)
        if fc.get("issues"):
            verify.add_corrections(run, fc)
            ctx["by_id"] = {c["id"]: c for c in run.read_json("claims.verified.json") if verify.usable_for_script(c)}
        run.write_json("factcheck.json", fc)
        print(f"      facts checked {fc.get('facts_checked', 0)}: " + (
            "all correct" if fc["verdict"] == "ok" else "NOT CHECKED" if fc["verdict"] == "not_checked" else
            "; ".join(f"{i['line']} {i['kind']}" for i in fc["issues"])) + f" | checks: {len(problems)} issue(s)")
        # 5. Final edit (Claude): fixes the fact problems and the checks' problems in the same pass, then the checklist
        print("  5/5 Final edit (Claude): fixes + gaps, complete lines, pauses for the voice...")
        script = _complete(run, script, ctx, fixes=_fixes_text(fc, problems))
        problems, words, seconds = all_checks(script, ctx["by_id"], ctx["recent"])
        fc["left"] = _facts_left(script, fc)
        run.write_json("factcheck.json", fc)
        problems += [f"Flagged by the fact check but still in the script: {x}" for x in fc["left"]]
    else:
        # 4. Complete (Claude as final editor): gaps, complete lines, consistent example, pauses for the voice
        print("  4/4 Complete (Claude, final editor)...")
        script = _complete(run, script, ctx)
        problems, words, seconds = all_checks(script, by_id, ctx["recent"])

        # One fix round if the final checks still fail
        if problems:
            script = _fix_round(run, script, problems, ctx)
            problems, words, seconds = all_checks(script, by_id, ctx["recent"])

        # Full fact-check of the facts this script cites (one fact fix round if any fail)
        if verify_mode() == "cited":
            script = check_facts(run, script, ctx)
            problems, words, seconds = all_checks(script, ctx["by_id"], ctx["recent"])

    script = _clean(script)
    script["outro"] = []  # v2: no fixed ending exchange; the ending varies (ending_type)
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
            "Apply the owner's request faithfully, but never break the hard rules (only verified facts, no advice, "
            "never over 90 seconds). "
            "Change only what the request needs, and keep the rest. Then make sure every line is still complete, "
            "connected and punctuated for the voice. In `editor_notes`, list what you changed.")
    effort = config.CLAUDE_EFFORT_ROUTINE if stage == "script_trim" else None  # owner's notes get full effort
    out = ask_claude(body, system=ctx["system"], schema=COMPLETE_SCHEMA, stage=stage, run=run, effort=effort).data
    notes = out.pop("editor_notes", [])
    run.write_json("script_feedback_notes.json", {"note": note, "changes": notes})
    problems, words, seconds = all_checks(out, ctx["by_id"], ctx["recent"])
    if verify_mode() == "script":  # no extra round: the changed lines' facts get one Gemini check, problems are shown
        from pipeline.stages import verify
        changed = _changed_lines(current, out)
        if changed:
            res = verify.check_script(run, {"scenes": changed, "example_math": out.get("example_math", [])},
                                      stage=f"{stage}_factcheck")
            fc = run.read_json("factcheck.json") if run.file("factcheck.json").exists() else {"issues": []}
            fc.setdefault("later", []).append({"why": stage, **res})
            run.write_json("factcheck.json", fc)
            problems += [f"Fact check after the change: {i['line']} ({i['kind']}): {i['problem']}"
                         for i in res.get("issues", [])]
    elif problems:
        out = _fix_round(run, out, problems, ctx)
        problems, words, seconds = all_checks(out, ctx["by_id"], ctx["recent"])
    if verify_mode() == "cited":  # a change may cite facts that had only the quick check
        out = check_facts(run, out, ctx, stage=f"{stage}_factfix")
        problems, words, seconds = all_checks(out, ctx["by_id"], ctx["recent"])
    out = _clean(out)
    out["outro"] = keep_outro
    out["meta"] = keep_meta
    _save(run, out, problems, words, seconds, None)
    print(f"  Feedback applied: {'; '.join(notes[:4]) or 'no changes'} ({words} words, ~{seconds:.0f}s)")
    return out


def trim_to_fit(run: Run, seconds: float, limit: float = 90.0) -> dict:
    """ONE trim round when the recorded voice runs over the limit: Claude cuts the script to fit (the voice step then
    re-records only the changed lines)."""
    target = limit - 3
    cut = int((seconds - target) * 2.3) + 3
    note = (f"The recorded voice is {seconds:.0f} seconds, but a Short must never be over {limit:.0f} seconds. "
            f"Cut about {cut} words (aim for {target:.0f} seconds): shorten or merge lines, drop side details and "
            "second examples, say long names and numbers fewer times. Keep the opening, the key steps of the story, "
            "and the ending type. Don't add anything.")
    print(f"  Voice is {seconds:.0f}s (> {limit:.0f}s): one trim round, cutting ~{cut} words...")
    return apply_feedback(run, note, stage="script_trim")


def script_text(run: Run, script: dict | None = None) -> str:
    """The script as a Telegram message: who says what, the length and the critic's scores."""
    script = script or run.read_json("script.json")
    meta = script.get("meta", {})
    names = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}
    rows = [f"📝 {script['title']}",
            f"~{meta.get('est_seconds', '?')}s · {meta.get('words', '?')} words · {len(script['scenes'])} lines"
            + (f" · {script['format']} · opening: {script.get('opening_type')} · ending: {script.get('ending_type')}"
               if script.get("format") else "")]
    scores = meta.get("critic_scores_draft") or {}
    if scores:
        rows.append("Critic (draft): " + " · ".join(f"{k} {v}" for k, v in scores.items()))
    if isinstance(meta.get("checks"), list):
        rows.append(f"⚠️ {len(meta['checks'])} check(s) failed: " + "; ".join(meta["checks"][:3]))
    try:
        from pipeline.stages.verify import facts_line
        rows.append(facts_line(run))
    except Exception:  # noqa: BLE001 — cosmetic
        pass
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
        playbook.note_safely("the owner dropped this topic at the script review.", run=run, kind="Script ❌")
        state = "drop"
    elif decision == "edit" and note:
        playbook.note_safely(note, run=run, kind="Script ✏️ (owner's change)")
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
        problems, words, seconds = all_checks(run.read_json("script.json"), by_id, recent_types(run))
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
