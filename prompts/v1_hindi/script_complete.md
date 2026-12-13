Here is the script after the writers' room (JSON):

{SCRIPT}

The headline(s) this Short explains:
{HEADLINES}

You are now the **final editor**. Read it as a 20-year-old viewer hearing it once, line by line, and fill the gaps. Go through this checklist and fix whatever fails:

1. **Explains the headline.** A viewer who saw the headline understands what happened, why it happened, and what it means for them. If a step of the "why" is missing or jumps, add the missing step (one short line, from the verified facts only).
2. **Every line is complete.** Each line is a full sentence that makes sense heard on its own. Rewrite telegraphic fragments: ❌ "Jaldi bank ki marzi nahi, Tinku." ✅ "Toh rate itni jaldi isliye badha, Tinku, kyunki yeh bank ki marzi nahi thi."
3. **Every line connects.** Each line follows from the previous one ("kyunki", "isliye", "toh", "ab", "lekin"). {ASKER}'s questions are full sentences and {EXPLAINER}'s next line answers exactly that question.
4. **The example.** There is at least one "maan lijiye" example; its numbers are consistent everywhere they appear (same rate, same amount), every calculation is in `example_math` and correct.
5. **Hard words.** Any term a 20-year-old wouldn't know is explained in a few words or through the example.
6. **The ending.** The last line answers the hook completely in 1–2 short sentences.
7. **The voice.** In `narration_tts`: "।" or "." at every sentence end, commas where a speaker breathes, no sentence longer than ~12 words, " || " for a deliberate beat (before a reveal, between example steps, before the punchline; max two per line). Numbers in Hindi words. `narration_roman` matches word for word, with normal punctuation and no " || ".
8. **Length.** As long as the explanation needs, at most about 100 seconds (about 290 words). Don't pad; don't cut a step the viewer needs.

Rules: use only the verified facts (cite their ids); no advice; keep the scene ids in order (renumber S1, S2, … if you add or remove a scene); the hook stays {ASKER}'s; keep everything that already works.

Return the full final script, matching the schema. In `editor_notes`, list each change you made in one short line (or "no changes").
