# Characters: Tinku & Pinku (how we create them, and the rules they follow)

The *format* (a recurring pair of characters carries the story) is inspired by channels like Storywise and Haze's Clips, but every design is **our own**. Never copy their characters, art style details, names or scenes.

## The cast (decided 2026-12-06)

| Character | Role in a Short | Personality | Look |
|---|---|---|---|
| **Tinku** (the asker, left) | Says the hook in first person ("…**mera** home loan mehenga!"), reacts while Pinku explains (confused, shocked, worried, relieved), answers "haan…" at the end | Curious, expressive, a bit dramatic | Indian, about 25, round friendly face, slightly chubby, messy black hair, big eyes, clean-shaven, **plain teal t-shirt** (#2A9D8F), smartphone in hand |
| **Pinku** (the explainer, right) | Explains the "kyun", does the "maan lijiye" maths, lands the punchline, asks "samjha?" | Smart friend over chai: calm, warm, a little cheeky | Indian, about 25 (same age as Tinku), slim, neat side-swept black hair, **rectangular black glasses**, light stubble, **marigold hoodie** (#FCA311) over a plain white t-shirt |

- **Voices (Sarvam bulbul:v4-flash):** Tinku = `aditya_hi_conversational`, Pinku = `anand_hi_news`. Set in `.env` (`SARVAM_SPEAKER_ASKER`, `SARVAM_SPEAKER`); names in `ASKER_NAME` / `EXPLAINER_NAME`.
- Humour comes from **situations and reactions**, never from appearance, caste, region, religion or gender.

## Style rules (every image, every time)
- **Stylised 3D animated-film look** (style 4): soft clay-like materials, rounded shapes, big expressive eyes, soft lighting. Clearly a cartoon, never realistic, so YouTube's AI label isn't needed. Reference: `explore/round3/style_ref.png`.
- **Waist-up** (cut at the waist), front-facing or 3/4, **plain white background**, no text, no logos on clothes, no speech bubbles.
- Big readable expressions. They must read at phone size.
- Same outfit and props every time. The outfit *is* the character.
- Never: real people's likeness (no politicians, CEOs, celebrities), brand logos, caricatures or stereotypes of any community, photorealism, a look that resembles an existing cartoon character or mascot.

Why style 4: creating the poses costs image quota once; after that every Short reuses the same PNGs, so per-video cost is ₹0 whatever the style.

## The pose and mood set

**Pinku (14):** `explaining` (open palm) · `point_left` (towards Tinku/stage) · `point_up` (at the stage) · `presenting` (palm towards a chart) · `thinking` (hand on chin) · `idea` (finger up) · `calculating` (calculator) · `surprised` · `laughing` · `shrug` · `thumbs_up` · `asking` ("samjha?", eyebrows up) · `waiting` (smiling, listening) · `explaining_mouth_open`

**Tinku (12):** `phone_worried` (looking at phone) · `asking` (hand raised, puzzled) · `confused` (scratching head) · `shocked` · `worried` · `sad` (empty wallet) · `thinking` · `mind_blown` · `relieved` · `nodding` (understood, "haan…") · `thumbs_up` · `shocked_mouth_open`

Plus one `blink` (eyes closed) version of each character's main listening pose, and for the end card: both `point_up` at the Subscribe button. **Mouth-open versions are not needed** (no lip movement, decided 2026-12-06).

## Steps

1. ✅ **Cast decided:** names, ages, outfits, style 4.
2. **Reference sheets:** made in the Gemini app from `explore/round3/duo.png` (prompt 1 of each character in `prompts.html`).
3. **Lock the reference:** the chosen sheet is saved as `assets/characters/<name>/00_sheet.png` and its exact description goes into `assets/characters/<name>/bible.md` (face, hair, outfit colours in hex, proportions, do/don't). Every later prompt repeats the bible word for word.
4. **Generate the poses:** one Antigravity call per pose, with the reference sheet in the working folder: "Use the character in 00_sheet.png as the exact reference… pose: {POSE}… waist-up, plain white background, no text". Raw files go to `assets/characters/<name>/raw/`.
5. **Prepare:** `python -m pipeline.tools.characters_prep` removes the background (rembg), puts every pose on the same 720×960 canvas (so swaps don't jump), writes `ready/<name>/` + `ready/manifest.json` and a contact sheet `ready/<name>_contact.jpg`. Missing poses fall back to the character's default; with no images at all, `standin/<name>.png` is used.
6. **Check consistency:** Claude looks at the contact sheet and lists poses that drift (face, outfit, colours); those get regenerated. Then **you approve** the set.
7. **Animate (in our video template, no AI):** pop-in with a bounce, gentle breathing, a blink every 3–4 s, mouth flap on the `_mouth_open` pose synced to the voice loudness, a small shake on `shocked`.
8. **Use in scripts:** each scene already has `speaker` (asker/explainer); it will also get the listener's reaction pose and a stage plan.

## Making the images: Gemini app (main route, from 2026-12-06)
You make them yourself in the **Gemini app** (gemini.google.com, Google AI Pro: about 100 Nano Banana Pro images a day, see [Google's limits page](https://support.google.com/gemini/answer/16275805)) with the copy-paste prompts in **[`prompts.html`](prompts.html)** (open it in the browser): one chat per character, `explore/round3/duo.png` attached, sheet first, then poses in the same chat; "mouth open" and "eyes closed" are edits of the pose just made, so they line up for animation. Save into `incoming/tinku/` and `incoming/pinku/` (renaming optional). Claude then removes backgrounds, lines up sizes, checks consistency and shows a contact sheet.
Backup routes: ChatGPT (good with reference images, few free images a day) or Antigravity CLI (below). Avoid tools whose free tier isn't licensed for commercial use (e.g. Krea, Kling).

## Image quota (Antigravity CLI)
Antigravity's image generation has its **own, small quota**: about 8–10 images per window, then `429 RESOURCE_EXHAUSTED … reset after ~3h45m` (seen 2026-12-06). Separately it sometimes answers `503 no capacity`; a retry a minute later usually works. So:
- The pose set (~30 images) is made over **3–4 quota windows**, a few poses at a time.
- Per-video illustrations must stay few (1–2 per Short) and always have a fallback (code graphics or stock).

## Placement in a Short
Both characters waist-up along the bottom of the safe area (heads ~y1150–1450): Tinku left, Pinku right, faces out of the right 170 px (YouTube buttons) and the bottom 400 px. The speaker is full colour and slightly bigger; the listener is a little smaller and shows a reaction pose. See VISUALS.md §2.

## Rights
Images made with Google's Gemini tools on your account can be used commercially under Google's generative AI terms. Keep the designs original so nobody else can claim them, and don't put real brands or real people in them.
