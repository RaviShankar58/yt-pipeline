"""One automatic fix round after you reject a video on Telegram.

    python -m pipeline.stages.fix <run_id> "the note"     # by hand (the Shorts lane calls fix_round itself)

Your note goes to Claude (prompts/fix_router.md), which decides what to redo: the script (then the voice, re-recording
only changed lines, the stock clips and the staging follow), the staging (poses and the graphics panel), and/or the
music. Then the video is rendered again. The lane sends it back for review once, marked as the fix round. There is
never a second automatic round: if that one is rejected too, the run stops and the fix is done by hand. A note
that needs a template or code change (layout, sizes, new poses, another voice...) stops the run straight away.
"""
from __future__ import annotations

import argparse
import json

from pipeline import config
from pipeline.common.runs import Run, open_run
from pipeline.stages import outro

SCHEMA = {
    "type": "object",
    "properties": {
        "redo_script": {"type": "boolean"},
        "script_note": {"type": "string"},
        "redo_staging": {"type": "boolean"},
        "staging_note": {"type": "string"},
        "music": {"type": "string", "enum": ["keep", "quieter", "louder", "change", "off"]},
        "hand_fix": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["redo_script", "script_note", "redo_staging", "staging_note", "music", "hand_fix", "summary"],
    "additionalProperties": False,
}


def _video_summary_v2(run: Run) -> str:
    """What the rejected v2 video contained: the lines, then the shots (type, time, what it showed)."""
    script = run.read_json("script.json")
    names = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}
    rows = [f"{s['id']} {names.get(s['speaker'], '')}: {s['narration_roman']}" for s in script["scenes"]]
    shots = []
    if run.file("scenes.json").exists():
        for k, sh in enumerate(run.read_json("scenes.json")["shots"], 1):
            shots.append(f"Shot {k} · {sh['type']} · {sh.get('start', 0):.1f}–{sh.get('end', 0):.1f}s (line {sh['line']}): "
                         f"{sh['why']}")
    music = run.read_json("music.json").get("title", "") if run.file("music.json").exists() else "none"
    secs = run.status().get("stages", {}).get("render", {}).get("seconds", "?")
    return (f"Title: {script['title']}\nLength: {secs}s · Music: {music}\n\nLines:\n" + "\n".join(rows)
            + "\n\nShots:\n" + "\n".join(shots))


def _video_summary(run: Run) -> str:
    """What the rejected video contained, line by line: who says what, poses, and the panel."""
    script = run.read_json("script.json")
    if "format" in script:
        return _video_summary_v2(run)
    staged = {d["id"]: d for d in run.read_json("direction.json")["scenes"]} if run.file("direction.json").exists() else {}
    names = {"asker": outro.ASKER, "explainer": outro.EXPLAINER}
    rows = []
    for s in script["scenes"] + script.get("outro", []):
        d = staged.get(s["id"], {})
        st = d.get("stage", {})
        panel = {k: v for k, v in st.items() if v not in ("", [], None)} if st else {}
        rows.append(f"{s['id']} {names.get(s.get('speaker', 'explainer'), '')}: {s['narration_roman']}"
                    + (f"\n    poses: speaker {d.get('speaker_pose')}, listener {d.get('listener_pose')}; "
                       f"panel: {json.dumps(panel, ensure_ascii=False)}" if d else ""))
    music = run.read_json("music.json").get("title", "") if run.file("music.json").exists() else "none"
    secs = run.status().get("stages", {}).get("render", {}).get("seconds", "?")
    return f"Title: {script['title']}\nLength: {secs}s · Music: {music}\n\n" + "\n".join(rows)


def plan(run: Run, note: str) -> dict:
    from pipeline.common.llm import ask_claude

    system = (config.ROOT / "prompts" / "fix_router.md").read_text(encoding="utf-8")
    system = system.replace("{ASKER}", outro.ASKER).replace("{EXPLAINER}", outro.EXPLAINER)
    ask = ("The rejected video:\n" + _video_summary(run)
           + "\n\nThe owner's note:\n\"\"\"\n" + note.strip() + "\n\"\"\"")
    out = ask_claude(ask, system=system, schema=SCHEMA, stage="fix_plan", run=run).data
    run.write_json("fix_plan.json", {"note": note, **out})
    return out


