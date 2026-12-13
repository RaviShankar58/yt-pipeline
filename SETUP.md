# SETUP: accounts and connections (Phase 0)

A record of every setup step: **what** was done, **where** (links), **why** it was needed, and its **status**.
If something breaks or needs redoing (new Mac, new account, expired login), start here.

**Rules that apply everywhere**
- Everything runs on the owner's **personal** accounts: the Google account that owns the channel, and a personal GitHub.
- Keys and tokens live only in `.env`, and the YouTube files in `secrets/`. Both are git-ignored; never paste them in chat.
  Edit `.env` in PyCharm, not TextEdit (TextEdit can insert "smart quotes" that break keys).
- Check any key with: `.venv/bin/python -m pipeline.selftest keys` (shows set/empty, never the values).

| Step | What | Status |
|---|---|---|
| A | YouTube channel | ✅ |
| B | Google Cloud + YouTube API (B1–B6) | ✅ (test upload OK) |
| C | Telegram review bot | ✅ tested |
| D | Free API keys (Gemini, Pixabay; Pexels skipped) | ✅ |
| E | Antigravity CLI (Gemini Pro) | ✅ tested |
| F | Mascot | ⏸ later (curr.md To-do) |
| G | YouTube API audit form | ✅ not needed (rule removed 2026-11-02) |

---

## A. YouTube channel ✅

- **What:** a Brand Account channel on the personal Google account, verified by phone.
  - Created as "Dhandha Simplified" (@SimplifiedDhandha) on 2026-12-05.
  - **Renamed on 2026-12-06 to "Simplified By Ravi" (@SimplifiedByRavi).**
- **Links:**
  - Channel: https://www.youtube.com/@SimplifiedByRavi
  - Create a channel: https://www.youtube.com/channel_switcher
  - Phone verification: https://www.youtube.com/verify
  - Studio: https://studio.youtube.com
- **Why:**
  - A *Brand Account* keeps the channel name separate from your personal name. You can add managers later and transfer it if ever needed.
  - *Phone verification* turns on custom thumbnails and videos longer than 15 minutes, which long videos need.

---

## B. Google Cloud project + YouTube API

The pipeline talks to YouTube through the **YouTube Data API**. To use it, Google needs a Cloud project
(the "app"), and you have to sign in to it once with the channel's account.

**Project:** `simplified-by-ravi-pipeline`
Dashboard: https://console.cloud.google.com/home/dashboard?project=simplified-by-ravi-pipeline

### B1. Create the project ✅
- **Link:** https://console.cloud.google.com/projectcreate
- **Settings:** name `simplified-by-ravi-pipeline`, location **No organisation**, no billing.
- **Why:** every Google API is used through a project. It holds the API switches, quota and sign-in settings.
  No billing means nothing in it can ever cost money.

### B2. Turn on the APIs ✅
- **Links:**
  - YouTube Data API v3: https://console.cloud.google.com/apis/library/youtube.googleapis.com
  - YouTube Analytics API: https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com
- **Why:**
  - The *Data API* is what uploads videos and sets titles, thumbnails, captions and privacy.
  - The *Analytics API* (read-only) lets the pipeline learn from click rate and watch time in Phase 5.
  - The default quota is 10,000 units a day, which is enough.

### B3. Consent screen (Google Auth Platform) ✅
- **Link:** https://console.cloud.google.com/auth/overview, then **Get started**
- **Settings:** App name, your Gmail as support email, Audience **External**, contact email, and accept the User Data Policy.
- **Why:** when the pipeline asks to manage your channel, Google shows a consent screen. This sets who is
  asking. *External* is the only option for personal Gmail accounts (*Internal* needs a company Workspace).

### B4. Homepage, privacy policy and publishing the app ✅
- **Why it came up:** Google won't move an External app to **In production** without a public homepage and
  privacy policy. And an app left in **Testing** has its sign-in **expire every 7 days**, which would break the daily pipeline.
- **B4a. Pages on GitHub Pages (free):**
  - Files are in `site/` (`index.html`, `privacy.html`, `logo-120.png`, `favicon.png`).
  - Repo: `https://github.com/<your-github-username>/simplified-by-ravi`, public.
    Pages is on under **Settings → Pages**, Branch **main**, **/ (root)**.
  - Live at `https://<your-github-username>.github.io/simplified-by-ravi/` and `…/privacy.html`.
  - The privacy policy describes exactly what the tool does: private, single-user, data stays on the Mac,
    nothing shared. It links the YouTube Terms of Service and Google Privacy Policy, as YouTube's API rules require.
  - ⚠️ **After the rename, re-upload `index.html` and `privacy.html`** (the channel link changed). On the repo,
    click **Add file → Upload files**, drag both in, then **Commit changes**.
- **B4b. Branding page:** https://console.cloud.google.com/auth/branding

  | Field | Value |
  |---|---|
  | App name | `Simplified By Ravi Pipeline` |
  | User support email / Developer contact | your Gmail |
  | App logo | **left empty on purpose**: uploading a logo forces Google's app verification |
  | Home page | `https://<your-github-username>.github.io/simplified-by-ravi/` |
  | Privacy policy | `https://<your-github-username>.github.io/simplified-by-ravi/privacy.html` |
  | Terms of Service | empty (optional) |
  | Authorised domains | `<your-github-username>.github.io` |

  - **Why "authorised domains":** Google only allows consent-screen links on domains listed there.
    `*.github.io` counts as your own domain.
