# Phases: how we build it

Requirements live in [`PLAN.md`](PLAN.md). Live progress lives in [`curr.md`](curr.md).

Each phase ends with a **demo plus your sign-off**. Only after that do we update `curr.md` and start the next phase.

👤 = your task · 🤖 = Claude's task · ✅ = done

| Phase | Name | Output | Status |
|---|---|---|---|
| 0 | Setup & foundations | Accounts, project skeleton, channel, mascot, a test private upload | ✅ Done 2026-12-06 (mascot carried to To-do) |
| 1 | Research & verification | Topic discovery, research, fact-checking; the 30-topic analysis | 🔄 In progress |
| 2 | Script & voice | Hinglish scripts, chosen voice, captions | ⬜ |
| 3 | Shorts live | Daily Shorts with Telegram approval and publishing | ⬜ |
| 4 | Long videos live | 2 long videos a week, with outline check and thumbnails | ⬜ |
| 5 | Grow & optimise | Analytics loop, Instagram, cost tuning, cloud, later upgrades | ⬜ |

---

## Phase 0: Setup & foundations

**Goal:** all accounts, keys and tools ready, the brand decided, and a test video uploaded privately through the API.

**Setup record and guide:** [`SETUP.md`](SETUP.md) (steps A–G: what, links, why, status).

### 👤 Your tasks
- [x] Confirm the **budget currency** (₹) and which accounts run the agents (option C, [`claude-options.md`](claude-options.md)).
- [x] **A.** Create the YouTube channel **Simplified By Ravi** / **@SimplifiedByRavi** (renamed from Dhandha Simplified) (Brand Account, personal Google account) and verify it by phone.
- [x] **B.** Google Cloud project: enable YouTube Data API v3, set the app to *In production*, create a Desktop OAuth client, save it to `secrets/client_secret.json`, then sign in. (B1–B6 ✅, private test upload OK)
- [x] **C.** Create the Telegram bot with @BotFather; token goes in `.env`. (@simplified_by_ravi_bot; test passed)
- [x] **D.** API keys in `.env`: Gemini (free, personal) and Pixabay (one key for images and videos). Pexels skipped: new keys are paused. No Anthropic key under option C. The voice key comes in Phase 2.
- [x] **E.** Install Antigravity CLI and log in with your **personal** Google account.
- [ ] **F.** Make the **mascot** in the Gemini app ([`assets/mascot/PROMPTS.md`](assets/mascot/PROMPTS.md)). ⏸ Moved to later (curr.md To-do); needed before Phase 3.
- [x] **G.** ~~Submit the YouTube API audit form~~: **not needed**. YouTube removed the private-only rule for unaudited projects on 2026-11-02, and the default quota is enough.

### 🤖 Claude's tasks
- [x] `git init`, `.gitignore` (excluding `.env`, `secrets/`, `runs/`) and the project layout from PLAN §6.
- [x] Python environment (`.venv`), dependencies, `config.py`, `.env` / `.env.example`.
- [x] FFmpeg installed. Remotion project in `video/` with Devanagari fonts (Poppins and Mukta); Hindi rendering checked with `BrandTest`.
- [x] Shared helpers: run folders (`common/runs.py`), `status.json`, token/cost ledger (`common/costlog.py`).
- [x] Switchable model layer ([`claude-options.md`](claude-options.md)):
  - [x] `llm/claude.py`: `claude_code` backend (option C, active, **self-test passed**) and `anthropic_api` backend (option A, written but untested until a key exists)
  - [x] `llm/gemini.py`: Antigravity CLI and free-API backends with automatic fallback (written; test waits on steps D/E)
  - [x] settings in `.env`; `python -m pipeline.selftest keys|claude|gemini|gemini_api|telegram|pixabay|all`
- [x] YouTube OAuth flow and `upload_private()` (`common/youtube.py`, `stages/publish.py`); test waits on step B.
- [x] Mascot prompts (`assets/mascot/PROMPTS.md`) and the background-removal tool (`pipeline/tools/mascot_prep.py`).
- [x] Claude Code script mode tested from Python (JSON output, structured output, web tools, token logging).
- [x] Antigravity CLI script mode: JSON output confirmed (~23 s with web search); quota check via `agy usage`. Free Gemini API is used only for no-search tasks (no free search quota); web-research backup is Claude.
- [x] Brand kit: colours and fonts (`video/src/brand.ts`).
- [ ] Logo, profile picture and banner (after step F).
- [x] Check whether the audit (step G) is still needed: it isn't (see SETUP.md G).

