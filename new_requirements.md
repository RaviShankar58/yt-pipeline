# New requirements: English, global stories, scene-by-scene videos

**Started:** 2026-12-12 · **Status:** ✅ direction agreed in round 5 and **merged into [`PLAN.md`](PLAN.md) v2 and [`phases.md`](phases.md) on 2026-12-13**. AI video clips are parked (no budget); visuals are made with code, free maps and our own character stills, at ₹0.
**This file is now the discussion record.** PLAN.md is the source of truth for requirements, and [`curr.md`](curr.md) tracks the work. Only two things live here alone: the discussion log (rounds 1–5) and the parked AI-video research at the end.

---

## 1. Why we're changing

- Views on Shorts #1–6 are low and falling (30, 58, 22, 4 … views; see curr.md).
- Every video uses the same template and only the topic changes. Viewers get nothing new to look at, and YouTube's "inauthentic content" monetization policy (July 2025) targets mass-produced, templated videos like that.
- The topics (gold-loan LTV, RBI rates, farm size) were narrow Indian policy news that fades within days and interests few people.

---

## 2. Channel, language and voice

| Item | Requirement |
|---|---|
| Channel | Same channel, **Simplified By Ravi** (@SimplifiedByRavi). The name may change later. |
| Language | Scripts, captions, titles and descriptions in **English**. Simple words, simple explanations. |
| Main viewers | **Indians.** Language and examples stay easy for Indian viewers. |
| Accent | **Indian-English** (clear and neutral). No British accent. |
| Voice engine | **Sarvam Bulbul, Indian-English voices**, for now. A better or local voice model may replace it later. |
| Voices per character | Every character has its own voice, so viewers can tell who is talking. |
| Speed | **1.10–1.15×, never above 1.15×**, set through the voice engine's pace setting rather than by speeding up the audio afterwards. |
| Captions | Timed from the final, sped-up audio (Whisper word timings). |
| YouTube settings | Channel default language set to English, and every new upload's audio language set to English. The 6 Hindi Shorts stay up. |

---

## 3. Lengths and schedule

| Format | Length | Words at ~1.12× (to calibrate with the real voice) | How often |
|---|---|---|---|
| Short | usually **70–90 s**, **never over 90 s** | ~195–250 | **5 a week** |
| Long video | **2.5–5 min** | ~420–840 | **2 a week** |

The pause-aware length estimate (curr.md To-do) is needed so scripts land inside these limits.

---

## 4. Topics: global stories

**Goal:** pick topics people around the world are already watching and searching for, mostly in English, and tell each one as a story. Not just business news any more.

**Topic families:**
- **Geopolitics:** conflicts, borders, chokepoints, alliances, world-moving decisions.
- **Natural events:** cyclones, earthquakes, volcanoes, floods, heatwaves, El Niño.
- **Historic events everyone remembers**, and what they mean today.
- **Business and money:** world business stories, the business behind brands, what the news does to your wallet.
- **Viral world stories**, and evergreen topics with proven demand.

**The theme:** how this is happening, how it happened, or what will happen next.

**Every video is a story.** It opens with something that grabs attention, the way the El Niño reel opens with "Just imagine if a giant natural fan that helps cool the eastern Pacific suddenly stopped working". Then it explains simply, step by step, and ends on something that pays off the opening.

**Signals (code collects them; AI only ranks the final shortlist):**
- **YouTube trending** in the US, UK and India (News, Education, Science & Tech).
- **A watchlist of ~50 global English channels** (explainers, geopolitics, business, science). Their newest uploads are ranked by views per hour since upload, which shows what's taking off right now.
- **Outlier finder:** YouTube videos with 5–10× more views than their channel has subscribers. Topics like these have proven demand, and we make our own version.
- **Reddit** daily top posts (worldnews, geopolitics, economics, todayilearned, and similar).
- **Wikipedia's most-viewed pages**, which show what the world is looking up.
- **Google Trends** (global and India) and **Google News** world headlines.

**Angle: explain who is affected, simply.**
- Cover the countries, regions or continents a story is about. Example: an El Niño video covers the regions where it happens and the countries it affects, in plain terms.
- Add an India angle **only when it fits naturally**. It's never forced.

