"""Visuals: one background clip per scene from Pixabay (free for commercial use, no attribution required).

    python -m pipeline.stages.visuals <run_id>

Searches Pixabay with each scene's `stock_query`. A clip must be relevant: at least half the
query's words appear in its tags, and foreign currency is rejected. Prefers vertical HD video,
never reuses a clip, and falls back to a matching vertical photo (slow zoom), then a shorter
query, then the plain brand background. Files go to visuals/, with credits in visuals.json.
"""
from __future__ import annotations

import argparse
import re
import time

import requests

from pipeline import config
from pipeline.common.runs import Run, open_run

VIDEO_API = "https://pixabay.com/api/videos/"
IMAGE_API = "https://pixabay.com/api/"


def _key() -> str:
    key = config.env("PIXABAY_API_KEY")
    if not key:
        raise SystemExit("PIXABAY_API_KEY is empty in .env")
    return key


RETRY_WAITS = (15, 45)  # seconds before the 2nd and 3rd try after a 429 / 5xx


def _get(url: str, **kw) -> requests.Response:
    """GET with up to 2 retries on Pixabay's temporary errors (429 Too Many Requests, 5xx)."""
    for wait in (*RETRY_WAITS, None):
        r = requests.get(url, **kw)
        if r.status_code not in (429, 500, 502, 503, 504) or wait is None:
            r.raise_for_status()
            return r
        r.close()
        wait = max(wait, int(r.headers.get("Retry-After", 0) or 0))
        print(f"    Pixabay {r.status_code}: waiting {wait}s and trying again...")
        time.sleep(wait)
    raise AssertionError("unreachable")


def _search_videos(q: str) -> list[dict]:
    r = _get(VIDEO_API, params={"key": _key(), "q": q, "per_page": 30, "safesearch": "true",
                                "video_type": "film"}, timeout=30)
    return r.json().get("hits", [])


STOP = {"and", "the", "with", "for", "from", "into", "indian", "india", "closeup", "close"}
FOREIGN = ("dollar", "euro", "usd", "pound", "yen", "bitcoin", "crypto", "american")


def _tag_words(tags: str, first: int = 8) -> set[str]:
    """Words of the first few tags only: Pixabay lists the main subject first, and later tags are often stuffed."""
    words = set(re.findall(r"[a-z]+", " ".join(tags.lower().split(",")[:first])))
    return words | {w[:-1] for w in words if w.endswith("s")} | {w + "s" for w in words}


def relevance(query: str, tags: str) -> float:
    """Share of the query's words that are whole words in the clip's tags (0..1). Foreign money scores 0."""
    tw = _tag_words(tags)
    if tw & set(FOREIGN) and not any(f in query.lower() for f in FOREIGN):
        return 0.0
    words = [w for w in re.findall(r"[a-z]+", query.lower()) if w not in STOP and len(w) > 2]
    if not words:
        return 0.5
    return sum(w in tw for w in words) / len(words)


MIN_RELEVANCE = 0.6  # 1 of 1, 2 of 2, 2 of 3 words


def _pick_video(hits: list[dict], used: set[int], query: str) -> tuple[dict, dict] | None:
    best, best_score = None, -1.0
    for h in hits:
        rel = relevance(query, h.get("tags", ""))
        if h["id"] in used or h.get("duration", 0) < 5 or rel < MIN_RELEVANCE:
            continue
        for size in ("large", "medium"):
            v = h["videos"].get(size) or {}
            if not v.get("url") or not v.get("width") or v.get("size", 0) > 80 * 1024 * 1024:
                continue
            vertical = v["height"] > v["width"]
            score = rel * 4 + (2 if vertical else 0) + min(v["height"], 1920) / 1920 + min(h.get("likes", 0), 200) / 200
            if score > best_score:
                best, best_score = (h, v), score
            break
    return best


def _image(q: str, used: set[int]) -> dict | None:
    r = _get(IMAGE_API, params={"key": _key(), "q": q, "per_page": 40, "safesearch": "true",
                                "orientation": "vertical", "image_type": "photo"}, timeout=30)
    hits = [h for h in r.json().get("hits", []) if h["id"] not in used and relevance(q, h.get("tags", "")) >= MIN_RELEVANCE]
    hits.sort(key=lambda h: (relevance(q, h.get("tags", "")), h.get("likes", 0)), reverse=True)
    return hits[0] if hits else None


def _download(url: str, path) -> bool:
    """Download one clip or photo. False (never a crash) if it still fails after the retries: the scene then
    tries its next option and, at worst, gets the plain brand background."""
    try:
        with _get(url, stream=True, timeout=120) as r:
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        return True
    except requests.RequestException as e:
        print(f"    Download failed, skipping this one: {e}")
        path.unlink(missing_ok=True)
        return False


def _subject(q: str) -> str:
    words = [w for w in re.findall(r"[a-z]+", q.lower()) if w not in STOP and len(w) > 2]
    return words[0] if words else ""


def _queries(q: str) -> list[str]:
    """The full query, then shorter ones that still contain its subject (first real word): 'gold bars closeup'
    must not shrink to 'bars closeup', which matched a cocktail bar on 2026-12-11."""
    words = q.split()
    subject = _subject(q)
    short = [qq for qq in (" ".join(words[:2]), " ".join(words[-2:])) if not subject or subject in qq.lower().split()]
    return list(dict.fromkeys([q, *short]))


def visuals(run: Run) -> list[dict]:
    script = run.read_json("script.json")
    vdir = run.path / "visuals"
    vdir.mkdir(exist_ok=True)
    run.set_stage("visuals", "running")
    used: set[int] = set()
    out = []
    for s in script["scenes"]:
        q = s["visual"]["stock_query"].strip() or s["on_screen"]
        item = None
        for qq in _queries(q):  # a matching video, else a matching photo, then a shorter query
            picked = _pick_video(_search_videos(qq), used, qq)
            if picked:
                h, v = picked
                path = vdir / f"{s['id']}.mp4"
                if not _download(v["url"], path):
                    used.add(h["id"])
                    continue
                item = {"scene": s["id"], "kind": "video", "file": f"visuals/{path.name}", "query": qq,
                        "pixabay_id": h["id"], "page": h["pageURL"], "user": h.get("user", ""),
                        "tags": h.get("tags", ""), "width": v["width"], "height": v["height"],
                        "duration": h.get("duration")}
                used.add(h["id"])
                break
            h = _image(qq, used)
            if h:
                path = vdir / f"{s['id']}.jpg"
                if not _download(h["largeImageURL"], path):
                    used.add(h["id"])
                    continue
                item = {"scene": s["id"], "kind": "image", "file": f"visuals/{path.name}", "query": qq,
                        "pixabay_id": h["id"], "page": h["pageURL"], "user": h.get("user", ""),
                        "tags": h.get("tags", "")}
                used.add(h["id"])
                break
        if not item:
            item = {"scene": s["id"], "kind": "none", "file": "", "query": q}
        out.append(item)
        print(f"  {s['id']}: {item['kind']:5} '{item['query']}' tags: {item.get('tags', '')[:60]}")
    run.write_json("visuals.json", out)
    run.set_stage("visuals", "done", clips=sum(i["kind"] != "none" for i in out))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    visuals(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
