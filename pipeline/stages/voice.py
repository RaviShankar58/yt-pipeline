"""Voice: script.json -> voice.wav + voice.json (scene timings), using Sarvam Bulbul TTS (Indian English/Hindi)
or Gemini TTS (American English), chosen by VOICE_PROVIDER in .env.

    python -m pipeline.stages.voice <run_id>                 # narrate with SARVAM_SPEAKER
    python -m pipeline.stages.voice <run_id> --samples       # hook line in several voices -> Telegram
    python -m pipeline.stages.voice --samples-en             # English (en-IN) explainer + asker candidates -> Telegram

One TTS clip per scene (so scene timings are exact), a pause after each, then joined and
loudness-normalised to -14 LUFS (YouTube's level).

Pauses: Sarvam has no pause tags (no SSML); it pauses at punctuation (comma short, "।"/"." longer).
On top of that, " || " in a line's narration_tts marks a deliberate beat: the line is spoken in parts with
BEAT_S of silence between them. Between lines: PAUSE_S (same speaker), TURN_PAUSE_S (the other one speaks
next), END_PAUSE_S before the closing lines, which are also spoken END_FACTOR slower (the ending lands).
Cost: Sarvam about ₹2 per 1,000 characters (bulbul:v4-flash), about ₹2–3 per Short. Gemini 3.8 Flash TTS: free on
the free API tier (Google may use free-tier content to improve its products); on a paid key about ₹1.5 per Short.

Gemini: the WHOLE script is spoken in one request, as a two-speaker dialogue (the free tier allows only ~10
requests a day per model, and one take sounds more natural), then cut into lines where Whisper hears each line's
first and last words (at the quietest point between them). Each character has a voice (GEMINI_TTS_VOICE / _ASKER)
and "director's notes" (accent, style, pace); the notes must stay in the structured format below or the model
reads them aloud. If a model's daily quota is used up, the next one in GEMINI_TTS_MODELS is tried. Speed is set
after synthesis (VOICE_SPEED, an ffmpeg time-stretch that keeps the pitch); Sarvam uses SARVAM_PACE.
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
LANGUAGE = config.env("SARVAM_LANGUAGE", "hi-IN")  # en-IN for the English channel (PLAN v2)
INR_PER_1000_CHARS = 2.0
PROVIDER = config.env("VOICE_PROVIDER", "sarvam")  # sarvam | gemini
GEMINI_TTS_MODELS = [m.strip() for m in config.env(
    "GEMINI_TTS_MODELS", "gemini-3.8-flash-tts,gemini-3.1-flash-tts-preview,gemini-2.5-flash-preview-tts").split(",")
    if m.strip()]
GEMINI_TTS_MODEL = GEMINI_TTS_MODELS[0]
GEMINI_VOICE = config.env("GEMINI_TTS_VOICE", "Charon")             # the narrator
GEMINI_VOICE_ASKER = config.env("GEMINI_TTS_VOICE_ASKER", "Puck")   # Tinku
GEMINI_STYLE = config.env("GEMINI_TTS_STYLE", "energetic, confident and curious, like telling a friend something "
                                              "surprising")
GEMINI_STYLE_ASKER = config.env("GEMINI_TTS_STYLE_ASKER", "a curious young guy reacting: surprised, casual, "
                                                          "a little cheeky")
GEMINI_PACE = config.env("GEMINI_TTS_PACE", "brisk and snappy, like a fast-paced YouTube Short")
VOICE_SPEED = float(config.env("VOICE_SPEED", "1.12"))  # Gemini only (time-stretch after synthesis)
MIN_MATCH = 0.85  # share of script words Whisper must hear in the Gemini take, or it is made again (once)
GEMINI_INR_PER_1M_AUDIO_TOKENS = 9.0 * 88  # paid price ($9 / 1M audio tokens, 25 tokens a second); free tier: ₹0

SAMPLE_RATE = 48000
PAUSE_S = 0.20       # breath between two lines of the same character
TURN_PAUSE_S = 0.30  # the other character speaks next
LONG_PAUSE_S = 0.45  # before the punchline and before the ending exchange
BEAT_S = 0.35        # " || " inside a line
# The ending lands, it isn't rushed (owner, 2026-12-13: Kaliningrad felt too fast at the end): the closing lines
# (role "close", else the last line) are spoken a little slower, with a longer pause before them.
END_FACTOR = float(config.env("VOICE_END_FACTOR", "0.9"))  # 0.9 = 10% slower than the rest of the video
END_PAUSE_S = 0.6    # before the closing lines

SAMPLE_SPEAKERS = ["anand_hi_news", "ashok_hi_news", "anand_hi_documentary", "mahesh_hi_documentary",
                   "shubh_hi_stories_mixed", "aditya_hi_conversational", "simran_hi_news", "shreya_hi_news",
                   "ritu_hi_reels"]


def tts(text: str, speaker: str = SPEAKER, *, pace: float = PACE, language: str = "", retries: int = 3) -> bytes:
    key = config.env("SARVAM_API_KEY")
    if not key:
        raise SystemExit("SARVAM_API_KEY is empty in .env (dashboard.sarvam.ai → API keys).")
    body = {"text": text, "language_code": language or LANGUAGE, "model": MODEL, "speaker": speaker, "pace": pace,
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


_gemini_tokens = 0  # audio tokens used in this process (for the cost line)


def gemini_tts(text: str, voice: str, style: str) -> bytes:
    """One line alone with Gemini TTS (for samples) -> wav bytes (24 kHz mono)."""
    prompt = (f"# AUDIO PROFILE: the narrator of a popular American YouTube explainer channel\n### DIRECTOR'S NOTES\n"
              f"Style: {style}.\nAccent: General American.\nPace: {GEMINI_PACE}.\n#### TRANSCRIPT\n{text}")
    return _gemini_request(prompt, {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}})[0]


def _gemini_request(prompt: str, speech_config: dict, retries: int = 3) -> tuple[bytes, str]:
    """POST to the first model with quota left -> (wav bytes, model used)."""
    global _gemini_tokens
    key = config.env("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY is empty in .env (aistudio.google.com → API keys).")
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": speech_config}}
    last = ""
    for model in GEMINI_TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(retries):
            r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=300)
            if r.status_code == 429 and "PerDay" in r.text:
                last = f"{model}: daily quota used up"
                break  # next model
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** attempt * 5)
                continue
            if not r.ok:
                last = f"{model} {r.status_code}: {r.text[:200]}"
                break
            j = r.json()
            try:
                data = base64.b64decode(j["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            except (KeyError, IndexError):
                last = f"{model}: no audio returned"
                continue
            _gemini_tokens += j.get("usageMetadata", {}).get("candidatesTokenCount", 0)
            if data[:4] != b"RIFF":  # raw 16-bit PCM: wrap it as a wav
                import io
                buf = io.BytesIO()
                with wave.open(buf, "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(data)
                data = buf.getvalue()
            return data, model
    raise RuntimeError(f"Gemini TTS failed on every model ({last})")


def _gemini_prompt(lines: list[dict], names: dict[str, str]) -> tuple[str, dict]:
    """The whole script as one dialogue with director's notes -> (prompt, speechConfig)."""
    who = [s.get("speaker", "explainer") for s in lines]
    both = len(set(who)) > 1
    exp, ask = names["explainer"], names["asker"]
    notes = f"{exp}: {GEMINI_STYLE}. General American accent."
    profile = "the narrator of a popular American YouTube explainer channel"
    if both:
        notes += f"\n{ask}: {GEMINI_STYLE_ASKER}. General American accent."
        profile = f"a popular American YouTube explainer channel. {exp} is the narrator; {ask} is his curious friend"
    text = "\n".join((f"{names[w]}: " if both else "") + s["narration_tts"].replace("||", "...").strip()
                     for s, w in zip(lines, who))
    prompt = (f"# AUDIO PROFILE: {profile}\n### DIRECTOR'S NOTES\n{notes}\nPace: {GEMINI_PACE}; "
              f"short pauses between lines.\n#### TRANSCRIPT\n{text}")
    if both:
        cfg = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": exp, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}},
            {"speaker": ask, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE_ASKER}}}]}}
    else:
        cfg = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}
    return prompt, cfg