**Mix:** across the families above, leaning evergreen (it keeps earning views; Quiet Wolf grew on evergreen topics only). The split is tuned from our own results.

**Speed:** news fades within 24–48 h, so a news topic must reach "live" quickly. Visuals come from code and stored images, so nothing waits on a GPU; the deeper scene crafting (§6) must still fit the same day for a news topic.

**Sensitive topics** (war, conflicts, India–Pakistan, China, religion):
- Neutral tone, and every claim fact-checked.
- No graphic images and no inflammatory titles.
- These topics can get limited ads, which we accept knowingly.

---

## 5. Interactivity is decided per video

After a topic is picked, a **cheap research pass on related videos** decides how to make this video interactive. It's built to use as few AI tokens as possible:

1. **Code only, 0 AI tokens:** search YouTube for the topic's top related videos and pick the top 3 by outlier score (views ÷ the channel's subscribers), plus their lengths. About 200 of the 10,000 daily YouTube API units.
2. **Code only, 0 AI tokens:** fetch about 50 top comments from those videos. Comments show what viewers asked, argued about and joked about.
3. **One cheap AI call** (free Gemini, not Claude) on a trimmed input of about 3–5k tokens. It returns a short **interaction brief**: the hook style that worked, 1–2 interactive moments, the comment question, the pacing, and what to avoid.
4. **Optional, only if Gemini quota allows:** watch just the first 15–20 s (the hook) of the #1 video.
5. **Cache** each brief by topic group. Similar topics reuse a recent brief, and the briefs grow into our playbook.
6. **Visual references, optional, only if Gemini quota allows:** the free Gemini API (it can watch YouTube links; tested 2026-12-13) watches the top 1–2 related videos and notes how they show the key moments: backgrounds, maps, images, metaphors. This feeds scene crafting (§6). We borrow ideas, never footage.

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

---

## 6. Formats and scenes: every scene is crafted

### Two formats, plus mixed; the topic decides

Ask: **"Where does this story happen?"**

| Format | When | Looks like |
|---|---|---|
| **Map video** (El Niño type) | The story happens in places: countries, routes, regions, oceans | Satellite map with camera moves, glowing regions, arrows and wind streaks, 3D icons, labels, counters, data maps; a dark map for history |
| **Character video** (Tinku/Pinku type, redesigned) | The story is about your money, your phone, your habits or a company | Characters in illustrated settings acting out the lines, plus graphics |
| **Mixed** | Both a place and an effect on people or wallets (e.g. "Red Sea attacks: why your phone costs more") | Map parts and character parts; a character can stand, point or travel on the map |

No fixed weekly split. Long videos are usually mixed.

### Every line is acted out on screen

- **The picture shows what the line says.** The owner's examples:
  - "If you go from America to Europe" (no transport mentioned): a world map where one of our characters travels from America to Europe.
  - "If you withdraw all your money from the bank": our character at a bank counter withdrawing money. If the next moment is tense: the bank staff look worried, and our character's face fits the scene (happy, relieved or worried, whatever the story needs).
- **Scene crafting step** (after the script ✅): for every line it writes a **scene brief**: setting or background, map and path (if any), who is in the scene, each character's pose and expression, props, images, camera move, mood, sound effect. Then it finds or makes each piece (§7).
- **Time over money.** Visuals cost ₹0, so we spend time instead: each scene is thought through, and the right map, expression, character and image are found or made for it.
- **References:** the visual-reference pass (§5, item 6) shows how related videos stage the key moments.
- **Attractive, not plain:** depth (layered images), glow and light, smooth camera moves, small sound effects (whoosh, pop) on changes.
- **Check:** Claude looks at a frame of every scene before the video goes to Telegram. One fix round, never a loop.

### Breaking the template (rules the code checks)

