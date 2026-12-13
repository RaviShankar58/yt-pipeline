"""Publish: the video goes to Telegram for ✅/❌ -> upload PRIVATE (only once approved) -> schedule / go public.

    python -m pipeline.stages.publish --login              # sign in once (opens browser)
    python -m pipeline.stages.publish --test               # upload a 10-second test video as PRIVATE
    python -m pipeline.stages.publish <run_id> --review    # send render.mp4 to Telegram, wait for ✅/❌
    python -m pipeline.stages.publish <run_id> --upload    # upload render.mp4 as private with metadata
    python -m pipeline.stages.publish <run_id> --live      # schedule for the next slot (after approval)

Reviewing before uploading means a rejected version never lands in YouTube Studio and doesn't use upload quota.
Nothing goes public without an approval recorded in status.json. Shorts publish at
SHORTS_PUBLISH_TIME (IST, default 09:00). If approval comes after that time on the same
day, the video goes public immediately (news gets stale).
"""
from __future__ import annotations

import argparse
import re
import subprocess
from datetime import datetime, timedelta, timezone

from pipeline import config
from pipeline.common import youtube
from pipeline.common.runs import IST, Run, new_run, now_ist, open_run

PUBLISH_TIME = config.env("SHORTS_PUBLISH_TIME", "09:00")
# YouTube requires the "altered or synthetic" label only for REALISTIC AI content: a real person made to
# say/do something, altered footage of a real event/place, a realistic scene that never happened, or AI
# music (support.google.com/youtube/answer/14328491). A generic AI narrator voice over stock footage,
# graphics and cartoon characters is none of these, so the default is off. Turn it on (or the visuals
# stage will) if a video ever uses photorealistic AI images or video.
SYNTHETIC = config.env_bool("YT_SYNTHETIC_DISCLOSURE", False)
CHANNEL_URL = "https://www.youtube.com/@SimplifiedByRavi"
# Hashtags (PLAN v2 §3.8, owner's call 2026-12-12): more hashtags, ALL relevant to the video: the script's 3 topic
# hashtags first (YouTube shows them above the title), then its relevant extra tags (people, countries, regions,
# companies, niche), then the Shorts tags and the channel's own. No unrelated reach tags. YouTube ignores ALL
# hashtags on a video with more than 60, so the total is capped at 30.
SHORTS_HASHTAGS = ["Shorts", "YouTubeShorts"]
CHANNEL_HASHTAGS = ["Explained", "SimplifiedByRavi"]
MAX_HASHTAGS = 30


def hashtag_line(topic: list[str], short: bool, extra: list[str] | None = None) -> str:
    """Topic hashtags first, then the relevant extra ones, the Shorts tags and the channel's; deduplicated, capped."""
    out, seen = [], set()
    for h in [*topic[:3], *(extra or []), *(SHORTS_HASHTAGS if short else []), *CHANNEL_HASHTAGS]:
        h = re.sub(r"[^\w]", "", h.lstrip("#"))
        if h and h.lower() not in seen:
            seen.add(h.lower())
            out.append(f"#{h}")
    return " ".join(out[:MAX_HASHTAGS])


def make_test_video(path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
         "-t", "10", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
         str(path)],
        check=True,
    )


