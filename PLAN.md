# PLAN — Product Requirements (PRD)

**Project:** Automated YouTube pipeline for an English explainer channel: the world's big stories, told simply
**Created:** 2026-12-05 · **v2:** 2026-12-13, the new direction merged from [`new_requirements.md`](new_requirements.md) (that file keeps the discussion record and the parked AI-video research)
**Status:** v1 (Hindi business Shorts) built and used for Shorts #1–6. v2 approved; build starts with [`phases.md`](phases.md) Phase 2.
**Related docs:** [`phases.md`](phases.md) (how we build it, phase by phase) · [`curr.md`](curr.md) (where we are right now) · [`VISUALS.md`](VISUALS.md) (v1 look; partly replaced by §3.4–3.5)

---

## 1. Vision

A channel that explains **the stories moving the world** (geopolitics, natural events, history everyone remembers, business and money) in simple English that Indians find easy to follow.

Every video is a **story**. It opens with something that grabs attention, then shows how this is happening, how it happened, or what will happen next. **Every line is acted out on screen** with maps, graphics and our own cast of characters, so no two videos look the same.

AI agents do most of the work: they find topics, research them, check facts, write scripts, voice them, stage every scene, make the videos and thumbnails, and publish. **Nothing goes public until the owner approves it.**

**Why v2** (2026-12-12/13):
- Views on the Hindi Shorts #1–6 were low and falling (30, 58, 22, 4 … views).
- Every video used the same template with only the topic changing. Viewers got nothing new to look at, and YouTube's "inauthentic content" monetization policy (July 2025) targets mass-produced, templated videos.
- The topics (gold-loan LTV, RBI rates, farm size) were narrow Indian policy news that faded within days and interested few people.

---

## 2. Goals and non-goals

### Goals
1. Publish **5 Shorts and 2 long videos a week**, mostly automatically.
2. **Every fact is checked against a source** before it reaches a script.
3. **No two videos look the same:** each is staged scene by scene from its own script (§3.4).
4. Owner review takes **about 1.5 hours a week** or less.
5. Running cost stays within **₹1,000 a month** (§8). Visuals cost ₹0.
6. Runs on the owner's Mac. Every stage can be re-run on its own.

### Not in scope for now (may come later)
- AI video clips and animated, lip-synced characters: parked because of cost (§3.6)
- A real face, or a clone of the owner's own voice
- Cloud hosting
- Investment advice or stock tips, **ever**
- Photorealistic AI images or video, **ever** (§3.7)

---

## 3. Channel

| Item | Decision |
|---|---|
| **Name** | **Simplified By Ravi** (@SimplifiedByRavi) for now; renaming to **Planet Simplified** (@PlanetSimplified), chosen 2026-12-13, after YouTube's 7-day wait (from about 2026-12-20). Tagline: "What happened, why, and how." ("Dhandha Simplified" until 2026-12-06.) |
| **Handle** | **@SimplifiedByRavi**: youtube.com/@SimplifiedByRavi |
| **Tagline** | To be decided: the Hinglish one (*Har cheez ke peeche ka business…*) no longer fits (§10) |
| **Audience** | Mainly **Indians** aged 18–35, plus anyone who follows world stories in English |
| **Language** | **English**: simple words, short sentences, simple explanations, examples that are easy for Indian viewers. An India angle only when it fits naturally, never forced. |
| **Voice** | **Sarvam Bulbul, Indian-English voices** (clear and neutral; no British accent), one voice per speaking character. Pace **1.10–1.15×, never above 1.15×**, set through the engine's pace setting, not by speeding up the audio afterwards. A better or local voice may replace it later. |
| **Face** | Faceless, with a cast of original stylised 3D characters (§3.5) |
| **YouTube settings** | Channel default language English; every new upload's audio language English. The 6 Hindi Shorts stay up. |

### 3.1 Topics

**Goal:** topics people around the world are already watching and searching for, mostly in English, each told as a story. Not just business news.

| Family | Examples |
|---|---|
| **Geopolitics** | conflicts, borders, chokepoints (Strait of Hormuz, Red Sea, Taiwan Strait), alliances, world-moving decisions |
| **Natural events** | cyclones, earthquakes, volcanoes, floods, heatwaves, El Niño |
| **Historic events everyone remembers** | what happened, how, and what it means today |
| **Business and money** | world business stories, the business behind brands, what the news does to your wallet |
| **Viral world stories and proven evergreen topics** | outliers: videos with 5–10× more views than their channel has subscribers |

