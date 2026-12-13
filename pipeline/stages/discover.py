"""Discover: find what to make.

    python -m pipeline.stages.discover news                 # today's top 5 news stories for the Short
    python -m pipeline.stages.discover news --ask           # ...and ask the owner on Telegram which one
    python -m pipeline.stages.discover topics --count 45    # score long-video topics -> backlog/

News lane (v2, English, global): code collects the signals: world headlines (Google News, BBC,
Al Jazeera, Reuters, NASA Earth Observatory, GDACS alerts; Reddit when it lets us in), Wikipedia's
most-viewed pages, famous events on this date, Google Trends (US, UK, India) and YouTube's most
popular videos. Gemini shortlists 10 stories (news and evergreen); the pipeline measures how much
each one is watched on YouTube; the best 5 by combined score -> runs/<date>_discover_news/
candidates.json (+ .md), optionally sent to Telegram to choose.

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


def _gn_topic(topic: str, edition: str = "US") -> str:
    """A Google News section feed (WORLD, SCIENCE, BUSINESS, NATION) for an English edition."""
    hl = {"US": "en-US", "IN": "en-IN", "GB": "en-GB"}[edition]
    return f"https://news.google.com/rss/headlines/section/topic/{topic}?hl={hl}&gl={edition}&ceid={edition}:en"


def _gn_search(q: str) -> str:
    return f"https://news.google.com/rss/search?q={q}+when:1d&hl=en-US&gl=US&ceid=US:en"


# World headlines (v2: English, global stories). Reddit usually refuses automated readers (403/429):
# it stays in the list and is skipped quietly when it fails.
FEEDS = [
    ("Google News World", _gn_topic("WORLD", "US")),
    ("Google News World (India)", _gn_topic("WORLD", "IN")),
    ("Google News India", _gn_topic("NATION", "IN")),
    ("Google News Science", _gn_topic("SCIENCE", "US")),
    ("Google News Business", _gn_topic("BUSINESS", "US")),
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("Reuters", _gn_search("site:reuters.com+world")),
    ("NASA Earth Observatory", "https://earthobservatory.nasa.gov/feeds/earth-observatory.rss"),
    ("GDACS disaster alerts", "https://www.gdacs.org/xml/rss.xml"),
    ("Reddit r/worldnews", "https://www.reddit.com/r/worldnews/top/.rss?t=day"),
    ("Reddit r/geopolitics", "https://www.reddit.com/r/geopolitics/top/.rss?t=day"),
    ("Reddit r/todayilearned", "https://www.reddit.com/r/todayilearned/top/.rss?t=day"),
]
SRC_KEYS = ("source", "publisher", "publisher_url", "title", "link", "published")
OPTIONAL_SOURCES = {"Reddit r/worldnews", "Reddit r/geopolitics", "Reddit r/todayilearned"}
TRENDS_GEOS = ["US", "GB", "IN"]
TRENDS_RSS = "https://trends.google.com/trending/rss?geo={geo}"
WIKI_TOP = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{d:%Y/%m/%d}"
WIKI_ONTHISDAY = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/{d:%m/%d}"
WIKI_UA = {"User-Agent": "news-digest-script/1.0 (personal, non-commercial)"}
YT_POPULAR = [(r, c) for r in ("US", "GB", "IN") for c in ("25", "27", "28")]  # News, Education, Sci & Tech

NOISE = re.compile(
    r"live updates|\blive:|\bLIVE\b|horoscope|quiz|crossword|wordle|photos:|in pics|watch:|video:|"
    r"stocks? to (buy|watch)|target price|buy or sell|share price (today|live)|stock market today|"
    r"\b(sensex|nifty|dow|s&p 500|nasdaq)\b.{0,40}\b(points|closes|ends|opens|today)\b|"
    r"\b(vs\.?|v)\b.{0,30}\b(score|highlights|prediction)\b|green (earthquake|flood|cyclone|tropical)",
    re.I,
)
WIKI_SKIP = re.compile(r"^(Main_Page|Special:|Wikipedia:|Portal:|File:|Help:|Template:|Category:|Talk:|User:|-$)"
                       r"|^(XXX|Cleopatra|Bible|Deaths_in_)", re.I)


# =============================================================================
# News lane (daily Short)
# =============================================================================
def _get_feed(url: str, retry: bool = True):
    import feedparser

    for attempt in range(3):
        r = requests.get(url, headers=UA, timeout=25)
        if r.status_code == 429 and retry and attempt < 2:  # Google News rate limit: wait and retry
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        return feedparser.parse(r.content)
    return feedparser.parse(b"")


def fetch_news(hours: int = 30) -> tuple[list[dict], dict[str, int]]:
    """World headlines from the last `hours`, near-duplicates merged. Also returns how many each source gave."""
    from rapidfuzz import fuzz

    now = time.time()
    items: list[dict] = []
    per_source: dict[str, int] = {}
    for source, url in FEEDS:
        optional = source in OPTIONAL_SOURCES
        try:
            feed = _get_feed(url, retry=not optional)
        except requests.RequestException as e:
            per_source[source] = 0
            if not optional:
                print(f"  ! {source}: {str(e)[:120]}")
            continue
        if "news.google.com" in url:
            time.sleep(1.5)  # be gentle with Google News
        n = 0
        for e in feed.entries:
            title = html.unescape(e.get("title", "")).strip()
            publisher, publisher_url = source, ""
            if "news.google.com" in url:
                m = re.search(r"\s+-\s+([^-]+)$", title)  # " - Publisher" at the end
                publisher = ((e.get("source") or {}).get("title") or (m.group(1) if m else "")).strip()
                publisher_url = (e.get("source") or {}).get("href", "")  # the publisher's site (the link is a redirect)
                title = re.sub(r"\s+-\s+[^-]+$", "", title)
                summary = ""
            else:
                summary = re.sub(r"<[^>]+>", " ", html.unescape(e.get("summary", "")))
                summary = re.sub(r"\s+", " ", summary).strip()[:220]
            if source.startswith("GDACS") and not re.search(r"\b(orange|red)\b", title, re.I):
                continue  # only serious alerts
            pub = e.get("published_parsed") or e.get("updated_parsed")
            age_h = (now - time.mktime(pub)) / 3600 if pub else None
            max_h = hours * 3 if source.startswith(("NASA", "GDACS")) else hours  # slower feeds
            if not title or (age_h is not None and age_h > max_h) or NOISE.search(title):
                continue
            n += 1
            items.append({"source": source, "publisher": publisher, "publisher_url": publisher_url,
                          "title": title, "summary": summary,
                          "link": e.get("link", ""), "hours_ago": round(age_h, 1) if age_h is not None else None,
                          "published": time.strftime("%Y-%m-%dT%H:%M:%SZ", pub) if pub else ""})
        per_source[source] = n

    items.sort(key=lambda x: x["hours_ago"] if x["hours_ago"] is not None else 99)
    kept: list[dict] = []
    for it in items:
        for k in kept:
            if fuzz.token_set_ratio(it["title"].lower(), k["title"].lower()) >= 88:
                k["also"].append({key: it[key] for key in SRC_KEYS})
                break
        else:
            kept.append({**it, "also": []})
    return kept, per_source


def fetch_trends() -> list[dict]:
    """Google Trends 'trending now' in the US, UK and India (top searches, all topics)."""
    out = []
    for geo in TRENDS_GEOS:
        try:
            feed = _get_feed(TRENDS_RSS.format(geo=geo))
        except requests.RequestException as e:
            print(f"  ! Google Trends {geo}: {e}")
            continue
        out += [{"geo": geo, "term": e.get("title", ""), "traffic": e.get("ht_approx_traffic", ""),
                 "news": e.get("ht_news_item_title", "")} for e in feed.entries[:15]]
    return out


def fetch_wiki_top(n: int = 40) -> list[dict]:
    """Wikipedia's most-viewed English pages (yesterday, or the day before if yesterday isn't out yet)."""
    for back in (1, 2):
        d = datetime.now(timezone.utc) - timedelta(days=back)
        try:
            r = requests.get(WIKI_TOP.format(d=d), headers=WIKI_UA, timeout=20)
        except requests.RequestException as e:
            print(f"  ! Wikipedia most-viewed: {e}")
            return []
        if r.status_code == 200:
            arts = r.json()["items"][0]["articles"]
            out = [{"title": a["article"].replace("_", " "), "views": a["views"], "date": f"{d:%Y-%m-%d}",
                    "link": f"https://en.wikipedia.org/wiki/{a['article']}"}
                   for a in arts if not WIKI_SKIP.search(a["article"])]
            return out[:n]
    return []


def fetch_on_this_day(days_ahead: int = 1) -> list[dict]:
    """Famous events on today's (and tomorrow's) date in history, from Wikipedia's 'selected anniversaries'."""
    out = []
    today = datetime.now(IST)
    for k in range(days_ahead + 1):
        d = today + timedelta(days=k)
        try:
            r = requests.get(WIKI_ONTHISDAY.format(d=d), headers=WIKI_UA, timeout=20)
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"  ! Wikipedia on this day: {e}")
            continue
        for ev in r.json().get("selected", []):
            year = ev.get("year")
            page = (ev.get("pages") or [{}])[0]
            out.append({"date": f"{d:%d %b}", "year": year, "years_ago": d.year - year if year else None,
                        "text": ev.get("text", ""),
                        "link": (page.get("content_urls", {}).get("desktop", {}) or {}).get("page", "")})
    return out


