"""Direction: who strikes which pose and what the top panel shows, per line (writes direction.json).

    python -m pipeline.stages.direct <run_id>

Claude picks, for every scene: the speaker's pose, the listener's reaction pose and the stage (headline cards,
number, before→after, cause→effect chain, ✓/✗ checklist, keyword, or the stock clip). Code then checks it:
poses must exist, every number on the stage must appear in that scene's own text, headline cards only in the
first scene and only real headlines from the news scan. Anything that fails falls back to a safe default, and
if the Claude call fails the whole direction comes from simple rules, so this step never blocks a Short.
The ending lines (O1–O3) are staged by code.
"""
from __future__ import annotations

import argparse
import json
import re

from pipeline import config
from pipeline.common.runs import Run, open_run
from pipeline.stages import outro
from pipeline.stages.script import _matches, parse_numbers

MANIFEST = config.ROOT / "assets" / "characters" / "ready" / "manifest.json"
STANDIN = config.ROOT / "assets" / "characters" / "standin"
CAST = {"asker": "tinku", "explainer": "pinku"}

POSE_INFO = {
    "t01_phone_worried": "looking at his phone, worried (reading bad news)",
    "t02_asking": "asking, palm up, puzzled",
    "t03_confused": "scratching his head, confused",
    "t04_shocked": "shocked, hand at his cheek, mouth open",
    "t05_worried": "worried, biting lip, hands clasped",
    "t06_sad": "sad, holding an empty wallet",
    "t07_thinking": "thinking, hand on chin",
    "t08_mind_blown": "mind blown, hands at his temples",
    "t09_relieved": "relieved, hand on chest",
    "t10_nodding": "understood, happy nod",
    "t11_thumbs_up": "big smile, thumbs up",
    "t12_listening": "listening calmly (neutral)",
    "t13_point_up": "pointing up, excited",
    "p01_explaining": "explaining calmly, open palm",
    "p02_point_up": "pointing up at the panel",
    "p03_point_left": "pointing at his friend",
    "p04_presenting": "presenting, palm out to the side",
    "p05_calculating": "tapping a calculator",
    "p06_thinking": "thinking, hand on chin",
    "p07_idea": "idea, finger up ('aha')",
    "p08_asking": "asking his friend 'samjha?'",
    "p09_waiting": "listening patiently, arms crossed, smiling",
    "p10_laughing": "laughing",
    "p11_shrug": "shrugging",
    "p12_thumbs_up": "confident thumbs up",
    "p13_surprised": "surprised",
    "p14_serious": "serious, finger raised ('but listen…')",
}
DEFAULTS = {  # (speaking, listening) fallbacks per character
    "tinku": ("t02_asking", "t12_listening"),
    "pinku": ("p01_explaining", "p09_waiting"),
}
END_POSES = {"tinku": "t13_point_up", "pinku": "p02_point_up"}
KINDS = ["headlines", "number", "compare", "chain", "checklist", "text", "media"]

STAGE_PROPS = {
    "kind": {"type": "string", "enum": KINDS},
    "title": {"type": "string"},
    "number": {"type": "string"}, "label": {"type": "string"},
    "before": {"type": "string"}, "after": {"type": "string"}, "change": {"type": "string"},
    "steps": {"type": "array", "items": {"type": "string"}},
    "items": {"type": "array", "items": {"type": "object", "properties": {"text": {"type": "string"}, "ok": {"type": "boolean"}},
                                         "required": ["text", "ok"], "additionalProperties": False}},
    "text": {"type": "string"}, "highlight": {"type": "string"},
}
SCHEMA = {
    "type": "object",
    "properties": {
        "headlines": {"type": "array", "items": {"type": "integer"}},
        "scenes": {"type": "array", "items": {
            "type": "object",
            "properties": {"id": {"type": "string"}, "speaker_pose": {"type": "string"}, "listener_pose": {"type": "string"},
                           "stage": {"type": "object", "properties": STAGE_PROPS, "required": ["kind"],
                                     "additionalProperties": False}},
            "required": ["id", "speaker_pose", "listener_pose", "stage"], "additionalProperties": False}},
    },
    "required": ["headlines", "scenes"], "additionalProperties": False,
}


def available_poses() -> dict[str, list[str]]:
    """Poses we have images for (the stand-in counts as every pose)."""
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    out = {}
    for who in CAST.values():
        poses = list(manifest.get(who, {}))
        if not poses and (STANDIN / f"{who}.png").exists():
            poses = [p for p in POSE_INFO if p.startswith(who[0])]
        out[who] = poses
    return out


