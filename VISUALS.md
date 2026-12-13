# VISUALS: how a Short looks (design spec)

> **v1 spec, partly replaced (2026-12-13).** The v1 templates (`Short`, `ShortDuo`, `EndCard`) and the direction step were removed the same day; v2 renders with `StoryShort`. [`PLAN.md`](PLAN.md) v2 §3.4–3.5 now decides the look: every line acted out, a layout per scene, characters only when a scene needs them, varied openings and endings, map videos, English. **Still valid from this file:** the style 4 characters, no lip movement, the speaker pop, quiet music rules, headline cards drawn by us. **Replaced:** the fixed layout (§2) with both characters parked at the bottom, the hook always being Tinku over headline cards, and the fixed "Samjha? / Haan / subscribe" ending.

Status: **draft for your review** (2026-12-06). Decisions so far: logo 4 (spark R); end card kept; two characters **Tinku** (asks) & **Pinku** (explains), waist-up, stylised 3D (style 4), same age, different casual clothes; two voices; a random "samjha? / haan / subscribe" ending; visuals = code-made graphics + characters as the base, Antigravity illustrations for key scenes, stock as fallback, real photos later; very quiet background music. Character details: `assets/characters/GUIDE.md`.

## 1. The format: a two-character "Kyun hua?"

- **Tinku, the asker** (teal t-shirt, phone): an ordinary young guy who *lives* the news. He says the hook in first person ("…agle hi din **mera** home loan mehenga! Itni jaldi kaise?") while the real headline is on screen, and reacts while Pinku explains (confused, shocked, worried, relieved).
- **Pinku, the explainer** (marigold hoodie, glasses): the smart friend. Explains the "kyun" and lands the punchline.
- **Two voices:** Pinku = `anand_hi_news` (the current narrator), Tinku = `aditya_hi_conversational` (same price). Tinku speaks the hook plus 1–3 tiny interjections ("Matlab?", "Yeh toh bada jhatka hai!"), so it feels like a conversation, not a lecture.
- **The ending (automatic, random):** after the punchline, Pinku asks "Samjha?" (one of 35 lines), Tinku answers "Haan…" (one of 35), and one of them says the subscribe line (one of 35) over the end card. Bank: `assets/outro/lines.json`; lines used in the last 20 Shorts are skipped (`pipeline/stages/outro.py`).
- Humour comes from **situations and reactions**, never from appearance, caste, region, religion or gender.

## 2. Screen layout (1080×1920), built 2026-12-06 as `video/src/compositions/ShortDuo.tsx`

```
 y=110  [R✶] Simplified By Ravi                 ← top-left corner (no "KYUN HUA?" tag)
 y=220  ┌──────────────────────────────┐
        │ STAGE PANEL (1000×660)         │  headline cards / number / before→after /
        │                                │  cause→effect chain / ✓✗ checklist / keyword / stock clip
 y=880  │              [Source: RBI] ←── │  source label bottom-right of the panel (links in the description)
        └──────────────────────────────┘
 y=900   TINKU / PINKU name tag + captions (word by word)
 y=1095  Tinku (left)        Pinku (right)    waist-up, heads ~y1140–1400, faces out of the right 170 px
 y=1520  ░░░░ YouTube title/channel overlay (bodies only) ░░░░
```
- The **speaker** pops out: ~20% bigger than the listener (1.04× vs 0.86×, `SPEAKER_SCALE` in `ShortDuo.tsx`), full brightness, with a springy pop on each change of turn. He holds one still pose that suits his line (no lip movement: you found it too fast; `MOUTH_FLAP=on` would bring it back). The **listener** is dimmer and shows a reaction pose.
- A pose change pops; "shocked" shakes; everyone breathes and blinks (where a blink image exists).
- The ending lines keep the punchline's panel; the subscribe line plays over the end card (compact version), with both characters pointing up at it.

## 3. What goes on the stage (picked per scene)

| Stage type | When | Made with | Cost |
|---|---|---|---|
| **Headline cards** | **Only the hook scene (S1)**, while Tinku says the hook: proof the story is real | **2–3 real headlines**, ideally one English and one Hindi (not a hard rule), from the topic's news sources (`topic.json`) or the research sources. Exact headline text, publisher name as a text badge (no publisher logos) and time, popping in like phone notifications. Never invented or reworded. Gone after S1. | ₹0 (code) |
| **Animated graphics** | Numbers, comparisons, the "maan lijiye" maths | Code templates fed by verified numbers: before→after card, counter, bar/line chart, threshold meter, EMI calculator, calendar/timeline, A→B link, ✓/✗ checklist, icons | ₹0 (code) |
| **Illustration** | Setting a scene: a bank counter, a family reading a letter | Antigravity, in the same flat style as the characters, never photorealistic, checked by Claude before use | ₹0 (Gemini Pro quota) |
| **Stock** | Fallback when an illustration fails | Pixabay, Claude picks from 5 candidates by looking at them, AI-generated stock skipped | ₹0 |
| **Real photo** (later) | A real person or place is named | Wikimedia Commons / PIB with credit | ₹0 |