def fetch_youtube_popular(yt) -> list[dict]:
    """Most popular videos today in the US, UK and India (News, Education, Science & Tech): 1 unit a call."""
    out, seen = [], set()
    for region, cat in YT_POPULAR:
        try:
            resp = yt.videos().list(part="snippet,statistics", chart="mostPopular", regionCode=region,
                                    videoCategoryId=cat, maxResults=10).execute()
        except Exception:  # noqa: BLE001 — some region/category charts don't exist
            continue
        for v in resp.get("items", []):
            if v["id"] in seen:
                continue
            seen.add(v["id"])
            out.append({"region": region, "category": cat, "title": v["snippet"]["title"],
                        "channel": v["snippet"]["channelTitle"],
                        "views": int(v.get("statistics", {}).get("viewCount", 0) or 0)})
    return out


INTEREST_BANDS = [50_000, 200_000, 1_000_000, 3_000_000]  # views on the top 5 recent videos -> 1..5
INTEREST_BANDS_EVERGREEN = [500_000, 2_000_000, 10_000_000, 30_000_000]  # top 5 of the last year


def youtube_interest(yt, query: str, days: int = 7, bands: list[int] = INTEREST_BANDS) -> dict:
    """How much is this being watched on YouTube? Views of the top videos for the query in the last `days`
    (worldwide, English). 100 units a search."""
    from pipeline.common import youtube

    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    resp = yt.search().list(part="id", q=query, type="video", order="relevance", publishedAfter=after,
                            relevanceLanguage="en", maxResults=20).execute()
    vids = youtube.video_details(yt, [i["id"]["videoId"] for i in resp.get("items", []) if i["id"].get("videoId")])
    vids.sort(key=lambda v: v["views"], reverse=True)
    top5 = sum(v["views"] for v in vids[:5])
    top = vids[0] if vids else None
    return {"query": query, "days": days, "videos": len(vids), "top5_views": top5, "score": _band(top5, bands),
            "top_video": {"title": top["title"], "channel": top["channel"], "views": top["views"],
                          "url": f"https://youtu.be/{top['id']}"} if top else None}


