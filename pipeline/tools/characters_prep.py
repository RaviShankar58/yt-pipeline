"""Character cut-outs for the video template.

    python -m pipeline.tools.characters_prep            # all characters
    python -m pipeline.tools.characters_prep tinku      # one character

Reads assets/characters/incoming/<name>/*.png (your Gemini images, named like t01_phone_worried.png,
t01_phone_worried_open.png, t12_listening_blink.png; 00_sheet and the _extra/_rejects folders are skipped),
removes the background (rembg), and lines every pose up so the face has the same size and position
(Gemini frames each picture a bit differently; the face is found with OpenCV, and a pose's _open/_blink
edits get exactly the same adjustment so they stay aligned). Small differences are left alone. Writes:

    assets/characters/ready/<name>/<pose>.png       (transparent, 720x960)
    assets/characters/ready/manifest.json           {name: {pose: {"src", "open", "blink"}}}
    assets/characters/ready/<name>_contact.jpg      contact sheet for the consistency check

Only new or changed images are processed again.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pipeline import config

BASE = config.ROOT / "assets" / "characters"
INCOMING = BASE / "incoming"
READY = BASE / "ready"
SIZE = (720, 960)  # 3:4, same as the Gemini portraits


def _face(path: Path) -> dict | None:
    """Largest face box, relative to the image: centre x, top y, width. None if not found or implausible."""
    import cv2

    im = cv2.imread(str(path))
    h, w = im.shape[:2]
    k = w / 600
    g = cv2.cvtColor(cv2.resize(im, (int(w / k), int(h / k))), cv2.COLOR_BGR2GRAY)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    found = casc.detectMultiScale(g, 1.08, 4, minSize=(50, 50))
    if len(found) == 0:
        return None
    x, y, fw, fh = max(found, key=lambda f: f[2] * f[3])
    box = {"cx": (x + fw / 2) * k / w, "top": y * k / h, "w": fw * k / w}
    return box if 0.15 < box["w"] < 0.6 and box["top"] < 0.4 else None


def _transforms(bases: list[Path]) -> dict[str, dict]:
    """Per base pose: scale and shift (relative units) that bring its face to the character's median face."""
    import statistics

    faces = {b.stem: _face(b) for b in bases}
    ok = [f for f in faces.values() if f]
    if not ok:
        return {b.stem: {"scale": 1.0, "dx": 0.0, "dy": 0.0} for b in bases}
    target = {k: statistics.median(f[k] for f in ok) for k in ("cx", "top", "w")}
    out = {}
    for stem, f in faces.items():
        if not f:
            out[stem] = {"scale": 1.0, "dx": 0.0, "dy": 0.0}
            continue
        scale = target["w"] / f["w"] if abs(f["w"] / target["w"] - 1) > 0.15 else 1.0
        # after scaling around the image centre, where does the face land?
        cx = 0.5 + (f["cx"] - 0.5) * scale
        top = 0.5 + (f["top"] - 0.5) * scale
        dx = target["cx"] - cx if abs(target["cx"] - cx) > 0.06 else 0.0
        dy = target["top"] - top if abs(target["top"] - top) > 0.05 or scale != 1.0 else 0.0
        out[stem] = {"scale": round(scale, 4), "dx": round(dx, 4), "dy": round(dy, 4)}
    return out


