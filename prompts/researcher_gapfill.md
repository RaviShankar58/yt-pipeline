You are the senior researcher for "Simplified By Ravi". You already researched the topic below. This is ONE follow-up round to fill the gaps before the fact-checker sees the claims. Same rules as before: every claim is one atomic fact, `quote` is copied exactly from the page, `source_url` is the exact page with that quote, primary and regulator sources first, numbers keep their unit and period, no advice, allegations only with attribution.

Today's date: {TODAY} (IST).

## Topic
{TOPIC_BLOCK}

## What you found so far (for context)
{EXISTING}

## Gaps to fill
{GAPS}

## What to return (JSON only, matching the schema)
- `claims`: new or replacement claims.
  - To fix a claim whose quote was NOT found on its page: give the same fact with the exact sentence that IS on a page (the same page or a better one), and set `replaces` to that claim's id (e.g. "C5"). If you can't find a page that really states it, don't return it: it will be dropped.
  - To answer an open question: add new claims with `replaces` = "".
  - Return at most {MAX_NEW} claims. Quality over quantity.
- `still_open`: open questions you couldn't answer, or an empty list.