Rule: **no photorealistic AI images, ever** (so no AI label is needed).

## 4. Example storyboard: the RBI rate-hike script

| Scene | Speaker (pose) | Listener (pose) | Stage |
|---|---|---|---|
| S1 hook | Tinku (worried, phone): "RBI ne rate badhaya, agle hi din mera home loan mehenga! Itni jaldi kaise?" | Pinku (smiling, waiting) | 2–3 real headline cards pop in, e.g. Zee Business (Hindi) "घर-गाड़ी का सपना पड़ेगा महंगा! PNB समेत इन 6 सरकारी बैंकों ने महंगा किया लोन…" + Financial Express (English) "Rate hike won't hit growth…"; Tinku looks at them. Cards leave when S2 starts. |
| S2 | Explainer (explaining): mehngai 6% paar, repo aadha percent badha | Asker (confused) | Inflation meter crossing the 6% line; repo counter 5.5% → 6% |
| S3 | Explainer (presenting): "Asli wajah? 2019 ka RBI rule…" | Asker (thinking) | Illustration or A→B graphic: Repo 🔗 Home loan |
| S3b | Asker (confused): "Matlab mera loan seedha RBI se juda hai?" | Explainer (nodding) | Same graphic, link highlighted |
| S4 | Explainer (pointing): banks ne poora aadha percent badhaya | Asker (shocked) | Bank rate card: PNB 8.35% → 8.85% |
| S5 | Explainer (calculating): "Maan lijiye ₹50 lakh…" | Asker (shocked → sad, empty wallet) | EMI calculator: ₹40,280 → ₹41,822, **+₹1,542/mahina** |
| S6 | Explainer (finger up): "Twist yeh hai: reset date…" | Asker (thinking) | Calendar with quarter markers; "EMI ↑ ya saal ↑" split card |
| S7 | Explainer (thumbs up): fixed-rate car loan par asar nahi | Asker (relieved) | Car icon + ✓ "Fixed rate: koi badlav nahi" |
| S8 close | Pinku (punchline): "…aapka loan seedha repo se bandha hai." | Tinku (idea pose) | Summary: Repo ↑ → Loan ↑ (agle hi din) |
| O1 | Pinku (asking): "Samjha?" (random) | Tinku (thinking) | Same summary |
| O2 | Tinku (nodding): "Haan bhai, ekdum clear!" (random) | Pinku (smiling) | Same summary |
| O3 + end card | Pinku or Tinku: "Tabhi toh kehta hoon, subscribe aur follow kar lo!" (random) | | Both point at Subscribe, Tinku gives a thumbs up as it's tapped; logo, Instagram, X |

## 5. Animation (all in code, no AI)
Pop-in with a bounce; gentle breathing; blink every 3–4 s; mouth flap on the speaker, synced to the voice loudness; quick pose swaps on reactions (with a small "pop" sound); a shake on "shocked"; graphics animate in step with the words that mention them.

## 6. Sound
Background music **only to fill the gaps**: 10 calm Kevin MacLeod tracks (incompetech.com, CC BY 4.0) in `assets/music/`, listed with their credit lines in `assets/music/credits.json`. A different track from the previous Short is picked at random; the credit goes into the description automatically. Volume is very low (8.5% in gaps, 3.5% under speech, fades in and out); `MUSIC=off` in `.env` turns it off. Later: small pop/whoosh effects on reactions and graphics.

## 7. Build order
1. **Design lock:** ✅ style 4, names, looks, voices, ending. Pending: reference sheets → your approval (image quota).
2. **Character assets:** pose sets, waist-up (asker ~12, explainer ~14) + blink and mouth-open variants → background removal → consistency check → your approval.
3. **Template:** ✅ `ShortDuo` (layout above, character animation, headline cards, graphics v1: number, before→after, chain, checklist, keyword, stock; end card with characters; music). Preview on the RBI script sent 2026-12-06 with Tinku's real poses and a Pinku stand-in.
4. **Pipeline:** ✅ script `speaker` per scene, second voice, random ending, music, **direction step** (`pipeline/stages/direct.py`: Claude picks poses + stage per line, code checks every number and pose, rules as fallback), character cut-outs (`pipeline/tools/characters_prep.py`). Pending: illustrations with fallback; Claude's visual check.
5. **Test** on the RBI script → Telegram → your review.
