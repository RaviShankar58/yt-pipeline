# Mascot "Munshi ji": prompts for the Gemini app

Make the mascot in the **Gemini app** (image generation) on your **personal** Google account.
It has to be an **original** character: don't reference or imitate any existing cartoon, celebrity or brand mascot.

## Step 1: Character sheet (pick the final look)

Paste this prompt and generate. Repeat or ask for tweaks until you love one.

```
Design an ORIGINAL cartoon mascot for a Hindi YouTube channel called "Simplified By Ravi"
that explains business and money in simple language.

Character: "Munshi ji", a friendly, witty Indian accountant in his early 40s. Slightly round
build, warm brown skin, neat black hair with a side parting, a thick neat moustache, round
black-rimmed glasses, bright expressive eyes, a confident knowing smile.
Outfit: marigold-yellow kurta (#FCA311) under a deep navy Nehru jacket (#14213D), a pencil
tucked behind one ear. He carries a red cloth-bound bahi-khata ledger (#C1121F) tied with
a thread.

Style: clean flat 2D vector illustration, bold smooth outlines, simple cel shading, modern
and premium, like a character from a high-quality explainer video. Must NOT resemble any
existing cartoon character, celebrity or brand mascot.

Show a character turnaround sheet: front view, 3/4 view and side view, full body, neutral
standing pose. Plain flat white background. No text, no logos, no ground shadows.
```

Useful tweak prompts:
- "Same character, make him a bit younger / older / rounder / slimmer"
- "Same character, simpler shapes and thicker outlines so it reads well on a phone screen"
- "Same character, without the pencil"

**Save the chosen sheet** as `assets/mascot/raw/00_sheet.png`.

## Step 2: The 12 poses (+1 profile picture)

For each pose:
1. Start the message by **attaching your chosen character sheet** (00_sheet.png).
2. Paste the template below, replacing `{POSE}`.
3. Download the result, save it as `assets/mascot/raw/<file name>.png`.

```
Using the EXACT same character as in the attached image (same face, glasses, moustache,
outfit, colours, line style and proportions), draw him full body in this pose:
{POSE}
Plain flat white background. No text. Character centred, filling about 85% of the image
height. Square image, high resolution.
```

| File name | `{POSE}` |
|---|---|
| `01_namaste.png` | hands folded in namaste, warm smile, slight friendly bow |
| `02_point_left.png` | pointing with one hand towards the LEFT side of the image, looking that way, enthusiastic |
| `03_point_right.png` | pointing with one hand towards the RIGHT side of the image, looking that way, enthusiastic |
| `04_thinking.png` | one hand on his chin, eyes looking up, thoughtful, ledger under the other arm |
| `05_shocked.png` | eyes wide, mouth open, both hands raised near his cheeks, glasses slightly askew |
| `06_laughing.png` | laughing heartily, eyes closed, one hand on his belly |
| `07_calculating.png` | holding a calculator and typing on it, focused, ledger tucked under his arm |
| `08_magnifying.png` | holding a big magnifying glass up to one eye, sly knowing smile, as if discovering a secret |
| `09_thumbs_up.png` | confident thumbs up, winking |
| `10_confused.png` | shrugging with palms up, eyebrows raised, puzzled expression |
| `11_presenting.png` | gesturing with an open palm towards the RIGHT side of the image, as if presenting a chart |
| `12_facepalm.png` | one hand on his forehead, eyes closed, exasperated |
| `13_profile.png` | head and shoulders only, facing front, big friendly smile (for the channel profile picture) |

## Step 3: Tell Claude

When the files are in `assets/mascot/raw/`, Claude runs:

```
.venv/bin/python -m pipeline.tools.mascot_prep
```

This removes the white backgrounds, trims and resizes every pose to 2048 px tall
(`assets/mascot/poses/`), and makes a contact sheet so you can check they look consistent.
Any pose that doesn't match gets regenerated.