PICK_SCORES = ["curiosity", "global_interest", "clear_story", "visual", "evergreen", "safety"]
MAX_TOTAL = 5 * len(PICK_SCORES) + 5 + 1  # + YouTube interest (/5) + 1 for a Google Trends match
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
                    "hook_question": {"type": "string"},
                    "family": {"type": "string", "enum": ["geopolitics", "natural", "history", "business", "viral"]},
                    "kind": {"type": "string", "enum": ["news", "evergreen"]},
                    "story_angle": {"type": "string"},
                    "format_hint": {"type": "string", "enum": ["map", "character", "mixed"]},
                    "places": {"type": "array", "items": {"type": "string"}},
                    "yt_query": {"type": "string"},
                    "trends_match": {"type": "string"},
                    "scores": {"type": "object", "properties": {k: {"type": "integer"} for k in PICK_SCORES},
                               "required": PICK_SCORES},
                    "related_long_topic": {"type": "string"},
                    "risk_notes": {"type": "string"},
                },
                "required": ["item_ids", "headline", "what_happened", "hook_question", "family", "kind",
                             "story_angle", "format_hint", "places", "yt_query", "trends_match", "scores",
                             "related_long_topic", "risk_notes"],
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


PER_SOURCE = 30  # newest headlines kept per source, so the big feeds don't crowd out the rest