def build_metadata(run: Run) -> dict:
    script = run.read_json("script.json")
    claims = {c["id"]: c for c in run.read_json("claims.verified.json")}
    used = list(dict.fromkeys(i for s in script["scenes"] for i in s["claim_ids"] if i in claims))
    sources, seen = [], set()
    for i in used:
        c = claims[i]
        if c["source_url"] in seen:
            continue
        seen.add(c["source_url"])
        pub = c.get("publisher") or re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", c["source_url"])
        sources.append(f"• {pub}: {c['source_url']}")
    v2 = "format" in script  # English v2 scripts; v1 (Hindi) runs keep their old metadata rules
    hashtags = hashtag_line(script.get("hashtags", []), short=run.status().get("kind") == "short",
                            extra=script.get("extra_hashtags", []))
    follow = [f"🔔 Subscribe: {CHANNEL_URL}?sub_confirmation=1"]
    # only real profile links (the .env placeholders are the platforms' home pages, with no username)
    homepages = {"https://www.instagram.com/", "https://instagram.com/", "https://x.com/", "https://twitter.com/"}
    if config.env("INSTAGRAM_URL") and config.env("INSTAGRAM_URL") not in homepages:
        follow.append(f"📸 Instagram: {config.env('INSTAGRAM_URL')}")
    if config.env("X_URL") and config.env("X_URL") not in homepages:
        follow.append(f"🐦 X (Twitter): {config.env('X_URL')}")
    headlines, stock_used = [], not v2
    credits = run.read_json("credits.json") if run.file("credits.json").exists() else []  # map/photo/icon credits
    if run.file("direction.json").exists():
        direction = run.read_json("direction.json")
        headlines = [f"• {h['publisher']}: {h['link']}" for h in direction.get("headlines", []) if h.get("link")]
        stock_used = any(d["stage"].get("kind") == "media" for d in direction["scenes"])
    description = "\n".join([
        script["description"].strip(), "",
        "📚 Sources:", *sources, "",
        *(["📰 Headlines shown in the video:", *headlines, ""] if headlines else []),
        *follow, "",
        *(["🎞️ Visuals: Pixabay"] if stock_used else []),
        *([f"🗺️ {c}" for c in credits]),
        *([f"🎵 Music: {run.read_json('music.json')['credit']}"] if run.file("music.json").exists() else []),
        "ℹ️ For information only, not financial or legal advice." if v2
        else "ℹ️ Yeh video sirf jaankari ke liye hai, financial advice nahi.",
    ])
    # The hashtags go last; trim the body (not the hashtags) if the whole thing runs past YouTube's limit.
    description = description[:4900 - len(hashtags) - 2].rstrip() + "\n\n" + hashtags
    tags, total = [], 0
    for t in script["tags"]:
        if total + len(t) + 1 > 450:
            break
        tags.append(t)
        total += len(t) + 1
    meta = {"title": script["title"][:100], "description": description[:4900], "tags": tags,
            "language": "en" if v2 else "hi", "category_id": youtube.CATEGORY_EDUCATION}
    run.write_json("metadata.json", meta)
    return meta


def upload(run: Run) -> str:
    st = run.status()["stages"].get("upload", {})
    if st.get("state") == "done":
        print(f"  Already uploaded: {st['video_id']}")
        return st["video_id"]
    meta = build_metadata(run)
    yt = youtube.client(interactive=False)
    run.set_stage("upload", "running")
    vid = youtube.upload_private(yt, run.file("render.mp4"), title=meta["title"], description=meta["description"],
                                 tags=meta["tags"], language=meta["language"], category_id=meta["category_id"])
    run.set_stage("upload", "done", video_id=vid, privacy="private")
    print(f"  Uploaded PRIVATE: https://studio.youtube.com/video/{vid}/edit")
    return vid


def next_slot(now: datetime | None = None) -> datetime | None:
    """Today's publish time if it's still ahead; None means 'publish now'."""
    if PUBLISH_TIME.lower() == "now":  # testing phase: go public as soon as it's approved
        return None
    now = now or datetime.now(IST)
    h, m = (int(x) for x in PUBLISH_TIME.split(":"))
    slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return slot if slot - now > timedelta(minutes=10) else None


TELEGRAM_MAX_MB = 45  # bots can send videos up to 50 MB; leave a margin


def review_copy(run: Run) -> "Path":
    """The video to send to Telegram: render.mp4 itself if it's small enough, else a smaller copy at a bitrate that
    fits (only for watching on the phone; YouTube still gets the full-quality render.mp4)."""
    src = run.file("render.mp4")
    if src.stat().st_size / 1e6 <= TELEGRAM_MAX_MB:
        return src
    out = run.file("render.review.mp4")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                               capture_output=True, text=True, check=True).stdout.strip())
    kbps = int(TELEGRAM_MAX_MB * 0.92 * 8000 / dur) - 160
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-preset", "medium",
                    "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
    print(f"  Review copy for Telegram: {out.stat().st_size / 1e6:.1f} MB ({kbps} kbps)")
    return out


