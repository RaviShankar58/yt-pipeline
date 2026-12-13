# CURRENT STATUS

**Last updated:** 2026-12-13
**Current phase:** **Phase 2: First English Shorts in the new style** (🔄 started 2026-12-13). Goal: one map Short and one character or mixed Short, in English, staged scene by scene, published. Phase 1 closed 2026-12-13 with your OK.
**Full plan:** [`PLAN.md`](PLAN.md) (v2) · **Phase details:** [`phases.md`](phases.md) · **Setup record:** [`SETUP.md`](SETUP.md) · **v2 discussion record:** [`new_requirements.md`](new_requirements.md)

---

## Snapshot

Phases re-planned on 2026-12-13 for v2 (old Phases 2–5 replaced; see [`phases.md`](phases.md)).

| Phase | Status | Notes |
|---|---|---|
| 0. Setup & foundations | ✅ Done (2026-12-06) | A–E done, G not needed; mascot (F) replaced by the cast. See [`SETUP.md`](SETUP.md) |
| 1. Research & verification | ✅ Done (2026-12-13) | Used for Shorts #1–6; closed with your OK |
| 2. First English Shorts in the new style | 🔄 In progress | ✅ Map Short published 2026-12-13 (Kaliningrad, US-2 voice). Next: the character/mixed Short (Nvidia, researched, voice US-1 by rotation). Also built: two-level fact-check (about half the Claude tokens per video) and the owner's playbook (`playbook.md`). Built: English prompts, 4 rotating voices (US-1/2/3 Gemini, IN Sarvam), Whisper captions, global Discover, map toolkit with overlap avoidance, place lookup, scene crafting, scene library, assets, StoryShort render, visual check |
| 3. Scene library, cast library, interactivity | ⬜ Not started | |
| 4. Shorts at 5 a week | ⬜ Not started | |
| 5. Long videos live | ⬜ Not started | |
| 6. Grow & optimise | ⬜ Not started | |

---

## Decisions made

