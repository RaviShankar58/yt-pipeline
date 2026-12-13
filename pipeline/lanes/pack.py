"""Research pack: topic -> research -> fact-check -> pack.md (the document you review).

    python -m pipeline.lanes.pack --news 1                     # pick #1 from today's news candidates
    python -m pipeline.lanes.pack --backlog T07                # a long-video topic from backlog/topics.csv
    python -m pipeline.lanes.pack --topic "IPL ka paisa kahan se aata hai?" --kind long
    python -m pipeline.lanes.pack --run <run_id>               # resume / redo the missing steps of a run

Add --second-opinion to have Gemini re-check claims Claude found weak or false.
"""
from __future__ import annotations

import argparse
import csv
import sys

from pipeline import config
from pipeline.common.runs import Run, new_run, open_run
from pipeline.config import USD_TO_INR
from pipeline.stages import research as research_stage
from pipeline.stages import verify as verify_stage
from pipeline.stages.discover import TOPICS_CSV


def latest_discover_run() -> Run:
    runs = sorted(p for p in config.RUNS_DIR.glob("*_discover_news*") if (p / "candidates.json").exists())
    if not runs:
        raise SystemExit("No news candidates yet: run `python -m pipeline.stages.discover news` first.")
    return Run(runs[-1])


def topic_from_news(rank: int, discover_id: str | None) -> dict:
    d = open_run(discover_id) if discover_id else latest_discover_run()
    picks = d.read_json("candidates.json")["picks"]
    p = next((x for x in picks if x["rank"] == rank), None)
    if not p:
        raise SystemExit(f"No candidate #{rank} in {d.id}")
    # v2 picks have hook_question / story_angle; v1 (Hindi) picks had why_question / business_reason_hypothesis
    return {"kind": "short", "title": p.get("hook_question") or p["why_question"], "question": p["headline"],
            "angle": p.get("story_angle") or p.get("business_reason_hypothesis", ""), "context": p["what_happened"],
            "family": p.get("family", ""), "format_hint": p.get("format_hint", ""), "places": p.get("places", []),
            "sources": p["sources"], "risk_notes": p["risk_notes"],
            "related_long_topic": p["related_long_topic"], "origin": {"type": "news", "ref": f"{d.id}#{rank}"}}


def topic_from_backlog(topic_id: str) -> dict:
    if not TOPICS_CSV.exists():
        raise SystemExit("No backlog yet: run `python -m pipeline.stages.discover topics` first.")
    with TOPICS_CSV.open(encoding="utf-8") as f:
        row = next((r for r in csv.DictReader(f) if r["id"] == topic_id), None)
    if not row:
        raise SystemExit(f"Topic {topic_id} not in backlog/topics.csv")
    return {"kind": "long", "title": row["title_hinglish"], "question": row["question"], "angle": row["angle"],
            "context": row["why_now"], "hints": [s for s in row["key_sources"].split("; ") if s],
            "origin": {"type": "backlog", "ref": topic_id}}


def build_pack(run: Run, *, second_opinion: bool = False) -> None:
    stages = run.status().get("stages", {})
    if stages.get("research", {}).get("state") != "done":
        research_stage.research(run)
    if run.status()["stages"].get("verify", {}).get("state") != "done":
        verify_stage.verify(run, use_second_opinion=second_opinion)
    run.write_file("pack.md", pack_md(run))
    print(f"\n  📦 Pack ready: {run.path.relative_to(config.ROOT)}/pack.md")