def gather_signals(hours: int = 30, max_items: int = 300) -> dict:
    """Everything the ranker sees, collected by code (no AI): headlines, Wikipedia most-viewed, on this day,
    Google Trends, YouTube most popular. Every source is optional: a failing one is reported and skipped."""
    from pipeline.common import youtube

    per: dict[str, int] = {}
    news, per_source = fetch_news(hours)
    items = []
    for it in news:  # already newest first
        per[it["source"]] = per.get(it["source"], 0) + 1
        if per[it["source"]] <= PER_SOURCE:
            items.append({**it, "type": "news"})
    items = items[:max_items]
    for w in fetch_wiki_top():
        items.append({"type": "wiki_top", "source": "Wikipedia most-viewed", "publisher": "Wikipedia",
                      "title": w["title"], "summary": f"{w['views']:,} views on {w['date']}", "link": w["link"],
                      "hours_ago": None, "published": "", "also": []})
    for ev in fetch_on_this_day():
        items.append({"type": "on_this_day", "source": "On this day", "publisher": "Wikipedia",
                      "title": f"{ev['date']} {ev['year']} ({ev['years_ago']} years ago): {ev['text']}",
                      "summary": "", "link": ev["link"], "hours_ago": None, "published": "", "also": []})
    for i, it in enumerate(items, 1):
        it["id"] = i
    trends = fetch_trends()
    yt, popular = None, []
    try:
        yt = youtube.client(interactive=False)
        popular = fetch_youtube_popular(yt)
    except Exception as e:  # noqa: BLE001
        print(f"  ! YouTube unavailable, ranking without it: {str(e)[:150]}")
    counts = {**per_source, "Wikipedia most-viewed": sum(i["type"] == "wiki_top" for i in items),
              "On this day": sum(i["type"] == "on_this_day" for i in items),
              "Google Trends": len(trends), "YouTube most popular": len(popular)}
    return {"items": items, "trends": trends, "popular": popular, "counts": counts, "yt": yt}


def _signal_line(it: dict) -> str:
    if it["type"] == "news":
        age = f", {it['hours_ago']}h ago" if it["hours_ago"] is not None else ""
        src = it["publisher"] or it["source"]
        return f"[{it['id']}] ({src}{age}) {it['title']}" + (f" — {it['summary']}" if it["summary"] else "")
    if it["type"] == "wiki_top":
        return f"[{it['id']}] (Wikipedia most-viewed, {it['summary']}) {it['title']}"
    return f"[{it['id']}] (On this day) {it['title']}"


def discover_news(n: int = 5, hours: int = 30, shortlist: int = 10) -> "Run":
    sig = gather_signals(hours)
    items, trends, popular, yt = sig["items"], sig["trends"], sig["popular"], sig["yt"]
    print("  Signals: " + ", ".join(f"{k} {v}" for k, v in sig["counts"].items()))
    if not any(it["type"] == "news" for it in items):
        raise SystemExit("No headlines found: check the internet connection or the feeds.")
    prompt = prompts.load(
        "news_ranker", TODAY=f"{datetime.now(IST):%Y-%m-%d}", N=shortlist,
        RECENT="\n".join(f"- {t}" for t in recent_titles()) or "- (none yet)",
        TRENDS="\n".join(f"- [{t['geo']}] {t['term']} ({t['traffic']} searches) — {t['news']}" for t in trends)
        or "- (unavailable)",
        YOUTUBE="\n".join(f"- [{p['region']}] {p['title']} ({p['channel']}, {_fmt_views(p['views'])} views)"
                          for p in popular[:45]) or "- (unavailable)",
        ITEMS="\n".join(_signal_line(it) for it in items))
    run = new_run("discover", "news")
    run.write_json("headlines.json", items)
    run.write_json("signals.json", {"trends": trends, "youtube_popular": popular, "counts": sig["counts"]})
    run.set_stage("discover", "running")
    r = ask_gemini(prompt, system="You are a sharp, careful story editor for a world-explainer channel.",
                   search=False, schema=RANK_SCHEMA, stage="discover_news", run=run)

    by_id = {it["id"]: it for it in items}
    picks = []
    for p in r.data["picks"][:shortlist]:
        srcs = []
        for i in p["item_ids"]:
            it = by_id.get(i)
            if it:
                srcs += [{key: it.get(key, "") for key in SRC_KEYS}] + it["also"]
        evergreen = p["kind"] == "evergreen"
        interest = {"score": 0, "top5_views": 0, "videos": 0, "query": p["yt_query"], "top_video": None,
                    "days": 365 if evergreen else 7}
        if yt and p["yt_query"].strip():
            try:
                interest = youtube_interest(yt, p["yt_query"], days=365 if evergreen else 7,
                                            bands=INTEREST_BANDS_EVERGREEN if evergreen else INTEREST_BANDS)
            except Exception as e:  # noqa: BLE001 — quota or network
                print(f"  ! YouTube interest failed for '{p['yt_query']}': {str(e)[:120]}")
        trend_bonus = 1 if p["trends_match"].strip() else 0
        p.update(sources=srcs, interest=interest, trend_bonus=trend_bonus,
                 total=sum(p["scores"].values()) + interest["score"] + trend_bonus)
        if p["scores"]["safety"] >= 3:
            picks.append(p)
    picks.sort(key=lambda x: x["total"], reverse=True)
    picks = picks[:n]
    for rank, p in enumerate(picks, 1):
        p["rank"] = rank
    run.write_json("candidates.json", {"created": now_ist(), "hours": hours, "picks": picks, "trends": trends,
                                       "counts": sig["counts"]})
    run.write_file("candidates.md", _candidates_md(picks))
    run.set_stage("discover", "done", picks=len(picks), backend=r.backend)
    print(f"\n  Saved {run.path.relative_to(config.ROOT)}/candidates.md\n")
    for p in picks:
        print(f"  {p['rank']}. [{p['total']}/{MAX_TOTAL}] {p['hook_question']}  ({p['family']}, {p['kind']}, "
              f"{p['format_hint']})\n"
              f"     YouTube ({p['interest']['days']}d): {_fmt_views(p['interest']['top5_views'])} views "
              f"('{p['interest']['query']}')" + (f" · Trends: {p['trends_match']}" if p["trends_match"] else ""))
    return run


