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
# Extra hashtags for reach (owner's call, 2026-12-07): after the script's 3 topic hashtags come the Shorts-feed tags
# (Shorts only) and broad Hindi / business / viral tags, on every video. YouTube ignores ALL hashtags on a video with
# more than 60, so the total is capped well below that. Generic "viral" tags are fine; avoid tags that misdescribe
# the video (a celebrity or sport it isn't about), which YouTube can treat as misleading metadata.
SHORTS_HASHTAGS = ["Shorts", "YTShorts", "ShortsFeed", "ViralShorts", "TrendingShorts"]
REACH_HASHTAGS = ["Viral", "Trending", "India", "Hindi", "HindiNews", "BusinessNews", "Business", "Finance", "Money",
                  "Economy", "IndianEconomy", "StockMarket", "Explained", "Knowledge", "Facts", "GK",
                  "SimplifiedByRavi"]
MAX_HASHTAGS = 30


def hashtag_line(topic: list[str], short: bool) -> str:
    """Topic hashtags first (the first three show by the title), then the reach tags, deduplicated, capped."""
    out, seen = [], set()
    for h in [*topic[:3], *(SHORTS_HASHTAGS if short else []), *REACH_HASHTAGS]:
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
    hashtags = hashtag_line(script.get("hashtags", []), short=run.status().get("kind") == "short")
    follow = [f"🔔 Subscribe: {CHANNEL_URL}?sub_confirmation=1"]
    if config.env("INSTAGRAM_URL"):
        follow.append(f"📸 Instagram: {config.env('INSTAGRAM_URL')}")
    if config.env("X_URL"):
        follow.append(f"🐦 X (Twitter): {config.env('X_URL')}")
    headlines, stock_used = [], True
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
        *([f"🎵 Music: {run.read_json('music.json')['credit']}"] if run.file("music.json").exists() else []),
        "ℹ️ Yeh video sirf jaankari ke liye hai, financial advice nahi.",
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
            "language": "hi", "category_id": youtube.CATEGORY_EDUCATION}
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


def review(run: Run, now: bool = False, fix_note: str = "") -> dict:
    """Send render.mp4 to Telegram and wait for ✅ / ❌ (and a note after ❌). `fix_note`: this is the fix-round
    version; the caption says what changed."""
    from pipeline.review import telegram

    meta = build_metadata(run)
    check = run.read_json("script_check.json") if run.file("script_check.json").exists() else {}
    n = run.status()["stages"].get("verify", {})
    slot = None if now else next_slot()
    when = f"{slot:%d %b, %H:%M} IST" if slot else "immediately"
    secs = run.status()["stages"].get("render", {}).get("seconds", "?")
    caption = ((f"🔁 Fix round (the only one): {fix_note[:300]}\n\n" if fix_note else "")
               + f"🎬 {meta['title']} ({secs}s)\n\n"
               f"Facts: ✅ {n.get('verified', '?')} verified · ⚠️ {n.get('weak', '?')} weak (not used) · "
               f"❌ {n.get('false', '?')} false (dropped)\n"
               + (f"⚠️ Script checks: {len(check['problems'])} issue(s)\n" if check.get("problems") else "")
               + (f"📝 Critic on the draft: " + " · ".join(f"{k} {v}" for k, v in check["critic_scores_draft"].items())
                  + "\n" if check.get("critic_scores_draft") else "")
               + f"\nApprove → uploads and goes public {when}."
               + ("" if fix_note else "\nReject → send a note; I'll make one fix round."))
    run.set_stage("review", "waiting_review", fix_round=bool(fix_note))
    print("  Sent to Telegram. Waiting for your ✅ / ❌ ...")
    result = telegram.ask_approval(run.file("render.mp4"), caption[:1024])
    run.set_stage("review", result["decision"], note=result.get("note", ""), decided=now_ist(), fix_round=bool(fix_note))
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