1. **Characters appear when a scene needs them** (the hook, a reaction, a punchline, acting out a line), not parked on screen for the whole video. Otherwise the picture fills the screen.
2. **Layout is chosen per scene** from the scene library below.
3. **Openings vary:** a shocking number, a map zooming in, a myth, a question to the viewer, a character moment. Never the same type of opening as the previous 2 videos.
4. **Endings vary:** loop back to the opening, a comment question, a twist. The fixed "Samjha? / Haan / subscribe" ending goes.
5. **Mood per topic:** colours and music fit the story (dark and tense for war and history, bright for science, warm for money).
6. **At least 4 different scene types per video.** The picture changes every 2–3 s in Shorts and every 4–6 s in long videos (the interaction brief can adjust it).

### Scene library (Remotion, ₹0; it grows when topics need new types)

- map: camera move and zoom to any place, glowing regions, arrows and routes, wind or current streaks, labels, icons dropping in
- character on the map: standing, pointing, travelling along a path
- data map: temperature, rain, population (NASA, NOAA)
- character scene: an illustrated setting (bank, street, office, port) with characters acting out the line
- A vs B split
- number counter
- timeline
- headline cards
- myth vs fact
- countdown or ranking
- pause-and-guess with timer
- chat bubbles between characters
- archive photo (public domain, with credit), moved with pans and zooms

### What each scene is made with

| Content | Made with |
|---|---|
| Text, numbers, charts, maps | Remotion (code), so they're always exact |
| Settings and characters | Our own stills in the characters' style (§7), moved in code: pops, depth layers, pans, zooms, pose and expression swaps |
| Real people and real events | Names, flags, maps, headline cards, public-domain archive photos |
| Anything that fails | Stock (Pixabay), then a Remotion graphic |
| AI video clips | ⏸ Parked (§8) |

### Map toolkit (all free)

| Need | Source | Licence |
|---|---|---|
| Satellite base map | NASA Blue Marble; Black Marble (night lights) for dark scenes | Public domain |
| Closer zooms | Sentinel-2 cloudless **2016** (EOX) | CC BY 4.0, credit needed. Later editions are non-commercial: don't use |
| Countries, borders, cities, rivers | Natural Earth | Public domain |
| Data maps | NASA, NOAA | Public domain |
| 3D icons | Microsoft Fluent 3D emoji; missing ones made in our style (§7) | MIT |
| Archive photos | Wikimedia Commons | Checked per image, credit given |
| Map maths, 3D globe | d3-geo, three.js | Open source |
| Music, sound effects | Current Kevin MacLeod tracks, Pixabay, YouTube Audio Library | Free, credit where required |

**Each video is staged from its own script**, so no two videos look the same.

---

## 7. Characters: a growing cast of stills

- **Stills, not animated video.** Characters are images in our stylised 3D style (style 4), like Tinku and Pinku now. Code adds the motion: pops, breathing, blinks, pose and expression swaps, moving across a map. No AI video. No lip movement: a speaking character holds a pose that fits the line, as now.
- **New poses and new characters are made when a scene needs them, and saved for future videos.** That covers:
  - new poses and expressions for existing characters (withdrawing money, travelling, worried, cheering)
  - new main characters like Tinku and Pinku, each with a personality card
  - extras: bank staff, officials, scientists, sailors, a crowd
  - settings and props in the same style (a bank counter, a port, a newsroom)
- **Reuse first.** The library is searched before anything is made. Every image is tagged (character, pose, expression, action, setting).
- **Starter library:** before daily runs, a first set of common poses, expressions, extras and settings is made, so most scenes reuse something and few images are needed per video.
- **Made with (₹0):**
  - Antigravity CLI, automatically: consistent characters from a reference image. It has a small quota (≈8–10 images per ~3h45m) and sometimes answers "no capacity".
  - The owner in the Gemini app (≈100 images a day on AI Pro): reference sheets for new main characters, and the starter library.
  - If neither is ready in time: the closest stored pose, then a graphic.
