"""Shorts lane (v2): story pick -> research pack -> script -> script approval on Telegram (✅ / ✏️ / ❌, goes ahead
after 60 min) -> voice -> captions (Whisper) -> scene crafting -> assets -> render (StoryShort) -> visual check (one
fix round) -> video approval on Telegram (one automatic fix round after a ❌ with a note) -> upload -> public at
SHORTS_PUBLISH_TIME (09:00 IST, or "now" while testing).

    python -m pipeline.lanes.shorts --daily           # scan news -> you pick on Telegram -> full run
    python -m pipeline.lanes.shorts --news 1          # full run from the latest scan's #1 pick
    python -m pipeline.lanes.shorts --run <run_id>    # continue a run from where it stopped
    python -m pipeline.lanes.shorts --run <id> --until render   # stop after a stage

Every stage is skipped if it's already done, so a failed run can simply be resumed.
"""
from __future__ import annotations

import argparse
import sys

from pipeline import config
from pipeline.common.runs import Run, new_run, open_run

ORDER = ["research", "verify", "script", "script_review", "voice", "captions", "craft", "assets", "render", "check",
         "review", "upload", "publish"]
DONE = {"script_review": ("approve", "auto", "edited"), "review": ("approve", "done"), "check": ("done", "skipped")}


MAX_SHORT_S = 90.0


MAX_SPEED = 1.20  # the owner's range is 1.10–1.20×


def _voice(run: Run) -> None:
    """Record the voice. A Short must never run over 90 s. VERIFY_MODE=script (default): the script was written to the
    code's length estimate (~80 s at most), so no trim round; if the real video would still run over, code speeds the
    voice up just enough (never above 1.20×; no new recording, no model call), else the owner is told. Older modes: ONE
    trim round (Claude cuts the script, only changed lines are re-recorded)."""
    from pipeline.stages import render, script, voice

    info = voice.voice(run)
    if config.VERIFY_MODE == "script":
        video = info["duration"] + render.TAIL_S
        if video <= MAX_SHORT_S:
            return
        base = voice.VOICE_SPEED if voice.PROVIDER == "gemini" else voice.PACE
        extra = min(video / (MAX_SHORT_S - 0.5), MAX_SPEED / base)
        if extra > 1.001:
            print(f"  Video would be {video:.1f}s (> 90 s): speeding the voice up ×{extra:.3f} (code, no new recording)")
            info = voice.voice(run, extra_speed=extra)
            run.set_stage("speedup", "done", factor=round(extra, 3), before=round(video, 1),
                          after=round(info["duration"] + render.TAIL_S, 1))
        if info["duration"] + render.TAIL_S > MAX_SHORT_S:
            from pipeline.review import telegram
            telegram.send_text(f"⚠️ The video is {info['duration'] + render.TAIL_S:.0f}s even at 1.20× (over 90 s). It "
                               "goes ahead; reject it with a note if it should be shorter.")
        return
    if info["duration"] <= MAX_SHORT_S or run.status()["stages"].get("trim", {}).get("state") == "done":
        return
    before = info["duration"]
    script.trim_to_fit(run, before, MAX_SHORT_S)
    info = voice.voice(run)
    run.set_stage("trim", "done", before=round(before, 1), after=round(info["duration"], 1))
    if info["duration"] > MAX_SHORT_S:
        from pipeline.review import telegram
        telegram.send_text(f"⚠️ After one trim round the voice is still {info['duration']:.0f}s (over 90 s). The video "
                           "goes ahead; reject it with a note if it should be shorter.")


def _check(run: Run) -> None:
    """Claude looks at a frame of every shot; serious problems get ONE fix round (re-plan those shots -> assets ->
    render). Never a second round: the owner's review comes next either way."""
    from pipeline.stages import assets, check, craft, render

    res = check.check(run)
    serious = [s for s in res.get("shots", []) if s["kind"] in ("broken", "readability", "mismatch")]
    if not serious or run.status()["stages"].get("check_fix", {}).get("state") == "done":
        return
    notes = "\n".join(f"- Shot {s['shot']} ({s['kind']}): {s['problem']} Fix: {s['fix']}" for s in serious)
    print(f"  Visual check fix round ({len(serious)} shot(s))...")
    craft.craft(run, feedback=notes)
    assets.build(run)
    render.render_story(run)
    run.set_stage("check_fix", "done", shots=[s["shot"] for s in serious])


def _done(run: Run, stage: str) -> bool:
    return run.status().get("stages", {}).get(stage, {}).get("state") in DONE.get(stage, ("done",))


