# PLAN — Product Requirements (PRD)

**Project:** Automated YouTube pipeline for a Hindi/Hinglish business-explainer channel
**Created:** 2026-12-05 · **Status:** Approved direction, build not started
**Related docs:** [`phases.md`](phases.md) (how we build it, phase by phase) · [`curr.md`](curr.md) (where we are right now)

---

## 1. Vision

A channel that explains **the business behind things Indians use every day, and the news they see**, in simple Hinglish.

AI agents do most of the work: they find topics, research them, check facts, write scripts, voice them, make the videos and thumbnails, and publish. **Nothing goes public until the owner approves it.**

---

## 2. Goals and non-goals

### Goals
1. Publish **1 Short every day** and **2 long videos every week**, mostly automatically.
2. **Every fact is checked against a source** before it reaches a script.
3. Owner review takes **about 1.5 hours a week** or less: roughly 5 minutes per Short, plus outline and final checks for each long video.
4. Running cost stays within **₹1,000–1,500 per month** (see §8).
5. Runs on the owner's Mac. Every stage can be re-run on its own.

### Not in scope for now (may come later)
- A real face, a lip-synced avatar, or a clone of the owner's own voice
- English videos
- Cloud hosting
- AI-generated video clips (cost)
- Investment advice or stock tips, **ever**

---

## 3. Channel

| Item | Decision |
|---|---|
| **Name** | **Simplified By Ravi** (renamed from "Dhandha Simplified" on 2026-12-06) |
| **Handle** | **@SimplifiedByRavi**: youtube.com/@SimplifiedByRavi |
| **Tagline** | *Har cheez ke peeche ka business, simple bhasha mein.* |
| **Audience** | Hindi-speaking Indians aged 18–35: students, young professionals and small-business owners in Tier 1–3 cities |
| **Language** | Conversational Hinglish. Uses "aap", short sentences, business terms kept in English and explained in Hindi. Indian number format (lakh/crore). Dollar amounts also shown in ₹, with the conversion date. |
| **Face** | Faceless, with an illustrated **mascot** (§3.3) |
| **Voice** | Ready-made Hindi voice, chosen in Phase 2 by listening tests |

### 3.1 Content pillars
| Pillar | Example topics |
|---|---|
| 🇮🇳 India Inc. | Zerodha bina ads ke kaise kamata hai? · DMart itna sasta kaise? · IRCTC ka monopoly |
| 💳 Paise ka system | UPI free hai toh PhonePe kamata kaise hai? · Credit card ka asli khel · Bank aapki FD se kitna kamata hai? |
| 🏏 Big events ka business | IPL ka paisa kahan se aata hai? · Bollywood box office ka hisaab · Indian wedding industry |
| 🌍 Global tech ka business | China Nvidia kyun chhod raha hai? · AI companies kamati kaise hain? |
| 🧠 Dimaag ka khel | ₹99 pricing kyun? · Supermarket mein doodh peeche kyun? · Swiggy ki surge fee |

### 3.2 Formats

**Short: "Kyun hua?"** (1080×1920; length follows the depth: usually 50–80 seconds, up to ~100 s / ~290 words; always explained with an example). Look and layout: see [`VISUALS.md`](VISUALS.md) (two characters: one asks, one explains).
| Time | Content |
|---|---|
| 0–3s | Hook: the news headline or a striking number, with the mascot reacting |
| 3–15s | What happened |
| 15–40s | The single business reason behind it |
| 40–50s | What it means for the viewer |
| End | A punchline that answers the hook (no "follow kijiye"). Later: "Poori kahani →" to the related long video, once long videos exist |

- Word-by-word captions burned into the video.
- **Two kinds of Shorts:**
  - **News Shorts:** about today's business news.
  - **Teaser Shorts:** cut from a long video's research. They cost almost nothing extra and link to that long video naturally.
  - Default mix: about 5 news Shorts and 2 teaser Shorts a week.

**Long video: "Kaise kaam karta hai?"** (1920×1080, 8–12 minutes)
- Order: hook question → what people assume → how it actually works → the numbers (charts) → hidden twist → what it means for the viewer → teaser for the next video.
- Chapters, subtitles (SRT file) and 3 thumbnail options to choose from.

