"""Visual check: Claude looks at a frame of every shot of render.mp4 before it goes to Telegram (PLAN v2 §3.4).

    python -m pipeline.stages.check <run_id>

One frame from the middle of each shot (from scenes.json) is cut from render.mp4 and laid out in labelled contact
sheets (3 frames each, 540×960 per frame) in check/. Claude (prompts/visual_check.md) opens them and reports broken,
unreadable or mismatched shots, with a concrete fix for the shot plan. The lane then runs ONE fix round (re-plan
with those notes -> assets -> render), never a loop. -> visual_check.json
"""
from __future__ import annotations

import argparse
import subprocess

from PIL import Image, ImageDraw, ImageFont

from pipeline.common import playbook, prompts
from pipeline.common.llm import ask_claude
from pipeline.common.runs import Run, open_run

FRAME_W, FRAME_H, PER_SHEET = 540, 960, 3
SCHEMA = {
    "type": "object",
    "properties": {
        "shots": {"type": "array", "items": {
            "type": "object",
            "properties": {"shot": {"type": "integer"},
                           "kind": {"type": "string", "enum": ["broken", "readability", "mismatch", "ugly"]},
                           "problem": {"type": "string"}, "fix": {"type": "string"}},
            "required": ["shot", "kind", "problem", "fix"]}},
        "overall": {"type": "string"},
    },
    "required": ["shots", "overall"],
}


def _font(size: int):
    for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def frames(run: Run) -> list[dict]:
    """Cut one frame per shot (middle of the shot) into check/; returns [{shot, t, path}]."""
    plan = run.read_json("scenes.json")
    out_dir = run.path / "check"
    out_dir.mkdir(exist_ok=True)
    out = []
    for k, sh in enumerate(plan["shots"], 1):
        t = (sh["start"] + sh["end"]) / 2
        if k == 1:
            t = min(t, sh["start"] + 0.6)  # the first frame people see
        path = out_dir / f"shot{k:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(run.file("render.mp4")),
                        "-frames:v", "1", "-vf", f"scale={FRAME_W}:{FRAME_H}", "-q:v", "3", str(path)], check=True)
        out.append({"shot": k, "t": round(t, 2), "path": path})
    return out


def sheets(run: Run, shots: list[dict]) -> list[str]:
    """Labelled contact sheets of PER_SHEET frames each. Returns their file names (in check/)."""
    names, font = [], _font(30)
    for i in range(0, len(shots), PER_SHEET):
        group = shots[i:i + PER_SHEET]
        sheet = Image.new("RGB", (FRAME_W * len(group) + 10 * (len(group) - 1), FRAME_H + 50), "white")
        d = ImageDraw.Draw(sheet)
        for j, s in enumerate(group):
            x = j * (FRAME_W + 10)
            sheet.paste(Image.open(s["path"]), (x, 50))
            d.text((x + 8, 8), f"Shot {s['shot']}  ({s['t']:.1f}s)", fill="black", font=font)
        name = f"sheet{i // PER_SHEET + 1}.jpg"
        sheet.save(run.path / "check" / name, quality=85)
        names.append(name)
    return names


def check(run: Run) -> dict:
    plan, captions = run.read_json("scenes.json"), run.read_json("captions.json")["words"]
    run.set_stage("check", "running")
    shots = frames(run)
    names = sheets(run, shots)
    rows = []
    for k, sh in enumerate(plan["shots"], 1):
        said = " ".join(w["text"] for w in captions if sh["start"] - 0.05 <= w["start"] < sh["end"])
        rows.append(f"Shot {k} · {sh['type']} · {sh['start']:.1f}–{sh['end']:.1f}s\n  Words: {said}\n  Meant to show: {sh['why']}")
    prompt = prompts.load("visual_check", SHEETS="\n".join(f"- check/{n}" for n in names), SHOTS="\n".join(rows))
    prompt += playbook.for_prompt()
    try:
        res = ask_claude("Check the frames now.", system=prompt, schema=SCHEMA, read_files=True, stage="visual_check",
                         run=run).data
    except Exception as e:  # noqa: BLE001 — optional step: the owner still reviews the video
        print(f"  ! visual check skipped: {str(e)[:200]}")
        run.set_stage("check", "skipped", reason=str(e)[:200])
        return {"shots": [], "overall": "skipped"}
    run.write_json("visual_check.json", res)
    serious = [s for s in res["shots"] if s["kind"] != "ugly"]
    run.set_stage("check", "done", problems=len(res["shots"]), serious=len(serious))
    print(f"  Visual check: {len(res['shots'])} problem(s) ({len(serious)} serious). {res['overall']}")
    for s in res["shots"]:
        print(f"    shot {s['shot']} [{s['kind']}] {s['problem']} → {s['fix']}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    check(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
