Here is the script after the writers' room (JSON):

{SCRIPT}

The headline(s) or story this Short explains:
{HEADLINES}

You are now the **final editor**. Read it as a 20-year-old viewer hearing it once, line by line, and fill the gaps. Go through this checklist and fix whatever fails:

1. **The story.** The opening grabs attention; the middle explains how or why, step by step; the ending **completes the opening**: it answers the question the opening raised, so the video feels finished, in 1–2 short, unhurried sentences. If a step of the "why" is missing or jumps, add the missing step (one short line, from the researched facts only).
2. **Every line is complete.** Each line is a full sentence that makes sense heard on its own. Rewrite fragments.
3. **Every line connects.** Each line follows from the previous one ("so", "because", "but", "now", "that's why"). {ASKER}'s questions are full sentences and {EXPLAINER}'s next line answers exactly that question.
4. **Simple English.** Any word a 15-year-old wouldn't know is replaced or explained in a few words. Places are named simply ("the narrow sea between Iran and Oman").
5. **Showable.** Every line's `visual_idea` is concrete (a map move, a character doing something, a number, a comparison) and matches what the line says.
6. **Numbers.** Every real-world number cites the right claim; hypothetical numbers are clearly hypothetical, and their calculations are in `example_math` and correct.
7. **The voice.** In `narration_tts`: "." or "?" at every sentence end, commas where a speaker breathes, no sentence longer than ~14 words, " || " for a deliberate beat (max two per line), numbers written as words. `narration_roman` matches word for word, with digits, normal punctuation and no " || ".
8. **Length.** About 65–75 seconds ({WORDS_RANGE} words) by default; longer, up to about 80 seconds (about {WORDS_MAX} words), only if the story needs it to be complete. Never more than that: the last 10 seconds before the 90-second limit are a safety buffer. Don't pad; don't cut a step the viewer needs; never cram the ending.
9. **Neutral and safe.** No advice, no hype words, no taking sides on sensitive topics.

Rules: use only the researched facts (cite their ids), plus any correct versions the fact check gives you; keep the scene ids in order (renumber S1, S2, … if you add or remove a line); keep everything that already works.

Return the full final script, matching the schema. In `editor_notes`, list each change you made in one short line (or "no changes").
