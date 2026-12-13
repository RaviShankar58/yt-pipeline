"""Voice rotation (owner's choice, 2026-12-13): four voice sets, and each video uses one of them, so the channel
doesn't always sound the same.

The set is chosen once per run, BEFORE the script, because each set speaks at its own rate and that decides how
many words fit in the default 65–75 s (up to 90 s when the story needs it). It is saved in the run as voice_preset.json, so fix rounds and re-voicing keep it.

How it's chosen: the topic's first-choice set (FAMILY_PREFS; India stories prefer IN), unless the previous video
used it; then the topic's second choice; if both are out, the set used least recently.

    VOICE_ROTATION=US-1,US-2,US-3,IN   the sets in rotation (empty = the old single voice from .env)
    VOICE_PRESET=US-2                  force one set for every video (empty = rotate)

    python -m pipeline.stages.voices <run_id>    # which set this run would get, and why
"""
from __future__ import annotations

import argparse
import json

from pipeline import config
from pipeline.common.runs import RUNS_DIR, Run, open_run

# cps = characters of narration_tts per second of speech, measured on the Kaliningrad test (2026-12-13)
PRESETS: dict[str, dict] = {
    "US-1": {"label": "American, clear and confident explainer", "provider": "gemini",
             "voice": "Charon", "asker": "Puck",
             "style": "energetic, confident and curious, like telling a friend something surprising",
             "cps": {"explainer": 18.0, "asker": 17.0}},  # re-measured on the full Nvidia Short (was 19.8 / 19.7: 79 s estimated, 83.7 s real)
    "US-2": {"label": "American, high-energy", "provider": "gemini",
             "voice": "Fenrir", "asker": "Achird",
             "style": "high-energy and punchy, genuinely excited by every surprising fact",
             "cps": {"explainer": 19.9, "asker": 18.7}},
    "US-3": {"label": "American, deep documentary storyteller", "provider": "gemini",
             "voice": "Algenib", "asker": "Zubenelgenubi",
             "style": "a gripping documentary storyteller: deep, dramatic and serious, building suspense",
             "cps": {"explainer": 17.2, "asker": 18.7}},
    "IN": {"label": "Indian English (Sarvam)", "provider": "sarvam",
           "voice": "shubh_en_narration", "asker": "dev_en_conversational", "pace": 1.18,
           "cps": {"explainer": 15.8, "asker": 17.1}},
}
FAMILY_PREFS = {
    "geopolitics": ["US-3", "US-1"],
    "history": ["US-3", "US-1"],
    "business": ["US-1", "IN"],
    "natural": ["US-2", "US-3"],
    "viral": ["US-2", "IN"],
}
INDIA_WORDS = ("india", "mumbai", "delhi", "bengaluru", "bangalore", "chennai", "kolkata", "hyderabad", "gujarat",
               "kerala", "punjab", "kashmir", "rupee", "rbi", "upi", "isro", "sebi")

ROTATION = [p.strip() for p in config.env("VOICE_ROTATION", "").split(",") if p.strip() in PRESETS]
FORCED = config.env("VOICE_PRESET", "")
CHARS_PER_WORD = 6.4  # narration_tts characters per caption word (numbers are spelled out)


def recent(exclude: Run | None = None) -> list[str]:
    """Sets used by other runs, newest first (test copies, named "<run>__<tag>", don't count)."""
    rows = []
    for p in RUNS_DIR.glob("*/voice_preset.json"):
        if "__" in p.parent.name or (exclude and p.parent == exclude.path):
            continue
        try:
            rows.append((p.stat().st_mtime, json.loads(p.read_text())["preset"]))
        except (OSError, KeyError, json.JSONDecodeError):
            continue
    return [name for _, name in sorted(rows, reverse=True)]


def _is_india(topic: dict) -> bool:
    text = " ".join([topic.get("title", "")] + list(topic.get("places", []) or [])).lower()
    return any(w in text for w in INDIA_WORDS)


def pick(topic: dict, history: list[str]) -> tuple[str, str]:
    """(set name, reason) for a topic, given the sets used before (newest first)."""
    if FORCED in PRESETS:
        return FORCED, "VOICE_PRESET in .env"
    family = topic.get("family", "")
    prefs = (["IN"] if _is_india(topic) else []) + FAMILY_PREFS.get(family, [])
    prefs = [p for k, p in enumerate(prefs) if p in ROTATION and p not in prefs[:k]]
    last = history[0] if history else None
    for p in prefs:
        if p != last:
            why = f"first choice for {family or 'this topic'}" if p == prefs[0] else \
                f"{prefs[0]} was used by the previous video"
            return p, why + (" (an India story)" if p == "IN" and _is_india(topic) else "")
    others = [p for p in ROTATION if p != last] or ROTATION
    lru = max(others, key=lambda p: history.index(p) if p in history else len(history) + 1)
    return lru, "used least recently"


def choose(run: Run) -> dict | None:
    """The run's voice set (chosen and saved on first use). None = rotation off: use the .env voice."""
    if run.file("voice_preset.json").exists():
        saved = run.read_json("voice_preset.json")
        if saved.get("preset") in PRESETS:
            return {"name": saved["preset"], **PRESETS[saved["preset"]]}
    if not ROTATION and FORCED not in PRESETS:
        return None
    topic = run.read_json("topic.json") if run.file("topic.json").exists() else {}
    name, why = pick(topic, recent(exclude=run))
    run.write_json("voice_preset.json", {"preset": name, "reason": why})
    print(f"  Voice set: {name} ({PRESETS[name]['label']}): {why}")
    return {"name": name, **PRESETS[name]}


TARGET_S = (65, 75)  # the default length of a Short (owner, 2026-12-13)
MAX_S = 80           # longest script by the estimate (owner: 90 s is the hard limit, 10 s safety buffer)


def words_for(cps: float, seconds: float) -> int:
    """Caption words that fill `seconds` at this speaking rate (about 5 s of the video are pauses)."""
    return int(round(cps * (seconds - 5) / CHARS_PER_WORD / 10) * 10)


def words_range(cps: float) -> tuple[int, int]:
    """Caption words for the default length, 65–75 s, at this speaking rate."""
    return words_for(cps, TARGET_S[0]), words_for(cps, TARGET_S[1])


def apply_to_voice(preset: dict | None) -> None:
    """Point the voice stage at this set."""
    if not preset:
        return
    from pipeline.stages import voice as v

    v.PROVIDER = preset["provider"]
    if preset["provider"] == "gemini":
        v.GEMINI_VOICE, v.GEMINI_VOICE_ASKER, v.GEMINI_STYLE = preset["voice"], preset["asker"], preset["style"]
    else:
        v.SPEAKER, v.SPEAKER_ASKER, v.PACE = preset["voice"], preset["asker"], preset.get("pace", v.PACE)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    run = open_run(ap.parse_args().run_id)
    if run.file("voice_preset.json").exists():
        print(json.dumps(run.read_json("voice_preset.json")))
        return
    topic = run.read_json("topic.json")
    name, why = pick(topic, recent(exclude=run))
    print(f"{name} ({PRESETS[name]['label']}): {why}; words {words_range(PRESETS[name]['cps']['explainer'])}")


if __name__ == "__main__":
    main()