- **B4c. Publish:** https://console.cloud.google.com/auth/audience, then **Publish app**, so it shows **In production**.
  - We don't need Google's app verification: only you use the app. You'll just see an "unverified app" warning when signing in.

### B5. Desktop sign-in client ✅
- **Link:** https://console.cloud.google.com/auth/clients, then **+ Create client**, type **Desktop app**, name `pipeline-mac`.
- **Saved as:** `secrets/client_secret.json`
- **Why:** this file identifies *our* app when it asks Google for permission. "Desktop app" is the right
  type for a program running on your Mac: sign-in happens in your browser and the result returns to the Mac.
- If it's ever lost: create a new client the same way and replace the file. Old sign-ins keep working.

### B6. Sign in once ✅ (2026-12-06: connected to Simplified By Ravi, test upload OK)
- **Run by Claude:** `.venv/bin/python -m pipeline.stages.publish --login`. This opens a browser tab:
  1. Choose your personal Google account.
  2. On *Choose an account or brand account*, pick **Simplified By Ravi**, not your personal channel.
  3. On *Google hasn't verified this app*, click **Advanced**, then **Go to Simplified By Ravi Pipeline (unsafe)**. This is normal for your own app.
  4. Tick **all** permission boxes, then **Continue**.
- **Saved as:** `secrets/youtube_token.json`. It refreshes itself, so you won't need to sign in again.
- **Then:** `.venv/bin/python -m pipeline.stages.publish --test` uploads a **private** 10-second video.
  Check it in Studio → Content, then delete it.
- **Why:** this is the one-time permission for the pipeline to upload to *your* channel. Choosing the Brand
  Account matters: otherwise videos would go to your personal channel.
- **Undo any time:** https://security.google.com/settings/security/permissions

---

## C. Telegram review bot ✅ (2026-12-06: test message delivered)

- **What:** bot **@simplified_by_ravi_bot**, created with https://t.me/BotFather (`/newbot`).
- **Saved as:** `TELEGRAM_BOT_TOKEN` in `.env`. `TELEGRAM_CHAT_ID` is filled in automatically by the test.
- **Still needed:** open https://t.me/simplified_by_ravi_bot, tap **Start** and send **hi**. Bots can't message
  you until you've messaged them first. Then Claude runs `python -m pipeline.selftest telegram`.
- **Why:** this is how you approve videos. Each finished video arrives on your phone with the preview,
  title and flagged facts, and ✅ Approve / ❌ Reject buttons. It's free and instant.
- **If the token leaks:** send `/revoke` to BotFather and put the new token in `.env`.

---

## D. Free API keys ✅

| Key (`.env`) | Where | Status | Why |
|---|---|---|---|
| `GEMINI_API_KEY` | https://aistudio.google.com/apikey (project `simplified-by-ravi-pipeline`) | ✅ tested | Free backup for Gemini tasks **without** web search, e.g. ranking headlines. Model `gemini-3.5-flash-lite` (2.5-flash is retired for new users). Its free tier has **no free Google Search quota**, so web-research backup is Claude (`GEMINI_SEARCH_FALLBACK=claude`). |
| `PIXABAY_API_KEY` | https://pixabay.com/api/docs/ (logged in) | ✅ tested | Free stock **images and videos** for B-roll. **One key works for both**: the docs page shows the same key under "Search Images" and "Search Videos". |
| `PEXELS_API_KEY` | https://www.pexels.com/api/ | ⛔ skipped | Pexels has **paused new API keys** (Dec 2026). Not needed: Pixabay covers stock footage. Try again later if we want more variety. |

- **Why free keys and no billing:** stock media and the backup model cost ₹0, which keeps us inside the ₹1,000–1,500 budget.
- We credit Pixabay in video descriptions.

---

## E. Antigravity CLI (your Gemini Pro subscription) ✅

- **Installed:** `agy` 1.5.25 (at `/opt/homebrew/bin/agy`), signed in with your personal Google account. You chose
  "trust folder" when asked. That's fine, because the pipeline runs it in an empty folder for each call.
- **Docs:** https://antigravity.google/docs/cli/install
- **Tested:** script mode with web search returned a sourced answer in about 23 seconds.
  - Models: `gemini-4-hydrogen-low/medium/high/xhigh` (run `agy models`).
  - Quota: a weekly limit plus a 5-hour limit. Check with `agy usage`; one research call didn't move it from 100%.
- **Why:** this is the **main research engine**: daily news scanning and topic research, with Google Search
  built in, at ₹0 on your existing subscription. Gemini researches and Claude fact-checks, so two different
  AI families cross-check each other.
- **Note for Phase 1:** source links come back as Google redirect URLs. The pipeline follows them to the real page
  (`resolve_redirect`) so the fact-checker can open and quote the original.

---

## F. Mascot ⏸ later

