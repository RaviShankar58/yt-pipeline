"""Telegram: send things to the owner and wait for Approve / Reject.

The bot only talks to TELEGRAM_CHAT_ID (the owner's chat) and ignores everyone else.
"""
from __future__ import annotations

import json
import re
import secrets
import time
from pathlib import Path

import requests

from pipeline import config


def _api(method: str) -> str:
    token = config.env("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is empty in .env")
    return f"https://api.telegram.org/bot{token}/{method}"


def _chat() -> str:
    chat = config.env("TELEGRAM_CHAT_ID")
    if not chat:
        raise SystemExit("TELEGRAM_CHAT_ID is empty: run `python -m pipeline.selftest telegram`")
    return chat


NET_ERRORS = (requests.ConnectionError, requests.Timeout)  # includes SSL errors and "connection reset"
SEND_WAITS = (5, 15)  # seconds before the 2nd and 3rd try of a send
POLL_PAUSE = 10       # seconds to pause after a failed poll while waiting for a tap


def redact(text: str) -> str:
    """Hide the bot token, which request errors include in the URL."""
    return re.sub(r"bot\d+:[\w-]+", "bot<token>", text)


def _post(method: str, **kw) -> requests.Response:
    """POST with up to 2 retries on network errors (a dropped connection must not kill the run)."""
    for wait in (*SEND_WAITS, None):
        try:
            return requests.post(_api(method), **kw)
        except NET_ERRORS as e:
            if wait is None:
                raise
            print(f"  Telegram {method}: {redact(str(e))[:120]}... trying again in {wait}s")
            time.sleep(wait)
    raise AssertionError("unreachable")


def _ok(r: requests.Response) -> dict:
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram error: {data.get('description')}")
    return data["result"]


def send_text(text: str, buttons: list[list[dict]] | None = None) -> dict:
    body = {"chat_id": _chat(), "text": text, "disable_web_page_preview": True}
    if buttons:
        body["reply_markup"] = {"inline_keyboard": buttons}
    return _ok(_post("sendMessage", json=body, timeout=30))


def send_audio(path: Path, title: str = "") -> dict:
    with open(path, "rb") as f:
        return _ok(_post("sendAudio", data={"chat_id": _chat(), "title": title, "caption": title},
                                 files={"audio": (path.name, f)}, timeout=120))


def send_photo(path: Path, caption: str = "") -> dict:
    """An image as a photo (Telegram compresses it; for looking at)."""
    with open(path, "rb") as f:
        return _ok(_post("sendPhoto", data={"chat_id": _chat(), "caption": caption[:1024]},
                         files={"photo": (path.name, f)}, timeout=120))


def send_document(path: Path, caption: str = "") -> dict:
    """A file as it is (no compression; e.g. a logo to upload in YouTube Studio)."""
    with open(path, "rb") as f:
        return _ok(_post("sendDocument", data={"chat_id": _chat(), "caption": caption[:1024]},
                         files={"document": (path.name, f)}, timeout=120))


def send_video(path: Path, caption: str, buttons: list[list[dict]] | None = None) -> dict:
    data = {"chat_id": _chat(), "caption": caption[:1024], "supports_streaming": "true"}
    if buttons:
        data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
    for wait in (*SEND_WAITS, None):  # the file is reopened for each try
        try:
            with open(path, "rb") as f:
                return _ok(requests.post(_api("sendVideo"), data=data, files={"video": (path.name, f)}, timeout=600))
        except NET_ERRORS as e:
            if wait is None:
                raise
            print(f"  Telegram sendVideo: {redact(str(e))[:120]}... trying again in {wait}s")
            time.sleep(wait)
    raise AssertionError("unreachable")


def _updates(offset: int | None, timeout: int = 50) -> list[dict]:
    params = {"timeout": timeout, "allowed_updates": json.dumps(["message", "callback_query"])}
    if offset is not None:
        params["offset"] = offset
    return _ok(requests.get(_api("getUpdates"), params=params, timeout=timeout + 15))


def _poll(offset: int | None, timeout: int = 50) -> list[dict]:
    """One poll inside a wait loop. A network error means "no news yet" (pause and poll again until the
    deadline), not a crash: on 2026-12-11 one SSL error killed the wait for the video approval."""
    try:
        return _updates(offset, timeout)
    except NET_ERRORS as e:
        print(f"  Telegram poll failed ({redact(str(e))[:100]}...), polling again in {POLL_PAUSE}s")
        time.sleep(POLL_PAUSE)
        return []


def _latest_offset() -> int | None:
    for wait in (*SEND_WAITS, None):
        try:
            ups = _updates(None, timeout=0)
            break
        except NET_ERRORS:
            if wait is None:
                raise
            time.sleep(wait)
    return ups[-1]["update_id"] + 1 if ups else None