- **The theme:** how this is happening, how it happened, or what will happen next.
- **Every video is a story:** an opening that grabs attention (the El Niño reel: "Just imagine if a giant natural fan that helps cool the eastern Pacific suddenly stopped working"), a simple step-by-step explanation, and an ending that pays off the opening.
- **Explain who is affected:** cover the countries, regions or continents a story is about, in plain terms.
- **Mix:** across the families, leaning evergreen (it keeps earning views; Quiet Wolf grew on evergreen topics only). The split is tuned from our own results.
- **Speed:** news fades within 24–48 h, so a news topic must go live the same day. Visuals come from code and stored images, so nothing waits on a GPU.
- **Sensitive topics** (war, conflicts, India–Pakistan, China, religion): see the content rules (§3.7). They can get limited ads, which we accept knowingly.

### 3.2 Formats and lengths

| Format | Size | Length | Words at ~1.12× (to calibrate with the real voice) | How often |
|---|---|---|---|---|
| **Short** | 1080×1920 | **65–75 s by default**; up to 90 s when the story needs it to be complete (a few videos); **never over 90 s** | ~190–220 at 65–75 s (per voice set) | **5 a week** |
| **Long video** | 1920×1080 | **2.5–5 min** | ~420–840 | **2 a week** |

**Visual format, chosen per topic.** Ask: *"Where does this story happen?"*

| Format | When | Looks like |
|---|---|---|
| **Map video** (El Niño type) | The story happens in places: countries, routes, regions, oceans | Satellite map with camera moves, glowing regions, arrows and wind streaks, 3D icons, labels, counters, data maps; a dark map for history |
| **Character video** (Tinku/Pinku type, redesigned) | The story is about your money, your phone, your habits or a company | Characters in illustrated settings acting out the lines, plus graphics |
| **Mixed** | Both a place and an effect on people or wallets (e.g. "Red Sea attacks: why your phone costs more") | Map parts and character parts; a character can stand, point or travel on the map |

No fixed weekly split. Long videos are usually mixed.

- **Story shape:** opening (its type varies, §3.4) → simple step-by-step explanation → ending that pays off the opening (a loop back to the start, a comment question, or a twist).
- Word-by-word captions burned into the video.
- **Long videos:** chapters, subtitles (SRT) and 3 thumbnail options.
- **Teaser Shorts:** a Short may be cut from a long video's research when it fits; it then links to that video.
- **Posting schedule:** Shorts go public right after approval while testing; a fixed slot later (09:00 or 19:00 IST, §10). Long videos on Wednesday and Sunday at 18:00 IST (first guess; analytics will refine it).

### 3.3 Interactivity, decided per video

After a topic is picked, a **cheap research pass on related videos** decides how to make this video interactive, using as few AI tokens as possible:

1. **Code only:** search YouTube for the topic's top related videos and pick the top 3 by outlier score (views ÷ the channel's subscribers), plus their lengths. About 200 of the 10,000 daily YouTube API units.
2. **Code only:** fetch about 50 top comments from those videos. Comments show what viewers asked, argued about and joked about.
3. **One cheap AI call** (free Gemini, not Claude) on a trimmed input of about 3–5k tokens. It returns a short **interaction brief**: the hook style that worked, 1–2 interactive moments, the comment question, the pacing, and what to avoid.
4. **Optional, only if Gemini quota allows:** watch the first 15–20 s (the hook) of the #1 video.
5. **Cache** each brief by topic group. Similar topics reuse a recent brief; the briefs grow into our playbook.
6. **Visual references, optional, quota-aware:** the free Gemini API (it can watch YouTube links; tested 2026-12-13) watches the top 1–2 related videos and notes how they show the key moments: backgrounds, maps, images, metaphors. This feeds scene crafting (§3.4). We borrow ideas, never footage.

The brief picks from a **default menu**, or proposes something new it saw working:
- a guess-the-answer pause with a countdown
- a comment question, posted automatically (the owner pins it with one tap: YouTube's API can't pin comments)
- a Shorts ending that runs back into the opening, so viewers rewatch
- an open question in long videos ("the third reason is the strange one")
- an "A or B?" choice for the viewer
- a myth-vs-fact quiz
- "rank these"
- a character speaking straight to the viewer

