"""Ending exchange after the punchline (assets/outro/lines.json):

    Pinku: "Samjha?"                      (one of 35, random)
    Tinku: "Haan bhai, ekdum clear!"      (one of 35, random)
    Pinku or Tinku: "Tabhi toh kehta hoon, subscribe aur follow kar lo!"   (one of 35, over the end card)

Lines used in the last 20 Shorts are skipped, so viewers don't hear the same ending twice in a row.

    python -m pipeline.stages.outro            # print 5 sample endings
"""
from __future__ import annotations

import json
import random

from pipeline import config
from pipeline.common.runs import Run

LINES = config.ROOT / "assets" / "outro" / "lines.json"
HISTORY = config.RUNS_DIR / "_outro_history.json"
AVOID_LAST = 20
ASKER = config.env("ASKER_NAME", "Tinku")
EXPLAINER = config.env("EXPLAINER_NAME", "Pinku")


def _fill(text: str) -> str:
    return text.replace("{ASKER}", ASKER).replace("{EXPLAINER}", EXPLAINER)


def _scene(sid: str, speaker: str, line: dict) -> dict:
    return {"id": sid, "role": "outro", "speaker": speaker, "narration_tts": _fill(line["tts"]),
            "narration_roman": _fill(line["roman"]), "on_screen": "", "highlight": "",
            "visual": {"type": "text", "stock_query": "", "number": "", "number_label": ""},
            "claim_ids": [], "example_math": []}


def pick(run: Run | None = None, rng: random.Random | None = None) -> list[dict]:
    rng = rng or random.Random()
    bank = json.loads(LINES.read_text(encoding="utf-8"))
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    recent = {k: {h[k] for h in history[-AVOID_LAST:]} for k in ("ask", "reply", "subscribe")}

    def choose(kind: str) -> tuple[int, dict]:
        options = [i for i in range(len(bank[kind])) if i not in recent[kind]] or list(range(len(bank[kind])))
        i = rng.choice(options)
        return i, bank[kind][i]

    a, ask = choose("ask")
    r, reply = choose("reply")
    s, sub = choose("subscribe")
    scenes = [_scene("O1", "explainer", ask), _scene("O2", "asker", reply), _scene("O3", sub["speaker"], sub)]
    if run is not None:
        history.append({"run": run.id, "ask": a, "reply": r, "subscribe": s})
        HISTORY.write_text(json.dumps(history[-200:], indent=1))
    return scenes


if __name__ == "__main__":
    for _ in range(5):
        o = pick()
        print(" | ".join(f"{'Tinku' if x['speaker'] == 'asker' else 'Pinku'}: {x['narration_roman']}" for x in o))