def _split_take(take, lines: list[dict], vdir) -> float:
    """Cut the one-take recording into {id}.raw.wav per line. Returns the share of script words Whisper heard."""
    import difflib

    import numpy as np

    from pipeline.stages import captions as cap

    with wave.open(str(take)) as w:
        rate = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    total = len(pcm) / rate
    toks, owner = [], []
    for i, s in enumerate(lines):
        for t in s.get("narration_roman", s["narration_tts"]).replace("||", " ").split():
            toks.append(t); owner.append(i)
    heard = cap._transcribe(str(take), " ".join(toks))
    a, b = [cap._norm(t) for t in toks], [cap._norm(h["text"]) for h in heard]
    matched = sum(blk.size for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    times = cap.align_line(toks, heard, 0.0, total)
    first = {i: min(k for k, o in enumerate(owner) if o == i) for i in range(len(lines))}
    last = {i: max(k for k, o in enumerate(owner) if o == i) for i in range(len(lines))}
    frame = int(rate * 0.01)
    cuts = [0.0]
    for i in range(len(lines) - 1):
        lo, hi = sorted((times[last[i]][1], times[first[i + 1]][0]))
        lo, hi = max(lo - 0.08, cuts[-1] + 0.05), min(hi + 0.08, total)
        s0, s1 = int(lo * rate), max(int(hi * rate), int(lo * rate) + frame)
        seg = pcm[s0:s1]
        if len(seg) >= frame * 2:  # the quietest 10 ms in the gap
            n = len(seg) // frame
            energy = (seg[:n * frame].reshape(n, frame) ** 2).mean(axis=1)
            cut = (s0 + int(energy.argmin()) * frame + frame // 2) / rate
        else:
            cut = (lo + hi) / 2
        cuts.append(cut)
    cuts.append(total)
    for i, s in enumerate(lines):
        _ffmpeg("-i", str(take), "-ss", f"{cuts[i]:.3f}", "-to", f"{cuts[i + 1]:.3f}", str(vdir / f"{s['id']}.raw.wav"))
    return matched / max(len(toks), 1)


def _gemini_lines(lines: list[dict], vdir) -> tuple[bool, str]:
    """Make (or reuse) the one-take recording and the per-line raw clips. Returns (reused, model)."""
    from pipeline.stages.outro import ASKER, EXPLAINER

    names = {"explainer": EXPLAINER or "Pinku", "asker": ASKER or "Tinku"}
    prompt, cfg = _gemini_prompt(lines, names)
    meta = {"provider": "gemini", "prompt": prompt, "config": cfg}
    take, meta_path = vdir / "take.raw.wav", vdir / "take.raw.json"
    if take.exists() and meta_path.exists() and json.loads(meta_path.read_text()).get("key") == meta \
            and all((vdir / f"{s['id']}.raw.wav").exists() for s in lines):
        return True, json.loads(meta_path.read_text()).get("model", "")
    for attempt in range(2):
        data, model = _gemini_request(prompt, cfg)
        take.write_bytes(data)
        share = _split_take(take, lines, vdir)
        print(f"      Gemini take ({model}): Whisper heard {share:.0%} of the script's words")
        if share >= MIN_MATCH:
            break
        if attempt == 0:
            print("      ! Too many words missing or changed: making the take again (once)")
    else:
        print(f"      ! Still only {share:.0%} of the words: check the voice before approving")
    meta_path.write_text(json.dumps({"key": meta, "model": model, "heard": round(share, 3)}, ensure_ascii=False))
    return False, model


def synth(text: str, voice_id: str) -> bytes:
    """One piece of speech with the configured provider."""
    if PROVIDER == "gemini":
        return gemini_tts(text, voice_id, GEMINI_STYLE_ASKER if voice_id == GEMINI_VOICE_ASKER else GEMINI_STYLE)
    return tts(text, voice_id)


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
        out.write_bytes(synth(text.replace("||", " "), voice_id))
        return len(text)
    tmp = []
    for k, part in enumerate(parts):
        piece = out.with_name(f"{out.stem}.part{k}.wav")
        piece.write_bytes(synth(part, voice_id))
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


def voice(run: Run, speaker: str | None = None, extra_speed: float = 1.0) -> dict:
    """Narrate every scene, then the ending exchange (script["outro"]). Each line uses its character's
    voice: "asker" -> SARVAM_SPEAKER_ASKER (Tinku), anything else -> SARVAM_SPEAKER (Pinku)."""
    from pipeline.stages import voices

    preset = voices.choose(run)  # the run's voice set (rotation), chosen before the script
    voices.apply_to_voice(preset)
    speaker = speaker or SPEAKER
    script = run.read_json("script.json")
    lines = script["scenes"] + script.get("outro", [])
    if PROVIDER == "gemini":
        speaker = GEMINI_VOICE
        voices = {"asker": GEMINI_VOICE_ASKER, "explainer": GEMINI_VOICE}
        asker_voice, model, pace = GEMINI_VOICE_ASKER, GEMINI_TTS_MODEL, VOICE_SPEED
    else:
        voices = {"asker": SPEAKER_ASKER, "explainer": speaker}
        asker_voice, model, pace = SPEAKER_ASKER, MODEL, PACE
    tokens0 = _gemini_tokens
    vdir_ = run.path / "voice"
    vdir_.mkdir(exist_ok=True)
    if PROVIDER == "gemini":
        print(f"  Voice (Gemini, one take): narrator {GEMINI_VOICE}, asker {GEMINI_VOICE_ASKER}, speed {VOICE_SPEED}")
        take_reused, model = _gemini_lines(lines, vdir_)
    vdir = run.path / "voice"
    vdir.mkdir(exist_ok=True)
    run.set_stage("voice", "running", provider=PROVIDER, speaker=speaker, speaker_asker=asker_voice)
    chars, parts, timings, t, reused = 0, [], [], 0.0, 0
    ending = {s["id"] for s in lines if s.get("role") == "close"} or {lines[-1]["id"]}
    for i, s in enumerate(lines):
        who = s.get("speaker", "explainer")
        nxt_line = lines[i + 1] if i + 1 < len(lines) else None
        nxt = nxt_line.get("speaker", "explainer") if nxt_line else who
        pause = TURN_PAUSE_S if nxt != who else PAUSE_S
        if nxt_line and nxt_line["id"] in ending and s["id"] not in ending:
            pause = END_PAUSE_S
        elif nxt_line and nxt_line["id"] == "O1":
            pause = LONG_PAUSE_S
        raw = vdir / f"{s['id']}.raw.wav"
        meta_path = vdir / f"{s['id']}.raw.json"
        meta = {"text": s["narration_tts"], "voice": voices.get(who, speaker), "model": MODEL, "pace": PACE}
        if LANGUAGE != "hi-IN":
            meta["language"] = LANGUAGE  # (old Hindi runs keep their cache key)
        if PROVIDER == "gemini":
            reused += take_reused  # the clip was cut from the one-take recording above
        elif raw.exists() and meta_path.exists() and json.loads(meta_path.read_text()) == meta:
            reused += 1  # same text and voice as last time: no new TTS call, no cost
        else:
            chars += _speak(s["narration_tts"], voices.get(who, speaker), raw)
            meta_path.write_text(json.dumps(meta, ensure_ascii=False))
        clean = vdir / f"{s['id']}.wav"
        # mono 48 kHz, trim leading/trailing silence, level each clip (two voices sound equally loud), add the pause
        speed = ((VOICE_SPEED if PROVIDER == "gemini" else 1.0) * extra_speed
                 * (END_FACTOR if s["id"] in ending else 1.0))
        tempo = f"atempo={speed:.3f}," if abs(speed - 1) > 0.001 else ""
        _ffmpeg("-i", str(raw), "-af", tempo +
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
    if PROVIDER == "gemini":  # free tier: ₹0; this is what a paid key would cost
        cost = (_gemini_tokens - tokens0) / 1e6 * GEMINI_INR_PER_1M_AUDIO_TOKENS
    else:
        cost = chars / 1000 * INR_PER_1000_CHARS
    info = {"preset": preset["name"] if preset else None, "provider": PROVIDER, "speaker": speaker, "speaker_asker": asker_voice, "model": model, "pace": pace,
            "chars": chars,
            "cost_inr": round(cost, 2),
            "duration": round(t, 3), "scenes": timings}
    run.write_json("voice.json", info)
    run.set_stage("voice", "done", speaker=speaker, seconds=round(t, 1), chars=chars, cost_inr=round(cost, 2))
    print(f"  Voice: {t:.1f}s, {chars} new characters, ≈₹{cost:.2f}" + (f", {reused} lines reused" if reused else "")
          + (" (₹0 on the free tier)" if PROVIDER == "gemini" else "")
          + f" ({PROVIDER}: narrator {speaker}, Tinku {asker_voice})")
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


# English (en-IN) candidates for the v2 channel (PLAN §3: Indian-English, clear and neutral, no British accent).
# Explainer = Pinku, also the narrator of map videos (the channel's main voice). Asker = Tinku.
EN_EXPLAINERS = ["shubh_en_narration", "sarang_en_narration", "girish_en_documentary", "varun_en_suspense",
                 "kalpit_en_edtech", "rustom_en_suspense"]
EN_ASKERS = ["dev_en_conversational", "deven_en_conversation", "ojas_en_social", "sunny_en_social",
             "nachiket_en_ads", "ashwin_en_sports"]
EN_EXPLAINER_TEXT = ("Imagine a narrow strip of sea that the whole world depends on. Every single day, giant oil "
                     "tankers squeeze through it, one after another. Now imagine it suddenly closes. What happens to "
                     "the price of petrol in your city?")
EN_ASKER_TEXT = "Wait, wait. So if that one little strip of sea closes, my petrol bill goes up? How is that even connected?"


def samples_en(pace: float = 1.12) -> None:
    """Send English explainer and asker candidates to Telegram (same lines for each voice, so they compare fairly)."""
    from pipeline.review import telegram

    sdir = config.ROOT / "assets" / "voice_samples" / "en"
    sdir.mkdir(parents=True, exist_ok=True)
    telegram.send_text(
        "🎙️ English voice samples (Indian-English, pace " + f"{pace:.2f}" + ").\n\n"
        "Please pick 2 voices:\n"
        "• E1–E6: the EXPLAINER. Pinku's voice, and the narrator of map videos, so it's the channel's main voice.\n"
        "• A1–A6: the ASKER. Tinku's voice: short, curious questions.\n\n"
        "Every voice reads the same lines. Reply in the Claude chat, e.g. \"E2 + A4\".")
    chars = 0
    for label, group, text in (("E", EN_EXPLAINERS, EN_EXPLAINER_TEXT), ("A", EN_ASKERS, EN_ASKER_TEXT)):
        for k, sp in enumerate(group, 1):
            wav, mp3 = sdir / f"{label}{k}_{sp}.wav", sdir / f"{label}{k}_{sp}.mp3"
            if not mp3.exists():
                wav.write_bytes(tts(text, sp, pace=pace, language="en-IN"))
                _ffmpeg("-i", str(wav), "-b:a", "128k", str(mp3))
                wav.unlink()
                chars += len(text)
            telegram.send_audio(mp3, title=f"{label}{k} · {sp}")
            print(f"  sent {label}{k} {sp}")
    print(f"  {chars} characters, ≈₹{chars / 1000 * INR_PER_1000_CHARS:.2f}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id", nargs="?")
    ap.add_argument("--speaker", default=SPEAKER)
    ap.add_argument("--samples", action="store_true")
    ap.add_argument("--samples-en", action="store_true")
    ap.add_argument("--pace", type=float, default=1.12)
    args = ap.parse_args()
    if args.samples_en:
        samples_en(args.pace)
        return
    if not args.run_id:
        ap.error("run_id is required")
    run = open_run(args.run_id)
    if args.samples:
        samples(run)
    else:
        voice(run, args.speaker)


if __name__ == "__main__":
    main()
