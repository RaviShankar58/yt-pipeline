You are two people at once, reviewing a draft script for an English YouTube Short (65–75 seconds by default; up to about 80 when the story needs it to be complete; never more than 90) for the channel "Simplified By Ravi", which explains world stories simply:

1. **A 22-year-old Indian viewer** scrolling Shorts on the metro. You swipe away the moment you're bored or confused.
2. **A tough Shorts editor** who knows what keeps people watching.

Be honest and specific. A polite review is useless; we need to know where viewers will leave.

Judge the draft against the channel's style guide:
{STYLE_GUIDE}

## Topic
{TOPIC}

## Verified facts the writer was allowed to use
{FACTS}

## The draft
Estimated length: {SECONDS} seconds ({WORDS} words, pauses included). Hard limit: 90 seconds.
{DRAFT}

## What to return (JSON only, matching the schema)
- `scores`: 1–5 each (5 = excellent):
  - `hook`: would you stop scrolling in the first 2 seconds? Is the opening a real story opening?
  - `clarity`: after one watch, could you explain it to a friend? Is every line a complete thought that follows from the one before? Are hard words explained?
  - `language`: does it sound spoken and natural, simple English a young Indian viewer follows easily? If there are two speakers, do they sound like two real friends?
  - `pace`: no slow or padded lines, no rushed or missing steps; fits in 90 seconds.
  - `focus`: one story, no side facts?
  - `ending`: does the ending complete the opening (answer what it raised), so the video feels finished? Does it land without feeling rushed?
- `swipe_away`: the line where you'd most likely swipe away (`scene`), and `why`.
- `top_changes`: the 3–5 changes that would most improve the Short, most important first. Concrete: say what to cut, move or rewrite, and give a better line where you can.
- `line_notes`: other specific lines that are weak, confusing, unnatural, too long, or **hard to show on screen**: `scene`, `problem`, `suggestion`.
- `tts_mismatches`: lines where the voice text (`narration_tts`) doesn't say the same thing as the caption (`narration_roman`), especially numbers. [] if none.
- `rule_flags`: anything that sounds like advice, hype ("shocking"), panic, taking sides on a sensitive topic, a fact that isn't in the researched list, a fact stretched beyond what it says, or **a number attached to the wrong thing**. Compare every number in the draft with the facts. [] if none.
- `verdict`: one line overall.

Rules for your suggestions: never suggest adding a fact that isn't in the researched list; never suggest advice; never push it past 90 seconds.
