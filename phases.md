# Phases: how we build it

Requirements live in [`PLAN.md`](PLAN.md). Live progress lives in [`curr.md`](curr.md).

Each phase ends with a **demo plus your sign-off**. Only after that do we update `curr.md` and start the next phase.

👤 = your task · 🤖 = Claude's task · ✅ = done

**Re-planned 2026-12-13** for the v2 direction (PLAN.md v2: English, global stories, every scene crafted, ₹0 visuals). Phases 0–1 are kept as built. The old Phases 2–5 (Hindi script and voice, Shorts live, long videos live, grow) are replaced by the new Phases 2–6 below. What was built in v1 and carries over is listed under "Already built".

| Phase | Name | Output | Status |
|---|---|---|---|
| 0 | Setup & foundations | Accounts, project skeleton, channel, a test private upload | ✅ Done 2026-12-06 |
| 1 | Research & verification | Topic discovery, research, fact-checking | ✅ Done 2026-12-13 (your OK) |
| 2 | First English Shorts in the new style | One map Short and one character or mixed Short, staged scene by scene, published | 🔄 In progress (started 2026-12-13) |
| 3 | Scene library, cast library, interactivity | Full scene library, starter cast library, interaction brief, wider discovery | ⬜ |
| 4 | Shorts at 5 a week | Reliable automatic Shorts, first "does v2 work?" check | ⬜ |
| 5 | Long videos live | 2 long videos a week, outline check, thumbnails | ⬜ |
| 6 | Grow & optimise | Analytics loop, Instagram, cloud, later upgrades | ⬜ |

---

## Already built (v1, Hindi era): carries over

These were built for Shorts #1–6 and are reused or adapted in Phases 2–5:
- **Discover** with an owner pick on Telegram (buttons, default after 60 min), **research** (one pass + one gap-fill, sources opened and quotes checked), **verify** (Claude, batches).
- **Script:** 4 rounds (Claude draft → Gemini critic → Claude revise → Claude final editor) + code checks + one fix round; **script approval on Telegram** (✅ / ✏️ / ❌).
- **Voice** (Sarvam, two voices, loudness-matched, reuse of unchanged lines), **music** (Kevin MacLeod tracks, ducked), **Pixabay** visuals with a relevance check and retries.
- **Direct step** (Claude picks poses and stage per line), **`ShortDuo`** Remotion template, end card, character cut-out tool.
- **Video approval on Telegram** before upload, **one automatic fix round**, private upload, publish/schedule, crash alerts with the resume command, Telegram retries.

---

## Phase 0: Setup & foundations ✅

**Goal:** all accounts, keys and tools ready, the brand decided, and a test video uploaded privately through the API.

**Setup record and guide:** [`SETUP.md`](SETUP.md) (steps A–G: what, links, why, status).

### 👤 Your tasks
- [x] Confirm the **budget currency** (₹) and which accounts run the agents (option C, [`claude-options.md`](claude-options.md)).
- [x] **A.** Create the YouTube channel **Simplified By Ravi** / **@SimplifiedByRavi** (renamed from Dhandha Simplified) (Brand Account, personal Google account) and verify it by phone.
- [x] **B.** Google Cloud project: enable YouTube Data API v3, set the app to *In production*, create a Desktop OAuth client, save it to `secrets/client_secret.json`, then sign in. (B1–B6 ✅, private test upload OK)
- [x] **C.** Create the Telegram bot with @BotFather; token goes in `.env`. (@simplified_by_ravi_bot; test passed)
- [x] **D.** API keys in `.env`: Gemini (free, personal) and Pixabay (one key for images and videos). Pexels skipped: new keys are paused. No Anthropic key under option C.
- [x] **E.** Install Antigravity CLI and log in with your **personal** Google account.
- [x] ~~**F.** Make the mascot "Munshi ji"~~: **replaced** by the cast of characters (PLAN §3.5, 2026-12-13).
- [x] **G.** ~~Submit the YouTube API audit form~~: **not needed**. YouTube removed the private-only rule for unaudited projects on 2026-11-02, and the default quota is enough.

### 🤖 Claude's tasks
- [x] `git init`, `.gitignore` (excluding `.env`, `secrets/`, `runs/`) and the project layout.
- [x] Python environment (`.venv`), dependencies, `config.py`, `.env` / `.env.example`.
- [x] FFmpeg installed. Remotion project in `video/` with fonts; rendering checked with `BrandTest`.
- [x] Shared helpers: run folders (`common/runs.py`), `status.json`, token/cost ledger (`common/costlog.py`).
- [x] Switchable model layer ([`claude-options.md`](claude-options.md)): `llm/claude.py` (`claude_code` active, `anthropic_api` written), `llm/gemini.py` (Antigravity CLI and free API with fallback), `python -m pipeline.selftest …`.
- [x] YouTube OAuth flow and `upload_private()` (`common/youtube.py`, `stages/publish.py`).
- [x] Claude Code and Antigravity CLI script mode tested (JSON output, web tools, quota check).
- [x] Brand kit: colours and fonts (`video/src/brand.ts`); logo option 4 ("spark R").
- [ ] Profile picture and banner (now: logo-based, or with the cast once it settles; see curr.md To-do).
- [x] Check whether the audit (step G) is still needed: it isn't (see SETUP.md G).

