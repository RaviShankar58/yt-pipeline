"""The owner's playbook (playbook.md at the repo root): what the owner wants, learned video by video.

The script writer, the script critic, the scene director and the visual check read it before every video.
The owner's Telegram reviews are added under "Notes from videos" automatically: ✏️ script changes, ❌ video notes,
✅ approvals and dropped topics. Suggestions from the Claude chat are added with --add, and anyone can edit the file
by hand. When the notes grow past CONDENSE_AT_WORDS, Claude folds them into the rules (--condense) and the owner
approves the new version on Telegram before it replaces the current one.

    python -m pipeline.common.playbook --show                          # what the prompts get
    python -m pipeline.common.playbook --add "note" [--run <run_id>]   # add a note (e.g. from the chat)
    python -m pipeline.common.playbook --condense                      # notes -> rules; you approve on Telegram
    python -m pipeline.common.playbook --use-proposal                  # take playbook.proposed.md without Telegram
"""
from __future__ import annotations

import argparse
import re
import shutil
from datetime import datetime

from pipeline import config
from pipeline.common.runs import IST, Run, open_run

PATH = config.ROOT / "playbook.md"
PROPOSED = config.ROOT / "playbook.proposed.md"
HISTORY = config.RUNS_DIR / "_playbook"
NOTES_MARK = "<!-- new notes go below this line -->"
CONDENSE_AT_WORDS = int(config.env("PLAYBOOK_CONDENSE_AT_WORDS", "900"))


def for_prompt() -> str:
    """The playbook as a prompt section (without the how-to header for people)."""
    if not PATH.exists():
        return ""
    lines = [ln for ln in PATH.read_text(encoding="utf-8").splitlines()
             if not ln.startswith((">", "# ")) and not ln.strip().startswith("<!--")]
    body = re.sub(r"^(#+) ", r"#\1 ", "\n".join(lines).strip(), flags=re.M)  # one heading level down
    body = re.sub(r"\n{3,}", "\n\n", body)
    return ("\n\n## The owner's playbook: follow it\n"
            "The channel owner's own rules and examples, and notes from their reviews of past videos. A note about "
            "one video was about that video: learn the pattern behind it, don't copy the specifics.\n\n" + body)


def _video_heading(run: Run) -> str:
    title, bits = run.id, []
    for name in ("script.json", "topic.json"):
        if run.file(name).exists():
            title = run.read_json(name).get("title") or title
            break
    if run.file("script.json").exists() and run.read_json("script.json").get("format"):
        bits.append(run.read_json("script.json")["format"])
    if run.file("voice_preset.json").exists():
        bits.append(run.read_json("voice_preset.json").get("preset", ""))
    date = run.id[:10] if re.match(r"\d{4}-\d{2}-\d{2}", run.id) else f"{datetime.now(IST):%Y-%m-%d}"
    return f"### {date} · {title}" + (f" ({' · '.join(b for b in bits if b)})" if bits else "")


def add_note(text: str, *, run: Run | None = None, kind: str = "") -> None:
    """Add one bullet under the video's block in "Notes from videos" (the block is created, newest first)."""
    text = " ".join(text.split())
    if not text or not PATH.exists():
        return
    doc = PATH.read_text(encoding="utf-8")
    if NOTES_MARK not in doc:
        doc = doc.rstrip() + "\n\n## Notes from videos (newest first)\n" + NOTES_MARK + "\n"
    bullet = f"- {kind + ': ' if kind else ''}{text}"
    marker = f"<!-- run:{run.id} -->" if run else f"<!-- general:{datetime.now(IST):%Y-%m-%d} -->"
    if marker in doc:
        start = doc.index(marker) + len(marker)
        nxt = re.search(r"^### ", doc[start:], flags=re.M)
        end = start + nxt.start() if nxt else len(doc)
        block = doc[start:end].rstrip("\n")
        doc = doc[:start] + block + "\n" + bullet + "\n\n" + doc[end:].lstrip("\n")
    else:
        heading = _video_heading(run) if run else f"### {datetime.now(IST):%Y-%m-%d} · General"
        cut = doc.index(NOTES_MARK) + len(NOTES_MARK)
        doc = doc[:cut] + f"\n{heading}\n{marker}\n{bullet}\n" + doc[cut:]
    PATH.write_text(re.sub(r"\n{3,}", "\n\n", doc).rstrip() + "\n", encoding="utf-8")


def note_safely(text: str, *, run: Run | None = None, kind: str = "") -> None:
    """add_note for pipeline hooks: a playbook problem must never stop a video."""
    try:
        add_note(text, run=run, kind=kind)
    except Exception as e:  # noqa: BLE001
        print(f"  ! playbook note not saved: {str(e)[:200]}")