Later, our own retention data (read-only Analytics permission) feeds in, so the brief learns what works on our channel.

### 3.4 Scenes: every line is acted out

- **The picture shows what the line says.** The owner's examples:
  - "If you go from America to Europe" (no transport mentioned): a world map where one of our characters travels from America to Europe.
  - "If you withdraw all your money from the bank": our character at a bank counter withdrawing money. If the next moment is tense, the bank staff look worried, and our character's face fits the scene (happy, relieved or worried, whatever the story needs).
- **Scene crafting** (after the script ✅): for every line, a **scene brief**: setting or background, map and path (if any), who is in the scene, each character's pose and expression, props, images, camera move, mood, sound effect. Then each piece is found or made (§3.5).
- **Time over money:** visuals cost ₹0, so we spend time instead. Each scene is thought through, and the right map, expression, character and image are found or made for it.
- **References:** the visual-reference pass (§3.3, item 6) shows how related videos stage the key moments.
- **Attractive, not plain:** depth (layered images), glow and light, smooth camera moves, small sound effects (whoosh, pop) on changes.
- **Check:** Claude looks at a frame of every scene before the video goes to Telegram. One fix round, never a loop.

**Breaking the template (rules the code checks):**
1. **Characters appear when a scene needs them** (the hook, a reaction, a punchline, acting out a line), not parked on screen for the whole video. Otherwise the picture fills the screen.
2. **Layout is chosen per scene** from the scene library.
3. **Openings vary:** a shocking number, a map zooming in, a myth, a question to the viewer, a character moment. Never the same type of opening as the previous 2 videos.
4. **Endings vary:** loop back to the opening, a comment question, a twist. The v1 "Samjha? / Haan / subscribe" ending goes.
5. **Mood per topic:** colours and music fit the story (dark and tense for war and history, bright for science, warm for money).
6. **At least 4 different scene types per video.** The picture changes every 2–3 s in Shorts and every 4–6 s in long videos (the interaction brief can adjust it).

**Scene library** (Remotion, ₹0; it grows when topics need new types):
- map: camera move and zoom to any place, glowing regions, arrows and routes, wind or current streaks, labels, icons dropping in
- character on the map: standing, pointing, travelling along a path
- data map: temperature, rain, population (NASA, NOAA)
- character scene: an illustrated setting (bank, street, office, port) with characters acting out the line
- A vs B split · number counter · timeline · headline cards · myth vs fact · countdown or ranking · pause-and-guess with timer · chat bubbles between characters
- archive photo (public domain, with credit), moved with pans and zooms

**What each scene is made with:**

| Content | Made with |
|---|---|
| Text, numbers, charts, maps | Remotion (code), so they're always exact |
| Settings and characters | Our own stills in the characters' style (§3.5), moved in code: pops, depth layers, pans, zooms, pose and expression swaps |
| Real people and real events | Names, flags, maps, headline cards, public-domain archive photos |
| Anything that fails | Stock (Pixabay), then a Remotion graphic |
| AI video clips | ⏸ Parked (§3.6) |

**Map toolkit (all free):**

| Need | Source | Licence |
|---|---|---|
| Satellite base map | NASA Blue Marble; Black Marble (night lights) for dark scenes | Public domain |
| Closer zooms | Sentinel-2 cloudless **2016** (EOX) | CC BY 4.0, credit needed. Later editions are non-commercial: don't use |
| Countries, borders, cities, rivers | Natural Earth | Public domain |
| Data maps | NASA, NOAA | Public domain |
| 3D icons | Microsoft Fluent 3D emoji; missing ones made in our style (§3.5) | MIT |
| Archive photos | Wikimedia Commons | Checked per image, credit given |
| Map maths, 3D globe | d3-geo, three.js | Open source |
| Music, sound effects | Current Kevin MacLeod tracks, Pixabay, YouTube Audio Library | Free, credit where required |

**From the v1 look ([`VISUALS.md`](VISUALS.md)), still valid:** style 4 characters, no lip movement, the speaker pop, quiet music ducked under the voice, headline cards drawn by us (never invented or reworded). **Replaced:** the fixed layout with both characters parked at the bottom, the hook always being Tinku over headline cards, and the fixed ending.

### 3.5 Characters: a growing cast of stills