### Done when
- `python -m pipeline.stages.publish --test` uploads a 10-second test video as **private**, and you can see it in YouTube Studio.
- `python -m pipeline.selftest claude` and `python -m pipeline.selftest gemini` both pass. A test switch of the Claude backend's setting works.
- The mascot's 12 transparent PNGs are in `assets/mascot/poses/`.
- The channel exists with a logo and banner.

---

## Phase 1: Research & verification

**Goal:** given a topic, produce a research pack with sources that you trust. Also produce the first real output: the **30-topic analysis**.

### 🤖 Build
- [x] `stages/discover.py`
  - [x] **News lane:** 14 feeds (ET, Mint, Inc42 and BusinessLine directly; Moneycontrol, Business Standard, Financial Express and Reuters through Google News, because they block feed readers). Noise filter, duplicate merge, and Gemini ranks the top 5 by India relevance, curiosity, clear "why" and safety → `candidates.json` + `candidates.md`. **Tested: 250 headlines → 5 picks in ~1.5 min.**
  - [x] **Long lane:** Gemini proposes topics across the 5 pillars (with web search); YouTube search data (existing Hindi long videos, views, age, views/subscribers) scores demand and gap → `backlog/topics.csv` + `backlog/topics_analysis.md`.
- [x] `stages/research.py`: Gemini with web search, primary sources first → `research.md` + `claims.json` (id, claim, importance, source URL, exact quote, source date and type). Then the pipeline **opens every source itself**, saves a text snapshot (`sources/`) and checks whether each quote is really on the page.
- [x] `stages/verify.py`: Claude checks claims in batches (3 in parallel), using the saved page passage as evidence and opening pages or searching itself when needed → `claims.verified.json` + `verify_report.md`. `--second-opinion` asks Gemini about weak/false ones. `--plant N` runs the planted-error test.
- [x] Prompts in `prompts/`: `news_ranker`, `topic_generator`, `researcher`, `verifier`.
- [x] `lanes/pack.py`: topic → research → verify → **`pack.md`** (the one document you review). Sources: `--news 1`, `--backlog T07`, `--topic "..."`; `--run` resumes.
- [x] Log token use per call (ledger + each run's `status.json`). `python -m pipeline.common.costlog --per-video` gives the average option-A cost per Short and long video.
- [ ] Measure the option-A cost on real packs (needs the 5 packs).

### 👤 Review
- [ ] Read **5 research packs** (3 news, 2 evergreen) and mark any wrong or weak claims the verifier missed.
- [ ] Review the **30-topic analysis** and pick the first 8 long-video topics.
- [ ] Check the measured option-A cost against the budget and update [`claude-options.md`](claude-options.md).

### Done when
- The verifier catches every wrong claim we deliberately plant in a test pack.
- You judge 5 out of 5 packs "trustworthy enough to script".
- The backlog has 30 scored topics, and the first 8 are chosen.

---

## Phase 2: Script & voice

**Goal:** scripts that sound like a good Hinglish explainer, read aloud by a voice you like.

### 🤖 Build
- [ ] `prompts/style_guide.md`: Hinglish tone, "aap", sentence length, lakh/crore formatting, showing $ amounts in ₹ too, banned phrases (advice-like wording), a hook formula, and a pronunciation list for brands and jargon.
- [x] `stages/script.py` for **Shorts**: draft (Claude) → critique (Gemini) → one revision (Claude), with the style guide (`prompts/style_guide.md`) and an example script; code checks every number (rounding allowed), "maan lijiye" example math, and length (since 2026-12-06: follows the depth, up to ~100 s); one fix round. Saves `script.draft.json`, `script_critique.json`, `script.json`, `script_check.json`.
- [x] (2026-12-06) **Final-editor round** (Claude, `prompts/script_complete.md`): fills gaps (headline explained, complete and connected lines, consistent example, voice punctuation and " || " beats). **Script approval on Telegram** (✅ / ✏️ / ❌, goes ahead after 60 min). **One automatic fix round** after a rejected video (`stages/fix.py`). Video review now happens before the upload.
- [ ] `stages/script.py` for long videos: Scenes carry narration, on-screen text, a visual cue, a `mascot_pose` and the claim IDs they rely on. Also outputs title options, description, tags, chapters and the thumbnail idea. A built-in check fails the script if any number isn't backed by a verified claim.
- [ ] `stages/outline.py` (long videos only): the one-page outline you approve.
- [ ] **Voice comparison:** the same 3 scripts read by Sarvam Bulbul, Google Cloud TTS (Hindi), ElevenLabs stock Hindi voices and IndicF5, each tried with the script in **Devanagari** and in **Roman** Hinglish. Output is a set of labelled MP3s for blind listening.
- [ ] `stages/voice.py` with the chosen provider: one clip per scene, loudness normalised, then joined into `voice.mp3`.
- [ ] `stages/captions.py`: Whisper word timings matched to the script text → `captions.json` and an `.srt` file.

### 👤 Review
- [ ] Blind listening test: pick the voice and the script form (Devanagari or Roman).
- [ ] Read 3 scripts aloud in your head: do they sound natural? Mark lines that sound off.
- [ ] Choose the caption style (Devanagari or Roman Hinglish).

### Done when
- One news topic goes all the way from topic to `voice.mp3` and `captions.json` with one command.
- You approve the voice and the script tone.

---

## Phase 3: Shorts live 🚀

**Goal:** a Short is produced every day, reaches your phone for approval, and publishes at 19:00.

### 🤖 Build
- [ ] Remotion `Short` template, 1080×1920:
  - hook card with a big number
  - word-by-word captions
  - mascot entrances by pose
  - logo and number cards, simple charts
  - stock B-roll
  - background music ducked under the voice
  - end card: "Poori kahani →"
- [ ] `stages/render.py`: turns `script.json`, the voice and the captions into Remotion props, then renders `render.mp4`.
- [ ] `stages/publish.py`:
  - upload as private, with metadata (title, description, hashtags, category, language `hi`, not made for kids, AI disclosure)
  - on approval: set to public, or schedule for 19:00
- [ ] `review/telegram_bot.py`:
  - sends the preview link, title, description and any flagged claims
  - ✅ Approve / ❌ Reject buttons, plus a note on rejection
  - a rejection re-runs only the stage it concerns
- [ ] `lanes/shorts.py`: runs all stages in order. A launchd job at 06:00 with a wake schedule. Telegram alert if anything fails.
- [ ] Teaser-Short mode: build a Short from an existing long video's research (used once long videos exist).

### 👤 Review
- [ ] Approve or reject daily Shorts for **7 days in a row**, and give feedback on visuals, pace and captions.

### Done when
- 7 Shorts published on 7 consecutive days, with ≤ 5 minutes of your time each.
- If the API audit isn't approved yet: you flip each approved Short to public by hand in Studio.

---

## Phase 4: Long videos live 🎬

**Goal:** 2 long videos a week (Wednesday and Sunday) with your outline check and thumbnail choice.

### 🤖 Build
- [ ] Remotion `Long` template, 1920×1080, with:
  - title and section cards
  - animated charts (bar, line, pie, waterfall for "where the money goes")
  - India map, flow diagrams (A → B → C)
  - logo comparison cards, number counters
  - stock B-roll, mascot reaction moments every 30–60 seconds
  - chapter markers
- [ ] `stages/thumbnail.py`: a Remotion `Thumbnail` template that renders 3 options (2–4 big words, a mascot reaction, a logo or main visual).
- [ ] `lanes/long.py`:
  - pick from the backlog → research → verify → **outline sent to you on Telegram for ✅** → script → voice → render → thumbnails
  - private upload → your final ✅ → scheduled publish
- [ ] Upload subtitles (SRT) and chapters in the description.
- [ ] Link each Short to its long video. Check whether the API supports the Short's "related video" field; if not, this is a step you do by hand in Studio.
- [ ] Teaser Shorts: 2 per long video.

### 👤 Review
- [ ] Approve outlines (2 per week), pick thumbnails, and do the final review.

### Done when
- 4 long videos published across 2 weeks on schedule, each needing ≤ 20 minutes of your time.

---

## Phase 5: Grow & optimise 📈

Do these one at a time, by priority, after reviewing a month of data.

- [ ] **Learn loop:** YouTube Analytics API → click rate, watch time, subscribers per video → `insights.json`, feeding back into topic scoring and hook style.
- [ ] Thumbnail and title A/B testing (YouTube's built-in "Test & compare" where available).
- [ ] **Instagram Reels** cross-posting of Shorts (Instagram Graph API, which needs a business or creator account).
- [ ] Cost tuning: prompt caching, model mix, and reusing research across a Short and its long video.
- [ ] Move scheduling from the Mac to a small cloud server.
- [ ] Mascot "talking" effect: 2 mouth shapes that switch with the volume of the voice.
- [ ] Optional upgrades: clone your own voice (record ~30 minutes of clean Hindi), English versions, a few AI video clips per video, sponsorship workflow (ASCI-compliant labels).