- **Checks:** Claude compares each new image with the character's reference sheet (one retry). A new **main** character also needs the owner's ✅ on Telegram before it's stored. New poses, extras and settings are seen in the video approval. At most 1 new main character per video.
- **Not only Tinku and Pinku.** Scenes can use anyone from the cast library.
- **A different face for each character.**
- **Personality card** for each main character, in the spirit of BB Ki Vines (same format idea, original characters):
  - **Look:** one signature colour or prop, recognisable within a second on a phone.
  - **Role in an explainer:** for example the know-it-all who explains, the sceptic ("why should I care?"), the money-minded uncle, the Gen-Z intern who speaks in memes.
  - **Speech:** speaking style, 1–2 catchphrases, voice and pace.
  - **Relationships and running jokes** with the other characters.
- **The script writer gets the cards** of the characters in a video, so every line stays in character.
- **Stored per character:** reference sheet (front, side, ¾), pose and expression images, voice, personality card.
- **Voices:** each main character who speaks gets their own Indian-English Sarvam voice. The number of distinct voices caps how many main characters can speak.
- **No character may look like a real person** (president, CEO, celebrity). Real people appear only as names, flags, maps, headline cards and public-domain archive photos.

---

## 8. AI video clips: ⏸ parked (2026-12-13)

No budget for them now; visuals come from code and stills (§6–7). This section is kept for a later character-animation lane like Quiet Wolf's. The model and hosting research is in "Parked: AI video models and hosting" at the end. When it comes back, these requirements apply:

- **Stylised 3D only, never photorealistic**, so no YouTube "altered or synthetic content" label is needed. If realistic AI footage is ever used, the label goes back on.
- **Characters are animated from their stored images** (image-to-video), never from text alone, so they look the same in every clip.
- **Same look for every clip:** one shared style instruction plus one colour grade, so clips from different models match.
- **Parallel generation:** different scenes are generated at the same time on whichever source suits their scene type.
- **One bounded quality check:**
  1. AI looks at 4 frames of each clip.
  2. If it fails, there is one retry on another model.
  3. If that fails too, the scene uses stock video or a Remotion graphic. No loops.
- **Clip library:** every clip is tagged and stored, and the library is searched before anything new is generated. Reuse saves GPU time.
- **Interchangeable backends:** model sources sit behind one setting, like the Claude A/B/C options, so a model or host can be swapped without touching the rest.
- **News topics** use fewer AI clips (maps, headline cards, graphics plus 1–2 AI shots) so they go live fast. Evergreen topics get the full AI treatment.
- **Model test before choosing defaults:**
  - The same ~10 prompts in our 3D style (at least one starting from a character image) run through each candidate model.
  - The owner gets a side-by-side page with the time and cost per clip.
  - We then pick a default model per scene type.

---

## 9. Hashtags and metadata

- **More hashtags, all relevant to the video:**
  1. 3 topic hashtags first (YouTube shows them above the title).
  2. Relevant tags for the people, countries, regions, companies and niche.
  3. The Shorts tags.
- **Limits:** capped at 30. YouTube ignores all hashtags on a video that has more than 60.
- **No unrelated reach tags.** This replaces the 2026-12-07 rule that allowed loosely related tags.
- **Tags field:** the hidden YouTube tags field is filled with relevant keywords too.

---

## 10. What stays the same

- Research → fact-check → script rounds. Facts we can't verify are dropped.
- Owner approval on Telegram for the script and for the video.
- Every AI step gets one bounded extra round, never a loop. Optional steps are skipped when quota is low.
- Uploads go up private and are made public only after approval.
- Shorts first. Long videos follow on the same building blocks.

---

## 11. References (read 2026-12-13)

- **Quiet Wolf (@QuietWolfz):**
  - Started 2026-09-05. 324k subscribers, 27.7M views, 60 videos in 14 weeks.
  - Evergreen "how everyday beliefs were sold to us" stories plus fables, with sources in every description.
  - A recurring cartoon cast (wolf narrator, pigs, cat, sheep). Almost every shot is an AI clip, and the characters talk with lip sync ("Animated with Higgsfield").
  - Shorts mostly 90–150 s; the biggest hits are 104–152 s.
  - **Too expensive for us now** (§8). What we take: the story structure and the sources-in-description habit.