def review(run: Run, now: bool = False, fix_note: str = "") -> dict:
    """Send render.mp4 to Telegram and wait for ✅ / ❌ (and a note after ❌). `fix_note`: this is the fix-round
    version; the caption says what changed."""
    from pipeline.review import telegram

    meta = build_metadata(run)
    check = run.read_json("script_check.json") if run.file("script_check.json").exists() else {}
    from pipeline.stages.verify import facts_line
    slot = None if now else next_slot()
    when = f"{slot:%d %b, %H:%M} IST" if slot else "immediately"
    secs = run.status()["stages"].get("render", {}).get("seconds", "?")
    caption = ((f"🔁 Fix round (the only one): {fix_note[:300]}\n\n" if fix_note else "")
               + f"🎬 {meta['title']} ({secs}s)\n\n"
               + facts_line(run) + "\n"
               + (f"⚠️ Script checks: {len(check['problems'])} issue(s)\n" if check.get("problems") else "")
               + (f"📝 Critic on the draft: " + " · ".join(f"{k} {v}" for k, v in check["critic_scores_draft"].items())
                  + "\n" if check.get("critic_scores_draft") else "")
               + f"\nApprove → uploads and goes public {when}."
               + ("" if fix_note else "\nReject → send a note; I'll make one fix round."))
    run.set_stage("review", "waiting_review", fix_round=bool(fix_note))
    print("  Sent to Telegram. Waiting for your ✅ / ❌ ...")
    result = telegram.ask_approval(review_copy(run), caption[:1024])
    run.set_stage("review", result["decision"], note=result.get("note", ""), decided=now_ist(), fix_round=bool(fix_note))
    from pipeline.common import playbook
    if result["decision"] == "approve":
        playbook.note_safely("approved" + (" after the fix round." if fix_note else " as it was."), run=run,
                             kind="Video ✅")
    elif result["decision"] == "reject":
        playbook.note_safely(result.get("note") or "rejected without a note.", run=run, kind="Video ❌")
    print(f"  Decision: {result['decision']} {result.get('note', '')}")
    return result


def go_live(run: Run, now: bool = False) -> dict:
    from pipeline.review import telegram

    if run.status()["stages"].get("review", {}).get("state") != "approve":
        raise SystemExit("Not approved on Telegram: refusing to publish.")
    vid = run.status()["stages"]["upload"]["video_id"]
    yt = youtube.client(interactive=False)
    slot = None if now else next_slot()
    if slot:
        at = slot.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        status = youtube.set_status(yt, vid, privacy="private", publish_at=at, synthetic=SYNTHETIC)
        msg = f"⏰ Scheduled: goes public {slot:%d %b %H:%M} IST\nhttps://youtube.com/shorts/{vid}"
    else:
        status = youtube.set_status(yt, vid, privacy="public", synthetic=SYNTHETIC)
        msg = f"🚀 Live now: https://youtube.com/shorts/{vid}"
    run.set_stage("publish", "done", video_id=vid, privacy=status.get("privacyStatus"),
                  publish_at=status.get("publishAt", ""), synthetic=status.get("containsSyntheticMedia"))
    telegram.send_text(msg)
    print(f"  {msg}")
    return status


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id", nargs="?")
    ap.add_argument("--login", action="store_true", help="sign in to YouTube and show the channel")
    ap.add_argument("--test", action="store_true", help="upload a private 10s test video")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--review", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--now", action="store_true", help="go public right after approval, not at the slot")
    args = ap.parse_args()

    if args.run_id:
        run = open_run(args.run_id)
        if args.upload:
            upload(run)
        if args.review:
            review(run, args.now)
        if args.live:
            go_live(run, args.now)
        return

    yt = youtube.client(interactive=True)
    ch = youtube.my_channel(yt)
    print(f"Signed in. Channel: {ch['snippet']['title']} ({ch['snippet'].get('customUrl', 'no handle')})")
    if args.test:
        run = new_run("test", "private upload test")
        video = run.file("test.mp4")
        make_test_video(video)
        run.set_stage("publish", "running")
        vid = youtube.upload_private(
            yt, video,
            title="Pipeline test (private) — delete me",
            description="Automated test upload from the Simplified By Ravi pipeline.",
        )
        run.set_stage("publish", "done", video_id=vid, privacy="private")
        print(f"Uploaded PRIVATE test video: https://studio.youtube.com/video/{vid}/edit")
        print("Check it in YouTube Studio, then delete it there.")


if __name__ == "__main__":
    main()
