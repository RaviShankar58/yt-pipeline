"""Voice: script.json -> voice.wav + voice.json (scene timings), using Sarvam Bulbul TTS.

    python -m pipeline.stages.voice <run_id>                 # narrate with SARVAM_SPEAKER
    python -m pipeline.stages.voice <run_id> --samples       # hook line in several voices -> Telegram

One TTS clip per scene (so scene timings are exact), a pause after each, then joined and
loudness-normalised to -14 LUFS (YouTube's level).

Pauses: Sarvam has no pause tags (no SSML); it pauses at punctuation (comma short, "।"/"." longer).
On top of that, " || " in a line's narration_tts marks a deliberate beat: the line is spoken in parts with
BEAT_S of silence between them. Between lines: PAUSE_S (same speaker), TURN_PAUSE_S (the other one speaks
next), LONG_PAUSE_S before the punchline and before the "samjha?" exchange.
Cost: about ₹2 per 1,000 characters (bulbul:v4-flash); about ₹1–1.5 per Short.
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import time
import wave

import requests

from pipeline import config
from pipeline.common.runs import Run, open_run

SARVAM_URL = "https://api.sarvam.ai/text-to-speech"
MODEL = config.env("SARVAM_MODEL", "bulbul:v4-flash")
SPEAKER = config.env("SARVAM_SPEAKER", "anand_hi_news")                        # Pinku, the explainer
SPEAKER_ASKER = config.env("SARVAM_SPEAKER_ASKER", "aditya_hi_conversational")  # Tinku, the asker
PACE = float(config.env("SARVAM_PACE", "1.05"))
INR_PER_1000_CHARS = 2.0
SAMPLE_RATE = 48000
PAUSE_S = 0.30       # breath between two lines of the same character
TURN_PAUSE_S = 0.45  # the other character speaks next
LONG_PAUSE_S = 0.65  # before the punchline and before the ending exchange
BEAT_S = 0.50        # " || " inside a line

SAMPLE_SPEAKERS = ["anand_hi_news", "ashok_hi_news", "anand_hi_documentary", "mahesh_hi_documentary",
                   "shubh_hi_stories_mixed", "aditya_hi_conversational", "simran_hi_news", "shreya_hi_news",
                   "ritu_hi_reels"]


def tts(text: str, speaker: str = SPEAKER, *, pace: float = PACE, retries: int = 3) -> bytes:
    key = config.env("SARVAM_API_KEY")
    if not key:
        raise SystemExit("SARVAM_API_KEY is empty in .env (dashboard.sarvam.ai → API keys).")
    body = {"text": text, "language_code": "hi-IN", "model": MODEL, "speaker": speaker, "pace": pace,
            "speech_sample_rate": SAMPLE_RATE, "output_audio_codec": "wav", "enable_preprocessing": True}
    for attempt in range(retries):
        r = requests.post(SARVAM_URL, json=body, headers={"api-subscription-key": key}, timeout=120)
        if r.status_code in (429, 500, 502, 503) and attempt < retries - 1:
            time.sleep(2 ** attempt * 2)
            continue
        if r.status_code == 402:
            raise SystemExit("Sarvam credits are used up: top up at dashboard.sarvam.ai.")
        if not r.ok:
            raise RuntimeError(f"Sarvam TTS {r.status_code}: {r.text[:300]}")
        return base64.b64decode("".join(r.json()["audios"]))
    raise RuntimeError("Sarvam TTS: retries exhausted")


def _ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _duration(path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def _speak(text: str, voice_id: str, out) -> int:
    """TTS one line into `out` (wav). Parts split by " || " are spoken separately with BEAT_S between them.
    Returns the characters billed."""
    parts = [p.strip() for p in text.split("||") if p.strip()]
    if len(parts) <= 1:
        out.write_bytes(tts(text.replace("||", " "), voice_id))
        return len(text)
    tmp = []
    for k, part in enumerate(parts):
        piece = out.with_name(f"{out.stem}.part{k}.wav")
        piece.write_bytes(tts(part, voice_id))
        trimmed = out.with_name(f"{out.stem}.part{k}.trim.wav")
        pad = f",apad=pad_dur={BEAT_S}" if k < len(parts) - 1 else ""
        _ffmpeg("-i", str(piece), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,"
                "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" + pad,
                "-ar", str(SAMPLE_RATE), "-ac", "1", str(trimmed))
        tmp.append(trimmed)
    lst = out.with_name(f"{out.stem}.parts.txt")
    lst.write_text("".join(f"file '{t.name}'\n" for t in tmp))
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out))
    return sum(len(p) for p in parts)


def voice(run: Run, speaker: str = SPEAKER) -> dict:
    """Narrate every scene, then the ending exchange (script["outro"]). Each line uses its character's
    voice: "asker" -> SARVAM_SPEAKER_ASKER (Tinku), anything else -> SARVAM_SPEAKER (Pinku)."""
    script = run.read_json("script.json")
    lines = script["scenes"] + script.get("outro", [])
    voices = {"asker": SPEAKER_ASKER, "explainer": speaker}
    vdir = run.path / "voice"
    vdir.mkdir(exist_ok=True)
    run.set_stage("voice", "running", speaker=speaker, speaker_asker=SPEAKER_ASKER)
    chars, parts, timings, t, reused = 0, [], [], 0.0, 0
    for i, s in enumerate(lines):
        who = s.get("speaker", "explainer")
        nxt_line = lines[i + 1] if i + 1 < len(lines) else None
        nxt = nxt_line.get("speaker", "explainer") if nxt_line else who
        pause = TURN_PAUSE_S if nxt != who else PAUSE_S
        if nxt_line and (nxt_line.get("role") == "close" or nxt_line["id"] == "O1"):
            pause = LONG_PAUSE_S
        raw = vdir / f"{s['id']}.raw.wav"
        meta_path = vdir / f"{s['id']}.raw.json"
        meta = {"text": s["narration_tts"], "voice": voices.get(who, speaker), "model": MODEL, "pace": PACE}
        if raw.exists() and meta_path.exists() and json.loads(meta_path.read_text()) == meta:
            reused += 1  # same text and voice as last time: no new TTS call, no cost
        else:
            chars += _speak(s["narration_tts"], voices.get(who, speaker), raw)
            meta_path.write_text(json.dumps(meta, ensure_ascii=False))
        clean = vdir / f"{s['id']}.wav"
        # mono 48 kHz, trim leading/trailing silence, level each clip (two voices sound equally loud), add the pause
        _ffmpeg("-i", str(raw), "-af",
                "silenceremove=start_periods=1:start_threshold=-50dB,"
                "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={pause}", "-ar", str(SAMPLE_RATE), "-ac", "1", str(clean))
        d = _duration(clean)
        timings.append({"id": s["id"], "speaker": who, "start": round(t, 3), "end": round(t + d, 3),
                        "speech_end": round(t + d - pause, 3)})
        parts.append(clean)
        t += d
    concat = vdir / "concat.txt"
    concat.write_text("".join(f"file '{p.name}'\n" for p in parts))
    joined = vdir / "joined.wav"
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(joined))
    _ffmpeg("-i", str(joined), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SAMPLE_RATE),
            str(run.path / "voice.wav"))
    cost = chars / 1000 * INR_PER_1000_CHARS
    info = {"speaker": speaker, "speaker_asker": SPEAKER_ASKER, "model": MODEL, "pace": PACE, "chars": chars,
            "cost_inr": round(cost, 2),
            "duration": round(t, 3), "scenes": timings}
    run.write_json("voice.json", info)
    run.set_stage("voice", "done", speaker=speaker, seconds=round(t, 1), chars=chars, cost_inr=round(cost, 2))
    print(f"  Voice: {t:.1f}s, {chars} new characters, ≈₹{cost:.2f}" + (f", {reused} lines reused" if reused else "")
          + f" (Pinku: {speaker}, Tinku: {SPEAKER_ASKER})")
    return info


def samples(run: Run) -> None:
    """Narrate the hook in several voices and send them to Telegram to choose from."""
    from pipeline.review import telegram

    hook = run.read_json("script.json")["scenes"][0]["narration_tts"].replace("||", " ")
    sdir = run.path / "voice_samples"
    sdir.mkdir(exist_ok=True)
    telegram.send_text(f"🎙️ Voice samples for: {hook}\nReply in the Claude chat with the one you like.")
    for sp in SAMPLE_SPEAKERS:
        wav, mp3 = sdir / f"{sp}.wav", sdir / f"{sp}.mp3"
        wav.write_bytes(tts(hook, sp))
        _ffmpeg("-i", str(wav), "-b:a", "128k", str(mp3))
        telegram.send_audio(mp3, title=sp)
        print(f"  sent {sp}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--speaker", default=SPEAKER)
    ap.add_argument("--samples", action="store_true")
    args = ap.parse_args()
    run = open_run(args.run_id)
    if args.samples:
        samples(run)
    else:
        voice(run, args.speaker)


if __name__ == "__main__":
    main()