- **X post (DamianoNotes):**
  - A "Map Explainer" workflow. Its example is GeoGlobeTales' Super El Niño reel (29.4M views on Instagram): 77 s, one narrator, no characters, all motion graphics on a satellite map.
  - **This is our map format** (§6).
  - His free kit (tutorial PDF and skill ZIP) unlocks after following him on X. The owner can download it into the project if wanted.
- **BB Ki Vines** is the reference for character personalities (format only).

---

## 12. Budget

- **₹1,000 a month at most.**
- **Voice (Sarvam) is the only cash cost:** about **₹100–200 a month** for 5 Shorts and 2 long videos a week. Based on Short #4 (115 s of audio for ₹3.34), plus 20% for redos.
- **Visuals: ₹0.** Remotion is free for individuals. Maps, data, icons and music are free. Character images come from Antigravity or the Gemini app.
- **Research and scripts: ₹0** (the owner's Gemini subscription; Claude option C, which the owner expects to stay).

---

## Discussion log

What was discussed, in order, so we can pick up from here.

**2026-12-12, round 1: the owner's brief**
- Change approach: one fixed template with only the topic changing isn't working.
- Asks: template follows the script and is interactive; topics likely to go viral; scripts in English; more and relevant hashtags; Shorts 70–80 s (up to 90), long 2.5–5 min; voice speed 1.10–1.15×.
- Use several open or good video models, in parallel, merged at the end.
- References: an X post by DamianoNotes and the channel Quiet Wolf (@quietwolfz). Neither could be read from here (see §11).
- Claude's points:
  - AI clips can't make the whole video: text and numbers stay in Remotion.
  - Hosted APIs for every clip break the ₹1,000–1,500 budget.
  - Route each scene to one model (parallel across scenes), not every model on the same scene.
  - Stylised 3D avoids the AI label.

**2026-12-12, round 2: corrections and decisions**
- Characters: a growing cast, not only Tinku/Pinku. New characters are created when needed and stored, each with fixed traits (BB Ki Vines as the format reference). → §7
- Interactivity: decided per video by a token-light research pass on related videos, not fixed rules. → §5
- Topics: global level (world events, geopolitics, viral stories), mostly English sources. → §4
- Accent: one that Indians understand easily, not British.
- Decided: stylised 3D AI clips (no label); same channel (name may change later).
- New question: run models on a second laptop as a local server, or host them somewhere.

**2026-12-12, round 3: decisions and the second laptop**
- India angle: never forced. Explain the countries or regions involved (owner's El Niño example). → §4
- Voice: Sarvam for now, a better or local model later. Accent: **Indian-English** (confirmed). → §2
- Faces: **different face for each character** (confirmed). → §7
- Second laptop (Acer Aspire 5, Intel graphics or MX550 / RTX 2050): ❌ can't run video models. → "Machines we have"
- "Overnight AI-clip generation": on the MacBook a clip takes ~3–5 min (guess), so a video's clips would be made at night. Too slow for news. A cloud GPU removes this.
- Modal explained (what it is, heavy models fit, monthly cost). Saved as **Path 1**.
- Hashtags: all relevant, no unrelated reach tags. → §9 (the owner can still ask to keep some broad tags)

**2026-12-12, round 4: API models**
- Owner's question: are API video models free, how good, and how far does the free part go? Could we rotate 4–5 free models, switch when one runs out, and keep backups (the MacBook included)?
- Finding:
  - Free API access is one-time trial credit only (Alibaba Wan, BytePlus Seedance): a few dozen clips in total.
  - Free allowances that renew exist only inside apps (Kling, Hailuo, Veo in the Gemini app), by hand.
  - Free app plans usually add watermarks, limit resolution, and may forbid commercial use.
  - Scripting those apps or opening extra accounts breaks their terms.
  - Saved as **Path 2**.
- Rotation kept, with sources that really renew: clip library → Modal → trial credits → MacBook overnight → capped paid fallback → stock or Remotion. Plus Veo hero shots by hand. Saved as **Path 3 (recommended)**.
- Owner: "save these discussions, we will start from here."

**2026-12-13, round 5: references, cost, and the decision**
- **Review of this file:** Claude flagged gaps: no lip sync, comments can't be pinned through the API, model licences, optimistic speed guesses, new characters slowing news videos, the voice count capping the cast, topic-source details, no success measure. Most of them go away with AI video parked; the rest are written into §5 and §7.
- **References read** (§11): Quiet Wolf is an AI-animated cartoon cast where every shot is an AI clip. The X post is a map explainer with no AI video at all.
- **Hosted open models.** The owner asked whether services that host open models cost less, and feared that local models aren't efficient:
  - Right about the MacBook (slow, small models only). But open-source doesn't mean local or weak: the same model on a cloud GPU or a hosted service is just as fast and good.
  - Cheapest prices found are in "Parked: AI video models and hosting".
  - Every shot an AI clip (the Quiet Wolf way) at 5 Shorts and 2 long videos a week costs ₹5,000–11,000 a month even at the cheapest prices. ❌
- **Owner's decisions:**
  - **Schedule:** 5 Shorts and 2 long videos a week. → §3
  - **Budget:** ₹1,000 a month at most. → §12
  - **Wolf-type videos** (AI-animated characters): not now, no money. AI video is parked. → §8
  - **Formats:** map video (El Niño type), character video (current type, redesigned) and mixed; the topic decides. → §6
  - **The same-template problem is fixed** with characters only when needed, layout per scene, varied openings and endings, mood per topic, and at least 4 scene types per video. → §6
  - **Every scene is crafted:** each line is acted out on screen. The owner's examples: a character travelling from America to Europe on the map; a character withdrawing money while the bank staff look worried. Related videos are used as references. Visuals cost nothing, so we spend time on them instead. → §6
  - **Characters:** new poses and new characters like Tinku and Pinku are made as scenes need them and saved for future videos. Stills only: the owner isn't asking for animated characters. → §7
  - **Topics:** not just business news. Geopolitics, natural events (cyclones and others), and historic events everyone remembers, told as "how this is happening / happened / will happen". Every video is a story with an engaging start. → §4
  - **Shorts never over 90 s.** Voice 1.10–1.15× at most, Indian-English, simple explanations. → §2, §3
  - Everything else suggested in rounds 4–5 is agreed: comment question pinned by hand, music and sound library, licence checks, visual check per scene.
  - **Claude:** assume option C stays.

---

## Parked: AI video models and hosting (for later)

*Researched in rounds 3–5. Not in use: AI video is parked (§8). Kept so the work is ready when there's budget for a character-animation lane. The volumes below assumed the old schedule (30 Shorts and 8 long videos a month).*

### Rough need
About 30–40% of each video is AI clips, with retries included:
- Short: ~8 clips
- Long video: ~20 clips

Per month: 30 Shorts + 8 long videos ≈ **~400 clips** of 4–5 s each.

### Machines we have

| Machine | Verdict |
|---|---|
| **Second laptop** (Acer Aspire 5, i5 12th gen, 16 GB RAM, Intel Iris Xe or at most MX550 / RTX 2050 with 2–4 GB VRAM) | ❌ **Not usable for video models.** They need an NVIDIA GPU with at least 8 GB VRAM, and this laptop is slower than the MacBook. Possible later role: an always-on machine for light pipeline jobs (news scan, Telegram, uploads). |
| **MacBook** (M5 Pro, 24 GB) | Wan 2.2 5B runs through `mlx-video`; LTX-2.5 needs ~23 GB, too tight. Guess: 3–5 min per clip (untested). ₹0, but slow, so clips would be made at night while the Mac isn't in use ("overnight generation"). Too slow for news topics. |

---

### Path 1: Modal (rent cloud GPUs, run open models)

**What it is:** a cloud service where we rent powerful GPUs by the second.
- Our code sends it a job ("make these 8 clips"). A GPU starts, makes the clips, sends them back and shuts down.
- We pay only while it's working; idle costs nothing.
- The free plan gives **$30 of credit every month**. It resets monthly and doesn't carry over.

**Can it run the heavy models?** Yes, any open model:
- Wan 2.2 14B, HunyuanVideo 1.5 and LTX-2 (19–22B) need 48–80 GB GPUs, and Modal has them (L40S, A100, H100).
- Up to 10 GPUs can run at once, so the "several models in parallel" idea works there.
- Closed models (Veo, Kling, Sora) can't be hosted anywhere. They're API-only (see Path 2).

| Model | GPU it needs on Modal |
|---|---|
| Wan 2.2 5B (fast, good) | L4 / A10G (24 GB) or L40S (48 GB) |
| Wan 2.2 14B (heavy, best open quality) | L40S (compressed) or H100 (80 GB) |
| HunyuanVideo 1.5 (heavy, cinematic motion) | L40S |
| LTX-2.x 19–22B (heavy, fast, can add sound) | H100 / A100 (80 GB) |
| Image models for characters (Flux, Qwen-Image) | L40S |

**Estimated monthly cost for ~400 clips:**
- Prices are from third-party pages (check modal.com/pricing): L40S ≈ $1.95/h, H100 ≈ $3.95/h.
- ₹88 per $ (rough).
- Minutes per clip are guesses until the model test.

| Plan | Cost | We pay after the $30 credit |
|---|---|---|
| Fast models for every clip (Wan 5B / LTX distilled, ~1.5 min/clip on L40S, ~10 h) | ~$20 | **₹0** |
| Fast models + a heavy model in fast mode for 2 hero shots per video | ~$24 | **₹0** |
| Heavy model in fast mode for every clip (~1.5 min/clip on H100, ~10 h) | ~$40 | ~₹900 |
| Heavy model at full quality for every clip (~5 min/clip on H100, ~33 h) | ~$130 | ~₹8,800 ❌ |

**Overheads:**
- **Model loading:** each time a GPU starts, loading the model takes ~1–3 min. We batch each video's clips into one session so it's paid once, adding ~$3–5 a month.
- **Model test:** ~40 clips ≈ $3–6, taken from the free credit.

**Lean:** the second row, with Modal as the main host and the MacBook overnight as backup.

**To check before signing up:**
- **Card:** whether a card is required, and whether a hard spending limit can stop charges beyond the free $30. Indian cards need international payments turned on, and banks add a ~2–3.5% forex fee.
- **Model storage:** the cost of storing weights (tens of GB) in Modal's storage.
- **Free credit:** whether it's still $30 and resets monthly.

---

### Path 2: API models with free tiers, rotated

**Idea:** find 4–5 good models with free API quotas. When one's free limit runs out, switch to the next, and keep a few as backup.

**What's actually free (checked 2026-12-12; free tiers change often):**

| Source | What's free | Renews? | Usable from code? | Catches |
|---|---|---|---|---|
| Google Veo, Gemini API | Nothing; paid only | — | ✅ | No free tier for video |
| Google Veo, your **AI Pro** (Gemini app / Flow) | ~3 Veo videos a day in the Gemini app, plus Flow credits | ✅ daily/monthly | ❌ **by hand only** | Check for a visible watermark |
| Alibaba Wan (Model Studio) | New-user quota, roughly 10–30 s of video per model | ❌ **one-time**, 90 days | ✅ | Tiny; a new account doesn't get more |
| BytePlus Seedance (ModelArk) | New-user free tokens (2M for vision models; unclear whether Seedance counts). Maybe ~10–20 short clips | ❌ one-time | ✅ | Amount unconfirmed |
| Kling, Hailuo, Runway, Pika, Vidu, PixVerse | Sign-up and/or daily login credits **in their apps** | some daily | ❌ apps only; their APIs are paid | Watermark, low resolution; free plans often exclude commercial use (a monetized channel is commercial use) |
| Hugging Face Inference Providers | $0.10/month (may have ended for free users in Oct 2026); $2 with PRO ($9/month) | monthly | ✅ | A few cents ≈ zero clips |
| fal.ai / Replicate | None (pay per clip) | — | ✅ | ~$0.04–0.09 per second of video |

**What this means:**
- **No free video API renews every month at a useful size.** Free API access is one-time trial credit: a few dozen clips in total, not per month.
- **Free allowances that do renew exist only inside apps**, which have no API.
- **Scripting those apps' websites**, or opening extra accounts to get more free credit, breaks their terms and gets accounts banned. Not an option.
- **Paying per clip for all ~400 clips** (e.g. LTX-2 Fast at $0.04/s) is ~$80 ≈ ₹7,000 a month. Far over budget.

**Quality, roughly, for our use (4–5 s stylised 3D shots behind narration):**
- **Best:** closed models (Veo 3.1, Kling, Seedance, Sora 2). Best motion, physics and prompt-following.
- **Good enough:** open models (Wan 2.2 14B, HunyuanVideo 1.5, LTX-2). Weaker on complex motion, hands and crowds.
- **All of them** garble text inside the picture, which is why text stays in Remotion.

---

### Path 3 (recommended in round 4; revised in round 5 below): one rotation across all sources, the MacBook included

The rotation idea from Path 2, with sources that really renew. The router tries each clip in this order and moves to the next source when one is used up (credit gone, "quota exceeded", or too slow for the deadline):

1. **Clip library:** reuse a matching clip we already made. ₹0.
2. **Modal, open models:** $30 free credit a month. Fast models for most clips, a heavy model for hero shots.
3. **One-time trial credits** (Alibaba Wan, BytePlus Seedance) for hero shots while they last.
4. **MacBook overnight:** for evergreen clips once the cloud credit is used up. Skipped for news (too slow).
5. **Paid fallback** (fal.ai) with a hard monthly cap, only when a news video can't wait. The cap could be ₹0 (never pay).
6. **Stock video or a Remotion graphic:** always available, so a video never gets stuck.

**Manual lane:** 1–2 hero shots per long video made with Veo in your AI Pro (Flow / Gemini app) by hand, the same way you make the character images now.

**Router rules:**
- **Credit tracking:** credits left per source are tracked in the cost ledger.
- **Low-credit warning:** Telegram warns when a source drops below 20%.
- **Retries:** one retry per clip at most, then the next source.
- **New sources plug in:** a new model or free offer joins with one config entry.

---

---

### Round 5: services that host open models (cheapest prices found, Dec 2026, ~₹88 per $)

Prices mostly come from comparison sites and change often; check each provider's own page before using one.

| What it's for | Cheapest option | Price |
|---|---|---|
| Animating a shot (Wan 2.2, open) | Kie.ai, fal, Replicate, WaveSpeed, Alibaba | ~₹4 per 5 s clip at 480p, ~₹9 at 720p |
| Animating a shot (LTX-2.3 Fast, open) | LTX's own service, Runware | ~₹7–13 per 5 s clip |
| Animating a shot (closed) | Veo 3.1 Lite | ~₹13 per 5 s clip. Kling and Seedance ~₹40–50 |
| Characters talking in sync (InfiniteTalk, Wan 2.2 S2V, open) | Kie.ai, WaveSpeed | ₹1.3–2.6 per second at 480p |
| Same characters in new scenes (Qwen-Image-Edit, open) | fal, Replicate, maybe Runware | ~₹1–2.6 per image |
| Same, with Google's Nano Banana | Gemini API | ~₹1.7–3.4 per image. Free only by hand in the Gemini app |
| Renting a GPU to run open models | Modal | $30 (~₹2,600) free credit a month |
| What Quiet Wolf uses | Higgsfield | From $19 a month (~₹1,670) |

**Estimated cost a month at 5 Shorts and 2 long videos a week:**
- Every shot an AI clip: ₹5,000–11,000 ❌
- Mixed (stills moved in code plus ~5 AI clips per Short), all on paid services: ₹2,000–4,500 ❌
- Mixed, bulk on Modal's free credit: ~₹200–600, if the speed guesses hold

**Revised lean for later:** Modal's free credit running open models as the main source. The cheapest paid service for overflow and lip sync, with a hard cap. Drop the MacBook for video, the one-time trial credits and Higgsfield. A ~$5 model test before choosing.

### If AI video comes back: questions to answer then
1. Path 1, 2 or 3 (as revised above)?
2. Paid-fallback cap?
3. Veo hero shots by hand in Flow / Gemini app (check for a watermark first)?
4. Which models go into the model test (include a licence check for a monetized channel)?