def _cut(src: Path, dst: Path, session, tf: dict) -> None:
    from PIL import Image
    from rembg import remove

    im = Image.open(src).convert("RGB")
    cut = remove(im, session=session, alpha_matting=True, alpha_matting_foreground_threshold=240,
                 alpha_matting_background_threshold=15)
    if abs(cut.width / cut.height - 0.75) >= 0.02:
        cut = _fit(cut, cut.width, int(cut.width / 0.75))
    if tf["scale"] != 1.0 or tf["dx"] or tf["dy"]:
        w, h = cut.size
        big = cut.resize((round(w * tf["scale"]), round(h * tf["scale"])), Image.LANCZOS)
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        x = round((w - big.width) / 2 + tf["dx"] * w)
        y = round((h - big.height) / 2 + tf["dy"] * h)
        canvas.alpha_composite(big, (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0)))
        if big.height + y < h:  # scaled down: extend the body to the bottom edge (it's cut at the waist anyway)
            strip = big.crop((0, big.height - 2, big.width, big.height)).resize((big.width, h - (big.height + y)))
            canvas.alpha_composite(strip, (max(x, 0), big.height + y), (max(-x, 0), 0))
        cut = canvas
    cut = cut.resize(SIZE, Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cut.save(dst, optimize=True)


def _fit(im, w: int, h: int):
    """Put an image of another shape on a 3:4 canvas, standing on the bottom edge."""
    from PIL import Image
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    canvas.alpha_composite(im, ((w - im.width) // 2, h - im.height))
    return canvas


def _contact(name: str, files: list[Path]) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    W, H, cols = 240, 320, 6
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * (H + 30)), (20, 33, 61))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, f in enumerate(files):
        im = Image.open(f)
        im.thumbnail((W, H))
        x, y = (i % cols) * W, (i // cols) * (H + 30)
        sheet.paste(im, (x, y), im)
        dr.text((x + 6, y + H + 4), f.stem, fill="white", font=font)
    out = READY / f"{name}_contact.jpg"
    sheet.save(out, quality=85)
    return out


def prep(names: list[str] | None = None) -> dict:
    from rembg import new_session

    session = new_session("u2net")
    manifest_path = READY / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for folder in sorted(p for p in INCOMING.iterdir() if p.is_dir()):
        name = folder.name
        if names and name not in names:
            continue
        srcs = [p for p in sorted(folder.glob("*.png")) if not p.stem.startswith(("00_", "Gemini_"))]
        bases = [p for p in srcs if not p.stem.endswith(("_open", "_blink"))]
        tfs = _transforms(bases)
        log_path = READY / name / "_prep.json"
        log = json.loads(log_path.read_text()) if log_path.exists() else {}
        done = 0
        for src in srcs:
            base = src.stem.removesuffix("_open").removesuffix("_blink")
            tf = tfs.get(base, {"scale": 1.0, "dx": 0.0, "dy": 0.0})
            dst = READY / name / src.name
            key = {"mtime": src.stat().st_mtime, **tf}
            if not dst.exists() or log.get(src.name) != key:
                _cut(src, dst, session, tf)
                log[src.name] = key
                done += 1
        for stale in (READY / name).glob("*.png"):  # renamed or rejected since last time
            if not (folder / stale.name).exists():
                stale.unlink()
                log.pop(stale.name, None)
        log_path.write_text(json.dumps(log, indent=1))
        moved = {k: v for k, v in tfs.items() if v["scale"] != 1.0 or v["dx"] or v["dy"]}
        if moved:
            print(f"{name}: re-framed " + ", ".join(f"{k} (x{v['scale']})" for k, v in moved.items()))
        poses: dict[str, dict] = {}
        files = sorted((READY / name).glob("*.png"))
        for f in files:
            stem = f.stem
            if stem.endswith("_open") or stem.endswith("_blink"):
                continue
            poses[stem] = {"src": f"{name}/{f.name}",
                           "open": f"{name}/{stem}_open.png" if (READY / name / f"{stem}_open.png").exists() else "",
                           "blink": f"{name}/{stem}_blink.png" if (READY / name / f"{stem}_blink.png").exists() else ""}
        manifest[name] = poses
        sheet = _contact(name, files) if files else None
        print(f"{name}: {len(poses)} poses ({done} new cut-outs)" + (f", contact sheet {sheet.relative_to(config.ROOT)}" if sheet else ""))
    READY.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=1))
    return manifest


if __name__ == "__main__":
    prep(sys.argv[1:] or None)