def pack_md(run: Run) -> str:
    topic = run.read_json("topic.json")
    data = run.read_json("research.json")
    claims = run.read_json("claims.verified.json")
    n = verify_stage.counts(claims)
    usage = run.usage_summary()
    stages = usage["by_stage"]
    minutes = sum(s["duration_s"] for s in stages.values()) / 60
    claude_inr = sum(s["api_equivalent_usd"] for k, s in stages.items() if k.startswith("verify")) * USD_TO_INR

    out = [
        f"# 📦 Research pack: {topic['title']}",
        "",
        f"**Format:** {'Short (Kyun hua?)' if topic['kind'] == 'short' else 'Long video (Kaise kaam karta hai?)'} · "
        f"**Run:** `{run.id}`  ",
        f"**Question:** {topic['question']}  ",
        f"**Answer in one line:** {data['answer_in_one_line']}",
        "",
        (f"**Facts:** {len(claims)} researched claims, labelled by code ({sum(bool(c['verification'].get('flags')) for c in claims)} "
         "with a ⚠ label). Every fact the script uses is checked by Gemini with a fresh Google search after the "
         "script's revision.  " if n["unchecked"] else
         f"**Fact-check:** ✅ {n['verified']} verified · ⚠️ {n['weak']} weak · ❌ {n['false']} false "
         f"(of {len(claims)} claims; {sum(verify_stage.level(c) == 'full' for c in claims)} had the full check)  "),
        f"**Model time:** {minutes:.0f} min · **Cost now:** ₹0 (subscriptions) · "
        f"**Fact-check cost if on option A (API):** ₹{claude_inr:.0f}",
        "",
        "## Summary",
        data["summary"],
        "",
    ]
    for s in data["sections"]:
        out += [f"### {s['heading']}", s["notes"], ""]

    icon = {"verified": "✅", "weak": "⚠️", "false": "❌", "unchecked": "🔹"}
    out += ["## Claims", "",
            ("🔹 = researched; the note shows what our code found (quote on the page or not, Wikipedia, opinion "
             "piece, old source). The writer prefers facts without a ⚠ label, and every fact the script uses is "
             "checked by Gemini with a fresh Google search before recording." if n["unchecked"] else
             "Only ✅ claims can go into the script. ⚠️ ones need fixing or a better source; ❌ ones are dropped. "
             "**Quick** = checked against its source page's text only (no browsing); every fact the script uses then "
             "gets the **full** check (Claude browses to confirm it) before anything is recorded."), "",
            "| | Id | Check | Claim | Source | Checker's note |", "|---|---|---|---|---|---|"]
    order = {"false": 0, "weak": 1, "unchecked": 2, "verified": 3}
    for c in sorted(claims, key=lambda c: (order[c["verification"]["verdict"]], int(c["id"][1:]))):
        v = c["verification"]
        note = v["reason"]
        if v.get("corrected_claim"):
            note += f" ➜ **Correct:** {v['corrected_claim']}"
        src = f"[{verify_stage._domain(c['source_url'])}]({c['source_url']})"
        if v.get("evidence_url") and v["evidence_url"] != c["source_url"]:
            src += f" · checked: [{verify_stage._domain(v['evidence_url'])}]({v['evidence_url']})"
        cell = lambda s: s.replace("|", "/").replace("\n", " ")  # noqa: E731
        lvl = {"full": "full", "screen": "quick", "label": "labels", "factcheck": "fact check"}.get(verify_stage.level(c), "")
        out.append(f"| {icon[v['verdict']]} | {c['id']} | {lvl} | {cell(c['claim'])} | {src} | {cell(note)} |")

    if data["open_questions"]:
        out += ["", "## Open questions", *[f"- {q}" for q in data["open_questions"]]]
    risks = data["risk_notes"] + ([topic["risk_notes"]] if topic.get("risk_notes") else [])
    if risks:
        out += ["", "## Risk notes", *[f"- {r}" for r in risks]]
    out += [
        "",
        "## 👤 Your review",
        "- [ ] Do any ✅ claims look wrong or misleading? Note their ids.",
        "- [ ] Is anything important missing for this story?",
        "- [ ] Verdict: **trustworthy enough to script?** (yes / no + why)",
        "",
        "_Details: `research.md` (full research), `verify_report.md` (every verdict with evidence), "
        "`sources/` (text snapshots of every source page)._",
    ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--news", type=int, metavar="RANK", help="a pick from the latest news candidates")
    g.add_argument("--backlog", metavar="ID", help="a topic id from backlog/topics.csv")
    g.add_argument("--topic", help="any topic, written as the question")
    g.add_argument("--run", metavar="RUN_ID", help="finish an existing run")
    ap.add_argument("--kind", choices=["short", "long"], default="long", help="with --topic")
    ap.add_argument("--angle", default="", help="with --topic: the angle or hypothesis to test")
    ap.add_argument("--discover", metavar="RUN_ID", help="with --news: which discover run (default: latest)")
    ap.add_argument("--second-opinion", action="store_true")
    args = ap.parse_args()

    if args.run:
        run = open_run(args.run)
    else:
        if args.news:
            topic = topic_from_news(args.news, args.discover)
        elif args.backlog:
            topic = topic_from_backlog(args.backlog)
        else:
            topic = {"kind": args.kind, "title": args.topic, "question": args.topic, "angle": args.angle,
                     "origin": {"type": "manual"}}
        run = new_run(topic["kind"], topic["title"])
        run.write_json("topic.json", topic)
        print(f"  Run: {run.id}")
    try:
        build_pack(run, second_opinion=args.second_opinion)
    except Exception as e:  # noqa: BLE001
        print(f"  ❌ {type(e).__name__}: {e}\n  Fix and resume with: python -m pipeline.lanes.pack --run {run.id}")
        sys.exit(1)


if __name__ == "__main__":
    main()
