"""Turn raw mascot images (white background) into clean transparent poses.

    .venv/bin/python -m pipeline.tools.mascot_prep

raw:   assets/mascot/raw/NN_name.png   (from the Gemini app)
out:   assets/mascot/poses/NN_name.png (transparent, trimmed, 2048 px tall)
       assets/mascot/contact_sheet.png (all poses side by side, for a consistency check)

Background removal uses `rembg` (installed on first run; downloads a ~170 MB model once).
"""
from __future__ import annotations

import subprocess
import sys

from PIL import Image

from pipeline.config import ASSETS_DIR, ROOT

RAW = ASSETS_DIR / "mascot" / "raw"
OUT = ASSETS_DIR / "mascot" / "poses"
TARGET_H = 2048
PAD = 0.04


def ensure_rembg():
    try:
        import rembg  # noqa: F401
    except ImportError:
        print("Installing rembg (one time)...")
        subprocess.run([str(ROOT / ".venv/bin/pip"), "install", "-q", "rembg[cpu]"], check=True)
    import rembg
    return rembg


def keep_main_subject(cut: Image.Image) -> Image.Image:
    """Drop small detached bits (e.g. a corner watermark) and keep the largest shape."""
    try:
        import numpy as np
        from scipy import ndimage  # installed with rembg
    except ImportError:
        return cut
    arr = np.array(cut)
    mask = arr[:, :, 3] > 16
    labels, n = ndimage.label(mask)
    if n <= 1:
        return cut
    sizes = ndimage.sum(mask, labels, range(1, n + 1))
    biggest = sizes.max()
    keep = np.isin(labels, [i + 1 for i, s in enumerate(sizes) if s >= biggest * 0.02])
    arr[:, :, 3] = np.where(keep, arr[:, :, 3], 0)
    return Image.fromarray(arr)


def process(path, rembg, session) -> Image.Image:
    img = Image.open(path).convert("RGBA")
    cut = keep_main_subject(rembg.remove(img, session=session))
    bbox = cut.getbbox()
    if bbox:
        cut = cut.crop(bbox)
    w, h = cut.size
    pad = int(max(w, h) * PAD)
    canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    canvas.paste(cut, (pad, pad))
    scale = TARGET_H / canvas.height
    return canvas.resize((round(canvas.width * scale), TARGET_H), Image.LANCZOS)


def contact_sheet(images: list[tuple[str, Image.Image]]) -> Image.Image:
    thumb_h = 400
    thumbs = [(n, im.resize((round(im.width * thumb_h / im.height), thumb_h))) for n, im in images]
    cols = 5
    cell_w = max(t.width for _, t in thumbs) + 20
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell_w, rows * (thumb_h + 20)), (20, 33, 61, 255))  # brand ink
    for i, (_, t) in enumerate(thumbs):
        x = (i % cols) * cell_w + (cell_w - t.width) // 2
        y = (i // cols) * (thumb_h + 20) + 10
        sheet.alpha_composite(t, (x, y))
    return sheet


def main() -> None:
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    files = sorted(p for p in RAW.iterdir() if p.suffix.lower() in exts and not p.name.startswith("00_"))
    if not files:
        sys.exit(f"No pose images in {RAW}. See assets/mascot/PROMPTS.md")
    rembg = ensure_rembg()
    session = rembg.new_session("isnet-general-use")
    OUT.mkdir(parents=True, exist_ok=True)
    done = []
    for p in files:
        im = process(p, rembg, session)
        im.save(OUT / f"{p.stem}.png", optimize=True)
        done.append((p.stem, im))
        print(f"  ✓ {p.stem}.png  {im.width}x{im.height}")
    contact_sheet(done).save(ASSETS_DIR / "mascot" / "contact_sheet.png")
    print(f"Done: {len(done)} poses → {OUT}\nContact sheet → assets/mascot/contact_sheet.png")


if __name__ == "__main__":
    main()