---

## Phase 1: Research & verification ✅ (closed 2026-12-13 with your OK)

**Goal:** given a topic, produce a research pack with sources you trust.

### 🤖 Build
- [x] `stages/discover.py`: news lane (Indian business feeds, Gemini ranks the top 5, owner picks on Telegram) and long lane (Gemini proposes topics; YouTube data scores demand and gap → `backlog/topics.csv`).
- [x] `stages/research.py`: Gemini with web search, primary sources first → `research.md` + `claims.json`; the pipeline opens every source, saves a snapshot and checks each quote; one gap-fill round.
- [x] `stages/verify.py`: Claude checks claims in batches → `claims.verified.json` + `verify_report.md`; `--second-opinion`, `--plant N`.
- [x] Prompts: `news_ranker`, `topic_generator`, `researcher`, `researcher_gapfill`, `verifier`.
- [x] `lanes/pack.py`: topic → research → verify → `pack.md`.
- [x] Token use logged per call (ledger + each run's `status.json`).
- [x] ~~Measure the option-A cost on real packs~~: dropped; option C stays (2026-12-13).

### 👤 Review
- [x] ~~Read 5 research packs (Hindi)~~ and ~~review the 30-topic Hindi analysis~~: **superseded** by v2. Research and verification were used for Shorts #1–6 and carry over unchanged; the discovery sources change in Phases 2–3.

### Done when
- ✅ Research and verification work end to end (shown on 6 published Shorts), and you OK'd closing this phase on 2026-12-13.

---

## Phase 2: First English Shorts in the new style 🔄 (started 2026-12-13)

**Goal:** one **map Short** and one **character or mixed Short**, in English, staged scene by scene, approved on Telegram and published. Every new piece is built in a first, small version here; Phase 3 grows them.

### 👤 Your tasks
- [ ] Set the channel's default language to **English** in YouTube Studio (Settings → Channel → Basic info).
- [x] **Voices:** on 2026-12-13 you chose to keep all 4 voice sets from the Telegram comparison and rotate them, so the channel doesn't always sound the same (`VOICE_ROTATION` in `.env`, `pipeline/stages/voices.py`): US-1 (Charon + Puck, clear explainer), US-2 (Fenrir + Achird, high-energy), US-3 (Algenib + Zubenelgenubi, documentary), IN (Sarvam Shubh + Dev, Indian English). Each topic family has a first and second choice (history and geopolitics: US-3, US-1; business: US-1, IN; natural events: US-2, US-3; viral: US-2, IN; India stories: IN first), never the same set twice in a row. The set is chosen before the script, because each speaks at its own rate (script length targets follow it: US-1/2 about 210–250 words, US-3 180–220, IN 170–200).
- [ ] Make any images Claude lists as missing for the first two Shorts, in the Gemini app (prompts supplied).
- [ ] Optional: download DamianoNotes' free Map Explainer kit (follow him on X on his page) into `references/`; Claude reads it before building the map toolkit.
- [ ] Approve or reject the two Shorts and give feedback on the look.

### 🤖 Build
- [x] **English scripts:** rewrite `prompts/style_guide.md` and the script prompts for English (simple words, story shape, opening types, number style, sensitive-topic rules); length 70–90 s, never over 90 s, with the **pause-aware length estimate** (curr.md To-do); one speaker per line. *(Done 2026-12-13: new style guide, script/critic/revise/complete prompts, an English example; the Hindi prompts are kept in `prompts/v1_hindi/`. The estimate counts words at 2.8/s, measured on the English samples, plus pauses.)*
- [~] **Voice:** one voice per speaking character, speed 1.10–1.20× (your change on 2026-12-13: the first preview felt slow). Two providers, set by `VOICE_PROVIDER`:
  - `sarvam`: Indian English (`SARVAM_LANGUAGE=en-IN`), `SARVAM_PACE=1.18`.
  - `gemini`: American English (Gemini TTS, free API tier). The whole script is spoken in **one take** as a two-speaker dialogue, then cut into lines with Whisper. Reason: the free tier allows only 10 requests a day per model, and one take also sounds more natural. Daily limit reached → the next model is tried (3.8 Flash → 3.1 Flash → 2.5 Flash). Speed `VOICE_SPEED=1.12` (time-stretch, pitch kept).
  - Shorter pauses for all voices: 0.20 s same speaker, 0.30 s turn change, 0.45 s before the close, 0.35 s for a " || " beat.
  - *Waiting for your pick from the 4 versions on Telegram; then re-measure the length estimate (`VOICE_CPS`) for the chosen voice.*
- [x] **Captions:** Whisper word timings on the final audio (replaces the per-scene estimate). *(`stages/captions.py`: mlx-whisper large-v3-turbo on this Mac, ₹0; caption words keep digits and take the heard words' times.)*
- [x] **Discover v1 (global):** Google News world, Wikipedia most-viewed, Reddit daily top (RSS), Google Trends (global and India), YouTube most-popular in US/UK/India (check it still returns data); Gemini ranks a shortlist; your pick on Telegram as now. *(Done: plus BBC, Al Jazeera, Reuters, NASA Earth Observatory, GDACS alerts and Wikipedia "on this day"; news and evergreen picks, scored /36. Reddit refuses automated readers from here (403/429), so it's skipped quietly.)*
- [~] **Scene crafting v1** (`stages/craft.py`, replaces `direct.py`): format choice (map, character, mixed) and a scene brief per line; code checks the template-breaking rules (≥4 scene types, opening type not repeated from the previous 2, characters only when needed). *(Built: `stages/craft.py` + `prompts/scene_director.md`; checks pace, variety, the asker on screen, icons, poses, places and numbers; one fix round. Being tested.)*
- [x] **Map toolkit v1** (Remotion): Blue Marble and Natural Earth base; camera move to any place; glowing region; route and arrow; labels; icon drop (Fluent 3D emoji); dark map; a character travelling along a path on the map. *(Done: `video/src/map/`, `tools/map_prep.py`, `tools/places.py` (names → coordinates and views: countries, provinces, seas, regions, cities, sea waypoints). Day, night and dark styles. Limit: the closest zoom is ~14° wide until Sentinel-2 is added; the poles can't be shown on this flat map.)*
- [~] **Scene library v1:** map, character on the map, character scene (full-screen setting with characters acting out the line), number counter, A vs B, headline cards, timeline. New full-screen layout: no characters parked at the bottom.
- [~] **Assets v1** (`stages/assets.py`, replaces `visuals.py`): search stored images by tag → new image from Antigravity with a consistency check → closest stored pose → graphic; Pixabay fallback.
- [x] **Openings and endings vary;** the fixed "Samjha? / Haan / subscribe" ending is removed. *(Opening and ending types are in the script; the checks block repeats.)*
- [x] **Publish:** English metadata (`en` language), hashtags per PLAN §3.8 (relevant only), tags field, sources in the description; resolve Google News redirect links to the real article (curr.md To-do). *(Done, except Google News links: decoding them needs Google's internal endpoint, which we don't use. Instead the publisher's own link is used where the feed gives one, otherwise the headline with the publisher's site.)*
- [~] **Visual check v1:** Claude looks at a frame of each scene; one fix round.
- [x] **Token cut: two-level fact-check** (2026-12-13, your OK): a quick check of every claim (no browsing) picks what the script may use; the full check (Claude browses) runs only on the facts the script cites, with one fact fix round. Tested with planted errors plus the claims the old check rejected (reports in the Kaliningrad run's `plant_test/`). Fact-check ~276k tokens instead of ~783k; a video ~0.5M Claude tokens instead of ~1M. *(To confirm on the first fresh topic after Nvidia.)*
- [x] **Owner's playbook** (`playbook.md`, 2026-12-13): your rules, examples and per-video notes, read by the script writer, critic, scene director and visual check. Telegram reviews are added automatically; tidy-up into rules with your ✅ on Telegram.
- [x] **Script-stage redesign** (2026-12-13, your design): no claim check (code labels), one Gemini fact check of the script's facts before the Opus final edit, no fix or trim rounds, an 80 s estimate gate with a code speed-up. Gemini test: planted errors 4/4, old rejections 5/7, false alarms 0/8 (Sonnet: 3/4, 6/7, 1).

### Done when
- One map Short and one character or mixed Short are approved on Telegram and published: English, ≤ 90 s, at least 4 scene types each.
  - [x] Map Short: Kaliningrad, published 2026-12-13 (https://youtube.com/shorts/airq_ytu37A; 63 s, 7 scene types).
  - [ ] Character or mixed Short (next: Nvidia, researched 2026-12-13).
- You agree they no longer look like the old template.

---

## Phase 3: Scene library, cast library, interactivity

**Goal:** enough variety and stored assets that no two videos look alike, and each video's interactivity comes from research.

### 👤 Your tasks
- [ ] Make the **starter library** in the Gemini app (Claude supplies the list and prompts: common poses and expressions for Tinku and Pinku, extras, settings).
- [ ] Approve new main characters on Telegram; review their personality cards.

### 🤖 Build
- [ ] **Cast library** (`assets/cast/`): per character a reference sheet, pose and expression images, voice and personality card; extras and settings; tags and search; the new-main-character flow with your ✅ (at most 1 per video); a prompt sheet for the starter library.
- [ ] **Personality cards** for Tinku and Pinku (and new characters); the script writer gets the cards of the characters in each video.
- [ ] **Rest of the scene library:** data map (NASA, NOAA), myth vs fact, countdown or ranking, pause-and-guess with timer, chat bubbles, archive photo with pan and zoom.
- [ ] **Look and sound:** mood per topic (colours and music), a sound-effects library (whoosh, pop), depth layers and glow.
- [ ] **Map toolkit v2:** 3D globe, closer zooms (Sentinel-2 2016, with credit), data overlays.
- [ ] **Interaction brief** (`stages/brief.py`): related videos by outlier score, ~50 comments, one free Gemini call, cached by topic group; the comment question is posted automatically (you pin it).
- [ ] **Visual references pass** (optional, quota-aware): Gemini watches the top 1–2 related videos and notes how they stage the key moments.
- [ ] **Discover v2:** the ~50-channel watchlist (views per hour since upload) and the outlier finder (daily search cap).

### Done when
- 5 Shorts in a row each use at least 4 scene types, with no opening type repeated within 3 videos, and each uses its interaction brief.
- The starter library is stored and tagged, and at least one new pose or extra was made and reused automatically.

---

## Phase 4: Shorts at 5 a week 🚀

**Goal:** 5 Shorts a week reach your phone for approval and publish with little effort from you.

### 👤 Your tasks
- [ ] Approve or reject Shorts for 2 weeks (10 Shorts) and give feedback.
- [ ] Decide the posting time (09:00 or 19:00 IST).
- [ ] Give the pipeline read-only Analytics permission (one re-consent), so it can send stats.

### 🤖 Build
- [ ] **Daily automation:** a launchd job on the 5 Short days with a wake schedule; the posting slot back on (`SHORTS_PUBLISH_TIME`).
- [ ] **Stats message on Telegram:** views at 48 h, "viewed vs swiped away" and average % viewed per Short.
- [ ] **The "does v2 work?" check** after the first 10 English Shorts, against the Hindi Shorts #1–6, written up in `curr.md`.
- [ ] **Housekeeping:** disk cleanup of published run folders; monthly cost total in `curr.md`.

### Done when
- 10 Shorts published in 2 weeks on schedule, each needing ≤ 5–10 minutes of your time.
- The first "does v2 work?" check is written up.

---

## Phase 5: Long videos live 🎬

**Goal:** 2 long videos a week (2.5–5 min, usually mixed format) with your outline check and thumbnail choice.

### 👤 Your tasks
- [ ] Approve outlines (2 a week), pick thumbnails, do the final review.

### 🤖 Build
- [ ] `stages/outline.py`: the one-page outline you approve on Telegram.
- [ ] Long script: 2.5–5 min, chapters, open questions ("the third reason is the strange one").
- [ ] 16:9 versions of the scene library and the map toolkit; picture changes every 4–6 s.
- [ ] Long-video research tuning: claim count, gap-fill size and run time on a real long topic.
- [ ] `stages/thumbnail.py`: 3 options (2–4 big words, a character reaction or main visual).
- [ ] `lanes/long.py` end to end; subtitles (SRT) and chapters uploaded; Shorts linked to their long video (by hand in Studio if the API can't).
- [ ] Teaser Shorts from a long video's research, when they fit.

### Done when
- 4 long videos published across 2 weeks on schedule, each needing ≤ 20 minutes of your time.

---

## Phase 6: Grow & optimise 📈

Do these one at a time, by priority, after reviewing a month of data.

- [ ] **Learn loop:** YouTube Analytics (retention, click rate, subscribers per video) → `insights.json`, feeding topic ranking and the interaction brief.
- [ ] Thumbnail and title testing (YouTube's built-in "Test & compare" where available).
- [ ] **Instagram Reels and X** cross-posting of Shorts.
- [ ] Move scheduling from the Mac to a small cloud server (or the second laptop for light jobs).
- [ ] A better or local voice model.
- [ ] **AI video lane** when there's budget: the parked research in [`new_requirements.md`](new_requirements.md) ("Parked: AI video models and hosting").
- [ ] Sponsorship workflow (ASCI-compliant labels).