def headline_candidates(run: Run) -> list[dict]:
    """Real headlines from the news scan, with a known publisher."""
    topic = run.read_json("topic.json") if run.file("topic.json").exists() else {}
    out = []
    for s in topic.get("sources", []):
        pub = s.get("publisher") or ("" if s["source"].startswith("Google News") else
                                     re.sub(r"\s*\((Hindi|English)\)\s*$", "", s["source"]))
        if not pub or not s.get("title"):
            continue
        lang = "hi" if re.search(r"[ऀ-ॿ]", s["title"]) else "en"
        out.append({"publisher": pub, "title": s["title"], "lang": lang, "link": s.get("link", ""),
                    "published": s.get("published", "")})
    return out


def _stage_text(st: dict) -> str:
    parts = [st.get(k, "") for k in ("title", "number", "label", "before", "after", "change", "text")]
    parts += st.get("steps", []) + [i["text"] for i in st.get("items", [])]
    return " ".join(p for p in parts if p)


def _pool(scene: dict) -> list[dict]:
    text = " ".join([scene.get("narration_roman", ""), scene.get("on_screen", ""),
                     scene["visual"].get("number", ""), scene["visual"].get("number_label", "")])
    for m in scene.get("example_math", []):
        text += f" {m.get('expression', '')} {m.get('result', '')}"
    return parse_numbers(text)


def check_stage(st: dict, scene: dict, first: bool, has_media: bool) -> str:
    """'' if the stage is fine, else the reason it isn't."""
    kind = st.get("kind")
    if kind == "headlines" and not first:
        return "headlines outside the first scene"
    if kind == "media" and not has_media:
        return "no stock clip for this scene"
    if kind == "number" and not st.get("number"):
        return "number stage without a number"
    if kind == "compare" and not (st.get("before") and st.get("after")):
        return "compare without before/after"
    if kind == "chain" and not 2 <= len(st.get("steps", [])) <= 4:
        return "chain needs 2–4 steps"
    if kind == "checklist" and not 1 <= len(st.get("items", [])) <= 4:
        return "checklist needs 1–4 items"
    pool = _pool(scene)
    bad = [n["text"] for n in parse_numbers(_stage_text(st)) if not _matches(n, pool)]
    return f"numbers not in the scene: {', '.join(bad)}" if bad else ""


def fallback_stage(scene: dict, first: bool, has_media: bool, headlines: list[int]) -> dict:
    if first and headlines:
        return {"kind": "headlines"}
    v = scene["visual"]
    if v.get("type") == "number" and v.get("number"):
        return {"kind": "number", "number": v["number"], "label": v.get("number_label", "")}
    if has_media and v.get("type") == "stock":
        return {"kind": "media"}
    return {"kind": "text", "text": scene.get("on_screen", ""), "highlight": scene.get("highlight", "")}


def _who(speaker: str) -> tuple[str, str]:
    me = CAST.get(speaker, "pinku")
    other = "tinku" if me == "pinku" else "pinku"
    return me, other


