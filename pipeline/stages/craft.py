"""Scene crafting: script + voice timings -> scenes.json (every line acted out, shot by shot). Replaces v1's Direct.

    python -m pipeline.stages.craft <run_id>
    python -m pipeline.stages.craft <run_id> --check     # only run the checks on scenes.json

Claude (prompts/scene_director.md) plans the shots in plain terms (places by name, poses by id, icons by name);
the Assets stage turns them into exact render props. The code checks the template-breaking rules (PLAN v2 §3.4):
  - a new picture every 2–3 s (shots 1–3.8 s; map shots with a real camera move up to 4.6 s);
  - at least 4 shot types, never the same type 3 times in a row (map shots that move somewhere new are fine);
  - when the asker speaks, he is on screen;
  - icons, poses and settings exist; numbers on screen come from the line or its cited facts;
  - the first shot differs in type from the last 2 videos' first shots.
Problems go back to Claude once (never a loop); anything left is recorded and the visual check looks again.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re

from pipeline import config
from pipeline.common import playbook, prompts
from pipeline.common.llm import ask_claude
from pipeline.common.runs import Run, open_run
from pipeline.stages import outro
from pipeline.stages.script import _matches, parse_numbers

CAST_DIR = config.ASSETS_DIR / "characters" / "ready"
SETS_DIR = config.ASSETS_DIR / "sets"
ICON_INDEX = config.ASSETS_DIR / "icons" / "fluent_index.json"
SHOT_TYPES = ["map", "character", "counter", "versus", "icons", "timeline", "title", "headlines"]
MIN_SHOT_S, MAX_SHOT_S, MAX_MAP_SHOT_S = 1.0, 3.8, 4.6
LEAD_S = 0.08  # a shot starts just before its first word

CHARACTERS = {
    "tinku": "Tinku: the curious asker. Teal T-shirt, usually holding a phone. Ordinary young guy who lives the news.",
    "pinku": "Pinku: the explainer and narrator. Yellow hoodie, glasses. The smart friend.",
}

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "mood": {"type": "string", "enum": ["tense", "calm", "curious", "hopeful", "dramatic"]},
        "shots": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "line": {"type": "string"},
                "from_word": {"type": "integer"},
                "type": {"type": "string", "enum": SHOT_TYPES},
                "transition": {"type": "string", "enum": ["cut", "fade", "zoom", "whip", "slide"]},
                "why": {"type": "string"},
                "spec": {"type": "object"},
            },
            "required": ["line", "from_word", "type", "transition", "why", "spec"]}},
        "wishlist": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["mood", "shots", "wishlist"],
}


# ---------- catalogs ----------

def cast() -> dict[str, dict[str, dict]]:
    """{who: {pose_id: {src, open, blink}}} from the ready manifest."""
    return json.loads((CAST_DIR / "manifest.json").read_text())


def cast_text() -> str:
    rows = []
    for who, poses in cast().items():
        rows.append(f"- {CHARACTERS.get(who, who)}\n  Poses (POSE_ID: what it shows): "
                    + "; ".join(f"{pid}: {re.sub(r'^[a-z]\d+_', '', pid).replace('_', ' ')}" for pid in poses))
    return "\n".join(rows)


def settings() -> list[str]:
    return sorted(p.stem for p in SETS_DIR.glob("*.png")) + sorted(p.stem for p in SETS_DIR.glob("*.jpg")) \
        if SETS_DIR.exists() else []


def icon_names() -> list[str]:
    return list(json.loads(ICON_INDEX.read_text()).keys()) if ICON_INDEX.exists() else []


def find_icon(name: str, names: list[str] | None = None) -> str | None:
    names = names if names is not None else icon_names()
    low = {n.lower(): n for n in names}
    return low.get(str(name).strip().lower())


# ---------- inputs ----------

def headlines(run: Run) -> list[dict]:
    topic = run.read_json("topic.json")
    out, seen = [], set()
    for s in topic.get("sources", []):
        t = (s.get("title") or "").strip()
        if t and t.lower() not in seen and len(out) < 6:
            seen.add(t.lower())
            out.append({"id": f"H{len(out) + 1}", "source": s.get("publisher") or s.get("source", ""), "title": t,
                        "date": (s.get("published") or "")[:10], "link": s.get("link", ""),
                        "publisher_url": s.get("publisher_url", "")})
    return out


def _line_words(run: Run) -> dict[str, list[dict]]:
    caps = run.read_json("captions.json")["words"]
    out: dict[str, list[dict]] = {}
    for w in caps:
        out.setdefault(w["line"], []).append(w)
    return out


def lines_text(script: dict, voice: dict, words: dict[str, list[dict]], claims: dict[str, dict]) -> str:
    names = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}
    by_id = {s["id"]: s for s in script["scenes"]}
    rows = []
    for t in voice["scenes"]:
        s = by_id.get(t["id"])
        if not s:
            continue
        ws = words.get(t["id"], [])
        rows.append(f"{t['id']} · {names.get(s['speaker'], s['speaker'])} · {t['start']:.1f}–{t['speech_end']:.1f}s "
                    f"({t['speech_end'] - t['start']:.1f}s)\n"
                    f"  Words: " + " ".join(f"[{i}]{w['text']}" for i, w in enumerate(ws)) + "\n"
                    f"  Word starts (s): " + " ".join(f"{i}:{w['start']:.1f}" for i, w in enumerate(ws)) + "\n"
                    f"  Visual idea: {s.get('visual_idea', '')}"
                    + "".join(f"\n  Fact {c}: {claims[c]['claim']}" for c in s.get("claim_ids", []) if c in claims))
    return "\n".join(rows)


def recent_first_shots(run: Run, n: int = 2) -> list[str]:
    rows = []
    for p in config.RUNS_DIR.glob("*/scenes.json"):
        if p.parent == run.path or "__" in p.parent.name:  # archives and test copies
            continue
        try:
            sh = json.loads(p.read_text()).get("shots", [])
        except (OSError, json.JSONDecodeError):
            continue
        if sh:
            rows.append((p.stat().st_mtime, sh[0]["type"]))
    return [t for _, t in sorted(rows, reverse=True)[:n]]


# ---------- timing ----------

def shot_times(plan: dict, voice: dict, words: dict[str, list[dict]]) -> list[str]:
    """Give each shot start/end seconds (from its first word). Returns timing problems."""
    problems = []
    order = [t["id"] for t in voice["scenes"]]
    total = voice["duration"]
    starts = []
    for k, sh in enumerate(plan["shots"]):
        ws = words.get(sh["line"])
        if sh["line"] not in order or not ws:
            problems.append(f"shot {k + 1}: unknown line '{sh['line']}'")
            starts.append(None)
            continue
        i = min(max(sh["from_word"], 0), len(ws) - 1)
        if i != sh["from_word"]:
            problems.append(f"shot {k + 1}: line {sh['line']} has no word {sh['from_word']} (0–{len(ws) - 1})")
        starts.append(0.0 if k == 0 else max(ws[i]["start"] - LEAD_S, 0.0))
    for k, sh in enumerate(plan["shots"]):
        if starts[k] is None:
            continue
        nxt = next((s for s in starts[k + 1:] if s is not None), total)
        sh["start"], sh["end"] = round(starts[k], 3), round(nxt, 3)
    good = [s for s in plan["shots"] if "start" in s]
    for a, b in zip(good, good[1:]):
        if b["start"] < a["start"]:
            problems.append(f"shots are out of order around line {b['line']} word {b['from_word']}")
    if plan["shots"] and (plan["shots"][0]["line"] != order[0] or plan["shots"][0]["from_word"] != 0):
        problems.append(f"the first shot must start at line {order[0]}, word 0")
    return problems


def retime(run: Run) -> list[str]:
    """New voice, same script: move every shot of scenes.json to the new word times (no new plan). The plan's
    line/word positions stay valid because the words are the same."""
    plan = run.read_json("scenes.json")
    problems = shot_times(plan, run.read_json("voice.json"), _line_words(run))
    run.write_json("scenes.json", plan)
    print(f"  Scenes re-timed to the new voice: {len(plan['shots'])} shots"
          + (f", {len(problems)} problem(s): " + "; ".join(problems[:3]) if problems else ""))
    return problems


# ---------- checks ----------

def _camera_moves(spec: dict) -> bool:
    cam = spec.get("camera") or {}
    return bool(cam.get("to")) and cam.get("to") != cam.get("from")


def _spec_numbers(sh: dict) -> str:
    sp = sh.get("spec") or {}
    t = sh["type"]
    if t == "counter":
        return f"{sp.get('prefix', '')}{sp.get('to', '')}{sp.get('suffix', '')}"
    if t == "versus":
        return " ".join(str((sp.get(k) or {}).get("value", "")) for k in ("left", "right"))
    if t == "title":
        return f"{sp.get('text', '')} {sp.get('sub', '')}"
    if t == "timeline":
        return " ".join(f"{e.get('year', '')} {e.get('text', '')}" for e in sp.get("events", []))
    if t == "icons":
        return " ".join(str(i.get("label", "")) for i in sp.get("items", []))
    if t == "map":
        return " ".join([sp.get("title", "")] + [str(x.get("label", "")) for x in sp.get("glows", []) + sp.get("streaks", [])]
                        + [str(x.get("caption", "")) for x in sp.get("markers", [])])
    if t == "character":
        return " ".join([str((sp.get("bubble") or {}).get("text", "")), str((sp.get("sign") or {}).get("text", ""))]
                        + [str(p.get("label", "")) for p in sp.get("props", [])])
    return ""


def map_places(spec: dict) -> list[tuple[str, object]]:
    """Every place a map spec refers to, as (where, place)."""
    out = []
    cam = spec.get("camera") or {}
    for k in ("from", "to"):
        v = cam.get(k) or {}
        if v.get("place"):
            out.append((f"camera.{k}", v["place"]))
    for g in spec.get("glows", []):
        out.append(("glow", g.get("at")))
    for r in spec.get("routes", []):
        out += [("route", v) for v in r.get("via", [])]
    for st in spec.get("streaks", []):
        out += [("streak", st.get("from")), ("streak", st.get("to"))]
    for coll in ("labels", "markers"):
        out += [(coll[:-1], x.get("place")) for x in spec.get(coll, [])]
    return [(w, v) for w, v in out if v is not None]


def _place_problems(k: int, spec: dict) -> list[str]:
    from pipeline.tools import places

    problems = []
    for where, v in map_places(spec):
        try:
            places.resolve(v)
        except KeyError as e:
            problems.append(f"shot {k}: {where}: {e}. Use another name or give [longitude, latitude].")
        except Exception as e:  # noqa: BLE001 — map data missing: the assets stage will say so
            return [f"place lookup unavailable: {e}"]
    for h in spec.get("highlight", []):
        try:
            places.region_feature(h.get("area") or h.get("country", ""))
        except KeyError as e:
            problems.append(f"shot {k}: highlight: {e}")
    return problems


def _icons_in(sh: dict) -> list[str]:
    sp, out = sh.get("spec") or {}, []
    out += [sp.get("icon")] if sp.get("icon") else []
    for k in ("left", "right"):
        if isinstance(sp.get(k), dict) and sp[k].get("icon"):
            out.append(sp[k]["icon"])
    for coll in ("items", "events", "props", "markers"):
        out += [x["icon"] for x in sp.get(coll, []) if isinstance(x, dict) and x.get("icon")]
    out += [a["reaction"] for a in sp.get("actors", []) if a.get("reaction")]
    out += [r["traveller"] for r in sp.get("routes", []) if r.get("traveller") and r["traveller"] not in ("pinku", "tinku")]
    return out


def check_plan(plan: dict, script: dict, voice: dict, claims: dict[str, dict], recent_first: list[str],
               heads: list[dict]) -> list[str]:
    problems = []
    shots = [s for s in plan["shots"] if "start" in s]
    if not shots:
        return ["no shots"]
    # pace
    for k, sh in enumerate(shots, 1):
        d = sh["end"] - sh["start"]
        limit = MAX_MAP_SHOT_S if sh["type"] == "map" and _camera_moves(sh.get("spec") or {}) else MAX_SHOT_S
        if d > limit + 0.05:
            problems.append(f"shot {k} ({sh['type']}, line {sh['line']}) lasts {d:.1f}s: max {limit}s. Split it "
                            "into two shots or start the next shot earlier.")
        elif d < MIN_SHOT_S and k < len(shots):
            problems.append(f"shot {k} ({sh['type']}, line {sh['line']}) lasts only {d:.1f}s: at least {MIN_SHOT_S}s.")
    # variety
    types = {s["type"] for s in shots}
    if len(types) < 4:
        problems.append(f"only {len(types)} shot types ({', '.join(sorted(types))}): use at least 4.")
    for k in range(2, len(shots)):
        trio = shots[k - 2:k + 1]
        if len({s["type"] for s in trio}) == 1:
            if trio[0]["type"] == "map" and all(_camera_moves(s.get("spec") or {}) for s in trio):
                continue
            problems.append(f"shots {k - 1}–{k + 1} are all '{trio[0]['type']}': break the run with another type.")
    if recent_first and shots[0]["type"] in recent_first and len(set(recent_first)) == 1:
        problems.append(f"the first shot is '{shots[0]['type']}', like the last videos' first shots: open differently.")
    # the asker is on screen when he speaks
    for t in voice["scenes"]:
        line = next((s for s in script["scenes"] if s["id"] == t["id"]), None)
        if not line or line.get("speaker") != "asker":
            continue
        over = [s for s in shots if s["start"] < t["speech_end"] and s["end"] > t["start"]]
        seen = any(a.get("who") == "tinku" for s in over for a in (s.get("spec") or {}).get("actors", [])) or \
            any(r.get("traveller") == "tinku" for s in over for r in (s.get("spec") or {}).get("routes", []))
        if not seen:
            problems.append(f"{t['id']} is {outro.ASKER}'s line but he isn't on screen: show him in a shot during it.")
    # assets exist
    names = icon_names()
    poses = cast()
    sets = set(settings())
    for k, sh in enumerate(shots, 1):
        for ic in _icons_in(sh):
            if names and not find_icon(ic, names):
                close = difflib.get_close_matches(str(ic), names, n=3, cutoff=0.5)
                problems.append(f"shot {k}: icon '{ic}' doesn't exist" + (f" (did you mean {', '.join(close)}?)" if close else ""))
        sp = sh.get("spec") or {}
        for a in sp.get("actors", []):
            if a.get("who") not in poses:
                problems.append(f"shot {k}: unknown character '{a.get('who')}'")
            elif a.get("pose") not in poses[a["who"]]:
                problems.append(f"shot {k}: {a['who']} has no pose '{a.get('pose')}' "
                                f"(poses: {', '.join(poses[a['who']])})")
        if sh["type"] == "map":
            problems += _place_problems(k, sp)
        img = (sp.get("set") or {}).get("image")
        if img and img not in sets:
            problems.append(f"shot {k}: setting image '{img}' doesn't exist; use a mood set")
        if sh["type"] == "headlines":
            ids = {h["id"] for h in heads}
            bad = [c.get("headline_id") for c in sp.get("cards", []) if c.get("headline_id") not in ids]
            if bad or not sp.get("cards"):
                problems.append(f"shot {k}: headline cards must use the listed headline ids ({', '.join(sorted(ids)) or 'none'})")
    # numbers on screen come from the line or its cited facts
    by_line = {s["id"]: s for s in script["scenes"]}
    for k, sh in enumerate(shots, 1):
        line = by_line.get(sh["line"])
        if not line:
            continue
        # a shot may cover the next lines too: allow their text and facts
        covered = [s for s in script["scenes"]
                   if any(t["id"] == s["id"] and t["start"] < sh["end"] and t["end"] > sh["start"] for t in voice["scenes"])]
        pool = []
        for s in covered or [line]:
            pool += parse_numbers(s["narration_roman"])
            pool += [n for c in s.get("claim_ids", []) if c in claims
                     for n in parse_numbers(claims[c]["claim"] + " " + claims[c].get("quote", ""))]
            for m in s.get("example_math") or []:
                pool += parse_numbers(m["expression"] + " " + m["result"])
        for n in parse_numbers(_spec_numbers(sh)):
            if not _matches(n, pool):
                problems.append(f"shot {k} ({sh['type']}): number '{n['text']}' isn't said in the line or its facts")
    return problems


# ---------- main ----------

def _context(run: Run) -> dict:
    script, voice = run.read_json("script.json"), run.read_json("voice.json")
    words = _line_words(run)
    from pipeline.stages.verify import usable_for_script
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")
              if usable_for_script(c)} if run.file("claims.verified.json").exists() else {}
    heads = headlines(run) if run.file("topic.json").exists() else []
    names = icon_names()
    system = prompts.load(
        "scene_director", ASKER=outro.ASKER, EXPLAINER=outro.EXPLAINER, CAST=cast_text(),
        SETTINGS=", ".join(settings()) or "none yet (use a mood set)",
        ICONS=", ".join(names) or "(icon list unavailable: use common emoji names)",
        TITLE=script["title"], FORMAT=script.get("format", "mixed"), OPENING=script.get("opening_type", "?"),
        ENDING=script.get("ending_type", "?"), PLACES=", ".join(script.get("places", [])) or "-",
        RECENT_FIRST=", ".join(recent_first_shots(run)) or "none yet",
        LINES=lines_text(script, voice, words, claims),
        HEADLINES="\n".join(f"- {h['id']}: {h['source']}: \"{h['title']}\"" for h in heads) or "- (none)")
    system += playbook.for_prompt()
    return {"script": script, "voice": voice, "words": words, "claims": claims, "heads": heads, "system": system,
            "recent_first": recent_first_shots(run)}


def _evaluate(plan: dict, ctx: dict) -> list[str]:
    problems = shot_times(plan, ctx["voice"], ctx["words"])
    return problems + check_plan(plan, ctx["script"], ctx["voice"], ctx["claims"], ctx["recent_first"], ctx["heads"])


def craft(run: Run, feedback: str = "", fresh: bool = False) -> dict:
    """Plan the shots. With `feedback` (the visual check's or the owner's notes on a rendered version), the
    previous plan is revised once with those notes; with `fresh` too (the script changed, so the old word
    positions are gone), a new plan is made with the notes in mind."""
    ctx = _context(run)
    run.set_stage("craft", "running")
    if feedback and fresh:
        print("  Scene plan, new, with the notes (Claude)...")
        ask = ("Plan the shots now. Notes from the owner on the previous version of this video, to apply:\n"
               + feedback.strip())
        stage = "craft_feedback"
    elif feedback and run.file("scenes.json").exists():
        old = run.read_json("scenes.json")
        run.write_json("scenes.before_fix.json", old)
        print("  Scene plan: revising with the notes (Claude)...")
        ask = ("Here is the shot plan of the rendered video:\n"
               + json.dumps({k: old[k] for k in ("mood", "shots", "wishlist")}, ensure_ascii=False)
               + "\n\nNotes on the rendered video:\n" + feedback.strip()
               + "\n\nRevise the plan to fix exactly these points, keep every other shot as it is, and return the "
                 "full plan.")
        stage = "craft_feedback"
    else:
        print("  Scene plan (Claude)...")
        ask, stage = "Plan the shots now.", "craft"
    plan = ask_claude(ask, system=ctx["system"], schema=PLAN_SCHEMA, stage=stage, run=run).data
    run.write_json("scenes.draft.json", plan)
    problems = _evaluate(plan, ctx)
    print(f"      {len(plan['shots'])} shots, {len({s['type'] for s in plan['shots']})} types, "
          f"{len(problems)} check issue(s)")
    if problems:
        print("  One fix round...")
        fix = ("Here is your shot plan:\n" + json.dumps({k: plan[k] for k in ("mood", "shots", "wishlist")},
                                                         ensure_ascii=False)
               + "\n\nThe checks found these problems:\n" + "\n".join(f"- {p}" for p in problems)
               + "\n\nFix them, keep everything else that works, and return the full plan.")
        try:
            plan = ask_claude(fix, system=ctx["system"], schema=PLAN_SCHEMA, stage="craft_fix", run=run).data
            problems = _evaluate(plan, ctx)
        except Exception as e:  # noqa: BLE001 — keep the first plan
            print(f"  ! fix round failed: {str(e)[:200]}")
    plan["checks"] = problems or "ok"
    plan["headlines"] = ctx["heads"]
    run.write_json("scenes.json", plan)
    types = [s["type"] for s in plan["shots"]]
    run.set_stage("craft", "done", shots=len(types), types=len(set(types)), check_problems=len(problems))
    print(f"  Scenes: {len(types)} shots ({', '.join(f'{t} {types.count(t)}' for t in dict.fromkeys(types))}). "
          f"Checks: {'ok' if not problems else problems}")
    if plan.get("wishlist"):
        print("  Wishlist: " + "; ".join(plan["wishlist"][:6]))
    return plan


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.check:
        ctx = _context(run)
        plan = run.read_json("scenes.json")
        print("\n".join(_evaluate(plan, ctx)) or "All checks passed.")
        return
    craft(run)


if __name__ == "__main__":
    main()
