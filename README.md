# Simplified By Ravi: automated YouTube pipeline

An AI pipeline that makes **Hindi/Hinglish business-explainer videos** for the YouTube channel
[**Simplified By Ravi** (@SimplifiedByRavi)](https://www.youtube.com/@SimplifiedByRavi) (to be renamed Planet Simplified, about 2026-12-20).

> *Har cheez ke peeche ka business, simple bhasha mein.*
> The business behind the things Indians use every day, and the news they see.

AI agents find the topic, research it, fact-check every claim, write the script, voice it, build the
visuals, render the video and upload it. **Nothing goes public until the owner approves it on Telegram.**

---

## Features

- **Daily news Shorts ("Kyun hua?")**: scans Indian business news, ranks the top 5 stories and asks on Telegram which one to make.
- **Fact-checked scripts**: every researched claim carries a source URL and a supporting quote, and code labels weak ones. Every fact the script states is checked by a fresh Gemini call with Google Search, and the final edit fixes or drops what fails.
- **Owner's playbook** (`playbook.md`): the owner's rules, examples and review notes, read before every video, so each video learns from the last.
- **Multi-model scriptwriting**: Claude drafts, Gemini critiques, Claude revises, then a final Claude editing pass. Code checks the numbers, the example math and the length.
- **Two-character format**: *Tinku* asks the question, *Pinku* explains it. Each character has its own Hindi voice, poses and reactions.
- **Code-rendered video**: [Remotion](https://www.remotion.dev/) templates (1080×1920) with headline cards, number panels, cause→effect chains, stock footage, captions, background music and an end card.
- **Human in the loop**: script approval and video approval on Telegram (✅ / ✏️ / ❌). A rejection with a note gets **one** automatic fix round, never more.
- **Resumable runs**: each video has its own run folder and every stage can be re-run by itself.
- **Switchable model backends**: Claude through Claude Code or the Anthropic API; Gemini through the Antigravity CLI or the Gemini API. Changing backend is one line in `.env`.
- **Low cost**: designed to stay within about ₹1,000–1,500 a month.

---

## How it works

```mermaid
flowchart LR
    A[Discover<br/>news scan + ranking] --> B[Research<br/>sources + claims]
    B --> C[Verify<br/>re-check every claim]
    C --> D[Script<br/>draft → critique → revise → edit]
    D --> E{Telegram<br/>script approval}
    E --> F[Voice<br/>Sarvam TTS]
    F --> G[Visuals<br/>Pixabay clips]
    G --> H[Direct<br/>poses + stage per line]
    H --> I[Render<br/>Remotion + FFmpeg]
    I --> J{Telegram<br/>video approval}
    J -- ✅ --> K[Upload + publish<br/>YouTube Data API]
    J -- ❌ + note --> L[One fix round] --> J
```

| # | Stage | Output |
|---|---|---|
| 1 | **Discover**: English and Hindi business feeds, YouTube search demand, Google Trends | `candidates.json` |
| 2 | **Research**: web search and page reading, primary sources preferred | `research.md`, `claims.json` |
| 3 | **Verify**: code labels each claim (quote found? Wikipedia? opinion? old?); the script's facts are checked by Gemini in step 4 | `claims.verified.json` |
| 4 | **Script**: Hinglish dialogue split into scenes, with title, description and tags | `script.json` |
| 5 | **Voice**: one clip per line, loudness-matched, timed pauses | `voice.wav` |
| 6 | **Visuals**: one relevant stock clip per scene, with fallbacks | `visuals/`, `visuals.json` |
| 7 | **Direct**: speaker pose, listener reaction and on-screen panel per line | `direction.json` |
| 8 | **Render**: Remotion composition | `render.mp4` |
| 9 | **Review**: sent to Telegram for approval | approve / reject |
| 10 | **Publish**: upload, metadata, hashtags, schedule or make public | live video |

---

## Tech stack

| Area | Tools |
|---|---|
| Pipeline | Python 3.13 |
| Research, critique | Gemini (Antigravity CLI `agy`, Gemini API fallback) |
| Fact-checking, scripts | Claude (Claude Code script mode or the Anthropic API) |
| Voice | Sarvam Bulbul (Hindi TTS) |
| Video | Remotion (React + TypeScript), FFmpeg |
| Stock media | Pixabay API |
| Review | Telegram Bot API |
| Publishing | YouTube Data API v3 (OAuth) |
| Page reading | trafilatura, feedparser, pypdf |
| Image prep | rembg, Pillow, OpenCV |

---

## Project structure

```
.
├── pipeline/
│   ├── lanes/          # end-to-end flows: shorts.py (daily Short), pack.py (research pack)
│   ├── stages/         # discover, research, verify, script, voices, voice, captions, craft, assets, render, check, fix, publish, outro
│   ├── common/         # LLM backends (claude.py, gemini.py), run folders, YouTube client, page fetching
│   ├── review/         # Telegram approval bot
│   ├── tools/          # asset prep: character cut-outs, maps, place lookup
│   ├── config.py       # settings loaded from .env
│   └── selftest.py     # checks for every external connection
├── prompts/            # every LLM prompt as a plain Markdown file, plus the style guide
├── video/              # Remotion project (StoryShort and its scenes, map toolkit, channel art, logos)
├── assets/             # brand, characters, music, outro lines
├── backlog/            # scored long-video topic ideas (made by `discover topics` when long videos start)
├── site/               # homepage + privacy policy (GitHub Pages, needed for Google OAuth)
├── PLAN.md             # product requirements
├── phases.md           # build plan, phase by phase
├── VISUALS.md          # look and layout of the videos
├── SETUP.md            # accounts, API keys and sign-in steps
└── .env.example        # every setting, with comments
```

Generated files (`runs/`, `video/out/`) and secrets (`.env`, `secrets/`) are git-ignored.

---

## Setup

**Requirements:** macOS, Python 3.13, Node.js, FFmpeg, and the
[Claude Code](https://claude.com/claude-code) and Antigravity CLIs signed in.

```bash
# 1. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Video renderer
cd video && npm install && cd ..

# 3. Settings
cp .env.example .env        # then fill in the keys (see SETUP.md)

# 4. Check every connection
python -m pipeline.selftest all
```

The accounts you need (YouTube Data API OAuth client, Telegram bot, Gemini, Pixabay, Sarvam) and why
each one is needed are covered step by step in [`SETUP.md`](SETUP.md).

---

## Usage

```bash
# Daily Short: scan news → pick on Telegram → research → script → video → approval → publish
python -m pipeline.lanes.shorts --daily

# Make a Short from the latest news scan's #1 story
python -m pipeline.lanes.shorts --news 1

# Resume a run where it stopped, or stop after one stage
python -m pipeline.lanes.shorts --run <run_id>
python -m pipeline.lanes.shorts --run <run_id> --until render

# News scan and long-video topic backlog
python -m pipeline.stages.discover news --ask
python -m pipeline.stages.discover topics --count 45

# Research pack only (research + fact-check → pack.md)
python -m pipeline.lanes.pack --topic "IPL ka paisa kahan se aata hai?" --kind long

# Preview the video templates
cd video && npm run studio
```

Each stage can also be run alone, for example `python -m pipeline.stages.verify <run_id> --second-opinion`.

---

## Content rules (enforced by the pipeline)

1. **Explain, never advise.** No buy, sell or hold advice on any stock or product.
2. **Every number and claim** maps to a source that has been re-checked. Unconfirmed claims are dropped.
3. **No accusations** of wrongdoing without several strong sources.
4. **No photorealistic AI images or video.** If that ever changes, YouTube's synthetic-content label is turned on.
5. Music and footage only from licensed or royalty-free libraries, credited where required.

---

## Roadmap

- [x] Setup: channel, YouTube API, Telegram bot, model backends
- [x] Shorts lane end to end (news → published Short)
- [ ] Word-level captions with Whisper
- [ ] Long videos (8–12 min, 16:9) with outlines and thumbnails
- [ ] Daily automation (launchd at 05:30 IST)
- [ ] Analytics feedback into topic ranking

---

## Credits

- Background music: Kevin MacLeod ([incompetech.com](https://incompetech.com)), licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Track credits are in `assets/music/credits.json`.
- Stock footage: [Pixabay](https://pixabay.com).
