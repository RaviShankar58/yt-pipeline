"""Fetch a source page as plain text, and find a quoted sentence in it.

Used before fact-checking: the pipeline opens every source itself, saves a text
snapshot in the run folder (sources/), and checks whether the researcher's quote is
really on the page. The fact-checker then gets the matching passage as evidence.
"""
from __future__ import annotations

import hashlib
import io
import re
import unicodedata
from dataclasses import dataclass, field

import requests

UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/130.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
}
MAX_PDF_PAGES = 250
MAX_BYTES = 40 * 1024 * 1024


@dataclass
class Page:
    url: str
    ok: bool
    status: int | None = None
    final_url: str = ""
    kind: str = ""            # html | pdf | other
    text: str = ""
    error: str = ""
    meta: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return hashlib.sha1(self.url.encode()).hexdigest()[:12]


def fetch(url: str, timeout: int = 30) -> Page:
    try:
        r = requests.get(url, headers=UA, timeout=timeout, allow_redirects=True, stream=True)
        content = r.raw.read(MAX_BYTES + 1, decode_content=True)
    except requests.RequestException as e:
        return Page(url, False, error=f"{type(e).__name__}: {e}"[:300])
    page = Page(url, r.ok, r.status_code, r.url)
    if not r.ok:
        page.error = f"HTTP {r.status_code}"
        return page
    ctype = r.headers.get("content-type", "").lower()
    try:
        if "pdf" in ctype or content[:5] == b"%PDF-":
            page.kind, page.text = "pdf", _pdf_text(content)
        elif "html" in ctype or "xml" in ctype or not ctype:
            page.kind, page.text = "html", _html_text(content, r.encoding or "utf-8")
        else:
            page.kind, page.ok, page.error = "other", False, f"unsupported content-type {ctype}"
    except Exception as e:  # noqa: BLE001 — a broken page shouldn't stop the run
        page.ok, page.error = False, f"parse error: {type(e).__name__}: {e}"[:300]
    if page.ok and len(page.text) < 200:
        page.ok, page.error = False, "page has almost no readable text (paywall, script-only or blocked)"
    return page


def _html_text(content: bytes, encoding: str) -> str:
    import trafilatura

    html = content.decode(encoding, errors="replace")
    text = trafilatura.extract(html, include_tables=True, include_comments=False, favor_recall=True) or ""
    if len(text) < 500:  # article extractor missed it: fall back to all visible text
        text = trafilatura.html2txt(html) or text
    return text


def _pdf_text(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    parts = []
    for i, p in enumerate(reader.pages):
        if i >= MAX_PDF_PAGES:
            break
        parts.append(f"[page {i + 1}]\n{p.extract_text() or ''}")
    return "\n".join(parts)


# ----------------------------------------------------------------------------
# Quote matching
# ----------------------------------------------------------------------------
_TRANS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " ",
                        "₹": "rs ", "…": "..."})


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(_TRANS).lower()
    s = re.sub(r"\brs\.?\s*", "rs ", s)
    return re.sub(r"\s+", " ", s).strip()


def find_quote(quote: str, text: str, window: int = 700) -> tuple[int, str]:
    """Return (match score 0-100, passage around the best match from the ORIGINAL text)."""
    from rapidfuzz import fuzz

    q, t = normalize(quote), normalize(text)
    if not q or not t:
        return 0, ""
    if q in t:
        score, start, end = 100, t.index(q), t.index(q) + len(q)
    else:
        al = fuzz.partial_ratio_alignment(q, t)
        score, start, end = int(round(al.score)), al.dest_start, al.dest_end
    # Map the position back approximately (normalised text is close in length to the original).
    ratio = len(text) / max(len(t), 1)
    a = max(0, int(start * ratio) - window)
    b = min(len(text), int(end * ratio) + window)
    return score, text[a:b].strip()