def notes_words() -> int:
    doc = PATH.read_text(encoding="utf-8") if PATH.exists() else ""
    return len(doc.split(NOTES_MARK, 1)[1].split()) if NOTES_MARK in doc else 0


CONDENSE_SCHEMA = {
    "type": "object",
    "properties": {"playbook": {"type": "string"}, "changes": {"type": "array", "items": {"type": "string"}}},
    "required": ["playbook", "changes"],
    "additionalProperties": False,
}


def condense(ask_owner: bool = True, wait_s: int = 1800) -> bool:
    """Claude folds the video notes into the rules -> playbook.proposed.md. With ask_owner, the owner approves it on
    Telegram (no answer = the current playbook stays and the proposal waits for --use-proposal)."""
    from pipeline.common.llm import ask_claude

    doc = PATH.read_text(encoding="utf-8")
    prompt = (
        "Below is playbook.md: a YouTube channel owner's rules for how videos are made, plus notes from their reviews "
        "of past videos. Rewrite it so it stays short and useful:\n"
        "- Fold the lessons from the notes into the rules (one short line each, under the right heading). A lesson "
        "that only applied to one video is dropped. Merge duplicates.\n"
        "- Never drop or weaken a rule or example the owner wrote, unless a newer note contradicts it: then the newer "
        "one wins. Keep the owner's own wording where you can.\n"
        "- Keep the 3 newest video blocks under 'Notes from videos' exactly as they are (with their <!-- run:... --> "
        "lines); remove older blocks once their lessons are in the rules.\n"
        f"- Keep the header (the lines starting with '>'), the headings and the line '{NOTES_MARK}' exactly.\n"
        "- Don't invent rules the notes don't support.\n"
        "Return the whole new file in `playbook`, and in `changes` what you changed, one line each.\n\n"
        "<playbook>\n" + doc + "\n</playbook>")
    r = ask_claude(prompt, system="You keep a YouTube channel owner's playbook short, faithful and useful.",
                   schema=CONDENSE_SCHEMA, stage="playbook_condense")
    new, changes = r.data["playbook"].strip() + "\n", r.data["changes"]
    if NOTES_MARK not in new:
        print("  ! condense: the proposal lost the notes marker, so it was not used")
        return False
    PROPOSED.write_text(new, encoding="utf-8")
    print(f"  Proposal saved: playbook.proposed.md ({len(doc.split())} → {len(new.split())} words)")
    print("\n".join(f"   • {c}" for c in changes))
    if not ask_owner:
        return False
    from pipeline.review import telegram
    telegram.send_document(PROPOSED, f"📒 Playbook tidy-up: {len(doc.split())} → {len(new.split())} words")
    pick = telegram.ask_buttons("📒 I folded the notes from recent videos into the playbook rules:\n"
                                + "\n".join(f"• {c}" for c in changes[:12])
                                + "\n\nUse the new version?", ["✅ Use it", "❌ Keep the current one"], wait_s)
    if pick == 0:
        use_proposal()
        telegram.send_text("📒 Playbook updated.")
        return True
    telegram.send_text("📒 Kept the current playbook." + (" (The proposal is saved as playbook.proposed.md.)"
                                                          if pick is None else ""))
    if pick == 1:
        PROPOSED.unlink(missing_ok=True)
    return False


def use_proposal() -> None:
    HISTORY.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PATH, HISTORY / f"playbook_{datetime.now(IST):%Y%m%d-%H%M}.md")
    PROPOSED.replace(PATH)


def maybe_condense() -> None:
    """After a video is published: tidy up when the notes have grown. Optional; never blocks a video."""
    try:
        if notes_words() > CONDENSE_AT_WORDS:
            print(f"▶ playbook ({notes_words()} words of notes > {CONDENSE_AT_WORDS}: tidy-up)")
            condense()
    except Exception as e:  # noqa: BLE001
        print(f"  ! playbook tidy-up skipped: {str(e)[:200]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--add", metavar="NOTE")
    ap.add_argument("--kind", default="Owner (chat)")
    ap.add_argument("--run", help="the video the note is about")
    ap.add_argument("--condense", action="store_true")
    ap.add_argument("--no-ask", action="store_true", help="condense: only write playbook.proposed.md")
    ap.add_argument("--use-proposal", action="store_true")
    args = ap.parse_args()
    if args.add:
        add_note(args.add, run=open_run(args.run) if args.run else None, kind=args.kind)
        print(f"Added. Notes: {notes_words()} words (tidy-up above {CONDENSE_AT_WORDS}).")
    elif args.condense:
        condense(ask_owner=not args.no_ask)
    elif args.use_proposal:
        use_proposal()
        print("playbook.md replaced (the old one is in runs/_playbook/).")
    else:
        print(for_prompt())


if __name__ == "__main__":
    main()