- **Stills, not animated video.** Characters are images in our stylised 3D style (style 4), like Tinku and Pinku. Code adds the motion: pops, breathing, blinks, pose and expression swaps, moving across a map. No AI video. No lip movement: a speaking character holds a pose that fits the line.
- **New poses and new characters are made when a scene needs them, and saved for future videos.** That covers:
  - new poses and expressions for existing characters (withdrawing money, travelling, worried, cheering)
  - new main characters like Tinku and Pinku, each with a personality card
  - extras: bank staff, officials, scientists, sailors, a crowd
  - settings and props in the same style (a bank counter, a port, a newsroom)
- **Reuse first.** The library is searched before anything is made. Every image is tagged (character, pose, expression, action, setting).
- **Starter library:** before daily runs, a first set of common poses, expressions, extras and settings is made, so most scenes reuse something and few images are needed per video.
- **Made with (₹0):**
  - Antigravity CLI, automatically: consistent characters from a reference image. Small quota (≈8–10 images per ~3h45m); Google sometimes answers "no capacity".
  - The owner in the Gemini app (≈100 images a day on AI Pro): reference sheets for new main characters, and the starter library.
  - If neither is ready in time: the closest stored pose, then a graphic.
- **Checks:** Claude compares each new image with the character's reference sheet (one retry). A new **main** character also needs the owner's ✅ on Telegram before it's stored. New poses, extras and settings are seen in the video approval. At most 1 new main character per video.
- **Not only Tinku and Pinku.** Scenes can use anyone from the cast library, and each character has a different face.
- **Personality card** for each main character, in the spirit of BB Ki Vines (same format idea, original characters):
  - **Look:** one signature colour or prop, recognisable within a second on a phone.
  - **Role in an explainer:** e.g. the know-it-all who explains, the sceptic ("why should I care?"), the money-minded uncle, the Gen-Z intern who speaks in memes.
  - **Speech:** speaking style, 1–2 catchphrases, voice and pace.
  - **Relationships and running jokes** with the others.
- **The script writer gets the cards** of the characters in a video, so every line stays in character.
- **Stored per character:** reference sheet (front, side, ¾), pose and expression images, voice, personality card.
- **Voices:** each main character who speaks gets their own Indian-English Sarvam voice. The number of distinct voices caps how many main characters can speak.
- The v1 mascot ("Munshi ji") is replaced by this cast.

### 3.6 Parked: AI video clips

Not now: no budget. Every shot as an AI clip (the Quiet Wolf way) would cost ₹5,000–11,000 a month even on the cheapest hosted open models. The requirements for when it comes back (stylised 3D only, image-to-video from stored characters, one bounded quality check, clip library, swappable backends, a model test first) and the hosting research (Modal, hosted open models, prices) are in [`new_requirements.md`](new_requirements.md) §8 and "Parked: AI video models and hosting".

### 3.7 Content rules (enforced by the pipeline)

1. **Explain, don't advise.** No buy/sell/hold advice on any stock or product (YouTube's policy on finance advice; SEBI's rules on finance influencers).
2. **Every number and claim** on screen or in the script maps to a source URL in `claims.json`, and that source has been re-checked. Facts we can't verify are dropped.
3. **No accusations** of fraud or wrongdoing unless several strong sources back them. If unsure, drop it.
4. **Sensitive topics** (war, conflicts, India–Pakistan, China, religion): neutral tone, every claim fact-checked, no graphic images, no inflammatory titles.
5. **No character looks like a real person** (president, CEO, celebrity). Real people appear only as names, flags, maps, headline cards and public-domain archive photos.
6. **Never photorealistic AI images or video,** so YouTube's "altered or synthetic content" label isn't needed (`YT_SYNTHETIC_DISCLOSURE=false`). If realistic AI footage is ever used, the label goes back on.
7. **Licences:** every map, data set, icon, photo and music track comes from a source whose licence allows a monetized channel, with credit where required. Logos and screenshots only for commentary or explanation.
8. **Sources in every description** (a habit taken from Quiet Wolf).
9. Label any future sponsorships as ASCI guidelines require.
10. **The owner's playbook** ([`playbook.md`](playbook.md)) is read by the script writer, script critic, scene director and visual check before every video. It holds the owner's rules, examples and notes from every review, so each video learns from the last.

### 3.8 Hashtags and metadata

- **More hashtags, all relevant to the video,** in this order:
  1. 3 topic hashtags first (YouTube shows them above the title).
  2. Relevant tags for the people, countries, regions, companies and niche.
  3. The Shorts tags.
