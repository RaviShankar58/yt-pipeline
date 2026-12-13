"""Render: the shot plan (assets.json) + voice + Whisper captions + music -> render.mp4 (Remotion `StoryShort`, 1080x1920).

    python -m pipeline.stages.render <run_id>

Builds props.json and renders with the run folder as Remotion's public dir, so the template reads the voice,
music and shot files directly. (The v1 Hindi templates `Short` / `ShortDuo` were removed on 2026-12-13.)
"""
from __future__ import annotations

import argparse
import json
import subprocess

from pipeline import config
from pipeline.common.runs import Run, open_run

FPS = 30
MUSIC_DIR = config.ROOT / "assets" / "music"


def pick_music(run: Run, frames: int) -> dict | None:
    """The background track. The first render picks a random one (not the previous Short's) and copies it into
    the run folder; re-renders keep it, so a re-render sounds like the version you reviewed. overrides.json
    {"music": "change" | "off" | "quieter" | "louder"} (written by a fix round) changes that.
    Volume is set in the template: very low, lower still under speech; `gain` scales it."""
    import random
    import shutil
    over = run.read_json("overrides.json").get("music", "keep") if run.file("overrides.json").exists() else "keep"
    credits = MUSIC_DIR / "credits.json"
    if not credits.exists() or config.env("MUSIC", "on") == "off" or over == "off":
        run.file("music.json").unlink(missing_ok=True)  # no music: no credit in the description
        return None
    gain = {"quieter": 0.55, "louder": 1.6}.get(over, 1.0)
    if over != "change" and run.file("music.json").exists() and run.file("music.mp3").exists():
        return {**run.read_json("music.json"), "gain": gain}
    tracks = [t for t in json.loads(credits.read_text()) if (MUSIC_DIR / t["file"]).exists()]
    if not tracks:
        return None
    # v2: music fits the video's mood (the scene plan's), when a track is tagged for it (assets/music/credits.json)
    mood = run.read_json("scenes.json").get("mood") if run.file("scenes.json").exists() else None
    fitting = [t for t in tracks if mood in t.get("moods", [])]
    tracks = fitting or tracks
    last = MUSIC_DIR / "_last.txt"
    avoid = {last.read_text().strip() if last.exists() else ""}
    if run.file("music.json").exists():  # "change": not the one you heard either
        cur = run.read_json("music.json")
        avoid |= {cur.get("track", ""), *(t["file"] for t in tracks if t["title"] == cur.get("title"))}
    choice = random.choice([t for t in tracks if t["file"] not in avoid] or tracks)
    shutil.copy(MUSIC_DIR / choice["file"], run.path / "music.mp3")
    last.write_text(choice["file"])
    info = {**choice, "track": choice["file"], "file": "music.mp3"}
    run.write_json("music.json", info)
    return {**info, "gain": gain}


TAIL_S = 1.2          # the last picture holds after the last word, so the ending lands (owner: Kaliningrad's end felt rushed)
MUSIC_VOLUME = 0.09   # under the voice; StoryShort ducks it further while words are spoken


def build_story_props(run: Run) -> dict:
    """assets.json (shots in frames) + voice + Whisper captions + music -> StoryShort props
    (video/src/story/types.ts)."""
    newest = max(run.file(f).stat().st_mtime for f in ("voice.json", "captions.json", "scenes.json")
                 if run.file(f).exists())
    if not run.file("assets.json").exists() or run.file("assets.json").stat().st_mtime < newest:
        from pipeline.stages import assets  # a new voice or plan moves every shot: never render the old timing
        print("  Assets are older than the voice or the shot plan: rebuilding them first")
        assets.build(run)
    shots = run.read_json("assets.json")["shots"]
    voice = run.read_json("voice.json")
    words = run.read_json("captions.json")["words"]
    total = int(round((voice["duration"] + TAIL_S) * FPS))
    if shots:  # the last shot runs to the end of the video
        last = shots[-1]
        last["durationInFrames"] = max(total - last["from"], 1)
        if last["shot"]["type"] == "map":
            last["shot"]["props"]["durationInFrames"] = last["durationInFrames"]
    props = {"fps": FPS, "durationInFrames": total, "voice": "voice.wav", "shots": shots,
             "captions": {"words": [{"text": w["text"], "start": w["start"], "end": w["end"]} for w in words],
                          "style": "pop"},
             "watermark": True}
    music = pick_music(run, total)
    if music:
        props["music"] = {"src": music["file"], "volume": round(MUSIC_VOLUME * music.get("gain", 1.0), 3), "duck": True}
    return props


def render_story(run: Run) -> None:
    props = build_story_props(run)
    props_path = run.write_json("story_props.json", props)
    run.set_stage("render", "running", template="StoryShort")
    out = run.path / "render.mp4"
    if out.exists():
        out.rename(run.path / "render.prev.mp4")
    cmd = ["npx", "remotion", "render", "src/index.ts", "StoryShort", str(out), f"--props={props_path}",
           f"--public-dir={run.path}", "--codec=h264", "--crf=18", "--log=error"]
    proc = subprocess.run(cmd, cwd=config.VIDEO_DIR, capture_output=True, text=True)
    if proc.returncode != 0:
        run.set_stage("render", "failed", error=(proc.stderr or proc.stdout)[-800:])
        raise RuntimeError(f"Remotion render failed:\n{(proc.stderr or proc.stdout)[-1500:]}")
    # Remotion's mono -> stereo mix comes out ~3 dB quiet: bring the whole mix to YouTube's -14 LUFS (video copied)
    loud = run.path / "render.loud.mp4"
    norm = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-c:v", "copy", "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(loud)],
                          capture_output=True, text=True)
    if norm.returncode == 0:
        loud.replace(out)
    else:
        print(f"  ! loudness pass skipped: {norm.stderr[-200:]}")
    size_mb = out.stat().st_size / 1e6
    secs = round(props["durationInFrames"] / FPS, 1)
    run.set_stage("render", "done", seconds=secs, size_mb=round(size_mb, 1), template="StoryShort",
                  shots=len(props["shots"]))
    print(f"  Rendered {out.relative_to(config.ROOT)} ({secs}s, {len(props['shots'])} shots, {size_mb:.1f} MB)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    render_story(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
