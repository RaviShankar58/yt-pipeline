"""Render: script + voice + visuals (+ direction) -> render.mp4 (Remotion, 1080x1920).

Uses the two-character `ShortDuo` template when direction.json and the character poses exist
(CHARACTERS=off in .env forces the old `Short` template).

    python -m pipeline.stages.render <run_id>

Builds props.json (scene frames, caption word timings, clip speeds) and renders with the
run folder as Remotion's public dir, so the template reads voice.wav and visuals/ directly.
Captions: each scene's words are spread over that scene's speech time, weighted by length
(word-level Whisper alignment comes later in Phase 2).
"""
from __future__ import annotations

import argparse
import re
import json
import subprocess

from pipeline import config
from pipeline.common.runs import Run, open_run

FPS = 30
MAX_CHUNK_WORDS = 4
MAX_CHUNK_CHARS = 22


def _publisher(c: dict) -> str:
    name = c.get("publisher") or re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", c["source_url"])
    return {"rbi.org.in": "RBI", "economictimes.indiatimes.com": "Economic Times", "livemint.com": "Mint",
            "thehindu.com": "The Hindu", "businesstoday.in": "Business Today"}.get(name, name)


def caption_chunks(script: dict, voice: dict) -> list[dict]:
    timing = {t["id"]: t for t in voice["scenes"]}
    chunks = []
    lines = script["scenes"] + [o for o in script.get("outro", []) if o["id"] in timing]
    for s in lines:
        t = timing[s["id"]]
        role = s.get("speaker", "explainer")
        who = (speaker_name(role), role)
        words = s["narration_roman"].replace("||", " ").split()
        if not words:
            continue
        weights = [len(w) + 2 for w in words]
        span = t["speech_end"] - t["start"]
        pos, timed = t["start"], []
        for w, wt in zip(words, weights):
            d = span * wt / sum(weights)
            timed.append({"t": w, "s": round(pos, 3), "e": round(pos + d, 3)})
            pos += d
        cur: list[dict] = []
        for w in timed:
            if cur and (len(cur) >= MAX_CHUNK_WORDS or len(" ".join(x["t"] for x in cur + [w])) > MAX_CHUNK_CHARS
                        or cur[-1]["t"][-1] in ".?!,"):
                chunks.append((who, cur))
                cur = []
            cur.append(w)
        if cur:
            chunks.append((who, cur))
    out = []
    for i, (who, c) in enumerate(chunks):
        end = chunks[i + 1][1][0]["s"] if i + 1 < len(chunks) else c[-1]["e"] + 0.3
        out.append({"s": c[0]["s"], "e": round(min(end, c[-1]["e"] + 0.6), 3), "words": c,
                    "who": who[0], "asker": who[1] == "asker"})
    return out


def speaker_name(speaker: str) -> str:
    """Name shown on the caption, so viewers know who's talking (until the characters are on screen)."""
    from pipeline.stages.outro import ASKER, EXPLAINER
    return ASKER if speaker == "asker" else EXPLAINER


def build_props(run: Run) -> dict:
    script = run.read_json("script.json")
    voice = run.read_json("voice.json")
    visuals = {v["scene"]: v for v in run.read_json("visuals.json")}
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")}
    scenes = []
    timing = {t["id"]: t for t in voice["scenes"]}
    lines = script["scenes"] + [o for o in script.get("outro", []) if o["id"] in timing]
    last_visual = {"kind": "none", "file": ""}
    for s in lines:
        t = timing[s["id"]]
        start, end = round(t["start"] * FPS), round(t["end"] * FPS)
        v = visuals.get(s["id"]) or (last_visual if s["role"] == "outro" else {"kind": "none", "file": ""})
        if s["role"] != "outro":
            last_visual = v
        dur_s = (end - start) / FPS + 0.3
        rate = 1.0
        if v["kind"] == "video" and v.get("duration"):
            rate = max(0.5, min(1.0, v["duration"] / dur_s))  # slow the clip down rather than freeze it
        pubs = list(dict.fromkeys(_publisher(claims[i]) for i in s["claim_ids"] if i in claims))
        scenes.append({
            "id": s["id"], "role": s["role"], "speaker": s.get("speaker", "explainer"), "from": start,
            "dur": max(end - start, 1),
            "onScreen": s["on_screen"], "highlight": s["highlight"], "sources": ", ".join(pubs[:2]),
            "visual": {"kind": v["kind"], "src": v.get("file", ""), "rate": round(rate, 3),
                       "type": s["visual"]["type"], "number": s["visual"].get("number", ""),
                       "numberLabel": s["visual"].get("number_label", "")},
        })
    voice_end = round(voice["duration"] * FPS) + 12
    end_card = None
    if float(config.env("END_CARD_SECONDS", "3")) > 0:
        # The last ending line (the subscribe ask) plays over the end card; without an ending, the card
        # follows the punchline for END_CARD_SECONDS.
        sub = timing.get("O3")
        card_from = round(sub["start"] * FPS) if sub else voice_end
        total = max(voice_end + (18 if sub else 0), card_from + round(float(config.env("END_CARD_SECONDS", "3")) * FPS))
        name = "Simplified By Ravi"  # shown until real handles are set (TODO in curr.md)
        end_card = {"from": card_from,
                    "instagram": config.env("INSTAGRAM_HANDLE") or (name if config.env("INSTAGRAM_URL") else ""),
                    "x": config.env("X_HANDLE") or (name if config.env("X_URL") else ""),
                    "line": "Roz ek naya \"Kyun hua?\""}
        if sub:
            scenes = [sc for sc in scenes if sc["id"] != "O3"]  # the card covers it and its caption (the voice still plays)
    else:
        total = voice_end
    scenes[-1]["dur"] = (end_card["from"] if end_card else total) - scenes[-1]["from"]
    music = pick_music(run, total)
    speech = [[round(t["start"] * FPS), round(t["speech_end"] * FPS)] for t in voice["scenes"]]
    return {"fps": FPS, "durationInFrames": total, "audio": "voice.wav", "tag": "KYUN HUA?",
            "scenes": scenes, "chunks": caption_chunks(script, voice), "endCard": end_card,
            "music": {"src": music["file"], "speech": speech, "gain": music["gain"]} if music else None}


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


