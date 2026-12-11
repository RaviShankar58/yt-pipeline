# CURRENT STATUS

**Last updated:** 2026-12-11
**Current phase:** **Phase 1: Research & verification** (🔄 building) + **first Short end-to-end** (your request: publish one real Short first, then refine each stage)
**Full plan:** [`PLAN.md`](PLAN.md) · **Phase details:** [`phases.md`](phases.md) · **Setup record:** [`SETUP.md`](SETUP.md)

---

## Snapshot

| Phase | Status | Notes |
|---|---|---|
| 0. Setup & foundations | ✅ Done (2026-12-06) | A–E done, G not needed. Mascot, banner and profile picture carried to To-do. See [`SETUP.md`](SETUP.md) |
| 1. Research & verification | 🔄 Building | News scan, topic backlog, research, fact-check |
| 2. Script & voice | ⬜ Not started | |
| 3. Shorts live | ⬜ Not started | Needs the mascot (F) first |
| 4. Long videos live | ⬜ Not started | |
| 5. Grow & optimise | ⬜ Not started | |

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

---

## Open questions

- 🗣 **TO DISCUSS: views are falling.** Checked 2026-12-10 00:01 IST (YouTube API): #1 gold 54 s → 30 views, #2 RBI 62 s → 58, #3 Scotch 116 s → 22, #4 UPI 117 s → 4. Likely cause: Shorts doubled in length (~2 min loses the Shorts-feed test audience); the 25-hashtag description started at the same time (#3), so the two can't be separated. Short #5 (farm size, 105.8 s) is another data point; check its views after 24–48 h. Points to discuss:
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
- ⏸ **F.** Mascot: later (see To-do).

### 🤖 Claude
- [x] Project skeleton, FFmpeg, Remotion brand kit, Hindi rendering.
- [x] Switchable model layer. Self-tests passed: **Claude** (claude_code), **Gemini** (Antigravity CLI with web search), **Gemini free API** (no-search tasks), **Pixabay** (images and videos).
- [x] Antigravity CLI JSON output and quota confirmed.
- [x] Renamed everything to Simplified By Ravi / @SimplifiedByRavi. Wrote [`SETUP.md`](SETUP.md) (replaces `docs/phase0-setup.md`).
- [x] B6: signed in (token in `secrets/youtube_token.json`), channel confirmed, private test upload OK (video id wTkZ6MZsj0Y).
- [x] Telegram self-test passed (chat id saved to `.env`, test message sent).
- [x] G: checked the current rules. No audit needed; the default quota covers ~10× our heaviest day.
- [ ] After F: clean the mascot poses; profile picture and banner.

---

## To-do (later)

- [x] ~~Post the whisky Short~~: 🎉 published 2026-12-07 13:23 IST after your ✅: https://youtube.com/shorts/rKA4nH-DeaU (no re-render, new hashtags).
- [ ] **Length estimate counts pauses:** the whisky script was estimated at 97 s but the explanation ran 107 s (the " || " beats and longer gaps aren't counted). Add them to the estimate so scripts stay under ~100 s. Seen again on 2026-12-08: the UPI script was estimated at 107 s (already over the limit; the one fix round didn't shorten it enough) and the voice ran 115.8 s. And on 2026-12-09: farm-size script est. 98 s, voice 104.8 s.
- [ ] **F. Mascot "Munshi ji"**: make the character sheet and 13 images in the Gemini app ([`assets/mascot/PROMPTS.md`](assets/mascot/PROMPTS.md)), save them to `assets/mascot/raw/`, then Claude runs `mascot_prep`. **Needed before Phase 3.**
- [ ] **Channel banner** (2560×1440, after F so it can include the mascot).
- [ ] **Profile picture:** the logo (`assets/brand/logo-800.png`) or the mascot face (`13_profile.png`) after F; your choice.
- [ ] **New logo (option 4, "spark R") is applied in the code.** You: upload `assets/brand/logo-square-800.png` as the YouTube profile picture (Studio → Customisation → Branding), and re-upload `site/logo-120.png` and `site/favicon.png` to the GitHub Pages repo. Banner after the characters are final. Old "S" files kept in `assets/brand/old-S/`.
- [ ] **Characters (Tinku & Pinku, style 4):** Tinku ✅ 12 poses (redo `t05_worried`). Pinku ✅ 7 poses; still missing p03_point_left, p07_idea, p12_thumbs_up, p14_serious (the tries came out off-model) and the non-⭐ ones. Mouth-open images not needed any more. 👤 You: make them in the Gemini app with [`assets/characters/prompts.html`](assets/characters/prompts.html) (44 images, 27 ⭐ first), save to `assets/characters/incoming/tinku|pinku/`. 🤖 Claude: background removal, sizing, consistency check, contact sheet → your approval. Meanwhile Claude builds the character template with stand-ins. Plan in [`assets/characters/GUIDE.md`](assets/characters/GUIDE.md).
- [ ] **Step 7 Visuals:** build per [`VISUALS.md`](VISUALS.md) §7 (template with the characters, graphics library, headline cards, reaction poses and stage plan per scene, end card with characters, illustrations with fallback). Done: second voice, ending exchange, music.
- [ ] **Replace the placeholder Instagram/X links:** `.env` has the platforms' official URLs for now (`INSTAGRAM_URL=https://www.instagram.com/`, `X_URL=https://x.com/`); the end card shows "Simplified By Ravi". Put in your real URLs and `INSTAGRAM_HANDLE` / `X_HANDLE` once the accounts exist. Later: auto-post Shorts to Instagram Reels and X.
- [ ] **Step 4 Outline (long videos):** configure later, when we start the long lane. Shorts skip this step.
- [ ] **Long-video research tuning:** check claim count (25–40), gap-fill size and run time on a real long topic; warn on Telegram when the Gemini weekly quota drops below 30%.
- [ ] **Long lane end to end** (`pipeline/lanes/long.py`): outline → script → voice → visuals → render → thumbnail → approval. Pick the first 8 long topics from `backlog/topics_analysis.md`.
- [ ] **Thumbnails** for long videos (template + text + mascot after F).
- [ ] **Headline links:** Google News headlines link to long news.google.com redirect URLs in the description; resolve them to the publisher's real article URL.
- [ ] **Disk cleanup:** delete stock clips from a run folder after it's published (a Short folder is ≈275 MB, mostly clips).
- [ ] **Whisper captions:** exact word timings instead of the current estimate per scene.
- [ ] **Voice samples:** listen to the Tinku/Pinku dialogue test on Telegram and confirm both voices or switch.
- [ ] **Daily automation:** set `SHORTS_PUBLISH_TIME=09:00` again (testing uses `now`), then a launchd job at 05:30 IST running `python -m pipeline.lanes.shorts --daily`. The Mac must be awake: plugged in with the lid open, or a scheduled wake (`pmset repeat wakeorpoweron`) at 05:25. The pipeline already blocks idle sleep while it runs.
- [ ] Pexels: try again later if Pixabay footage turns out too limited (new keys were paused in Dec 2026).
- [x] ~~Rename the channel to "Simplified By Ravi"~~: done 2026-12-06 (name, handle, code, site pages, docs). Only the site re-upload is left (see Next actions).
- ⚠️ Don't upload a logo on the Google Cloud Branding page. It would force Google's app verification.

---

## Monthly cost tracker

| Month | Language models | Voice | Other | Total | Budget |
|---|---|---|---|---|---|
| 2026-12 | ₹0 | ₹0 | ₹0 | ₹0 | ₹1,000–1,500 |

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