FAMILY_ICONS = {"geopolitics": "🌍", "natural": "🌀", "history": "📜", "business": "💰", "viral": "🔥"}


def ask_pick(run, wait_min: int | None = None) -> int | None:
    """Send the candidates to Telegram; return the rank the owner tapped (0 = skip, None = no answer)."""
    from pipeline.review import telegram

    wait_min = wait_min if wait_min is not None else int(config.env("SHORTS_PICK_WAIT_MIN", "60"))
    picks = run.read_json("candidates.json")["picks"]
    lines = [f"🗞️ Today's Short: pick a story (waiting {wait_min} min)\n"]
    for p in picks:
        q = p.get("hook_question") or p.get("why_question", "")
        lines.append(f"{p['rank']}. {FAMILY_ICONS.get(p.get('family', ''), '•')} {q}\n"
                     f"   {p['headline']}\n"
                     f"   {p.get('format_hint', '?')} video · {p.get('kind', 'news')} · score {p['total']}/{MAX_TOTAL}"
                     f" · YouTube: {_fmt_views(p['interest']['top5_views'])} views"
                     + (f" · 🔥 Trends: {p['trends_match']}" if p["trends_match"] else ""))
    choice = telegram.ask_choice("\n\n".join(lines), len(picks), wait_s=wait_min * 60)
    data = run.read_json("candidates.json")
    data["chosen"] = choice
    data["chosen_at"] = now_ist()
    run.write_json("candidates.json", data)
    return choice


def _candidates_md(picks: list[dict]) -> str:
    out = [f"# Today's Short candidates ({datetime.now(IST):%d %b %Y})", "",
           f"Score out of {MAX_TOTAL} = Gemini's curiosity + global interest + clear story + visual + evergreen + "
           "safety (each /5) + YouTube interest (/5; last 7 days for news, last year for evergreen) "
           "+ 1 if it matches a Google Trends search.", ""]
    for p in picks:
        s, it = p["scores"], p["interest"]
        out += [
            f"## {p['rank']}. {FAMILY_ICONS.get(p['family'], '')} {p['hook_question']}",
            f"**{p['headline']}**  ",
            f"{p['family']} · {p['kind']} · {p['format_hint']} video · places: {', '.join(p['places']) or '-'}  ",
            f"Score {p['total']}/{MAX_TOTAL} (" + ", ".join(f"{k.replace('_', ' ')} {s[k]}" for k in PICK_SCORES)
            + f", YouTube {it['score']}, trends +{p['trend_bonus']})",
            "",
            f"- **What happened:** {p['what_happened']}",
            f"- **Story angle:** {p['story_angle']}",
            f"- **YouTube, last {it.get('days', 7)} days** (`{it['query']}`): {_fmt_views(it['top5_views'])} views on "
            "the top 5 videos"
            + (f"; biggest: [{it['top_video']['title']}]({it['top_video']['url']}) "
               f"({_fmt_views(it['top_video']['views'])})" if it.get("top_video") else ""),
        ]
        if p["trends_match"]:
            out.append(f"- **🔥 Google Trends:** {p['trends_match']}")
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