- **Capped at 30.** YouTube ignores all hashtags on a video that has more than 60.
- **No unrelated reach tags** (this replaced the 2026-12-07 rule on 2026-12-12).
- **Tags field:** the hidden YouTube tags field is filled with relevant keywords too.
- Title and description in English; the description lists the sources and the music credit.

---

## 4. Pipeline: what each stage must do

Each video gets its own **run folder**. Every stage reads files from that folder and writes new ones, so any stage can be re-run alone. Every AI step gets **one bounded extra round, never a loop**; optional steps are skipped when quota is low.

| # | Stage | Input → output | Must do |
|---|---|---|---|
| 1 | **Discover** | signals → `candidates.json` | **Code collects the signals; AI only ranks the final shortlist.** YouTube most-popular in the US, UK and India (News, Education, Science & Tech); a watchlist of ~50 global English channels ranked by views per hour since upload; an outlier finder (videos with 5–10× more views than the channel has subscribers; daily search cap, since each YouTube search costs 100 units); Reddit daily top posts (worldnews, geopolitics, economics, todayilearned…, via RSS); Wikipedia's most-viewed pages; Google Trends (global and India) and Google News world headlines. The owner picks on Telegram (as in v1). **Long lane:** a topic backlog scored by demand and competing videos. |
| 2 | **Research** | topic → `research.md` + `claims.json` | Gemini with web search, primary sources first. Each claim has a source URL and the supporting quote; the pipeline opens every source and checks the quote. One gap-fill round. |
| 3 | **Verify** | `claims.json` → `claims.verified.json` | **Labels only, by code** (no model call): was the quote found on its source page, is the source Wikipedia, an opinion piece or old. The real fact check runs on the script: after the revision, **one fresh Gemini call with Google Search checks every fact the script states**, and the Opus final edit fixes what it finds. (`VERIFY_MODE=cited` / `all` keep the older Claude checks.) |
| 4 | **Interaction brief** | topic → `brief.json` | The research pass on related videos (§3.3): related videos, comments, one free Gemini call; optional hook watch and visual references; cached by topic group. |
| 5 | **Outline** (long only) | verified claims → `outline.md` | One page: hook, sections, key numbers. **The owner approves it before production.** |
| 6 | **Script** | claims + brief → `script.json` | English story script (§3.1). Claude drafts → Gemini critiques → Claude revises once → Claude final editor fills the gaps; code checks numbers, examples and length (one fix round). Each line has a speaker from the cast (the script writer has their personality cards). The opening type differs from the previous 2 videos. Also: title options, description, sources, hashtags and tags, chapters (long), thumbnail idea (long), the comment question. **Then Telegram: ✅ / ✏️ change (applied once) / ❌ drop;** no answer in 60 min = it goes ahead. |
| 7 | **Voice** | `script.json` → `voice.mp3` | Sarvam Indian-English, one voice per speaking character, pace 1.10–1.15× through the engine. One clip per line; loudness-matched. |
| 8 | **Captions** | `voice.mp3` → `captions.json` (+ `.srt` for long) | Word timings from Whisper (local) on the final audio, checked against the script text. |
| 9 | **Scene crafting** | script + timings + brief → `scenes.json` | Chooses the format (map, character or mixed) and writes a scene brief for every line (§3.4). Code checks the template-breaking rules. Replaces v1's Direct step. |
| 10 | **Assets** | `scenes.json` → `assets/` | Finds or makes every piece: cast library search → a new image from Antigravity (checked) → the closest stored pose → a graphic; maps and data from the toolkit; archive photos; icons; stock as fallback; music and sound effects by mood. Replaces v1's Visuals step. |
| 11 | **Render** | everything above → `render.mp4` | Remotion scene library: 9:16 for Shorts, 16:9 for long videos; burned-in captions; music ducked under the voice. |
| 12 | **Visual check** | `render.mp4` → `visual_check.json` | Claude looks at a frame of every scene; one fix round. |
| 13 | **Thumbnail** (long only) | script → `thumb_{a,b,c}.png` | 1280×720, under 2 MB, 2–4 big words, a character reaction or main visual, high contrast. |
| 14 | **Review** | render + metadata → approve/reject | Video to Telegram with the title and fact counts; ✅ / ❌ (+ note). **A ❌ with a note gets one automatic fix round**; never a second. Only an approved video is uploaded. A new main character's ✅ also comes here. |
| 15 | **Publish** | approval → live video | Upload private, then public on approval or at the slot. Category Education, language `en`, not made for kids, metadata per §3.8. Post the comment question (the owner pins it). |
| 16 | **Learn** (later) | YouTube Analytics → `insights.json` | Retention, click rate and subscribers per video feed topic ranking and the interaction brief. |