def _review(run: Run, now: bool) -> None:
    """The video on Telegram. After a ❌ with a note: one automatic fix round (pipeline/stages/fix.py), then the new
    version once more. Never a second automatic round."""
    from pipeline.review import telegram
    from pipeline.stages import fix, publish

    stages = run.status()["stages"]
    rev, fx = stages.get("review", {}), stages.get("fix", {})
    if rev.get("state") == "reject" and not rev.get("fix_round") and fx.get("state") in (None, "running"):
        note = rev.get("note", "")  # resumed after a rejection, before the fix round finished
    else:
        fixed = fx.get("state") == "done"
        res = publish.review(run, now, fix_note=fx.get("summary", "") if fixed else "")
        if res["decision"] != "reject":
            return
        if fixed or fx.get("state") == "stopped":
            telegram.send_text("❌ Rejected again. There's no second automatic round: stopped here, and it gets fixed "
                               "by hand in the Claude chat (your note is saved).")
            return
        note = res.get("note", "")
    if fix.fix_round(run, note):
        res = publish.review(run, now, fix_note=run.status()["stages"]["fix"]["summary"])
        if res["decision"] == "reject":
            telegram.send_text("❌ Rejected again. There's no second automatic round: stopped here, and it gets fixed "
                               "by hand in the Claude chat (your note is saved).")


def run_lane(run: Run, until: str = "publish", now: bool = False) -> None:
    from pipeline.stages import assets, captions, craft, publish, render, script, verify, voice
    from pipeline.stages import research as research_stage
    from pipeline.lanes.pack import pack_md
    from pipeline.common import playbook

    steps = {
        "research": lambda: research_stage.research(run),
        "verify": lambda: (verify.verify(run), run.write_file("pack.md", pack_md(run))),
        "script": lambda: script.write_script(run),
        "script_review": lambda: script.review_script(run),
        "voice": lambda: _voice(run),
        "captions": lambda: captions.captions(run),
        "craft": lambda: craft.craft(run),
        "assets": lambda: assets.build(run),
        "render": lambda: render.render_story(run),
        "check": lambda: _check(run),
        "review": lambda: _review(run, now),
        "upload": lambda: publish.upload(run),
        "publish": lambda: (publish.go_live(run, now), playbook.maybe_condense()),
    }
    for stage in ORDER:
        if _done(run, stage):
            print(f"✓ {stage} (already done)")
        else:
            print(f"▶ {stage}")
            steps[stage]()
            if stage == "script_review" and not _done(run, stage):
                print("  Script dropped: stopping here.")
                return
            if stage == "review" and not _done(run, stage):
                print("  Not approved: stopping here. Fix and resume with --run.")
                return
        if stage == until:
            break


def _daily_pick() -> tuple[int, str]:
    """Scan the news, ask the owner on Telegram, and fall back to SHORTS_PICK_DEFAULT if no answer."""
    from pipeline.review import telegram
    from pipeline.stages.discover import ask_pick, discover_news

    d = discover_news()
    choice = ask_pick(d)
    if choice == 0:
        telegram.send_text("⏭ OK, no Short today.")
        print("Owner chose to skip today.")
        return 0, d.id
    if choice is None:
        default = config.env("SHORTS_PICK_DEFAULT", "1")
        if default == "skip":
            telegram.send_text("⏰ No pick received, so no Short today.")
            return 0, d.id
        choice = int(default)
        telegram.send_text(f"⏰ No pick received: going with #{choice}. You can still reject the video before 09:00.")
    else:
        telegram.send_text(f"👍 Making #{choice}. The script will come here for approval in about 35-45 minutes, "
                           "then the video.")
    return choice, d.id


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--daily", action="store_true", help="scan news, ask on Telegram, then make the Short")
    g.add_argument("--news", type=int, metavar="RANK")
    g.add_argument("--run", metavar="RUN_ID")
    ap.add_argument("--until", choices=ORDER, default="publish")
    ap.add_argument("--now", action="store_true", help="go public right after approval (skip the 09:00 slot)")
    args = ap.parse_args()
    if args.run:
        run = open_run(args.run)
    else:
        from pipeline.lanes.pack import topic_from_news
        rank, discover_id = args.news, None
        if args.daily:
            rank, discover_id = _daily_pick()
            if not rank:
                return
        topic = topic_from_news(rank, discover_id)
        run = new_run("short", topic["title"])
        run.write_json("topic.json", topic)
    print(f"Run: {run.id}")
    try:
        run_lane(run, args.until, args.now)
    except Exception as e:  # noqa: BLE001
        from pipeline.review.telegram import redact
        print(f"❌ {type(e).__name__}: {redact(str(e))}\nResume with: python -m pipeline.lanes.shorts --run {run.id}")
        _alert_crash(run, e)
        sys.exit(1)
    print(f"Folder: {run.path.relative_to(config.ROOT)}")


def _alert_crash(run: Run, e: Exception) -> None:
    """Tell the owner on Telegram that the run stopped, so a crash after the script approval isn't just silence."""
    from pipeline.review import telegram
    from pipeline.review.telegram import redact

    status = run.status()
    stages = status.get("stages", {})
    stage = next((k for k in ORDER if stages.get(k, {}).get("state") == "running"), "?")
    try:
        telegram.send_text(f"⚠️ Today's Short stopped at the {stage} step, so no video is coming yet.\n\n"
                           f"{status.get('title', run.id)}\n\nError: {type(e).__name__}: {redact(str(e))[:300]}\n\n"
                           f"Resume: python -m pipeline.lanes.shorts --run {run.id}")
    except Exception as te:  # noqa: BLE001
        print(f"  (Telegram alert failed too: {te})")


if __name__ == "__main__":
    main()
