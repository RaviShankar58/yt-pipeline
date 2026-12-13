"""YouTube Data API: sign-in (OAuth, desktop app) and uploads.

First run opens a browser to sign in with the Google account that owns the
channel; the token is saved to secrets/youtube_token.json for later runs.
"""
from __future__ import annotations

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from pipeline import config

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",           # edit videos: privacy, thumbnails, metadata
    "https://www.googleapis.com/auth/youtube.force-ssl",  # captions
]
CATEGORY_EDUCATION = "27"


def get_credentials(interactive: bool = True) -> Credentials:
    token_path = config.YOUTUBE_TOKEN
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not interactive:
            raise RuntimeError("YouTube sign-in needed: run `python -m pipeline.stages.publish --login`")
        if not config.YOUTUBE_CLIENT_SECRET.exists():
            raise FileNotFoundError(
                f"Missing {config.YOUTUBE_CLIENT_SECRET}. Download the OAuth 'Desktop app' client "
                "JSON from Google Cloud and save it there (see SETUP.md, step B5)."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(config.YOUTUBE_CLIENT_SECRET), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent")
    token_path.parent.mkdir(exist_ok=True)
    token_path.write_text(creds.to_json())
    token_path.chmod(0o600)
    return creds


def client(interactive: bool = True):
    return build("youtube", "v3", credentials=get_credentials(interactive), cache_discovery=False)


def my_channel(yt) -> dict:
    resp = yt.channels().list(part="snippet,status", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("This Google account has no YouTube channel yet.")
    return items[0]


def upload_private(
    yt,
    video_path: Path,
    *,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    language: str = "en",
    category_id: str = CATEGORY_EDUCATION,
) -> str:
    """Upload a video as PRIVATE. Returns the video id. Publishing is a separate, approved step."""
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags or [],
            "categoryId": category_id,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  upload {int(status.progress() * 100)}%")
    return response["id"]


# --------------------------------------------------------------------------
# Search and stats (topic scoring). Quota: search.list has its own bucket of
# 100 calls a day; videos.list and channels.list cost 1 unit per call (≤50 ids).
# --------------------------------------------------------------------------
def search_video_ids(yt, query: str, *, max_results: int = 15, region: str = "IN",
                     language: str = "hi") -> list[str]:
    resp = yt.search().list(
        part="id", q=query, type="video", maxResults=max_results,
        regionCode=region, relevanceLanguage=language, order="relevance",
    ).execute()
    return [i["id"]["videoId"] for i in resp.get("items", []) if i.get("id", {}).get("videoId")]


def video_details(yt, ids: list[str]) -> list[dict]:
    out = []
    for i in range(0, len(ids), 50):
        resp = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for v in resp.get("items", []):
            out.append({
                "id": v["id"],
                "title": v["snippet"]["title"],
                "channel_id": v["snippet"]["channelId"],
                "channel": v["snippet"]["channelTitle"],
                "published": v["snippet"]["publishedAt"],
                "views": int(v.get("statistics", {}).get("viewCount", 0) or 0),
                "duration_s": iso_duration_s(v.get("contentDetails", {}).get("duration", "")),
            })
    return out


def channel_subscribers(yt, channel_ids: list[str]) -> dict[str, int | None]:
    out: dict[str, int | None] = {}
    ids = list(dict.fromkeys(channel_ids))
    for i in range(0, len(ids), 50):
        resp = yt.channels().list(part="statistics", id=",".join(ids[i:i + 50])).execute()
        for c in resp.get("items", []):
            st = c.get("statistics", {})
            out[c["id"]] = None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0) or 0)
    return out


def iso_duration_s(d: str) -> int:
    import re
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return days * 86400 + h * 3600 + mi * 60 + s


# --------------------------------------------------------------------------
# Going live. videos.update replaces the whole `status` part, so we read the
# current status first and send every mutable field back.
# --------------------------------------------------------------------------
def set_status(yt, video_id: str, *, privacy: str, publish_at: str | None = None,
               synthetic: bool | None = None) -> dict:
    cur = yt.videos().list(part="status", id=video_id).execute()["items"][0]["status"]
    status = {
        "privacyStatus": privacy,
        "embeddable": cur.get("embeddable", True),
        "license": cur.get("license", "youtube"),
        "publicStatsViewable": cur.get("publicStatsViewable", True),
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status["privacyStatus"] = "private"   # YouTube requires private + publishAt for scheduling
        status["publishAt"] = publish_at
    if synthetic is not None:
        status["containsSyntheticMedia"] = synthetic
    try:
        return yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()["status"]
    except Exception as e:  # noqa: BLE001 — retry without the AI-disclosure field if the API rejects it
        if "containsSyntheticMedia" in status and "containsSyntheticMedia" in str(e):
            status.pop("containsSyntheticMedia")
            return yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()["status"]
        raise