**Posting schedule** (first guess; analytics will refine it)
- Shorts: every day at **09:00 IST** (owner's choice, 2026-12-06: fresh morning news). Approval after 09:00 publishes immediately.
- Long videos: Wednesday and Sunday at 18:00 IST.

### 3.3 Mascot
- An **original** illustrated character. It must not copy any existing cartoon or brand character.
- Working concept: **"Munshi ji"**, a friendly, modern take on the traditional munshi who keeps the *hisaab*. Glasses, a red *bahi-khata* (ledger) or a calculator, flat 2D style.
- **12 poses** as transparent PNGs (2048 px), all in the same style:
  namaste/intro · pointing left · pointing right · thinking · shocked · laughing · calculating · magnifying glass ("asli khel") · thumbs up · confused/shrug · presenting a chart · facepalm
- Made once, by hand, in the Gemini app (included in the owner's subscription). Claude supplies the prompts.
- **How it's used in videos:**
  - The script marks a `mascot_pose` for each scene.
  - The renderer slides or bounces the mascot in at the hook, at transitions, and at moments of surprise.
  - In long videos it appears about every 30–60 seconds, between explanation segments.
- Later upgrade: 2 mouth shapes that switch with the volume of the voice, for a simple "talking" effect.

### 3.4 Content rules (enforced by the pipeline)
1. **Explain, don't advise.** No buy/sell/hold advice on any stock or product. YouTube's policy on AI-voiced finance advice and SEBI's rules on finance influencers both apply.
2. **Every number and claim** on screen or in the script maps to a source URL in `claims.json`, and that source has been re-checked.
3. **No accusations** of fraud or wrongdoing about a company unless several strong sources back them. If unsure, drop it.
4. Use logos and screenshots only for commentary or explanation. Background music only from licensed or royalty-free libraries.
5. Turn on YouTube's altered/synthetic-content label wherever it applies.
6. Label any future sponsorships as ASCI guidelines require.

---

## 4. Pipeline: what each stage must do

Each video gets its own **run folder**. Every stage reads files from that folder and writes new ones, so any stage can be re-run alone.

| # | Stage | Input → output | Must do |
|---|---|---|---|
| 1 | **Discover** | RSS/news + backlog → `candidates.json` | **News lane:** scan ET, Mint, Moneycontrol, Business Standard, Inc42 and Reuters each morning, and rank 5 stories by India relevance, curiosity, and whether there's a clear "why". **Long lane:** keep a topic backlog scored by search demand, competing videos and their views. |
| 2 | **Research** | topic → `research.md` + `claims.json` | Use web search and page fetching. Prefer primary sources: annual reports, investor decks, RBI/SEBI/NPCI data, company sites. Output a list of claims, each with a source URL and the supporting quote. |
| 3 | **Verify** | `claims.json` → `claims.verified.json` | Re-open every source and confirm it says what the claim says. Mark each claim verified, weak or false. Drop false claims; flag weak ones to the owner. Optionally get a second opinion from a different model family (Gemini). |
| 4 | **Outline** (long only) | verified claims → `outline.md` | One page: hook, sections, key numbers. **The owner approves this before production starts.** |
| 5 | **Script** | outline/claims → `script.json` | **Shorts: Claude drafts → Gemini critiques (as a young viewer and an editor) → Claude revises once → Claude final editor fills the gaps** (headline explained, every line complete and connected, consistent example, voice punctuation), following `prompts/style_guide.md`, then code checks numbers, "maan lijiye" example math and length (one fix round). **Then the script goes to Telegram: ✅ / ✏️ change (applied once) / ❌ drop; no answer in 60 min = it goes ahead.** Hinglish narration split into scenes. Each scene has its narration, on-screen text, a visual cue (chart, map, logo, stock search term, diagram), a `mascot_pose`, and the IDs of the claims it uses. The script also includes the title options, description, tags, chapters and the thumbnail idea. |
| 6 | **Voice** | `script.json` → `voice.mp3` | Ready-made Hindi TTS voice. Normalize loudness. One audio clip per scene, so timings are known. |
| 7 | **Captions** | `voice.mp3` → `captions.json` + `.srt` | Word-level timings from Whisper (running locally), checked against the script text. |
| 8 | **Render** | everything above → `render.mp4` | Remotion templates. Shorts: 9:16 with burned-in captions. Long: 16:9. Charts, India map, logo cards, number counters, diagrams, stock footage (Pexels/Pixabay), the mascot, and background music ducked under the voice. |
| 9 | **Thumbnail** (long only) | `script.json` → `thumb_{a,b,c}.png` | 1280×720, under 2 MB. 2–4 big words, a mascot reaction, a logo or main visual, high contrast. Text drawn by the browser, so Hindi letters render correctly. |
| 10 | **Review** | render + metadata → approve/reject | Send the video to Telegram with the title, fact counts and critic scores, plus ✅ Approve / ❌ Reject (+ note) buttons. Only an approved video is uploaded (private, then public at the slot). **A ❌ with a note gets one automatic fix round:** Claude decides what to redo (script, staging, music), the video is made again and sent once more. Never a second automatic round; notes needing a template/code change are fixed by hand. |
| 11 | **Publish** | approval → live video | Set to public or schedule it. Set thumbnail, captions, category (Education), language (hi), not made for kids, and the AI-disclosure flag. Link each Short to its related long video. |
| 12 | **Learn** (Phase 5) | YouTube Analytics → `insights.json` | Click rate, watch time and subscribers gained per video feed back into topic ranking. |

---

## 5. Requirements beyond features

- **Safety:** nothing becomes public without the owner's explicit approval.
- **Secrets:** API keys live in a `.env` file that git ignores. They never appear in logs or commits.
- **Every run is traceable:** each run folder has a `status.json` with the stage, timestamps, cost and errors. Nothing is overwritten silently; re-runs are versioned.
- **Speed:** a news Short is ready for review by 12:00 IST on the same day.
- **Failure handling:** if a stage fails, retry it once. If it fails again, send the owner a Telegram message and stop. Never publish a partial result.
- **Cost tracking:** every API call's cost is logged per run and summed per month in `curr.md`.

---

## 6. Architecture

```
SHORTS LANE (daily)
05:30 Discover → Research → Verify → Script → Telegram script ✅/✏️/❌ (60 min)
      → Voice → Visuals → Direct → Render(9:16) → Telegram video ✅/❌ (one fix round)
      → Upload → 09:00 Publish

LONG LANE (2/week)
Backlog → Research → Verify → Outline ✋ → Script → Voice → Captions → Render(16:9)
      → 3 Thumbnails → Upload PRIVATE → Telegram ✅/❌ → Publish + link Shorts
```

### Folder layout
```
YT/
├── PLAN.md · phases.md · curr.md
├── pipeline/                 # Python: the stages and lanes
│   ├── config.py
│   ├── stages/               # discover, research, verify, outline, script, voice,
│   │                         # captions, render, thumbnail, publish, learn
│   ├── lanes/                # shorts.py, long.py (run stages in order)
│   ├── review/               # telegram_bot.py
│   └── common/               # llm/ (claude.py: claude_code | anthropic_api backends;
│                             #       gemini.py), cost logger, run-folder helpers
├── video/                    # Remotion (TypeScript): Short, Long, Thumbnail templates
├── assets/                   # mascot/, fonts/, music/, brand/
├── prompts/                  # agent prompts + Hinglish style guide
├── backlog/                  # topics.csv (long-video backlog)
├── runs/                     # one folder per video (generated; not committed)
│   └── 2026-12-06_short_crowdstrike-zscaler/
│       topic.json research.md claims.json claims.verified.json script.json
│       voice.mp3 captions.json render.mp4 thumb_a.png metadata.json status.json
└── .env                      # secrets (git-ignored)
```

### Tools

| Area | Choice | Notes |
|---|---|---|
| Orchestration | Python 3.13 | Already installed |
| News scanning and research | Gemini on the owner's personal account (Antigravity CLI in script mode; free Gemini API as fallback) | Google Search built in; ₹0 |
| Fact-checking and scripts | Claude Opus 5.5 through Claude Code in script mode (option C). Switchable to the Anthropic API (option A) with one setting. | A different model family checks Gemini's research. See [`claude-options.md`](claude-options.md). |
| Voice | Phase 2 shortlist: **Sarvam Bulbul** (built for Hinglish, ~₹1 per 1,000 characters), **Google Cloud TTS Hindi** (free monthly allowance), **ElevenLabs stock Hindi voices** (paid), **AI4Bharat IndicF5** (free, local) | Edge TTS left out because its commercial-use terms are unclear |
| Captions | Whisper, local | |
| Video | Remotion (React) + FFmpeg | Remotion is free for individuals and very small companies |
| Fonts | Mukta / Poppins / Noto Sans Devanagari | All support Devanagari; open licenses |
| Stock footage and music | Pexels/Pixabay APIs, YouTube Audio Library | Free |
| Review | Telegram bot | Free |
| Publishing | YouTube Data API v3 (OAuth) | No audit needed since YouTube dropped the private-only rule (2026-11-02); default quota is enough |
| Scheduling | macOS launchd | Mac must be awake. Move to a cloud server later. |

**Hardware:** Apple M5 Pro with 24 GB of memory. That's enough for Remotion, Whisper and IndicF5. FFmpeg still needs installing.

---

## 7. Success measures

| Area | What we measure | Target |
|---|---|---|
| Accuracy | Factual errors found **after** publishing | 0 |
| Reliability | Days a Short is ready for review by 12:00 IST | ≥ 90% |
| Owner time | Review time per week | ≤ 1.5 h |
| Cost | Monthly spend | ≤ budget (§8) |
| Channel (watch the trend; no fixed targets yet) | Click rate, average view duration, subscribers per Short, progress to YouTube's payment threshold (1,000 subscribers + 4,000 watch hours, or 10M Shorts views in 90 days) | Reviewed monthly |

---

## 8. Budget

**Owner's budget:** about **₹1,000–1,500 a month** (confirmed ₹), spent only where needed.

**Who does what:**
- **Gemini** (owner's personal Gemini Pro through Antigravity CLI, or the free Gemini API as a fallback): news scanning and research. **₹0.**
- **Claude:** fact-checking and scripts, because quality matters most there. Gemini researching and Claude checking also means two model families cross-check each other.
- Everything else is ₹0: visuals are built in code, stock media and music are free, the mascot is made by hand once, and the Mac does the hosting.

**Which Claude account does the fact-checking and scripts?** Estimates are for 30 Shorts and 8 long videos a month, to be checked against real usage in Phase 1.

| Option | Claude account | Claude cost | Total (incl. ~₹100 voice) | Fully automatic? | Notes |
|---|---|---|---|---|---|
| **A** ✅ recommended | Personal Anthropic API key (pay per use) | ~₹700–1,300 | **~₹800–1,400** | Yes | Automation is allowed with API keys. Content is 100% the owner's. A monthly spend cap can be set in the Console. |
| B | Personal Claude Pro subscription | ₹1,999–2,399 fixed | ~₹2,100–2,500 ❌ over budget | No: runs are started by hand in Claude Code | The consumer terms don't allow scripted or unattended use. Usage limits are shared with the owner's own chats. |
| C | Employer's Claude Enterprise | ₹0 | ~₹100 | Yes | Needs the employer's written OK. Risks: content ownership, admin visibility, stops if the owner changes jobs. |

**Chosen: option C** (2026-12-05). Full details, how the pipeline stays switchable, and step-by-step switching to A or B are in [`claude-options.md`](claude-options.md).

---

## 9. Risks and how we handle them

| Risk | How we handle it |
|---|---|
| Fact error or defamation | Claims list with sources, a verifier that re-reads every source, owner review, a no-accusations rule |
| YouTube's "inauthentic content" policy (mass-produced content gets demonetized) | Original angle in every video, a consistent mascot and brand, real research, human approval, no recycled templates of other people's work |
| YouTube API quota limits, or the private-only rule coming back | Default quota (100 uploads plus 10,000 units a day) is ~10× our heaviest day. If the rules change, use the audit form (https://support.google.com/youtube/contact/yt_api_form); until it's approved, make approved videos public by hand in Studio. |
| Hinglish voice sounds robotic or mispronounces words | Listening tests in Phase 2, a pronunciation list for brands and jargon, and a choice between Devanagari and Roman script tested per voice |
| Hindi text renders wrong in thumbnails | Draw text with the browser engine (Remotion), not simple image libraries |
| Copyright (footage, music, logos) | Licensed sources only; logos used only for commentary |
| Mac asleep or offline at 6 AM | launchd wake schedule, a Telegram alert on failure, cloud server later |
| Cost overrun | Cost logged per run, monthly total in `curr.md`, alerts near the budget |
| SEBI and finance-influencer rules | Explain, never advise; no stock calls |
| Option C depends on the employer's Claude account (access, limits, content ownership) | One-setting switch to A or B ([`claude-options.md`](claude-options.md)); token use logged so A's cost is always known; revisit before monetisation |

---

## 10. Open questions

1. ~~Budget currency~~: resolved, ₹.
2. ~~Which Claude account does the fact-checking and scripts?~~: resolved, option C. See [`claude-options.md`](claude-options.md).
3. ~~Channel name~~: resolved. **Simplified By Ravi**, handle **@SimplifiedByRavi**.
4. Final mascot name and look. The owner approves it in Phase 0.