def direct(run: Run, feedback: str = "") -> dict:
    """Stage every line. `feedback`: the owner's note on a rejected video (fix round); the previous staging is
    shown to Claude, which changes what the note asks for and keeps the rest."""
    from pipeline.common.llm import ask_claude

    script = run.read_json("script.json")
    scenes = script["scenes"]
    visuals = {v["scene"]: v for v in run.read_json("visuals.json")} if run.file("visuals.json").exists() else {}
    has_media = {s["id"]: visuals.get(s["id"], {}).get("kind") in ("video", "image") for s in scenes}
    poses = available_poses()
    cands = headline_candidates(run)
    run.set_stage("direct", "running")

    pose_lines = []
    for who, name in (("tinku", outro.ASKER), ("pinku", outro.EXPLAINER)):
        pose_lines.append(f"**{name}:** " + "; ".join(f"`{p}` {POSE_INFO.get(p, '')}" for p in poses[who]))
    system = (config.ROOT / "prompts" / "director.md").read_text(encoding="utf-8")
    system = system.replace("{ASKER}", outro.ASKER).replace("{EXPLAINER}", outro.EXPLAINER)
    system = system.replace("{POSES}", "\n".join(pose_lines))
    payload = {
        "headline_candidates": [{"n": i, "publisher": c["publisher"], "lang": c["lang"], "title": c["title"]}
                                for i, c in enumerate(cands)],
        "scenes": [{"id": s["id"], "role": s["role"],
                    "speaker": outro.ASKER if s.get("speaker") == "asker" else outro.EXPLAINER,
                    "narration": s["narration_roman"], "on_screen": s.get("on_screen", ""),
                    "example_math": s.get("example_math", []), "stock": "yes" if has_media[s["id"]] else "no"}
                   for s in scenes],
    }
    ask = "Stage this Short:\n" + json.dumps(payload, ensure_ascii=False, indent=1)
    if feedback and run.file("direction.json").exists():
        prev = run.read_json("direction.json")
        run.write_json("direction.before_fix.json", prev)
        ask += ("\n\nThe channel owner rejected the previous version of this video. Their note:\n\"\"\"\n"
                + feedback.strip() + "\n\"\"\"\nThe previous staging (by scene id; it may not match the scenes "
                "above if the script changed):\n"
                + json.dumps([{k: d[k] for k in ("id", "speaker_pose", "listener_pose", "stage")}
                              for d in prev["scenes"] if not d["id"].startswith("O")], ensure_ascii=False)
                + "\nChange what the note asks for and keep what already works.")
    data, problems = None, []
    try:
        data = ask_claude(ask,
                          system=system, schema=SCHEMA, stage="direct", run=run).data
    except Exception as e:  # noqa: BLE001 — never block a Short on staging
        problems.append(f"Claude call failed, used rules: {e}")

    picked = {d["id"]: d for d in (data or {}).get("scenes", [])}
    headlines = [i for i in (data or {}).get("headlines", []) if 0 <= i < len(cands)][:3]
    if not headlines and cands:  # rules: one English + one Hindi if possible
        en = [i for i, c in enumerate(cands) if c["lang"] == "en"][:1]
        hi = [i for i, c in enumerate(cands) if c["lang"] == "hi"][:1]
        headlines = (hi + en) or list(range(min(2, len(cands))))

    out = []
    for k, s in enumerate(scenes):
        me, other = _who(s.get("speaker", "explainer"))
        d = picked.get(s["id"], {})
        sp, lp = d.get("speaker_pose", ""), d.get("listener_pose", "")
        if sp not in poses[me]:
            if sp:
                problems.append(f"{s['id']}: unknown speaker pose '{sp}'")
            sp = DEFAULTS[me][0] if DEFAULTS[me][0] in poses[me] else (poses[me] or [""])[0]
        if lp not in poses[other]:
            if lp:
                problems.append(f"{s['id']}: unknown listener pose '{lp}'")
            lp = DEFAULTS[other][1] if DEFAULTS[other][1] in poses[other] else (poses[other] or [""])[0]
        st = d.get("stage") or {}
        if k == 0 and headlines:
            st = {"kind": "headlines", "title": ""}
        why = check_stage(st, s, k == 0, has_media[s["id"]]) if st else "missing"
        if why:
            problems.append(f"{s['id']}: stage dropped ({why})")
            st = fallback_stage(s, k == 0, has_media[s["id"]], headlines)
        out.append({"id": s["id"], "speaker": me, "speaker_pose": sp, "listener": other, "listener_pose": lp, "stage": st})

    # The ending, staged by code: "samjha?" → "haan…" → subscribe (over the end card).
    stage_last = out[-1]["stage"] if out else {"kind": "text", "text": "", "highlight": ""}
    for o in script.get("outro", []):
        me, other = _who(o["speaker"])
        if o["id"] == "O1":
            sp, lp = "p08_asking", "t07_thinking"
        elif o["id"] == "O2":
            sp, lp = "t10_nodding", "p12_thumbs_up"
        else:
            sp, lp = END_POSES[me], END_POSES[other]
        sp = sp if sp in poses[me] else DEFAULTS[me][0]
        lp = lp if lp in poses[other] else DEFAULTS[other][1]
        out.append({"id": o["id"], "speaker": me, "speaker_pose": sp, "listener": other, "listener_pose": lp,
                    "stage": stage_last})

    direction = {"scenes": out, "headlines": [cands[i] for i in headlines], "end_poses": END_POSES,
                 "problems": problems}
    run.write_json("direction.json", direction)
    run.set_stage("direct", "done", problems=len(problems))
    kinds = " ".join(f"{d['id']}:{d['stage']['kind']}" for d in out if not d["id"].startswith("O"))
    print(f"  Direction: {kinds}" + (f" | {len(problems)} fixed: " + "; ".join(problems[:4]) if problems else ""))
    return direction


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    direct(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