def fix_round(run: Run, note: str) -> bool:
    """Plan and apply the one fix round. True = a new render.mp4 is ready to review; False = stopped
    (the owner is told on Telegram why)."""
    from pipeline.review import telegram
    from pipeline.stages import direct, render, script, visuals, voice

    st = run.status().get("stages", {}).get("fix", {}).get("state")
    if st in ("done", "stopped"):
        print(f"  Fix round already used ({st}): no second automatic round.")
        return False
    if not note.strip():
        telegram.send_text("❌ Rejected without a note, so there's nothing to fix automatically. Stopped here.")
        run.set_stage("fix", "stopped", reason="no note")
        return False
    run.set_stage("fix", "running", note=note)
    p = plan(run, note)
    can = p["redo_script"] or p["redo_staging"] or p["music"] != "keep"
    hand = p["hand_fix"]
    if not can:
        telegram.send_text("🛠 Your note needs a change I can't make automatically:\n"
                           + "\n".join(f"• {h}" for h in hand or ["(unclear note)"])
                           + "\nStopped here: this gets fixed by hand in the Claude chat.")
        run.set_stage("fix", "stopped", reason="hand fix needed", hand_fix=hand)
        print("  Fix round: needs a hand change: " + "; ".join(hand))
        return False

    telegram.send_text(f"🔧 Fix round (the only one): {p['summary']}"
                       + ("\nNot in this round (needs a hand change): " + "; ".join(hand) if hand else "")
                       + "\nThe new video will come here in a few minutes.")
    print(f"  Fix round: {p['summary']}")
    if "format" in run.read_json("script.json"):
        did = _apply_v2(run, note, p)
        run.set_stage("fix", "done", summary=p["summary"], did=did, hand_fix=hand)
        return True
    did = []
    if p["redo_script"]:
        script.apply_feedback(run, note + "\n\nWhat this means for the script: " + p["script_note"], stage="fix_script")
        voice.voice(run)  # unchanged lines are reused
        visuals.visuals(run)
        did.append("script")
    if p["music"] != "keep":
        overrides = run.read_json("overrides.json") if run.file("overrides.json").exists() else {}
        run.write_json("overrides.json", {**overrides, "music": p["music"]})
        did.append(f"music {p['music']}")
    if p["redo_script"] or p["redo_staging"]:
        direct.direct(run, feedback=p["staging_note"] if p["redo_staging"] else "")
        if p["redo_staging"]:
            did.append("staging")
    render.render(run)
    run.set_stage("fix", "done", summary=p["summary"], did=did, hand_fix=hand)
    return True


def _apply_v2(run: Run, note: str, p: dict) -> list[str]:
    """v2 fix: script -> voice -> captions -> new shot plan, or a revised shot plan; music; then assets and render."""
    from pipeline.stages import assets, captions, craft, render, script, voice

    did = []
    if p["redo_script"]:
        script.apply_feedback(run, note + "\n\nWhat this means for the script: " + p["script_note"], stage="fix_script")
        voice.voice(run)  # unchanged lines are reused
        captions.captions(run)
        craft.craft(run, feedback=p["staging_note"] if p["redo_staging"] else "", fresh=True)
        did.append("script")
    elif p["redo_staging"]:
        craft.craft(run, feedback=note + "\n\nWhat this means for the shots: " + p["staging_note"])
    if p["redo_staging"]:
        did.append("scenes")
    if p["music"] != "keep":
        overrides = run.read_json("overrides.json") if run.file("overrides.json").exists() else {}
        run.write_json("overrides.json", {**overrides, "music": p["music"]})
        did.append(f"music {p['music']}")
    assets.build(run)
    render.render_story(run)
    return did


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("note")
    ap.add_argument("--plan-only", action="store_true", help="only show what would be redone")
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.plan_only:
        print(json.dumps(plan(run, args.note), ensure_ascii=False, indent=1))
        return
    print("New render ready." if fix_round(run, args.note) else "Stopped.")


if __name__ == "__main__":
    main()