> **Replaced (2026-12-13)** by the cast of characters (`assets/characters/`, PLAN §3.5). The mascot files and `mascot_prep` were removed; they're in git history (commit 9a8ab04).

- **What:** "Munshi ji", an original illustrated character with 12 poses plus a profile picture, made in the Gemini app.
- **How:** follow `assets/mascot/PROMPTS.md`. Save files to `assets/mascot/raw/`, then Claude runs
  `python -m pipeline.tools.mascot_prep` (removes backgrounds, trims, resizes, makes a contact sheet).
- **Why:** a faceless channel still needs a recognisable "face". The mascot reacts between explanations
  (shocked, thinking, pointing) and appears on thumbnails, which builds brand recall. It also helps show the
  channel isn't generic mass-produced content.
- **Needed before:** Phase 3 (the Shorts template uses the poses). Tracked in the `curr.md` To-do.

---

## G. YouTube API audit form ✅ not needed (checked 2026-12-06)

- **What it was for:** from 28 July 2020, videos uploaded through the API by an **unaudited** project were locked to
  **private**. The audit (https://support.google.com/youtube/contact/yt_api_form) was how you lifted that lock.
- **What changed:** on **2 November 2026**, YouTube **removed that rule**. Videos uploaded by unverified projects can
  now be public or unlisted without an audit.
  - Revision history: https://developers.google.com/youtube/v3/revision_history (entry "November 2, 2026")
  - Audit guide: https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits says *"you don't need
    an audit to upload public or unlisted videos within your default quota."*
- **The form now** is only for asking for **more quota** than the default. We don't need more:

  | Default daily quota | Our heaviest day (1 Short + 1 long video) |
  |---|---|
  | 100 uploads (`videos.insert`, 1 unit each, its own bucket) | 2 uploads |
  | 10,000 units for everything else | ~1,100 units: `thumbnails.set` 50, `captions.insert` 400 ×2, `videos.update` 50 ×2, `playlistItems.insert` 50, `channels.list` / `videos.list` 1 each |

- **So:** approved videos will go public through the API. No manual step in Studio, and no screen recording or form.
- **One thing to keep in mind:** an upload that doesn't say its privacy now defaults to **public**. Our code always
  uploads as **private** first (`upload_private`) and only makes a video public after you approve it on Telegram.
- **If we ever need more quota** (for example a second channel, or many more uploads a day), fill in the form then.
  Claude drafts the answers.

---

## Bookmarks: keep an eye on everything

| What | Link | Check for |
|---|---|---|
| Channel | https://www.youtube.com/@SimplifiedByRavi | How it looks to viewers |
| YouTube Studio | https://studio.youtube.com | Videos, comments, analytics, warnings |
| YouTube API quota | https://console.cloud.google.com/apis/api/youtube.googleapis.com/quotas?project=simplified-by-ravi-pipeline | Daily units used (limit 10,000 + 100 uploads) |
| YouTube API traffic/errors | https://console.cloud.google.com/apis/api/youtube.googleapis.com/metrics?project=simplified-by-ravi-pipeline | Failed calls |
| Google sign-in app status | https://console.cloud.google.com/auth/overview?project=simplified-by-ravi-pipeline | Still "In production" |
| Apps with access to your Google account | https://myaccount.google.com/connections | "Simplified By Ravi Pipeline" listed; revoke here if ever needed |
| YouTube API rule changes | https://developers.google.com/youtube/v3/revision_history | New limits or rules (like the 2026-11-02 change) |
| Sarvam (voice) | https://dashboard.sarvam.ai | Credits left (₹100 free), usage, API key |
| Gemini free API | https://aistudio.google.com | API key and usage (free tier) |
| Gemini Pro via Antigravity CLI | run `agy usage` in Terminal | Weekly and 5-hour limits |
| Claude (option C, Claude Code) | run `/usage` inside Claude Code | Plan usage |
| Pixabay | https://pixabay.com/api/docs/ | API key (limit 100 requests a minute) |
| Telegram bot | https://t.me/simplified_by_ravi_bot · BotFather: https://t.me/BotFather | Review messages; `/revoke` if the token leaks |
| Homepage and privacy policy | your GitHub repo `simplified-by-ravi` (Settings → Pages) | Site still live |

**On the Mac:**
- `curr.md`: current status.
- `runs/`: one folder per video.
- `.venv/bin/python -m pipeline.common.costlog`: this month's cost. Add `--per-video` for the cost per Short.
- `.venv/bin/python -m pipeline.selftest all`: checks every connection.

---

## Where everything lives

| Thing | Location |
|---|---|
| All keys and settings | `.env` (template: `.env.example`) |
| YouTube app file and sign-in token | `secrets/client_secret.json`, `secrets/youtube_token.json` |
| Homepage and privacy policy (source) | `site/` (live on your GitHub Pages) |
| Logo and wordmark | `assets/brand/` |
| Characters (cast), prompts and poses | `assets/characters/` (see its `GUIDE.md`) |
| Connection tests | `.venv/bin/python -m pipeline.selftest keys \| claude \| gemini \| gemini_api \| telegram \| pixabay \| all` |