---

## 5. Requirements beyond features

- **Safety:** nothing becomes public without the owner's explicit approval. Uploads go up private first.
- **Secrets:** API keys live in a `.env` file that git ignores. They never appear in logs, commits or messages.
- **Every run is traceable:** each run folder has a `status.json` with the stage, timestamps, cost and errors. Nothing is overwritten silently; re-runs are versioned.
- **Speed:** a news Short is ready for review the same day it's picked.
- **Failure handling:** network calls retry; a stage that still fails sends the owner a Telegram message with the stage and the resume command, then stops. Never publish a partial result.
- **Cost tracking:** every paid call's cost is logged per run and summed per month in `curr.md`.

---

## 6. Architecture

```
SHORTS LANE (5 a week)
Discover → Telegram pick → Research → Verify → Interaction brief → Script
      → Telegram script ✅/✏️/❌ → Voice → Captions → Scene crafting → Assets
      → Render (9:16) → Visual check → Telegram video ✅/❌ (one fix round)
      → Upload private → Publish

LONG LANE (2 a week)
Backlog → Research → Verify → Interaction brief → Outline ✋ → Script ✋
      → Voice → Captions → Scene crafting → Assets → Render (16:9) → Visual check
      → 3 Thumbnails → Telegram ✅/❌ → Upload private → Publish + link Shorts
```

### Folder layout
```
YT/
├── PLAN.md · phases.md · curr.md · new_requirements.md (v2 discussion record)
├── pipeline/                 # Python: the stages and lanes
│   ├── config.py
│   ├── stages/               # discover, research, verify, brief*, outline*, script, voice,
│   │                         # captions*, craft* (was direct), assets* (was visuals), render,
│   │                         # check*, thumbnail*, publish, fix, learn*      (* = to build)
│   ├── lanes/                # shorts.py, long.py*, pack.py
│   ├── review/               # telegram.py
│   └── common/               # llm/ (claude.py, gemini.py), youtube, cost ledger, run folders
├── video/                    # Remotion (TypeScript): scene library, map toolkit, Short and Long, Thumbnail
├── assets/
│   ├── cast/                 # cast library*: per character reference sheet, poses, voice, card; extras; settings
│   ├── maps/                 # Blue Marble, Black Marble, Natural Earth, Sentinel-2 2016*
│   ├── icons/ · sfx/         # Fluent 3D emoji, sound effects*
│   └── brand/ · fonts/ · music/ · characters/ (v1 Tinku/Pinku files)
├── prompts/                  # agent prompts + English style guide
├── backlog/                  # topic backlog
├── runs/                     # one folder per video (generated; not committed)
└── .env                      # secrets (git-ignored)
```

### Tools

| Area | Choice | Notes |
|---|---|---|
| Orchestration | Python 3.13 | |
| Discovery and research | Gemini on the owner's personal account (Antigravity CLI; the free Gemini API for no-search tasks such as the interaction brief) | Google Search built in; ₹0 |
| Fact-checking and scripts | Claude through Claude Code in script mode (option C). Switchable to the Anthropic API (option A) with one setting. | A different model family checks Gemini's research. See [`claude-options.md`](claude-options.md). |
| Voice | Sarvam Bulbul, Indian-English voices | ~₹2 per 1,000 characters |
| Captions | Whisper, local | |
| Video | Remotion (React) + FFmpeg; d3-geo and three.js for maps | Remotion is free for individuals and very small companies |
| Character images | Antigravity CLI (automatic) and the Gemini app (by hand) | ₹0 |
| Maps, data, icons, photos | NASA, NOAA, Natural Earth, EOX Sentinel-2 2016, Fluent 3D emoji, Wikimedia Commons | Free; licences in §3.4 |
| Stock, music, sound effects | Pixabay, Kevin MacLeod (incompetech), YouTube Audio Library | Free, credit where required |
| Review | Telegram bot | Free |
| Publishing | YouTube Data API v3 (OAuth) | Default quota is enough |
| Scheduling | macOS launchd | Mac must be awake. Cloud later. |