def _wait_for_tap(token: str, message_id: int, offset: int | None, wait_s: int,
                  answers: dict[str, str]) -> tuple[str | None, int | None]:
    """Wait for a button tap whose callback_data is '<code>:<token>'. Returns (code, offset)."""
    chat = str(_chat())
    deadline = time.time() + wait_s
    while time.time() < deadline:
        for u in _poll(offset, timeout=min(50, max(1, int(deadline - time.time())))):
            offset = u["update_id"] + 1
            cq = u.get("callback_query")
            if not (cq and str(cq["message"]["chat"]["id"]) == chat and cq.get("data", "").endswith(f":{token}")):
                continue
            code = cq["data"].split(":", 1)[0]
            try:  # cosmetic (toast + remove the buttons): never lose the tap over these
                _post("answerCallbackQuery", timeout=20,
                      json={"callback_query_id": cq["id"], "text": answers.get(code, "OK")})
                _post("editMessageReplyMarkup", timeout=20,
                      json={"chat_id": chat, "message_id": message_id, "reply_markup": {"inline_keyboard": []}})
            except NET_ERRORS:
                pass
            return code, offset
    return None, offset


def ask_choice(text: str, n: int, wait_s: int = 3600) -> int | None:
    """Send a message with buttons 1..n and 'Skip today'. Returns the chosen number, 0 for skip, None on timeout."""
    token = secrets.token_hex(4)
    row = [{"text": str(i), "callback_data": f"{i}:{token}"} for i in range(1, n + 1)]
    buttons = [row, [{"text": "⏭ Skip today", "callback_data": f"0:{token}"}]]
    offset = _latest_offset()
    msg = send_text(text, buttons)
    answers = {str(i): f"Picked #{i} ✅" for i in range(1, n + 1)} | {"0": "Skipping today"}
    code, _ = _wait_for_tap(token, msg["message_id"], offset, wait_s, answers)
    return None if code is None else int(code)


def ask_buttons(text: str, labels: list[str], wait_s: int = 1800) -> int | None:
    """Send a message with one button per label. Returns the tapped label's index, None on timeout."""
    token = secrets.token_hex(4)
    buttons = [[{"text": label, "callback_data": f"{i}:{token}"}] for i, label in enumerate(labels)]
    offset = _latest_offset()
    msg = send_text(text, buttons)
    code, _ = _wait_for_tap(token, msg["message_id"], offset, wait_s,
                            {str(i): f"{label} ✓" for i, label in enumerate(labels)})
    return None if code is None else int(code)


def _wait_for_note(offset: int | None, wait_s: int = 1800) -> str:
    """The owner's next text message in the chat ('' if none in time, or if they reply 'skip')."""
    chat = str(_chat())
    deadline = time.time() + wait_s
    while time.time() < deadline:
        for u in _poll(offset):
            offset = u["update_id"] + 1
            m = u.get("message")
            if m and str(m["chat"]["id"]) == chat and m.get("text"):
                return "" if m["text"].strip().lower() == "skip" else m["text"].strip()
    return ""


def send_long(text: str, limit: int = 3900) -> None:
    """Send a text longer than Telegram's 4096-character limit as several messages, split at line breaks."""
    chunk = ""
    for line in text.split("\n"):
        if chunk and len(chunk) + len(line) + 1 > limit:
            send_text(chunk)
            chunk = ""
        chunk += line[:limit] + "\n"
    if chunk.strip():
        send_text(chunk)


def ask_script_approval(text: str, wait_s: int = 3600) -> dict:
    """Send the script with ✅ Approve / ✏️ Change / ❌ Drop and wait (default 60 min).
    Returns {"decision": "approve"|"edit"|"drop"|"timeout", "note": str}."""
    token = secrets.token_hex(4)
    buttons = [[{"text": "✅ Approve", "callback_data": f"a:{token}"},
                {"text": "✏️ Change", "callback_data": f"e:{token}"},
                {"text": "❌ Drop", "callback_data": f"d:{token}"}]]
    question = f"Approve this script? No answer in {wait_s // 60} min = it goes ahead as it is."
    offset = _latest_offset()
    if len(text) + len(question) + 2 > 3900:
        send_long(text)
        msg = send_text(question, buttons)
    else:
        msg = send_text(text + "\n\n" + question, buttons)
    code, offset = _wait_for_tap(token, msg["message_id"], offset, wait_s,
                                 {"a": "Approved ✅", "e": "Send your change ✏️", "d": "Dropped ❌"})
    if code is None:
        return {"decision": "timeout", "note": ""}
    if code == "a":
        return {"decision": "approve", "note": ""}
    if code == "d":
        return {"decision": "drop", "note": ""}
    send_text("✏️ What should change? Reply with a short note (any language). 'skip' = keep it as it is.")
    return {"decision": "edit", "note": _wait_for_note(offset)}


def ask_approval(video: Path, caption: str, wait_s: int = 6 * 3600) -> dict:
    """Send the video with ✅/❌ buttons and wait for the owner's tap (and a note after ❌)."""
    token = secrets.token_hex(4)
    buttons = [[{"text": "✅ Approve", "callback_data": f"a:{token}"},
                {"text": "❌ Reject", "callback_data": f"r:{token}"}]]
    offset = _latest_offset()  # ignore anything sent before this review
    msg = send_video(video, caption, buttons)
    code, offset = _wait_for_tap(token, msg["message_id"], offset, wait_s, {"a": "Approved ✅", "r": "Rejected ❌"})
    if code is None:
        return {"decision": "timeout"}
    if code == "a":
        return {"decision": "approve"}
    send_text("❌ Rejected. What should change? Reply with a short note (or 'skip').")
    return {"decision": "reject", "note": _wait_for_note(offset)}
