"""Discover: find what to make.

    python -m pipeline.stages.discover news                 # today's top 5 news stories for the Short
    python -m pipeline.stages.discover news --ask           # ...and ask the owner on Telegram which one
    python -m pipeline.stages.discover topics --count 45    # score long-video topics -> backlog/

News lane: read English and Hindi business feeds, drop noise and duplicates; Gemini shortlists
10 stories (with what a viewer would search for); the pipeline measures how much each one is
being watched on YouTube this week (+ Google Trends India); the best 5 by combined score
-> runs/<date>_discover_news/candidates.json (+ .md), optionally sent to Telegram to choose.

Long lane: Gemini proposes topics across the five pillars; YouTube search data (what
already exists, its views and age) measures demand and the gap; the combined score
ranks them -> backlog/topics.csv and backlog/topics_analysis.md.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
import re
import statistics
import time
from datetime import datetime, timedelta, timezone

import requests

from pipeline import config
from pipeline.common import prompts
from pipeline.common.llm import ask_gemini
from pipeline.common.runs import IST, new_run, now_ist
from pipeline.common.webpage import UA

BACKLOG_DIR = config.ROOT / "backlog"
TOPICS_CSV = BACKLOG_DIR / "topics.csv"


def _gnews(site: str, extra: str = "", lang: str = "en") -> str:
    q = f"site:{site}+{extra}+when:1d" if extra else f"site:{site}+when:1d"
    if lang == "hi":
        return f"https://news.google.com/rss/search?q={q}&hl=hi&gl=IN&ceid=IN:hi"
    return f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


# Direct RSS where the site allows it; Google News for sites that block feed readers.
FEEDS = [
    # English
    ("Economic Times", "https://economictimes.indiatimes.com/rssfeedstopstories.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms"),
    ("Mint", "https://www.livemint.com/rss/companies"),
    ("Mint", "https://www.livemint.com/rss/markets"),
    ("Mint", "https://www.livemint.com/rss/economy"),
    ("Mint", "https://www.livemint.com/rss/money"),
    ("Inc42", "https://inc42.com/feed/"),
    ("BusinessLine", "https://www.thehindubusinessline.com/feeder/default.rss"),
    ("Moneycontrol", _gnews("moneycontrol.com")),
    ("Business Standard", _gnews("business-standard.com")),
    ("Financial Express", _gnews("financialexpress.com")),
    ("Reuters", _gnews("reuters.com", "India")),
    # Hindi: what Hindi viewers are already hearing about
    ("ABP Live (Hindi)", "https://www.abplive.com/business/feed"),
    ("Dainik Bhaskar (Hindi)", "https://www.bhaskar.com/rss-v1--category-1051.xml"),
    ("Zee Business (Hindi)", _gnews("zeebiz.com/hindi", lang="hi")),
    ("Navbharat Times (Hindi)", _gnews("navbharattimes.indiatimes.com/business", lang="hi")),
    ("Aaj Tak (Hindi)", _gnews("aajtak.in/business", lang="hi")),
    ("Google News Hindi: Business", "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=hi&gl=IN&ceid=IN:hi"),
]
TRENDS_RSS = "https://trends.google.com/trending/rss?geo=IN"

NOISE = re.compile(
    r"stocks? to (buy|watch)|target price|buy or sell|share price (today|live)|live updates|\blive:|"
    r"\b(sensex|nifty)\b.{0,40}\b(points|closes|ends|opens|today)\b|gmp\b|subscription status|"
    r"horoscope|quiz|crossword|photos:|in pics|watch:|video:|top gainers|top losers|"
    r"stock market today|market outlook|trade setup|"
    r"राशिफल|लाइव अपडेट|\bLIVE\b|टॉप गेनर|शेयर बाजार आज|स्टॉक्स? टू बाय|ये शेयर खरीद",
    re.I,
)


# =============================================================================
# News lane
# =============================================================================
def _get_feed(url: str):
    import feedparser

    for attempt in range(3):
        r = requests.get(url, headers=UA, timeout=25)
        if r.status_code == 429 and attempt < 2:  # Google News rate limit: wait and retry
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        return feedparser.parse(r.content)
    return feedparser.parse(b"")


def fetch_news(hours: int = 30) -> list[dict]:
    from rapidfuzz import fuzz

    now = time.time()
    items: list[dict] = []
    for source, url in FEEDS:
        try:
            feed = _get_feed(url)
        except requests.RequestException as e:
            print(f"  ! {source}: {e}")
            continue
        if "news.google.com" in url:
            time.sleep(1.5)  # be gentle with Google News
        for e in feed.entries:
            title = html.unescape(e.get("title", "")).strip()
            publisher = re.sub(r"\s*\((Hindi|English)\)\s*$", "", source)
            if "news.google.com" in url:
                m = re.search(r"\s+-\s+([^-]+)$", title)  # " - Publisher" at the end
                publisher = ((e.get("source") or {}).get("title") or (m.group(1) if m else "")).strip()
                title = re.sub(r"\s+-\s+[^-]+$", "", title)
                summary = ""
            else:
                summary = re.sub(r"<[^>]+>", " ", html.unescape(e.get("summary", "")))
                summary = re.sub(r"\s+", " ", summary).strip()[:220]
            pub = e.get("published_parsed") or e.get("updated_parsed")
            age_h = (now - time.mktime(pub)) / 3600 if pub else None
            if not title or (age_h is not None and age_h > hours) or NOISE.search(title):
                continue
            items.append({"source": source, "publisher": publisher, "title": title, "summary": summary,
                          "link": e.get("link", ""), "hours_ago": round(age_h, 1) if age_h is not None else None,
                          "published": time.strftime("%Y-%m-%dT%H:%M:%SZ", pub) if pub else ""})

    # Merge near-duplicate headlines (same story, several outlets). Cross-language duplicates
    # (Hindi vs English) are merged by Gemini instead.
    items.sort(key=lambda x: x["hours_ago"] if x["hours_ago"] is not None else 99)
    kept: list[dict] = []
    for it in items:
        for k in kept:
            if fuzz.token_set_ratio(it["title"].lower(), k["title"].lower()) >= 88:
                k["also"].append({key: it[key] for key in ("source", "publisher", "title", "link", "published")})
                break
        else:
            kept.append({**it, "also": []})
    for i, it in enumerate(kept, 1):
        it["id"] = i
    return kept


def fetch_trends() -> list[dict]:
    """Google Trends India 'trending now' (top searches, all topics)."""
    try:
        feed = _get_feed(TRENDS_RSS)
    except requests.RequestException as e:
        print(f"  ! Google Trends: {e}")
        return []
    return [{"term": e.get("title", ""), "traffic": e.get("ht_approx_traffic", ""),
             "news": e.get("ht_news_item_title", "")} for e in feed.entries]


INTEREST_BANDS = [50_000, 200_000, 1_000_000, 3_000_000]  # views on the top 5 recent videos -> 1..5


def youtube_interest(yt, query: str, days: int = 7) -> dict:
    """How much is this being watched on YouTube right now? Views of the top recent videos for the query."""
    from pipeline.common import youtube

    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    resp = yt.search().list(part="id", q=query, type="video", order="relevance", publishedAfter=after,
                            regionCode="IN", relevanceLanguage="hi", maxResults=20).execute()
    vids = youtube.video_details(yt, [i["id"]["videoId"] for i in resp.get("items", []) if i["id"].get("videoId")])
    vids.sort(key=lambda v: v["views"], reverse=True)
    top5 = sum(v["views"] for v in vids[:5])
    top = vids[0] if vids else None
    return {"query": query, "videos": len(vids), "top5_views": top5, "score": _band(top5, INTEREST_BANDS),
            "top_video": {"title": top["title"], "channel": top["channel"], "views": top["views"],
                          "url": f"https://youtu.be/{top['id']}"} if top else None}


RANK_SCHEMA = {
    "type": "object",
    "properties": {
        "picks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item_ids": {"type": "array", "items": {"type": "integer"}},
                    "headline": {"type": "string"},
                    "what_happened": {"type": "string"},
                    "why_question": {"type": "string"},
                    "business_reason_hypothesis": {"type": "string"},
                    "yt_query": {"type": "string"},
                    "trends_match": {"type": "string"},
                    "scores": {
                        "type": "object",
                        "properties": {k: {"type": "integer"} for k in
                                       ("india_relevance", "curiosity", "clear_why", "safety")},
                        "required": ["india_relevance", "curiosity", "clear_why", "safety"],
                    },
                    "related_long_topic": {"type": "string"},
                    "risk_notes": {"type": "string"},
                },
                "required": ["item_ids", "headline", "what_happened", "why_question", "business_reason_hypothesis",
                             "yt_query", "trends_match", "scores", "related_long_topic", "risk_notes"],
            },
        }
    },
    "required": ["picks"],
}


def recent_titles(days: int = 14) -> list[str]:
    cutoff = time.time() - days * 86400
    out = []
    for st in config.RUNS_DIR.glob("*/status.json"):
        if st.stat().st_mtime < cutoff:
            continue
        s = json.loads(st.read_text(encoding="utf-8"))
        if s.get("kind") == "short":
            out.append(s.get("title", ""))
    return [t for t in out if t]


PER_SOURCE = 30  # newest headlines kept per source, so big English feeds don't crowd out Hindi ones


def discover_news(n: int = 5, hours: int = 30, max_items: int = 350, shortlist: int = 10) -> "Run":
    from pipeline.common import youtube

    per: dict[str, int] = {}
    items = []
    for it in fetch_news(hours):  # already newest first
        per[it["source"]] = per.get(it["source"], 0) + 1
        if per[it["source"]] <= PER_SOURCE:
            items.append(it)
    items = items[:max_items]
    for i, it in enumerate(items, 1):
        it["id"] = i
    hindi = sum("(Hindi)" in it["source"] or "Hindi" in it["source"] for it in items)
    print(f"  {len(items)} distinct headlines from the last {hours}h ({hindi} Hindi)")
    if not items:
        raise SystemExit("No headlines found: check the internet connection or the feeds.")
    trends = fetch_trends()
    lines = [f"[{it['id']}] ({it['source']}, {it['hours_ago']}h ago) {it['title']}"
             + (f" — {it['summary']}" if it["summary"] else "") for it in items]
    prompt = prompts.load(
        "news_ranker", TODAY=f"{datetime.now(IST):%Y-%m-%d}", N=shortlist,
        RECENT="\n".join(f"- {t}" for t in recent_titles()) or "- (none yet)",
        TRENDS="\n".join(f"- {t['term']} ({t['traffic']} searches) — {t['news']}" for t in trends) or "- (unavailable)",
        ITEMS="\n".join(lines))
    run = new_run("discover", "news")
    run.write_json("headlines.json", items)
    run.write_json("trends.json", trends)
    run.set_stage("discover", "running")
    r = ask_gemini(prompt, system="You are a sharp, careful business news editor.", search=False,
                   schema=RANK_SCHEMA, stage="discover_news", run=run)

    # Measure real interest on YouTube for each shortlisted story.
    try:
        yt = youtube.client(interactive=False)
    except Exception as e:  # noqa: BLE001
        print(f"  ! YouTube unavailable, ranking without it: {e}")
        yt = None
    by_id = {it["id"]: it for it in items}
    picks = []
    for p in r.data["picks"][:shortlist]:
        srcs = []
        for i in p["item_ids"]:
            it = by_id.get(i)
            if it:
                srcs += [{key: it[key] for key in ("source", "publisher", "title", "link", "published")}] + it["also"]
        interest = {"score": 0, "top5_views": 0, "videos": 0, "query": p["yt_query"], "top_video": None}
        if yt and p["yt_query"].strip():
            try:
                interest = youtube_interest(yt, p["yt_query"])
            except Exception as e:  # noqa: BLE001 — quota or network
                print(f"  ! YouTube interest failed for '{p['yt_query']}': {e}")
        trend_bonus = 1 if p["trends_match"].strip() else 0
        p.update(sources=srcs, interest=interest, trend_bonus=trend_bonus,
                 total=sum(p["scores"].values()) + interest["score"] + trend_bonus)
        if p["scores"]["safety"] >= 3:
            picks.append(p)
    picks.sort(key=lambda x: x["total"], reverse=True)
    picks = picks[:n]
    for rank, p in enumerate(picks, 1):
        p["rank"] = rank
    run.write_json("candidates.json", {"created": now_ist(), "hours": hours, "picks": picks, "trends": trends})
    run.write_file("candidates.md", _candidates_md(picks))
    run.set_stage("discover", "done", picks=len(picks), backend=r.backend)
    print(f"\n  Saved {run.path.relative_to(config.ROOT)}/candidates.md\n")
    for p in picks:
        print(f"  {p['rank']}. [{p['total']}/26] {p['why_question']}\n"
              f"     YouTube this week: {_fmt_views(p['interest']['top5_views'])} views ('{p['interest']['query']}')"
              + (f" · Trends: {p['trends_match']}" if p["trends_match"] else ""))
    return run


def ask_pick(run, wait_min: int | None = None) -> int | None:
    """Send the candidates to Telegram; return the rank the owner tapped (0 = skip, None = no answer)."""
    from pipeline.review import telegram

    wait_min = wait_min if wait_min is not None else int(config.env("SHORTS_PICK_WAIT_MIN", "60"))
    picks = run.read_json("candidates.json")["picks"]
    lines = [f"🗞️ Today's Short: pick a story (waiting {wait_min} min)\n"]
    for p in picks:
        lines.append(f"{p['rank']}. {p['why_question']}\n"
                     f"   {p['headline']}\n"
                     f"   Score {p['total']}/26 · YouTube this week: {_fmt_views(p['interest']['top5_views'])} views"
                     + (f" · 🔥 Trends: {p['trends_match']}" if p["trends_match"] else ""))
    choice = telegram.ask_choice("\n\n".join(lines), len(picks), wait_s=wait_min * 60)
    data = run.read_json("candidates.json")
    data["chosen"] = choice
    data["chosen_at"] = now_ist()
    run.write_json("candidates.json", data)
    return choice


def _candidates_md(picks: list[dict]) -> str:
    out = [f"# Today's Short candidates ({datetime.now(IST):%d %b %Y})", "",
           "Score out of 26 = Gemini's India relevance + curiosity + clear why + safety (each /5) "
           "+ YouTube interest this week (/5) + 1 if it matches a Google Trends India search.", ""]
    for p in picks:
        s, it = p["scores"], p["interest"]
        out += [
            f"## {p['rank']}. {p['why_question']}",
            f"**{p['headline']}**  ",
            f"Score {p['total']}/26 (India {s['india_relevance']}, curiosity {s['curiosity']}, "
            f"clear why {s['clear_why']}, safety {s['safety']}, YouTube {it['score']}, trends +{p['trend_bonus']})",
            "",
            f"- **What happened:** {p['what_happened']}",
            f"- **Likely reason:** {p['business_reason_hypothesis']}",
            f"- **YouTube this week** (`{it['query']}`): {_fmt_views(it['top5_views'])} views on the top 5 videos"
            + (f"; biggest: [{it['top_video']['title']}]({it['top_video']['url']}) "
               f"({_fmt_views(it['top_video']['views'])})" if it.get("top_video") else ""),
        ]
        if p["trends_match"]:
            out.append(f"- **🔥 Google Trends India:** {p['trends_match']}")
        if p["related_long_topic"]:
            out.append(f"- **Links to long video:** {p['related_long_topic']}")
        if p["risk_notes"]:
            out.append(f"- ⚠️ {p['risk_notes']}")
        out.append("- Sources: " + "; ".join(f"[{x['source']}]({x['link']})" for x in p["sources"][:4]))
        out.append("")
    return "\n".join(out)


# =============================================================================
# Long lane: topic backlog
# =============================================================================
PILLARS = ["india_inc", "paise_ka_system", "big_events", "global_tech", "dimaag_ka_khel"]
SCORE_KEYS = ["curiosity", "evergreen", "explainability", "visual", "data_availability", "safety"]

TOPICS_SCHEMA = {
    "type": "object",
    "properties": {
        "topics": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title_hinglish": {"type": "string"},
                    "question": {"type": "string"},
                    "pillar": {"type": "string"},
                    "angle": {"type": "string"},
                    "why_now": {"type": "string"},
                    "yt_query": {"type": "string"},
                    "key_sources": {"type": "array", "items": {"type": "string"}},
                    "scores": {
                        "type": "object",
                        "properties": {k: {"type": "integer"} for k in SCORE_KEYS},
                        "required": SCORE_KEYS,
                    },
                    "notes": {"type": "string"},
                },
                "required": ["id", "title_hinglish", "question", "pillar", "angle", "why_now",
                             "yt_query", "key_sources", "scores", "notes"],
            },
        }
    },
    "required": ["topics"],
}

CSV_FIELDS = ["rank", "id", "title_hinglish", "pillar", "question", "angle", "why_now", "yt_query",
              "key_sources", *SCORE_KEYS, "fit", "demand", "gap", "outlier", "score", "median_views",
              "top_video_views", "top_video_age_months", "top_video_url", "strong_videos", "status"]


def _band(x: float, cuts: list[float]) -> int:
    """1..5: how many thresholds x reaches (+1)."""
    return 1 + sum(x >= c for c in cuts)


def youtube_metrics(videos: list[dict], subs: dict, now: datetime) -> dict:
    longs = [v for v in videos if v["duration_s"] >= 240]  # compare with long-form videos only
    if not longs:
        return {"demand": 1, "gap": 5, "outlier": 1, "median_views": 0, "top_video_views": 0,
                "top_video_age_months": "", "top_video_url": "", "strong_videos": 0, "top_video": None}
    views = sorted((v["views"] for v in longs), reverse=True)
    median = statistics.median(views[:10])
    top = max(longs, key=lambda v: v["views"])
    age_m = (now - datetime.fromisoformat(top["published"].replace("Z", "+00:00"))).days / 30.4
    strong = sum(v >= 100_000 for v in views)
    ratios = [v["views"] / subs[v["channel_id"]] for v in longs
              if (subs.get(v["channel_id"]) or 0) >= 1000]
    best_ratio = max(ratios, default=0)
    gap = _band(age_m, [6, 12, 24, 36])               # old top video = room for a fresh one
    if strong < 3:
        gap = min(5, gap + 1)                          # few strong videos = little competition
    return {
        "demand": _band(median, [30_000, 100_000, 300_000, 1_000_000]),
        "gap": gap,
        "outlier": _band(best_ratio, [0.3, 1, 2, 5]),  # views/subscribers: topic pulls beyond channel size
        "median_views": int(median),
        "top_video_views": top["views"],
        "top_video_age_months": round(age_m),
        "top_video_url": f"https://youtu.be/{top['id']}",
        "strong_videos": strong,
        "top_video": {"title": top["title"], "channel": top["channel"], "views": top["views"]},
    }


def discover_topics(count: int = 45, keep: int = 30) -> None:
    from pipeline.common import youtube

    BACKLOG_DIR.mkdir(exist_ok=True)
    existing = []
    if TOPICS_CSV.exists():
        with TOPICS_CSV.open(encoding="utf-8") as f:
            existing = list(csv.DictReader(f))
    prompt = prompts.load("topic_generator", TODAY=f"{datetime.now(IST):%Y-%m-%d}", N=count,
                          EXISTING="\n".join(f"- {r['title_hinglish']}" for r in existing) or "- (empty)")
    print(f"  Asking Gemini for {count} topics (with web search)...")
    r = ask_gemini(prompt, system="You are a sharp content strategist for an Indian business-explainer channel.",
                   search=True, schema=TOPICS_SCHEMA, stage="discover_topics", timeout_s=1500)
    topics = [t for t in r.data["topics"] if t["scores"]["safety"] >= 3]
    print(f"  {len(topics)} topics (after dropping risky ones). Checking YouTube for each...")

    yt = youtube.client(interactive=False)
    found: dict[str, list[str]] = {}
    for t in topics:
        try:
            found[t["id"]] = youtube.search_video_ids(yt, t["yt_query"], max_results=15)
        except Exception as e:  # noqa: BLE001 — quota or network: score without YouTube data
            print(f"  ! YouTube search failed for {t['id']}: {e}")
            found[t["id"]] = []
    all_ids = list(dict.fromkeys(i for ids in found.values() for i in ids))
    details = {v["id"]: v for v in youtube.video_details(yt, all_ids)}
    subs = youtube.channel_subscribers(yt, [v["channel_id"] for v in details.values()])

    now = datetime.now(timezone.utc)
    rows = []
    for t in topics:
        m = youtube_metrics([details[i] for i in found[t["id"]] if i in details], subs, now)
        sc = t["scores"]
        fit = statistics.mean(sc[k] for k in SCORE_KEYS if k != "safety")
        score = round(20 * (0.40 * fit + 0.30 * m["demand"] + 0.15 * m["gap"] + 0.15 * m["outlier"]), 1)
        rows.append({**t, **m, "fit": round(fit, 1), "score": score})
    rows.sort(key=lambda x: x["score"], reverse=True)
    stamp = f"{datetime.now(IST):%Y%m%d-%H%M}"
    (BACKLOG_DIR / f"topics_raw_{stamp}.json").write_text(
        json.dumps({"created": now_ist(), "topics": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    write_backlog(select_top(rows, keep), len(rows), existing, stamp)


def select_top(rows: list[dict], keep: int, min_per_pillar: int = 3) -> list[dict]:
    """Best `keep` by score, with pillar balance: at most 40% from one pillar, at least 3 from each."""
    rows = sorted(rows, key=lambda x: x["score"], reverse=True)
    cap = math.ceil(keep * 0.4)
    top, per = [], {}
    for row in rows:
        if len(top) < keep and per.get(row["pillar"], 0) < cap:
            per[row["pillar"]] = per.get(row["pillar"], 0) + 1
            top.append(row)
    for pillar in PILLARS:
        extra = [r for r in rows if r["pillar"] == pillar and r not in top]
        while per.get(pillar, 0) < min_per_pillar and extra:
            # drop the lowest-scored topic from a pillar that can spare one
            spare = [r for r in reversed(top) if per[r["pillar"]] > min_per_pillar]
            if not spare:
                break
            top.remove(spare[0])
            per[spare[0]["pillar"]] -= 1
            top.append(extra.pop(0))
            per[pillar] = per.get(pillar, 0) + 1
    return sorted(top, key=lambda x: x["score"], reverse=True)


def rerank(raw_file: str, keep: int) -> None:
    """Re-select from a saved topics_raw_*.json (no new Gemini or YouTube calls). Rewrites this batch."""
    rows = json.loads((BACKLOG_DIR / raw_file).read_text(encoding="utf-8"))["topics"]
    stamp = f"{datetime.now(IST):%Y%m%d-%H%M}"
    write_backlog(select_top(rows, keep), len(rows), [], stamp)


def write_backlog(top: list[dict], total: int, existing: list[dict], stamp: str) -> None:
    if TOPICS_CSV.exists():
        TOPICS_CSV.rename(BACKLOG_DIR / f"topics_{stamp}.bak.csv")
    with TOPICS_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for old in existing:  # keep earlier topics (chosen / done ones especially)
            w.writerow({k: old.get(k, "") for k in CSV_FIELDS})
        for rank, row in enumerate(top, 1):
            w.writerow({**row, **row["scores"], "rank": rank, "key_sources": "; ".join(row["key_sources"]),
                        "status": "candidate"})
    (BACKLOG_DIR / "topics_analysis.md").write_text(_analysis_md(top, total), encoding="utf-8")
    print(f"\n  Saved backlog/topics.csv and backlog/topics_analysis.md ({len(top)} topics)\n")
    for rank, row in enumerate(top[:10], 1):
        print(f"  {rank:2}. [{row['score']}] {row['id']} {row['title_hinglish']}")


PILLAR_NAMES = {"india_inc": "🇮🇳 India Inc.", "paise_ka_system": "💳 Paise ka system",
                "big_events": "🏏 Big events", "global_tech": "🌍 Global tech", "dimaag_ka_khel": "🧠 Dimaag ka khel"}


def _fmt_views(n: int) -> str:
    if n >= 10_000_000:
        return f"{n / 10_000_000:.1f} cr"
    if n >= 100_000:
        return f"{n / 100_000:.1f} lakh"
    return f"{n:,}"


def _analysis_md(top: list[dict], total: int) -> str:
    out = [
        f"# Long-video topic analysis ({datetime.now(IST):%d %b %Y})",
        "",
        f"Gemini proposed {total} topics (with web search for what's current in India). Each was checked against "
        "YouTube search (Hindi results, long-form videos only) and scored out of 100:",
        "",
        "| Part | Weight | What it measures |",
        "|---|---|---|",
        "| **Fit** | 40% | Gemini's 1–5 scores for curiosity, evergreen value, how explainable and visual it is, and whether public data exists |",
        "| **Demand** | 30% | Median views of the top 10 existing Hindi videos (1 = under 30k … 5 = over 10 lakh) |",
        "| **Gap** | 15% | How old the most-watched video is, plus a bonus if fewer than 3 videos passed 1 lakh views |",
        "| **Outlier** | 15% | Best views-to-subscribers ratio: the topic pulled views beyond the channel's size |",
        "",
        "Limits: YouTube search is only a proxy for demand, and Gemini's scores are judgment calls. Treat the order as a "
        "starting point.",
        "",
        "**Your task:** pick the first **8** long-video topics (reply with their ids, e.g. T03, T11 ...). "
        "Mix pillars, and put 1–2 timely ones first.",
        "",
        "| # | Id | Topic | Pillar | Score | Fit | Demand | Gap | Outlier | Median views | Top video |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for rank, t in enumerate(top, 1):
        tv = (f"[{_fmt_views(t['top_video_views'])}, {t['top_video_age_months']} mo]({t['top_video_url']})"
              if t["top_video_url"] else "none")
        out.append(f"| {rank} | {t['id']} | {t['title_hinglish']} | {PILLAR_NAMES.get(t['pillar'], t['pillar'])} | "
                   f"**{t['score']}** | {t['fit']} | {t['demand']} | {t['gap']} | {t['outlier']} | "
                   f"{_fmt_views(t['median_views'])} | {tv} |")
    out += ["", "## Details", ""]
    for rank, t in enumerate(top, 1):
        out += [f"### {rank}. {t['id']}: {t['title_hinglish']}",
                f"- **Question:** {t['question']}",
                f"- **Angle:** {t['angle']}"]
        if t["why_now"]:
            out.append(f"- **Why now:** {t['why_now']}")
        out.append(f"- **Likely sources:** {'; '.join(t['key_sources'])}")
        if t.get("top_video"):
            v = t["top_video"]
            out.append(f"- **Biggest existing video:** \"{v['title']}\" by {v['channel']} "
                       f"({_fmt_views(v['views'])} views, {t['top_video_age_months']} months old)")
        out.append(f"- **YouTube search used:** `{t['yt_query']}` · strong videos (1 lakh+): {t['strong_videos']}")
        if t["notes"]:
            out.append(f"- ⚠️ {t['notes']}")
        out.append("")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lane", required=True)
    n = sub.add_parser("news", help="rank today's news for the Short")
    n.add_argument("--n", type=int, default=5)
    n.add_argument("--hours", type=int, default=30)
    n.add_argument("--ask", action="store_true", help="send the 5 picks to Telegram and wait for a choice")
    t = sub.add_parser("topics", help="build the long-video topic backlog")
    t.add_argument("--count", type=int, default=45)
    t.add_argument("--keep", type=int, default=30)
    t.add_argument("--rerank", metavar="RAW_JSON", help="re-select from a saved backlog/topics_raw_*.json")
    args = ap.parse_args()
    if args.lane == "news":
        run = discover_news(args.n, args.hours)
        if args.ask:
            choice = ask_pick(run)
            print(f"  Your pick: {choice if choice else ('skip' if choice == 0 else 'no answer')}")
    elif args.rerank:
        rerank(args.rerank, args.keep)
    else:
        discover_topics(args.count, args.keep)


if __name__ == "__main__":
    main()