# ---------- two-character template (ShortDuo) ----------

CHAR_DIR = config.ROOT / "assets" / "characters"


def use_duo(run: Run) -> bool:
    """The character template is used when direction.json exists and Tinku's poses are ready."""
    manifest = CHAR_DIR / "ready" / "manifest.json"
    return (config.env("CHARACTERS", "on") != "off" and run.file("direction.json").exists()
            and manifest.exists() and bool(json.loads(manifest.read_text()).get("tinku")))


def mouth_flags(wav_path, frames: int) -> str:
    """'1' where the voice is loud enough for an open mouth in that video frame, else '0'.
    Long open runs get a closed frame every third frame, so the mouth flaps instead of hanging open."""
    import wave

    import numpy as np

    with wave.open(str(wav_path), "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    hop = sr / FPS
    rms = np.array([np.sqrt(np.mean(data[int(i * hop):int((i + 1) * hop)] ** 2)) if int(i * hop) < len(data) else 0.0
                    for i in range(frames)])
    speech = rms[rms > 0]
    thr = 0.28 * (np.percentile(speech, 95) if len(speech) else 1.0)
    flags, run_len = [], 0
    for v in rms:
        on = v > thr
        run_len = run_len + 1 if on else 0
        flags.append("1" if on and run_len % 3 != 0 else "0")
    return "".join(flags)


def _cast_files(run: Run, direction: dict) -> dict:
    """Copy the poses this Short uses into the run folder (Remotion reads from there); returns the cast prop."""
    import shutil

    manifest = json.loads((CHAR_DIR / "ready" / "manifest.json").read_text())
    used: dict[str, set] = {"tinku": set(), "pinku": set()}
    for d in direction["scenes"]:
        used[d["speaker"]].add(d["speaker_pose"])
        used[d["listener"]].add(d["listener_pose"])
    for who, pose in direction["end_poses"].items():
        used[who].add(pose)
    cast = {}
    for role, who, name, side in (("asker", "tinku", speaker_name("asker"), "left"),
                                  ("explainer", "pinku", speaker_name("explainer"), "right")):
        poses = {}
        for pose in used[who]:
            entry = manifest.get(who, {}).get(pose)
            if entry:
                files = {k: entry[k] for k in ("src", "open", "blink") if entry.get(k)}
            else:  # no image yet: the stand-in (one picture for every pose, no mouth movement)
                files = {"src": f"standin/{who}.png"}
            for k, rel in files.items():
                src = (CHAR_DIR / "ready" / rel) if not rel.startswith("standin/") else (CHAR_DIR / rel)
                dst = run.path / "chars" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
                    shutil.copy(src, dst)
            poses[pose] = {"src": "chars/" + files["src"], "open": "chars/" + files["open"] if "open" in files else "",
                           "blink": "chars/" + files["blink"] if "blink" in files else ""}
        cast[role] = {"name": name, "side": side, "poses": poses}
    return cast


def _headline_date(published: str) -> str:
    from datetime import datetime, timedelta, timezone
    if not published:
        return ""
    try:
        t = datetime.strptime(published, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) + timedelta(hours=5, minutes=30)
    except ValueError:
        return ""
    return t.strftime("%-d %b %Y")


def build_duo_props(run: Run) -> dict:
    props = build_props(run)
    direction = run.read_json("direction.json")
    voice = run.read_json("voice.json")
    timing = {t["id"]: t for t in voice["scenes"]}
    visuals = {v["scene"]: v for v in run.read_json("visuals.json")} if run.file("visuals.json").exists() else {}
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")}
    script = run.read_json("script.json")
    by_id = {s["id"]: s for s in script["scenes"] + script.get("outro", [])}
    role_of = {"tinku": "asker", "pinku": "explainer"}

    lines, stages = [], []
    last_media = None
    for d in direction["scenes"]:
        t = timing.get(d["id"])
        if not t:
            continue
        s = by_id[d["id"]]
        start, end = round(t["start"] * FPS), round(t["end"] * FPS)
        lines.append({"id": d["id"], "from": start, "speechEnd": round(t["speech_end"] * FPS), "end": end,
                      "speaker": role_of[d["speaker"]], "speakerPose": d["speaker_pose"], "listenerPose": d["listener_pose"]})
        if d["id"] == "O3":
            continue  # plays over the end card
        st = dict(d["stage"])
        v = visuals.get(d["id"])
        if st["kind"] == "media":
            v = v if v and v.get("kind") in ("video", "image") else last_media
            if not v:
                st = {"kind": "text", "text": s.get("on_screen", ""), "highlight": s.get("highlight", "")}
            else:
                last_media = v
                dur_s = (end - start) / FPS + 0.3
                rate = max(0.5, min(1.0, v["duration"] / dur_s)) if v["kind"] == "video" and v.get("duration") else 1.0
                st.update(media={"kind": v["kind"], "src": v["file"], "rate": round(rate, 3)},
                          caption=s.get("on_screen", ""), highlight=s.get("highlight", ""))
        pubs = list(dict.fromkeys(_publisher(claims[i]) for i in s.get("claim_ids", []) if i in claims))
        stages.append({"id": d["id"], "from": start, "dur": max(end - start, 1), "stage": st,
                       "sources": ", ".join(pubs[:2]) if st["kind"] != "headlines" else ""})
    # merge consecutive identical stages (the ending reuses the punchline's), so they don't re-animate
    merged = []
    for st in stages:
        if merged and st["stage"] == merged[-1]["stage"]:
            merged[-1]["dur"] = st["from"] + st["dur"] - merged[-1]["from"]
        else:
            merged.append(st)
    if props["endCard"]:
        merged[-1]["dur"] = props["endCard"]["from"] - merged[-1]["from"]

    props.update(
        stages=merged, lines=lines, cast=_cast_files(run, direction),
        endPoses={role_of[k]: v for k, v in direction["end_poses"].items()},
        # Mouth movement is off (your review, 2026-12-06: "lips too fast"): each line shows one still pose.
        # MOUTH_FLAP=on in .env brings it back.
        mouth=mouth_flags(run.file("voice.wav"), props["durationInFrames"]) if config.env("MOUTH_FLAP", "off") == "on" else "",
        headlines=[{"publisher": h["publisher"], "title": h["title"], "date": _headline_date(h.get("published", ""))}
                   for h in direction["headlines"]],
    )
    return props


def render(run: Run) -> None:
    duo = use_duo(run)
    props = build_duo_props(run) if duo else build_props(run)
    props_path = run.write_json("props.json", props)
    run.set_stage("render", "running")
    out = run.path / "render.mp4"
    if out.exists():
        out.rename(run.path / "render.prev.mp4")
    cmd = ["npx", "remotion", "render", "src/index.ts", "ShortDuo" if duo else "Short", str(out), f"--props={props_path}",
           f"--public-dir={run.path}", "--codec=h264", "--crf=18", "--log=error"]
    proc = subprocess.run(cmd, cwd=config.VIDEO_DIR, capture_output=True, text=True)
    if proc.returncode != 0:
        run.set_stage("render", "failed", error=(proc.stderr or proc.stdout)[-800:])
        raise RuntimeError(f"Remotion render failed:\n{(proc.stderr or proc.stdout)[-1500:]}")
    size_mb = out.stat().st_size / 1e6
    run.set_stage("render", "done", seconds=round(props["durationInFrames"] / FPS, 1), size_mb=round(size_mb, 1))
    print(f"  Rendered {out.relative_to(config.ROOT)} ({props['durationInFrames'] / FPS:.1f}s, {size_mb:.1f} MB)")


# ---------- v2: scene-by-scene Short (StoryShort) ----------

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
    run = open_run(ap.parse_args().run_id)
    if run.file("assets.json").exists():
        render_story(run)
    else:
        render(run)


if __name__ == "__main__":
    main()
