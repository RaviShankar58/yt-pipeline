"""Captions: exact word timings for the caption text, from the real voice (Whisper, on this Mac).

    python -m pipeline.stages.captions <run_id>

The voice reads `narration_tts` (numbers as words) but the captions show `narration_roman` (digits), so
Whisper's words are used as time anchors: caption words that match a heard word take its exact time;
the rest (e.g. "$10 billion" heard as "ten billion dollars") are spread between their neighbours by length.
Each line stays inside its own time window from voice.json. If Whisper fails, every line's words are
spread over the line by length (the v1 behaviour), and captions.json says so.

-> captions.json: {"source": "whisper" | "estimate", "words": [{"text", "start", "end", "line"}]}
"""
from __future__ import annotations

import argparse
import difflib
import re

from pipeline import config
from pipeline.common.runs import Run, open_run

MODEL = config.env("WHISPER_MODEL", "mlx-community/whisper-large-v3-turbo")


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _transcribe(path: str, prompt: str) -> list[dict]:
    import mlx_whisper

    r = mlx_whisper.transcribe(path, path_or_hf_repo=MODEL, word_timestamps=True, language="en",
                               initial_prompt=prompt[:800], condition_on_previous_text=False)
    return [{"text": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
            for seg in r.get("segments", []) for w in seg.get("words", []) if w["word"].strip()]


def _spread(words: list[str], start: float, end: float) -> list[tuple[float, float]]:
    """Spread words over [start, end] by length (longer words take longer)."""
    weights = [max(len(w), 2) for w in words]
    total, t, out = sum(weights) or 1, start, []
    for w in weights:
        d = (end - start) * w / total
        out.append((t, t + d))
        t += d
    return out


def align_line(caption: list[str], heard: list[dict], start: float, end: float) -> list[tuple[float, float]]:
    """Times for each caption word: exact where a heard word matches, interpolated in between."""
    if not heard:
        return _spread(caption, start, end)
    a, b = [_norm(w) for w in caption], [_norm(h["text"]) for h in heard]
    times: list[tuple[float, float] | None] = [None] * len(caption)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            h = heard[blk.b + k]
            times[blk.a + k] = (h["start"], h["end"])
    # fill gaps between anchors
    i = 0
    while i < len(caption):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(caption) and times[j] is None:
            j += 1
        left = times[i - 1][1] if i > 0 else start
        right = times[j][0] if j < len(caption) else max(end, left + 0.2)
        if right - left < 0.08 * (j - i):  # no room between anchors: share the neighbours' time
            right = left + 0.18 * (j - i)
        for k, span in enumerate(_spread(caption[i:j], left, right)):
            times[i + k] = span
        i = j
    # keep order and minimum length
    out, last = [], start
    for s, e in times:  # type: ignore[misc]
        s = max(s, last)
        e = max(e, s + 0.06)
        out.append((round(s, 3), round(e, 3)))
        last = s
    return out


def captions(run: Run) -> dict:
    script, voice = run.read_json("script.json"), run.read_json("voice.json")
    lines = {s["id"]: s for s in script["scenes"] + script.get("outro", [])}
    run.set_stage("captions", "running")
    heard, source = [], "whisper"
    try:
        prompt = " ".join(lines[t["id"]]["narration_roman"] for t in voice["scenes"] if t["id"] in lines)
        heard = _transcribe(str(run.path / "voice.wav"), prompt)
    except Exception as e:  # noqa: BLE001 — captions still work from the estimate
        print(f"  ! Whisper failed ({str(e)[:150]}): spreading words by length instead")
        source = "estimate"
    words, matched, total = [], 0, 0
    for t in voice["scenes"]:
        line = lines.get(t["id"])
        if not line:
            continue
        cap = line["narration_roman"].split()
        start, end = t["start"], t.get("speech_end", t["end"])
        mine = [h for h in heard if start - 0.15 <= (h["start"] + h["end"]) / 2 <= end + 0.15]
        spans = align_line(cap, mine, start, end)
        hn = {_norm(h["text"]) for h in mine}
        matched += sum(_norm(w) in hn for w in cap)
        total += len(cap)
        words += [{"text": w, "start": s, "end": e, "line": t["id"]} for w, (s, e) in zip(cap, spans)]
    info = {"source": source, "model": MODEL if source == "whisper" else "", "matched": matched, "words_total": total,
            "words": words}
    run.write_json("captions.json", info)
    run.set_stage("captions", "done", source=source, matched=f"{matched}/{total}")
    print(f"  Captions: {total} words, {matched} matched to the heard voice ({source})")
    return info


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    captions(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