**Hardware:** Apple M5 Pro with 24 GB of memory: enough for Remotion and Whisper. The second laptop (Acer Aspire 5) has no usable GPU; at most an always-on machine for light jobs later.

---

## 7. Success measures

| Area | What we measure | Target |
|---|---|---|
| Accuracy | Factual errors found **after** publishing | 0 |
| Variety | Scene types per video; repeated opening types | ≥ 4 per video; never the same opening type as the previous 2 |
| Reliability | News Shorts ready for review the same day they're picked | ≥ 90% |
| Owner time | Review time per week | ≤ 1.5 h |
| Cost | Monthly spend | ≤ ₹1,000 (§8) |
| Does v2 work? | Views at 48 h; "viewed vs swiped away" and average % viewed | Checked after the first 10 English Shorts, against the Hindi Shorts #1–6 |
| Channel (trend, no fixed targets yet) | Click rate, average view duration, subscribers per video, progress to YouTube's payment threshold (1,000 subscribers + 4,000 watch hours, or 10M Shorts views in 90 days) | Reviewed monthly |

---

## 8. Budget

**Owner's budget: ₹1,000 a month at most** (from 2026-12-13; it was ₹1,000–1,500).

| Item | Cost a month |
|---|---|
| Voice (Sarvam) for 5 Shorts and 2 long videos a week | **~₹100–200** (Short #4: 115 s of audio for ₹3.34; plus 20% for redos) |
| Visuals: Remotion, maps, data, icons, music, character images | ₹0 |
| Discovery and research (owner's Gemini subscription) | ₹0 |
| Fact-checking and scripts (Claude, option C) | ₹0 |
| **Total** | **~₹100–200** |

**Claude account:** option C (employer's Claude Enterprise through Claude Code script mode), chosen 2026-12-05; the owner expects it to stay. Options A and B, and how to switch, are in [`claude-options.md`](claude-options.md).

---

## 9. Risks and how we handle them

| Risk | How we handle it |
|---|---|
| Fact error or defamation | Claims list with sources, a verifier that re-reads every source, owner review, a no-accusations rule |
| YouTube's "inauthentic content" policy (templated, mass-produced videos) | Every video staged from its own script, template-breaking rules checked by code (§3.4), real research, original characters, human approval |
| Sensitive topics (war, religion, India–Pakistan, China): offence, limited ads | Neutral tone, every claim fact-checked, no graphic images, no inflammatory titles; limited ads accepted |
| Character image quota (Antigravity "no capacity", small quota) | Starter library made ahead, reuse first, the owner's Gemini app as backup, then the closest pose or a graphic |
| Licence problems with maps, data, icons, photos or music | Only sources listed in §3.4, credit where required; Sentinel-2 only the 2016 edition (later ones are non-commercial) |
| A discovery source disappears (YouTube retired its Trending page in 2025; Reddit's API needs an app) | Several independent signals; RSS feeds where APIs are hard; check each source when building |
| Switching language on a channel with 6 Hindi Shorts | Hindi Shorts stay up; channel default language set to English; v2 judged on its own numbers after 10 Shorts |
| English voice sounds robotic or mispronounces names | Listening test of Sarvam's Indian-English voices in Phase 2; a pronunciation list for names and places |
| YouTube API quota limits | Default quota (100 uploads plus 10,000 units a day); daily cap on outlier searches (100 units each) |
| Copyright (footage, music, logos) | Licensed sources only; logos only for commentary; reference videos give ideas, never footage |
| Mac asleep or offline | launchd wake schedule, a Telegram alert on failure, cloud server later |
| Cost overrun | Cost logged per run, monthly total in `curr.md`; visuals ₹0 by design |
| SEBI and finance-influencer rules | Explain, never advise; no stock calls |
| Option C depends on the employer's Claude account | One-setting switch to A or B ([`claude-options.md`](claude-options.md)) |

---

## 10. Open questions

1. ~~Budget currency~~: resolved, ₹.
2. ~~Which Claude account?~~: resolved, option C.
3. Channel name: **Planet Simplified** chosen 2026-12-13; the rename waits until about 2026-12-20 (YouTube's 7-day limit). Until then: Simplified By Ravi, @SimplifiedByRavi.
4. ~~Mascot~~: replaced by the cast of characters (§3.5).
5. **Posting time for Shorts** once testing ends: 09:00 or 19:00 IST?
6. **A new tagline** in English.