| Date | Decision |
|---|---|
| 2026-12-05 | Niche: **business explainers** ("the business behind things you use / the news you see"). Science or future tech parked for later. |
| 2026-12-05 | Language: **Hindi/Hinglish**, Indian audience. English maybe later. |
| 2026-12-05 | Schedule: **1 Short a day** ("Kyun hua?") + **2 long videos a week** ("Kaise kaam karta hai?"). Each Short links to a related long video. |
| 2026-12-05 | **Faceless**, with an original illustrated mascot (working concept "Munshi ji", 12 poses) that appears between explanations. |
| 2026-12-05 | **Ready-made voice** to start. Own voice clone possibly later. |
| 2026-12-05 | Channel created as "Dhandha Simplified" (@SimplifiedDhandha). Brand Account, verified by phone. |
| 2026-12-06 | **Channel renamed: "Simplified By Ravi", handle @SimplifiedByRavi** (youtube.com/@SimplifiedByRavi). Code, site pages, mascot prompts and docs updated. |
| 2026-12-05 | The channel and everything it publishes stay on your **personal Google account**. |
| 2026-12-05 | Runs on **your Mac** for now. Cloud later. |
| 2026-12-05 | Budget **₹1,000–1,500 a month** (confirmed ₹), spent only if needed. |
| 2026-12-05 | Model accounts: news scanning and research on your **personal Gemini** (₹0). Fact-checking and scripts on **Claude, option C** (employer Enterprise through Claude Code script mode, ₹0). The pipeline is built so moving to option A or B takes one setting. See [`claude-options.md`](claude-options.md). |
| 2026-12-05 | Every video goes to you for approval before it publishes. |
| 2026-12-05 | Logo: a marigold "S" with growth bars on navy (`assets/brand/`). Not uploaded on the Google Cloud Branding page. |
| 2026-12-06 | **Pexels skipped** (new API keys are paused). **Pixabay** covers stock images and videos with one key. |
| 2026-12-06 | Gemini setup: **Antigravity CLI** (`agy`, your Gemini Pro) is the main research engine. The **free Gemini API** (`gemini-3.5-flash-lite`) is only a backup for tasks without web search, because its free tier has no search quota. Web-research backup is Claude. |
| 2026-12-06 | **Mascot (F) moved to later.** It's needed before Phase 3 (Shorts template). |
| 2026-12-06 | **First Short end-to-end before refining stages** (your call). Topic: gold-loan LTV margin calls (news pick #1). |
| 2026-12-06 | Voice: **Sarvam Bulbul v4-flash** (₹2 per 1,000 characters, about ₹1.2 per Short; ₹100 free credit). Default narrator `anand_hi_news`; other voices can be tried with `voice --samples`. |
| 2026-12-06 | Captions in **Roman Hinglish**. Voice text in Devanagari with English words in Latin script (best for Sarvam). |
| 2026-12-06 | Shorts publish at **09:00 IST daily**; approval after 09:00 publishes immediately. The first Short goes public right after approval (`--now`) as a check. |
| 2026-12-06 | YouTube "altered or synthetic content" box ticked (AI voice): `YT_SYNTHETIC_DISCLOSURE=true`. |
| 2026-12-06 | **Phase 0 closed** with your OK; mascot (F), banner and profile picture carried in To-do. **Phase 1 started.** |
| 2026-12-06 | **No YouTube API audit (G).** The private-only rule for unaudited projects was removed on 2026-11-02. Default quota (100 uploads plus 10,000 units a day) is plenty. Videos are still uploaded private first and made public only after your approval. |
| 2026-12-06 | **Focus on Shorts only** for now; long videos (and Step 4 Outline) configured later. |
| 2026-12-06 | Research = **one pass + ONE gap-fill round**, never a loop. The gap-fill answers open questions and re-sources claims whose quote wasn't on a readable page. It's skipped if the Gemini Pro quota is below 30% (`GAPFILL_MIN_QUOTA`). It uses no YouTube quota. |
| 2026-12-06 | **Blocked or paywalled pages:** no workaround. Claude tries to open them or find another source; anything it can't confirm is marked weak and **never reaches the script**. |
| 2026-12-06 | No freshness rule for sources. |
| 2026-12-06 | **Script = option B:** Claude drafts → Gemini critiques → Claude revises once (no hook contest, no hook pick on Telegram). |
| 2026-12-06 | Shorts length **45–55 s** (about 135–155 words). Ending: **a punchline that answers the hook**, no "follow kijiye". |
| 2026-12-06 | **"Maan lijiye" rupee examples allowed**; code checks the math. Spoken numbers may be rounded; exact figures can go on screen. |
| 2026-12-06 | **No AI label** (`YT_SYNTHETIC_DISCLOSURE=false`). YouTube requires it only for realistic AI content (a real person made to say/do something, altered real footage, a realistic scene that never happened, AI music). A generic narrator voice, stock footage, graphics and cartoon characters aren't that. Turned off on Short #1 too. **Rule:** never use photorealistic AI images or video; if we ever do, the label goes back on. |
| 2026-12-06 | Voice (Step 6) stays as it is for now. |
| 2026-12-06 | **End card** (3 s: logo, Subscribe tap, Instagram/X) after every Short. Description gets Subscribe, Instagram and X links; Instagram/X lines appear once `INSTAGRAM_URL`, `X_URL`, `INSTAGRAM_HANDLE`, `X_HANDLE` are set in `.env`. |
| 2026-12-06 | **Logo: option 4, "spark R"** (white R with a marigold spark on navy). Applied in code (`brand.logo`), exported to `assets/brand/`; old "S" kept in `assets/brand/old-S/`. |
| 2026-12-06 | **Two-character format:** **Tinku** asks (says the hook in first person while the real headline shows, reacts), **Pinku** explains. Same age (~25), different casual clothes (Tinku: teal t-shirt + phone; Pinku: marigold hoodie + glasses), waist-up, **stylised 3D** (style 4: heavy image use once, then the same PNGs every Short). Characters also appear on the end card. See [`VISUALS.md`](VISUALS.md) and [`assets/characters/GUIDE.md`](assets/characters/GUIDE.md). |
| 2026-12-06 | **Two voices:** Pinku = `anand_hi_news`, Tinku = `aditya_hi_conversational` (same price). Each line is loudness-matched. |
| 2026-12-06 | **Ending exchange (automatic, random):** Pinku "Samjha?" → Tinku "Haan…" → Pinku or Tinku "Tabhi toh kehta hoon, subscribe aur follow kar lo!" (over the end card). 35 lines each in `assets/outro/lines.json`; lines from the last 20 Shorts are skipped. |
| 2026-12-06 | **Music:** 10 Kevin MacLeod tracks (incompetech, CC BY 4.0, credit added to the description), very quiet, only to fill gaps (8.5% volume in gaps, 3.5% under speech). |
| 2026-12-06 | **Visuals:** code-made graphics + characters as the base of every Short, Antigravity illustrations for key scenes, Pixabay as fallback, real photos later, background music. Hook shows the real headlines as our own headline cards. |
| 2026-12-06 | Instagram/X: platforms' official URLs as placeholders until real accounts exist. |
| 2026-12-06 | **No lip movement** (your Telegram review: "lips too fast"): each line shows one still pose that suits it; the speaker is brighter/bigger. Mouth-open images are no longer needed (`MOUTH_FLAP=off`). |
| 2026-12-06 | **Hook headlines:** 2–3 real headline cards (ideally one English, one Hindi) only during S1, as proof the story is real. |
| 2026-12-06 | **Character images are made by you in the Gemini app** (≈100 images/day on Google AI Pro) instead of Antigravity CLI (≈8–10 per ~3h45m). |
| 2026-12-06 | **Testing phase: publish as soon as you approve** on Telegram (`SHORTS_PUBLISH_TIME=now`). Back to `09:00` when daily automation starts. |
| 2026-12-06 | **Script approval on Telegram** before the video is made: ✅ Approve / ✏️ Change (your note is applied once, the new script is sent to you, then it goes ahead) / ❌ Drop. No answer in 60 min = it goes ahead (`SCRIPT_REVIEW_MINUTES`). |
| 2026-12-06 | **One automatic fix round** after you ❌ a video with a note: Claude decides what to redo (script, staging = poses/panel, music) and sends the new version once, marked "Fix round". Never a second automatic round; a note that needs a template/code change stops the run and is fixed by hand. |
| 2026-12-06 | **Video review before upload:** the video goes to Telegram first, and only an approved one is uploaded. Rejected versions never reach Studio or use upload quota. |
| 2026-12-06 | **Script length follows the depth** (no 45–55 s rule): usually 50–80 s, up to ~100 s (110–290 words); **always a "maan lijiye" example**; every line a complete, connected sentence; the ending answers the hook fully. **4 rounds:** Claude draft → Gemini critic → Claude revise → **Claude final editor** (fills gaps: headline explained, complete lines, consistent example, pauses). |
| 2026-12-06 | **Voice pauses:** Sarvam has no pause tags, so the script punctuates for the voice ("।" sentence ends, commas for breaths, ≤12 words a sentence) and marks a deliberate beat with " \|\| " (spoken in parts with 0.5 s silence). Gaps between lines: 0.30 s same speaker, 0.45 s turn change, 0.65 s before the punchline and before "samjha?". |
| 2026-12-07 | **More hashtags on every video** (your call, unrelated ones OK): the 3 topic hashtags, then Shorts-feed tags (#Shorts #YTShorts #ShortsFeed #ViralShorts #TrendingShorts, Shorts only), then broad reach tags (#Viral #Trending #India #Hindi #HindiNews #BusinessNews #Business #Finance #Money #Economy #IndianEconomy #StockMarket #Explained #Knowledge #Facts #GK #SimplifiedByRavi). Capped at 30 (YouTube ignores all hashtags above 60). Lists in `pipeline/stages/publish.py` (`SHORTS_HASHTAGS`, `REACH_HASHTAGS`). New videos only: Shorts #1 and #2 keep their old descriptions. |
| 2026-12-06 | **Speaker pop:** the character who's talking is ~20% bigger (1.04× vs 0.86×) and fully lit; the listener is dimmer; a springy pop on each change of turn. |
| 2026-12-13 | **New direction agreed** (round 5 of [`new_requirements.md`](new_requirements.md); it overrides the Hindi, layout, ending, length and hashtag decisions above). English with an Indian-English Sarvam voice at 1.10–1.15× (never above), simple explanations. Topics: geopolitics, natural events, historic events everyone remembers, business and money, viral world stories, told as stories ("how this is happening / happened / will happen"). |
| 2026-12-13 | **Schedule: 5 Shorts and 2 long videos a week.** Shorts usually 70–90 s, **never over 90 s** (changed 2026-12-13: 65–75 s by default, see below); long videos 2.5–5 min. **Budget: ₹1,000 a month at most** (expected ~₹100–200, voice only). |
| 2026-12-13 | **Formats: map video (El Niño type), character video (current type, redesigned) and mixed**; the topic decides ("where does this story happen?"). **Every line is acted out on screen** by a scene-crafting step (scene brief per line, references from related videos), with template-breaking rules: characters only when needed, layout per scene, varied openings and endings, mood per topic, at least 4 scene types. Visuals cost ₹0 (Remotion, free maps and data, our own stills). |
| 2026-12-13 | ~~**Two-level fact-check**~~ (superseded the same day by the script fact check below; still available as `VERIFY_MODE=cited`) (your OK, to cut token use without lowering quality): a **quick check** of every researched claim (one Claude call, no browsing: the claim against its source page's text, plus the source's quality and age) decides what the script may use. Then the **full check** (Claude browses) runs **only on the facts the script cites**; a failed one gets **one** fix round. Every fact in a video is still fully checked. The full check stays on **Opus** (Sonnet missed a known problem and used more tokens). Routine rounds (check fixes, length trim, fact fix) run at medium effort; the draft, revision, completion, owner's notes and shot plans stay at high. `VERIFY_MODE=all` restores the old way. |
| 2026-12-13 | **Models (your call):** **Opus** only for the important work: the script draft, revision and final edit, your script changes, and the shot plans. **Sonnet** for the checks and routine rounds: both fact-check levels, check fixes, length trim, fact fix, visual check, fix-round planning, playbook tidy-up. One table in `pipeline/config.py` (`LIGHT_STAGES`). Sonnet's quick check matched Opus exactly in the test. In the full check it let one borderline claim through (the Moscow distance) that Opus held back. |
| 2026-12-13 | **Length: 65–75 s by default** (your call; replaces "usually 70–90 s"). Timing is a guide, not a rule: a complete script and explanation come first, so a few Shorts may run up to 90 s. **Never over 90.** |
| 2026-12-13 | ~~**Endings call back to the opening**~~ (softened the same day: the ending must *complete* the opening; a callback is one way, not a rule) (your Kaliningrad feedback): the last line brings back the opening's words or image and answers it ("Do you know this small patch…?" → "…and that's why this small patch…"), sums up the whole story and isn't rushed. The closing lines are spoken 10% slower, with a 0.6 s pause before them and a 1.2 s hold on the last picture. |
| 2026-12-13 | **Fact check on the script, not the research** (your design, `VERIFY_MODE=script`, the default): no claim-by-claim check. Code labels each researched fact (quote found on its page? Wikipedia? opinion? old?) and the writer prefers strong ones. After the revision, **one fresh Gemini call** (Antigravity, Google Search) checks every fact the script states, ideally on a different source; correct versions it finds become citable facts (X1, X2…). The **Opus final edit** fixes the fact problems and the automatic checks' problems in the same pass. **No separate fix rounds, no trim round.** Backup if Antigravity fails: Sonnet. |
| 2026-12-13 | **Length gate: ~80 s by the code estimate** (your call: 90 s is the hard limit, 10 s buffer). The estimate counts each voice set's speed, pauses, the slower ending and the 1.2 s hold (Kaliningrad: 62.1 s estimated vs 61.2 s real). If a real video would still pass 90 s, code speeds the voice up just enough (≤ 1.20×), with no new recording and no model call. |
| 2026-12-13 | **Endings complete the opening** (your correction): the ending answers what the opening raised so the video feels finished; echoing the opening is one way, not a must. |
| 2026-12-13 | **Owner's playbook** ([`playbook.md`](playbook.md)): your rules, examples and lessons in one file. The script writer, script critic, scene director and visual check read it before every video. Your Telegram reviews (✏️ script changes, ❌ video notes, ✅ approvals, dropped topics) are added automatically, and suggestions from the chat are added by Claude. When the notes pass ~900 words, Claude folds them into the rules and you approve the new version on Telegram. |
| 2026-12-13 | **Characters stay stills** (no AI animation). New poses, new characters like Tinku and Pinku, extras and settings are made when a scene needs them and saved for reuse; a new main character needs your ✅. **AI video clips parked** (no budget); the research is kept in new_requirements.md. Claude stays on option C. |

---

## Open questions

- ✅ **NEW DIRECTION agreed (2026-12-13)** and **merged into [`PLAN.md`](PLAN.md) v2 and [`phases.md`](phases.md)** the same day. **▶ Start here next session:** Phase 2 progress (phases.md checklist). It also answers points 1, 3 and 4 below (length, hashtags, Analytics data).
- 🗣 **Still open (PLAN §10):** posting time for Shorts once testing ends (09:00 or 19:00 IST?); a new tagline in English.
- 🗣 **(Mostly answered by the new direction) Views are falling.** Checked 2026-12-10 00:01 IST (YouTube API): #1 gold 54 s → 30 views, #2 RBI 62 s → 58, #3 Scotch 116 s → 22, #4 UPI 117 s → 4. Likely cause: Shorts doubled in length (~2 min loses the Shorts-feed test audience); the 25-hashtag description started at the same time (#3), so the two can't be separated. Short #5 (farm size, 105.8 s) is another data point; check its views after 24–48 h. Points to discuss:
  1. **Length:** Shorts back to 50–65 s? (Reverses the 2026-12-06 "length follows the depth, up to ~100 s" decision.)
  2. **Posting time:** go live at 19:00 IST (`SHORTS_PUBLISH_TIME=19:00`) instead of right after approval?
  3. **Hashtags:** drop the unrelated reach hashtags (e.g. #StockMarket on a whisky Short) and keep topic + Shorts-feed tags?
  4. **Better data:** get Studio's "viewed vs swiped away" and "average % viewed". Either switch Chrome to the Simplified By Ravi channel, or give the pipeline a read-only Analytics permission (one re-consent) for a daily stats message on Telegram.

---

## Next actions

### 👤 You (details in [`SETUP.md`](SETUP.md))
- [x] **A.** Channel → now **Simplified By Ravi / @SimplifiedByRavi**.
- [x] **B.** B1–B6 ✅. Signed in to **Simplified By Ravi (@simplifiedbyravi)**; private test upload worked. ⏳ Delete the test video in Studio ("Pipeline test (private) — delete me").
- [x] **C.** Bot @simplified_by_ravi_bot ✅: chat id saved, test message delivered.
- [x] **D.** Gemini key ✅, Pixabay key ✅ (one key for images and videos). Pexels skipped.
- [x] **E.** Antigravity CLI installed and signed in ("trust folder" chosen).
- [x] Re-uploaded `site/index.html` and `site/privacy.html` to GitHub Pages.
- [x] **G.** ~~Audit form~~: **not needed**. YouTube removed the private-only rule on 2026-11-02 and our usage fits the default quota (see SETUP.md G).
- [x] ~~**F.** Mascot~~: replaced by the cast of characters (2026-12-13).
- [x] **OK to close Phase 1** and start Phase 2: given 2026-12-13.
- [ ] **Rename the channel to Planet Simplified, on or after 2026-12-20.** On 2026-12-13 YouTube said "You'll need to wait 7 days before you can change your name again", so the name stays **Simplified By Ravi** until then. Steps: Studio → Customization → Profile → Name **Planet Simplified** (+ Handle **@PlanetSimplified** if not claimed yet) → Publish. Then tell me, and I'll switch the pipeline back to the new name (the same find/replace as on 2026-12-13: prompts, `video/src/brand.ts` name + handle, `publish.py` CHANNEL_URL + hashtag, `selftest.py`, `render.py`, docs), update the channel keywords and the description's first line, and can put the full banner (logo + name + buttons, `ChannelBanner` mode "full") on the channel.
- [ ] **Upload logo A** (your pick, 2026-12-13) in Studio → Customization → Profile → Picture (the API can't set profile pictures): `assets/brand/v2/logo_a_800.png`, also on Telegram as a file.
- [x] **Banner:** for now a subscribe-only banner (Earth at night + Like / Share / Subscribe, no name), put on the channel through the API on 2026-12-13 (`assets/brand/v2/banner_subscribe.jpg`). The full banner with logo and name waits for the rename.
- [ ] **Kaliningrad Short:** tell me which parts of the explanation to improve; it then gets its fix round with the US-3 voice (the rotation's pick for geopolitics) and comes back for your ✅.
- [ ] **Channel default language → English** in YouTube Studio (Settings → Channel → Basic info).

### 🤖 Claude
- [x] Project skeleton, FFmpeg, Remotion brand kit, Hindi rendering.
- [x] Switchable model layer. Self-tests passed: **Claude** (claude_code), **Gemini** (Antigravity CLI with web search), **Gemini free API** (no-search tasks), **Pixabay** (images and videos).
- [x] Antigravity CLI JSON output and quota confirmed.
- [x] Renamed everything to Simplified By Ravi / @SimplifiedByRavi. Wrote [`SETUP.md`](SETUP.md) (replaces `docs/phase0-setup.md`).
- [x] B6: signed in (token in `secrets/youtube_token.json`), channel confirmed, private test upload OK (video id wTkZ6MZsj0Y).
- [x] Telegram self-test passed (chat id saved to `.env`, test message sent).
- [x] G: checked the current rules. No audit needed; the default quota covers ~10× our heaviest day.
- [x] ~~After F: clean the mascot poses~~: mascot replaced by the cast. Profile picture and banner are in To-do.
- [x] Merged the v2 direction into [`PLAN.md`](PLAN.md) (v2) and [`phases.md`](phases.md) (re-planned Phases 2–6) on 2026-12-13.
- [~] **Phase 2 build** (checklist in [`phases.md`](phases.md)). First test topic: Discover #5 of 2026-12-13, "Why does Russia own a piece of land trapped inside Europe?" (Kaliningrad, map Short).

---

## To-do (later)


- [ ] **Confirm the token cut on a real video:** the first fresh topic after Nvidia (Nvidia's facts were already fully checked the old way). Compare its `runs/_ledger.jsonl` totals with Kaliningrad's ~1M Claude tokens; the target is ~0.5M.

- [x] ~~Post the whisky Short~~: 🎉 published 2026-12-07 13:23 IST after your ✅: https://youtube.com/shorts/rKA4nH-DeaU (no re-render, new hashtags).
- [ ] **→ Phase 2. Length estimate counts pauses:** the whisky script was estimated at 97 s but the explanation ran 107 s (the " || " beats and longer gaps aren't counted). Add them to the estimate so scripts stay under ~100 s. Seen again on 2026-12-08: the UPI script was estimated at 107 s (already over the limit; the one fix round didn't shorten it enough) and the voice ran 115.8 s. And on 2026-12-09: farm-size script est. 98 s, voice 104.8 s.
- [x] ~~**F. Mascot "Munshi ji"**~~: replaced by the cast of characters (PLAN §3.5, 2026-12-13).
- [ ] **Channel banner** (2560×1440), once the cast settles so it can include the characters.
- [ ] **Profile picture:** the logo (`assets/brand/logo-square-800.png`) now; a cast image later if you prefer.
- [ ] **New logo (option 4, "spark R") is applied in the code.** You: upload `assets/brand/logo-square-800.png` as the YouTube profile picture (Studio → Customisation → Branding), and re-upload `site/logo-120.png` and `site/favicon.png` to the GitHub Pages repo. Banner after the characters are final. Old "S" files kept in `assets/brand/old-S/`.
- [ ] **→ Phase 3 (starter library). Characters (Tinku & Pinku, style 4):** Tinku ✅ 12 poses (redo `t05_worried`). Pinku ✅ 7 poses; still missing p03_point_left, p07_idea, p12_thumbs_up, p14_serious (the tries came out off-model) and the non-⭐ ones. Mouth-open images not needed any more. 👤 You: make them in the Gemini app with [`assets/characters/prompts.html`](assets/characters/prompts.html) (44 images, 27 ⭐ first), save to `assets/characters/incoming/tinku|pinku/`. 🤖 Claude: background removal, sizing, consistency check, contact sheet → your approval. Meanwhile Claude builds the character template with stand-ins. Plan in [`assets/characters/GUIDE.md`](assets/characters/GUIDE.md).
- [x] ~~**Step 7 Visuals** per VISUALS.md §7~~: replaced by Phases 2–3 (scene crafting, scene library, map toolkit, cast library). Done in v1: second voice, ending exchange, music.
- [ ] **Replace the placeholder Instagram/X links:** `.env` has the platforms' official URLs for now (`INSTAGRAM_URL=https://www.instagram.com/`, `X_URL=https://x.com/`); the end card shows "Simplified By Ravi". Put in your real URLs and `INSTAGRAM_HANDLE` / `X_HANDLE` once the accounts exist. Later: auto-post Shorts to Instagram Reels and X.
- [ ] **→ Phase 5. Step 4 Outline (long videos):** configure later, when we start the long lane. Shorts skip this step.
- [ ] **→ Phase 5. Long-video research tuning:** check claim count (25–40), gap-fill size and run time on a real long topic; warn on Telegram when the Gemini weekly quota drops below 30%.
- [ ] **→ Phase 5. Long lane end to end** (`pipeline/lanes/long.py`): outline → script → voice → scenes → render → thumbnail → approval. First long topics from the v2 backlog (the Hindi `backlog/topics_analysis.md` is superseded).
- [ ] **→ Phase 5. Thumbnails** for long videos (template + text + a character reaction).
- [ ] **→ Phase 2. Headline links:** Google News headlines link to long news.google.com redirect URLs in the description; resolve them to the publisher's real article URL.
- [ ] **→ Phase 4. Disk cleanup:** delete stock clips from a run folder after it's published (a Short folder is ≈275 MB, mostly clips).
- [ ] **→ Phase 2. Whisper captions:** exact word timings instead of the current estimate per scene.
- [x] ~~**Voice samples:** the Hindi Tinku/Pinku dialogue test~~: replaced by picking Indian-English voices in Phase 2.
- [ ] **→ Phase 4. Daily automation:** set `SHORTS_PUBLISH_TIME=09:00` again (testing uses `now`), then a launchd job at 05:30 IST running `python -m pipeline.lanes.shorts --daily`. The Mac must be awake: plugged in with the lid open, or a scheduled wake (`pmset repeat wakeorpoweron`) at 05:25. The pipeline already blocks idle sleep while it runs.
- [ ] Pexels: try again later if Pixabay footage turns out too limited (new keys were paused in Dec 2026).
- [x] ~~Rename the channel to "Simplified By Ravi"~~: done 2026-12-06 (name, handle, code, site pages, docs). Only the site re-upload is left (see Next actions).
- ⚠️ Don't upload a logo on the Google Cloud Branding page. It would force Google's app verification.

---

## Monthly cost tracker

| Month | Language models | Voice | Other | Total | Budget |
|---|---|---|---|---|---|
| 2026-12 | ₹0 | ₹0 | ₹0 | ₹0 | ₹1,000–1,500 (₹1,000 max from 2026-12-13) |

---

## Change log

- **2026-12-05:** Created PLAN.md, phases.md and curr.md. Direction approved; Phase 0 is next.
- **2026-12-05:** Confirmed the budget is in ₹ and the name Dhandha Simplified. Narrowed the agent-account question to options A/B/C.
- **2026-12-05:** Chose option C. Added `claude-options.md` (all three options plus switching steps) and updated PLAN.md and phases.md to match. Waiting for your confirmation to start Phase 0.
- **2026-12-05:** **Phase 0 started.** Claude's setup is done (skeleton, FFmpeg, Remotion brand kit, model layer, YouTube and Telegram code, mascot tooling). Claude self-test passed via Claude Code script mode.
- **2026-12-05:** Step A done: channel created at @SimplifiedDhandha. Click-by-click guide for B–G written.
- **2026-12-05:** B1–B3 done (project `simplified-by-ravi-pipeline`). B4 needs a homepage and privacy policy: Claude made `site/` (for GitHub Pages) plus the logo and wordmark (`assets/brand/`).
- **2026-12-06:** B4–B5, C, D and E done. Pexels skipped (keys paused); Pixabay key moved to its correct `.env` line and tested. Gemini free API switched to `gemini-3.5-flash-lite` for no-search tasks only; Antigravity CLI tested. **Channel renamed to Simplified By Ravi / @SimplifiedByRavi** everywhere. Wrote `SETUP.md` (setup record: what, links, why) and retired `docs/phase0-setup.md`. Mascot (F) moved to To-do. B6 sign-in started.
- **2026-12-06:** **B6 done:** YouTube sign-in connected to Simplified By Ravi (@simplifiedbyravi); private 10-second test upload succeeded. Then the Telegram test passed: chat id saved, test message delivered.
- **2026-12-06:** Checked step G against YouTube's current docs: the private-only lock was removed on 2026-11-02, so **no audit is needed**. Updated SETUP.md, PLAN.md and phases.md.
- **2026-12-06:** **Phase 0 closed** (your OK). Site pages re-uploaded. **Phase 1 started.**
- **2026-12-06:** Phase 1 built: news scan, topic backlog (30 topics), research, fact-check, packs. First pack (gold loans): 9 ✅ / 4 ⚠️ / 1 ❌. Then built the Short chain (script, Sarvam voice, Pixabay visuals with relevance check, Remotion `Short` template, private upload, Telegram ✅/❌, publish/schedule) and started the first Short.
- **2026-12-06:** 🎉 **First Short published** after your ✅ on Telegram: https://youtube.com/shorts/3kUEuCsDMps (gold-loan LTV, 53.7 s, Sarvam `anand_hi_news`, cost ≈₹1.7 voice + ₹0 everything else).
- **2026-12-06:** Step 1 (Discover) upgraded at your request: **6 Hindi sources** added (ABP, Dainik Bhaskar, Zee Business, NBT, Aaj Tak, Google News Hindi business), max 30 headlines per source; **trend signals**: YouTube views this week for each story plus Google Trends India; Gemini shortlists 10 and the final 5 are scored out of 26; **you pick on Telegram** (buttons 1–5 / Skip; after 60 min with no answer it uses #1; settings `SHORTS_PICK_WAIT_MIN`, `SHORTS_PICK_DEFAULT`). Daily command: `python -m pipeline.lanes.shorts --daily`.
- **2026-12-06:** Step 2 (Research) changes: **one gap-fill round** after the first pass (open questions plus quotes not found; quota guard 30%; never repeats), sources already fetched are reused, the verifier prompt now says outright that paywalled or blocked facts are weak and dropped. Found that the Mac **idle-sleeps on battery mid-run** (froze a test call for 50 minutes): the pipeline now keeps the Mac awake (`caffeinate`) while any run is open. Step 4 and long-video items moved to To-do.
- **2026-12-06:** Step 5 (Script) rebuilt as option B: style guide (`prompts/style_guide.md`), example script (`prompts/examples/short_gold_loan.md`), new `script_short.md`, `script_critic.md`, `script_revise.md`. New checks in code: numbers with correct rounding (lakh/crore aware), example math (incl. EMI formula), length 45–55 s. Telegram approval now shows the critic's scores. Known limit: code can't tell if a number from a fact is used for the wrong thing (e.g. the 80% limit for a different loan size); the critic is told to look for that.
- **2026-12-06:** AI label removed (default off; Short #1 updated, its description no longer says "Voice: AI"). Description now has Subscribe + Instagram/X lines. New **end card** (`video/src/compositions/EndCard.tsx`) after every Short; the close scene shows the punchline instead of the old logo card. Logo: 4 "R" options (`video/src/compositions/LogoR.tsx`), one setting `brand.logo` switches it everywhere. Found that **Antigravity CLI can generate images** (₹0, ~1 min each, consistent characters from a reference image) but Google returned "no capacity" on 3 of 5 calls. Character guide: `assets/characters/GUIDE.md`. Review page: `review/2026-12-06/index.html`.
- **2026-12-06:** Characters named **Tinku** (asker) & **Pinku** (explainer), stylised 3D (style 4), same age, different casual clothes; duo image made, reference sheets waiting on Antigravity's **image quota** (≈8–10 images per window, then a ~3h45m wait). Built: two voices in the voice step, the speaker per scene in the script, the random **"samjha? / haan / subscribe" ending** (35 lines each, `pipeline/stages/outro.py`), the subscribe line playing over the end card, captions for the ending lines, and quiet **background music** (10 CC BY tracks, credit in the description). Dialogue test of the RBI script sent to Telegram for a listen.
- **2026-12-06:** **Character template built** (`ShortDuo`): brand top-left, no KYUN HUA? tag, source label bottom-right (your layout notes); stage panel with real headline cards in S1 (one Hindi + one English when available), number / before→after / chain / checklist / keyword / stock graphics; Tinku left, Pinku right with mouth movement from the voice, blinking, reaction poses, pose pops; compact end card with both pointing at Subscribe. New **direction step** (Claude picks poses + panel per line; code checks numbers/poses; rules if it fails). News scan now keeps each headline's publisher and time. Your Tinku images: renamed, 17/19 usable, cut out. RBI preview (Pinku stand-in) sent to Telegram. You're rejecting the old-template RBI Short.
- **2026-12-06:** RBI Short re-made with characters: your Pinku images renamed (7 poses usable; 10 off-model set aside), prep now lines faces up across poses; S4 example changed to a 2% margin so both examples use 7.5% → 8%; voice step reuses unchanged lines (re-voice cost ₹0.31). First character version rejected on Telegram (lips too fast) → mouth movement removed, re-rendered and sent again.
- **2026-12-06:** 🎉 **Short #2 published (first with Tinku & Pinku)** after your ✅ on Telegram: https://youtube.com/shorts/3-onoqsIM0I (RBI rate hike, 61 s, still poses, headline cards, graphics). Two rejected private uploads remain in Studio (RMltatt3fqQ old template, iSW0MmV3zmE with lip movement): delete them when convenient.
- **2026-12-06:** Your review points built: **script approval on Telegram** (✅ / ✏️ / ❌, 60-min auto-continue, new stage `script_review`), **one automatic fix round** for a rejected video (`pipeline/stages/fix.py` + `prompts/fix_router.md`; script / staging / music, then one more review), **review before upload**, re-renders keep the reviewed music track. Script: flexible length up to ~100 s, always an example, complete connected lines, new **final-editor round** (`prompts/script_complete.md`), pause rules for the voice. Voice: " || " beats and longer gaps. Template: bigger speaker pop. Test run `2026-12-06_short_rbi-v3-test` (not sent to Telegram).
- **2026-12-07:** **First full test of the new pipeline** (news scan → your pick on Telegram → research → fact-check → 4 script rounds → script ✅ on Telegram → voice → clips → staging → render → video on Telegram): British whisky story, 16 facts verified, 280 words, video 115 s, voice ₹3.30. You liked the video with no changes; posting it tomorrow (To-do). Timings: research 19 min, script 26 min (slow: the terminal forced Claude to its highest effort level; `.env` now always wins), voice to render 3 min. The topic-pick message now says the script comes in 35–45 min.
- **2026-12-07:** Whisky Short resent to Telegram for approval (no re-render, no changes; the news hasn't moved on). **Descriptions now carry 25 hashtags on a Short** (3 topic + Shorts-feed + broad reach tags; long videos get the same minus the Shorts ones), applied at upload. The hashtags are kept whole even if a long description has to be trimmed.
- **2026-12-07:** 🎉 **Short #3 published** after your ✅ on Telegram: https://youtube.com/shorts/rKA4nH-DeaU ("Scotch par duty ghati, phir bhi itni mehengi kyun?", 115 s, voice ₹3.30), the first with the 25-hashtag description.
- **2026-12-08:** 🎉 **Short #4 published** after your ✅ on Telegram: https://youtube.com/shorts/r7VmyAQFaS8 ("HDFC aur ICICI Bank ₹500 tak ke UPI payment par SMS alert kyun band kar rahe hain?", news pick #1, 24/26). Full daily run: news scan → your pick → research (20 facts, 18 quotes found on the page, 12 min) → fact-check (20 ✅) → 4 script rounds (311 words, est. 107 s) → script ✅ → voice (115.8 s, ₹3.34) → render (116.8 s) → video ✅ → upload → live. About 55 min from pick to live, including your two approvals. Log: `runs/_logs/2026-12-08_daily.log`.
- **2026-12-10:** 🎉 **Short #5 published** after your ✅ on Telegram: https://youtube.com/shorts/BsAtL7_f3R8 ("Bharat mein khet pehli baar 1 hectare se chhote kyun ho gaye aur isse kisanon par kya asar padega?", news pick #3, 22/26). Research 14 claims in 590 s + gap-fill 6 (20/20 quotes found) → fact-check 18 ✅ / 2 ⚠️ → 4 script rounds + one check-fix round (284 words, est. 98 s) → script ✅ → voice (104.8 s, ≈₹3.10) → render (105.8 s) → video ✅ → live 00:23 IST. About 40 min from pick to live. Log: `runs/_logs/2026-12-09_daily.log`. Same night: first views check (see Open questions).
- **2026-12-11:** Short #6 ("US Fed ke ek faisle se India mein sona aur chaandi achanak itna sasta kyun ho gaya?", news pick #1) **stopped silently after the script ✅**: at 12:49 Pixabay's image server answered 429 Too Many Requests, the visuals step had no retry, so the run crashed, and a crash sent nothing to Telegram. (Earlier the same morning a Telegram send for the news pick also failed with "connection reset"; the run was resumed from the finished scan.) **Fixed:** Pixabay calls now retry twice (15 s, 45 s) on 429/5xx; a download that still fails is skipped (next option, at worst the brand background) instead of crashing; shorter fallback queries must keep the subject word ("gold bars closeup" had shrunk to "bars closeup" and matched a cocktail bar); any crash in the Shorts lane now sends a ⚠️ Telegram message with the stage and the resume command. Resumed at 19:12 → render OK (113.3 s, 20.7 MB). Sent for video approval at 19:16, but at 19:36 one SSL error while polling Telegram killed the wait (same weakness as the morning's connection reset). **Fixed:** Telegram sends retry twice (5 s, 15 s); a failed poll while waiting for a tap just pauses 10 s and polls again until the deadline; the bot token is now hidden in error messages (request errors include it in the URL, and the first crash alert sent it to the owner's chat). Video re-sent at 19:38 for approval. 🎉 **Short #6 published** 22:05 IST after your ✅: https://youtube.com/shorts/QvOyDzGJZ6c (the tap took a while to register: several Telegram polls stalled and timed out at 65 s, so the button seemed dead).
- **2026-12-12:** **New direction discussed** (4 rounds, nothing built): English scripts with an Indian-English voice (Sarvam for now), global viral topics, scene-by-scene template, interactivity chosen per video by a cheap research pass, a growing character cast (different faces, fixed personalities), stylised 3D AI clips (no label), Shorts 70–90 s, long 2.5–5 min, speed 1.10–1.15×, relevant hashtags only, same channel. Second laptop ruled out for models (no suitable GPU). Hosting options written up as Path 1 (Modal), Path 2 (free APIs: mostly one-time trials) and Path 3 (rotation across sources, recommended). All in [`new_requirements.md`](new_requirements.md).
- **2026-12-13:** **New direction agreed** (round 5, nothing built yet). Read the two references: Quiet Wolf (324k subscribers in 14 weeks; every shot an AI clip, too expensive for us) and DamianoNotes' X post (a map explainer: GeoGlobeTales' El Niño reel, 29.4M views, no AI video). Priced services that host open video models: every shot an AI clip would cost ₹5,000–11,000 a month, so AI video is parked. Decided: 5 Shorts and 2 long videos a week, ₹1,000 a month at most, Shorts never over 90 s, map / character / mixed formats chosen by topic, every line acted out on screen, characters stay stills (new poses and characters made as needed and saved), wider topics (geopolitics, natural events, historic events). Written into [`new_requirements.md`](new_requirements.md) (§2–8, §11–12, round 5 of the log).
- **2026-12-13:** **v2 merged into the plan.** [`PLAN.md`](PLAN.md) rewritten as v2 (English, global stories, map / character / mixed formats, every line acted out, cast of stills, interactivity per video, 16 pipeline stages incl. the new interaction brief, scene crafting, assets and visual check, ₹1,000 budget, updated risks and success measures). [`phases.md`](phases.md) re-planned: Phases 0–1 kept, old Phases 2–5 replaced by **2 First English Shorts in the new style → 3 Scene library, cast library, interactivity → 4 Shorts at 5 a week → 5 Long videos live → 6 Grow & optimise**. To-do items tagged with their phase; the mascot (F) is replaced by the cast. `new_requirements.md` stays as the discussion record and keeps the parked AI-video research.
- **2026-12-13:** **Phase 1 closed** (your OK). **Phase 2 started:** first English Shorts in the new style.
- **2026-12-13:** **Phase 2 build, day 1.**
  - **English scripts:** new style guide and script prompts. Story shape, 6 opening types and 4 ending types (code blocks repeats), 70–90 s (≤ 90), 2.8 words/s plus pauses. The Hindi prompts are kept in `prompts/v1_hindi/`.
  - **Voice:** `SARVAM_LANGUAGE` setting; 12 English samples sent to Telegram (₹3.90).
  - **Captions:** Whisper (mlx-whisper, on this Mac, ₹0) gives exact word times.
  - **Discover v1 (global):** Google News world, India, science and business; BBC; Al Jazeera; Reuters; NASA EO; GDACS; Wikipedia most-viewed and "on this day"; Google Trends US, UK and India; YouTube most popular. News and evergreen picks, scored /36. Reddit is blocked from here and skipped.
  - **Map toolkit:** NASA satellite maps in day, night and dark styles; camera moves; glows, routes with a character travelling, wind streaks, labels, icons; ~26 s to render 15 s. Place lookup (`tools/places.py`) covers countries, provinces, seas, regions, cities and sea waypoints.
  - **Scene crafting** (`stages/craft.py`): Claude plans shots per line, the code checks the template rules, one fix round.
  - **Visual check** (`stages/check.py`): Claude looks at a frame of every shot.
  - **Publishing:** English metadata, relevant hashtags, credits.
  - **Fix round:** adapted to v2.
- **2026-12-13:** **First v2 test Short (Kaliningrad, map), not sent yet.**
  - **The pipeline ran end to end:** research (13 facts verified), English script, voice, captions, 34 shots (7 types), assets, render (80.7 s, 4.5 min), visual check.
  - **Length fix:** the first voice was 102.5 s. Real scripts speak ~14 characters/s, slower than the samples, so the estimate now counts characters per speaker (`VOICE_CPS`, `VOICE_CPS_ASKER`). New guard: if the recording is over 90 s, ONE automatic trim round re-records only the changed lines (here 102.5 → 80 s, ₹1.74).
  - **The visual check caught:**
    - labels and icons overlapping on maps (being fixed in the map engine);
    - a counter ring that looked full at 50%, and an uneven icon grid (being fixed);
    - the director using a glow for Kaliningrad because it didn't know provinces can be highlighted (prompt fixed).
  - **Telegram:** bots can't send videos over 50 MB, so a smaller review copy is sent; YouTube still gets the full file.
  - **Scene director's wishlist** (images to make for future videos): Tinku "this tiny" pinch pose, Tinku on a map looking far away, a conference-table setting, a railway border crossing, a NATO-style shield icon, a GPS pin, a power pylon, an LNG platform.
  - **Provisional voices** until you pick: E1 `shubh_en_narration` (Pinku/narrator) and A1 `dev_en_conversational` (Tinku), pace 1.12, set in `.env`.
  - **Fixed after the check:** the map engine now avoids overlaps (labels and icons move clear of each other, no jitter); the counter ring shows the real %; the icon grid is regular; character-scene labels no longer overlap. Music now follows the video's mood (tracks tagged in `assets/music/credits.json`): this Short got "Investigations" instead of "Lobby Time". Only 2 of the 10 tracks suit tense stories, so more go on the Phase 3 list.
  - **Preview sent to your Telegram** (test only, no approve buttons; 80.7 s). Waiting for your feedback.
- **2026-12-13:** **Your feedback on the first preview:** the explanation was good and easy to follow, but it felt slow; you asked for American voices like the El Niño Shorts, sent as videos.
  - **Speed:** 1.10–1.20× from now on: `SARVAM_PACE` 1.12 → 1.18, and shorter gaps between lines for every voice. The old voice ran 2.21 words/s; the American versions run 2.5–2.9, about the pace of US explainer Shorts.
  - **American voices:** Gemini TTS (free API tier; ~₹1.5 per Short on a paid key). Sarvam has only Indian accents. ElevenLabs (the usual "El Niño" sound) needs a paid plan (Starter ~$5–6/month) and an account; not tried yet.
  - **Free-tier limit found:** 10 requests a day per Gemini TTS model, so the whole script is spoken in one take and cut into lines by Whisper (1 request per Short; Whisper heard 99% of the words in all 3 takes).
  - **Sent the same Short in 4 voices** (same shots, re-timed to each voice): US-1 Charon + Puck (61 s), US-2 Fenrir + Achird (61 s), US-3 Algenib + Zubenelgenubi (70 s), IN Shubh + Dev at 1.18 (76 s).
  - The 4 versions are test copies, `runs/<Kaliningrad run>__us1/__us2/__us3/__in`. After your pick, the picked one becomes the real version and the other copies are deleted (they would otherwise count in the "recent openings" variety check).
  - **New:** `craft.retime(run)` moves the same shots onto a new voice's word times, with no new plan and no Claude call. The render now rebuilds the assets itself if they're older than the voice or the shot plan (the first try at the 4 versions played the old 80 s shot timing over the new voice).
  - **Length estimate to fix after the pick:** the US voices speak ~19.8 characters/s and the IN voice ~16, but `VOICE_CPS` is still 14, so scripts come out short (61 s here). Set it to the chosen voice's rate so scripts fill 70–88 s.
- **2026-12-13:** **Voice rotation (your decision):** all 4 sets stay, one per video (see phases.md, Phase 2 "Voices"). Kaliningrad → US-3, Nvidia → US-1. The script's length target follows the chosen voice's speaking rate.
- **2026-12-13:** 🎉 **First v2 Short published** (Phase 2's map Short) after your ✅ on Telegram: https://youtube.com/shorts/airq_ytu37A ("Why Does Russia Own a Piece of Land Trapped Inside Europe?", 1:03, English, US-2 voice = Gemini Fenrir + Achird, 34 shots of 7 types, music "Investigations", 13 verified facts, 8 sources in the description, 16 tags, 22 hashtags).
  - The run folder is now the US-2 version. The first (Indian-voice) version is kept as `…__v1_sarvam`; the other test copies are deleted. Variety checks now skip `__` folders.
  - The Instagram/X lines are left out of descriptions until real profile links are set (they pointed at the bare home pages).
  - Still to do for Phase 2: the character or mixed Short, then your OK that both look different from the old template.
- **2026-12-13:** **Rename postponed:** YouTube blocks name changes for 7 days, so the name stays Simplified By Ravi until about 2026-12-20 (to-do above); the pipeline is switched back to Simplified By Ravi / @SimplifiedByRavi. You set the description yourself (with "Simplified By Ravi"). Through the API: the channel keywords now say "Simplified By Ravi", and the subscribe-only banner is live. Logo: you picked A.
- **2026-12-13:** **Channel art made:**
  - **Banner (2560×1440):** background by Antigravity (Earth at night with glowing routes, navy and marigold). The name, tagline, logo and Like / Share / Subscribe buttons are drawn in code (`video/src/compositions/ChannelArt.tsx`, composition `ChannelBanner`), all inside YouTube's safe area, so phones show them too.
  - **Logos:** A and B by Antigravity, C drawn in code (`ChannelLogo`). Files are in `assets/brand/v2/`.
- **2026-12-13:** **New name: Planet Simplified** (your choice), tagline "What happened, why, and how." Through the API: description, keywords, default language English, country India are set; the name change was ignored by YouTube (Studio only). The name is updated in the prompts, brand kit, hashtags (#PlanetSimplified) and docs. The handle (@SimplifiedByRavi in the watermark and channel link) changes after you claim @PlanetSimplified. Not done yet: the website pages in `site/` (they still describe the old Hindi channel and need re-uploading to GitHub Pages), a new logo and banner (the current "S with growth bars" is about business).
- **2026-12-13:** **Channel name discussion started:** the channel has no description, keywords or default language yet (4 subscribers, 6 videos), so renaming now costs little. Free handles found include @PlanetSimplified, @SimplifiedAtlas, @PocketAtlas and @PlainPlanet.
- **2026-12-13:** **Second test topic researched:** "Why is Nvidia renting AI chips instead of selling them?" (character video, 21/21 facts verified). The script waits for your feedback on the first preview.
- **2026-12-13:** **Token use cut (fact-check) and the playbook built.**
  - **Where the tokens went:** the Kaliningrad Short used about 1 million Claude tokens; the fact-check was 783k of them (all 20 claims, with browsing), although the script used only 10.
  - **Two-level fact-check** (`pipeline/stages/verify.py`, new `prompts/fact_screen.md`): quick check of all claims, full check of the cited ones only (`verify_cited`, run by the script stage, also after ✏️ changes and fix rounds), one fact fix round (`script.check_facts`). The full-check prompt now skips re-opening the source page when its text is already there and opens at most 2 pages per claim. Claims whose page couldn't be read are marked "unread": the script may use them, and the full check decides.
  - **Tests** on the Kaliningrad claims (reports in that run's `plant_test/`): 4 planted errors plus the 7 claims the old check rejected plus 5 true controls. **Full check (new rules, Opus):** all 7 old rejections caught, 3 of 4 planted errors caught (the 4th, "July 1945" for the Potsdam Conference, is arguably true: it ran 17 July–2 August), ~30k tokens per claim (was ~39k). **Quick check:** the same catches for ~14k tokens in total. **Sonnet:** let 1 old rejection through and used ~40k tokens per claim, so the full check stays on Opus.
  - **Whole flow on a copy of the run:** quick check 20k + full check of 10 cited facts 239k + one fact fix round 17k (it rewrote one line, whose essay-only fact failed) = **276k instead of 783k**. Estimated video total: **~0.5M Claude tokens instead of ~1M**.
  - **Playbook:** `playbook.md` (seeded with your rules, the America→Europe and bank-withdrawal examples, and the Kaliningrad notes), `pipeline/common/playbook.py` (`--add`, `--show`, `--condense`), hooks in the script review and video review, tidy-up after publishing.
  - Also: the Telegram script and video messages now say how the video's facts were checked; `pack.md` shows quick/full per claim; the per-video cost report no longer counts archive and test copies.
- **2026-12-13:** **Your feedback built: lighter models, length, endings.**
  - **Models:** `config.claude_model(stage)` picks the model per step: Opus for the script (draft, revision, final edit, your changes) and the shot plans; Sonnet for both fact-check levels, check fixes, trim, fact fix, visual check, fix planning and the playbook tidy-up. **Sonnet tests:** quick check identical to Opus (7/7 old rejections, 3/4 planted, ~14k tokens for 16 claims); full check 6/7 + 3/4 with ~40k tokens per claim, but at half the price per token (~$0.55 vs $0.82 on the test set).
  - **Length:** 65–75 s by default (~190–220 words for the US voices), up to 90 s if the story needs it, never over 90. The checks flag only under ~55 s or over 90 s.
  - **Endings:** style guide, final editor, critic and example script now require the ending to call back to the opening, sum up the whole story and not be rushed. The closing lines are 10% slower (`VOICE_END_FACTOR`), with a 0.6 s pause before them, and the last picture holds 1.2 s (was 0.7). Tested by re-timing Kaliningrad's voice in a copy: its last line went from 5.4 s to 6.0 s.
  - **Playbook:** your Kaliningrad notes (rushed end, ending should relate to the start, timing not strict, 65–75 s) added as notes and rules.
- **2026-12-13:** **Your script-stage design built** (`VERIFY_MODE=script`, now the default; `cited` and `all` remain as fallbacks).
  - **Step 4 dropped:** the verify stage now only labels facts by code (no model call): quote found on its page, page unreadable, Wikipedia, opinion/analysis URL, source 3+ years old. Kaliningrad: 8 of 20 got a ⚠ label.
  - **New script order:** draft (Opus) → critique (Gemini) → revise (Opus) → **fact check (one fresh Gemini call with Google Search, `prompts/script_factcheck.md`)** + code checks → **final edit (Opus) fixes both** → script review. Removed: the check-fix round, the full Claude check, the fact-fix round and the trim round. A flagged fact still in the final script is caught by code and shown on Telegram. Your ✏️ changes and ❌ fix rounds: the changed lines get one Gemini check; problems are shown, not looped.
  - **Length:** estimate gate 80 s; the code speed-up (≤ 1.20×) replaces trimming.
  - **Endings:** "complete the opening" (callback optional) in the style guide, critic, final editor, example and playbook.
  - **Fallbacks on Sonnet:** if Antigravity fails, research and the fact check fall back to Sonnet (never Opus).
  - **Gemini test passed** (after you re-verified your Google account for Antigravity). Test: the Kaliningrad script with the 4 planted errors and the 7 facts the old check rejected worked into its lines, plus 8 true lines (reports in that run's `plant_test/report_script_gemini_*.md`).
    - **Run 1:** planted 4/4, old rejections 2/7 (it caught the 2 plainly wrong ones but trusted Wikipedia-only and old-essay facts), 1 flag on a true line (actually fair: "Lithuania stopped sanctioned goods by rail" leaves out that transit resumed under quotas in July 2022).
    - **Change:** the checker now also sees our code's ⚠ labels per fact and must confirm a ⚠ fact on an independent reliable source (Wikipedia, mirrors and blogs don't count); overstatement ("confirmed" vs "agreed in principle") counts as a problem.
    - **Run 2:** planted **4/4**, old rejections **5/7**, false alarms **0/8**. Missed only the two borderline ones (the Moscow distance, which Sonnet also passed, and a Wikipedia border length close to official figures). It also found that Kaliningrad has three air bases, not two. For comparison, Opus 3/4 + 7/7 and Sonnet 3/4 + 6/7, each with 1 false alarm.
    - **Cost:** ~560k Gemini tokens, 4.6 min, about 1% of the weekly Antigravity limit per check; 0 Claude tokens.
  - **Expected Claude use per Short:** ~165k tokens (Opus ~125k: draft, revise, final edit, scene plan; Sonnet ~42k: visual check), ~210k when the visual check needs a scene fix. This morning: ~1,020k, all Opus.
- **2026-12-13:** **Clean-up for the new flow** (your request). Removed what only the old Hindi videos used. Everything removed from the project is still in git history (commit 9a8ab04 "before new approach").
  - **Old Hindi video path:** the direction step (`direct.py`, `prompts/director.md`), Pixabay stock clips (`visuals.py`), the `Short` / `ShortDuo` / `EndCard` templates and their render code, and the old branch of the ❌ fix round. v2 renders only with `StoryShort`.
  - **Old files:** the mascot ("Munshi ji", replaced by the cast) and `mascot_prep`, the Hindi prompt archive (`prompts/v1_hindi/`), the Hindi long-video topic list (`backlog/`, remade by `discover topics` when long videos start), the 6 Dec design mock-ups (`review/`), the character style options not chosen (`explore/round2`), the stand-in image, the rejected and extra pose images, and an empty PyCharm sample (`main.py`). Kept: `explore/round3` (Pinku and Tinku's style reference) and the accepted pose originals (`characters_prep` needs them).
  - **Local only (not in git):** deleted the test runs, the Kaliningrad Sarvam-voice copy, the demo renders (`video/out/`), and the stock clips, voice pieces and music copies of the 6 published Hindi Shorts. Their records and final videos are kept. `runs/` went from 2.1 GB to 0.3 GB.
  - Checked: every pipeline module loads, the StoryShort props build for Kaliningrad, and the video code type-checks.
