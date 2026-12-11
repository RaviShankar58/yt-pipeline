"""Run folders: one folder per video, holding every stage's input and output.

runs/2026-12-06_short_crowdstrike-zscaler/
    status.json      stage states, timestamps, token use, errors
    topic.json, research.md, claims.json, ... (written by stages)

Files are never silently overwritten: `write_file` keeps the previous copy
as name.v1.ext, name.v2.ext, ... so re-runs stay traceable.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from pipeline.config import RUNS_DIR

IST = timezone(timedelta(hours=5, minutes=30))
_STATUS_LOCK = threading.RLock()  # stages may log from several threads at once


def now_ist() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


def slugify(text: str, max_len: int = 48) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:max_len].rstrip("-") or "untitled"


@dataclass
class Run:
    path: Path

    @property
    def id(self) -> str:
        return self.path.name

    # ---- files -------------------------------------------------------
    def file(self, name: str) -> Path:
        return self.path / name

    def write_file(self, name: str, content: str | bytes) -> Path:
        target = self.file(name)
        if target.exists():
            n = 1
            while (backup := target.with_name(f"{target.stem}.v{n}{target.suffix}")).exists():
                n += 1
            target.rename(backup)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
        return target

    def write_json(self, name: str, data: Any) -> Path:
        return self.write_file(name, json.dumps(data, ensure_ascii=False, indent=2))

    def read_json(self, name: str) -> Any:
        return json.loads(self.file(name).read_text(encoding="utf-8"))

    # ---- status ------------------------------------------------------
    def status(self) -> dict:
        p = self.file("status.json")
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def _save_status(self, status: dict) -> None:
        self.file("status.json").write_text(
            json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def set_stage(self, stage: str, state: str, **extra: Any) -> None:
        """state: running | done | failed | skipped | waiting_review"""
        with _STATUS_LOCK:
            status = self.status()
            entry = status.setdefault("stages", {}).setdefault(stage, {})
            entry.update({"state": state, "at": now_ist(), **extra})
            self._save_status(status)

    def add_usage(self, record: dict) -> None:
        with _STATUS_LOCK:
            status = self.status()
            status.setdefault("llm_calls", []).append(record)
            self._save_status(status)

    def usage_summary(self) -> dict:
        """Totals of the model calls logged for this run (option-A equivalent cost for Claude)."""
        calls = self.status().get("llm_calls", [])
        out: dict = {"calls": len(calls), "api_equivalent_usd": 0.0, "billed_usd": 0.0, "by_stage": {}}
        for c in calls:
            st = out["by_stage"].setdefault(c["stage"], {"calls": 0, "api_equivalent_usd": 0.0, "duration_s": 0.0})
            st["calls"] += 1
            st["api_equivalent_usd"] += c.get("api_equivalent_usd") or 0
            st["duration_s"] += c.get("duration_s") or 0
            out["api_equivalent_usd"] += c.get("api_equivalent_usd") or 0
            out["billed_usd"] += c.get("billed_usd") or 0
        return out


_AWAKE = False


def keep_awake() -> None:
    """Stop macOS from idle-sleeping while this process works on a run (sleep freezes network
    calls mid-way). Ends automatically when the process exits. A closed lid on battery still sleeps."""
    global _AWAKE
    exe = shutil.which("caffeinate")
    if _AWAKE or not exe:
        return
    subprocess.Popen([exe, "-i", "-s", "-w", str(os.getpid())],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _AWAKE = True


def new_run(kind: str, title: str, when: datetime | None = None) -> Run:
    """kind: 'short' | 'long' | 'test'."""
    when = when or datetime.now(IST)
    path = RUNS_DIR / f"{when:%Y-%m-%d}_{kind}_{slugify(title)}"
    n = 2
    base = path
    while path.exists():
        path = base.with_name(f"{base.name}-{n}")
        n += 1
    path.mkdir(parents=True)
    run = Run(path)
    run._save_status({"id": run.id, "kind": kind, "title": title, "created": now_ist(), "stages": {}})
    keep_awake()
    return run


def open_run(run_id: str) -> Run:
    path = RUNS_DIR / Path(run_id).name  # accept "runs/<id>" or "<id>"
    if not path.is_dir():
        raise FileNotFoundError(f"No run folder {path}")
    keep_awake()
    return Run(path)
