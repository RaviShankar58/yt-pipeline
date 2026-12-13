"""Map toolkit v1: satellite base maps, crops, country shapes, places and 3D icons for map scenes.

    .venv/bin/python -m pipeline.tools.map_prep download   # fetch the free sources once (~45 MB) into assets/maps/raw/
    .venv/bin/python -m pipeline.tools.map_prep base       # write assets/maps/base_day.jpg and base_night.jpg
    .venv/bin/python -m pipeline.tools.map_prep demo       # build video/out/map_demo_public/ + props.json for MapDemo

Sources (all free):
    NASA Blue Marble Next Generation, topography + bathymetry, July 2004, 21600x10800   public domain
    NASA Black Marble 2016 night lights, 3 km, 13500x6750                               public domain
    Natural Earth admin-0 countries (50m, 10m) and populated places (50m)               public domain
    Microsoft Fluent Emoji 3D PNGs (fetched on demand by icon())                         MIT

Everything is drawn in Web Mercator (the shapes people know, good in a vertical frame). The NASA images are
equirectangular; both projections are cylindrical, so x is linear in longitude in both and only rows are remapped.
The world base is square: x = (lon + 180) / 360 * W, y = W/2 - ln(tan(pi/4 + lat/2)) * W / (2 pi), lat clipped
to +-85.0511 deg. video/src/map/geo.ts uses the same formulas.

Python helpers used by the pipeline (scene crafting):
    crop(style, west, south, east, north, px_per_deg)  -> {"src", "bounds", "path"}  hi-res Mercator crop
    country_features(["India", "PER", ...])             -> GeoJSON FeatureCollection (small, rounded)
    place("London") / place("Peru") / place("Paris, France") -> [lon, lat]
    icon("Thermometer")                                 -> Path to a Fluent 3D PNG in assets/icons/fluent/
    put_file(src, dest)                                 -> hard-link (or copy) an asset into a run folder

Run folder layout for MapScene (the run folder is Remotion's --public-dir; props paths are relative to it):
    maps/base_day.jpg, maps/base_night.jpg   world bases (only the styles used; "dark" uses base_day)
    maps/<crop>.jpg                          crops from crop() (its "src")
    geo/<name>.json                          country_features() output (or put the GeoJSON inline in props)
    icons/<name>.png                         icon() output
    chars/<pose>.png                         character poses for route travellers
Symlinks do NOT work in the public dir (Remotion serves 404 for them): use put_file (hard link, else copy).

Resolution: the 8192 px bases are 22.8 px per degree of longitude, crisp down to a span of ~50 deg in a
1080-wide frame. Closer views need a crop(): day up to 60 px/deg (crisp to span ~18), night up to
37.5 px/deg (span ~30). Known source quirk: Blue Marble has a seam at 80 N (different polar data).
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from pipeline.config import ASSETS_DIR, ROOT, VIDEO_DIR

Image.MAX_IMAGE_PIXELS = None  # the NASA masters are 233 Mpx

MAPS = ASSETS_DIR / "maps"
RAW = MAPS / "raw"
CROPS = MAPS / "crops"
ICONS = ASSETS_DIR / "icons" / "fluent"
MAX_LAT = 85.0511287798066  # Web Mercator limit (square world)
UA = {"User-Agent": "map-prep/1.0 (python urllib)"}

_NASA = "https://assets.science.nasa.gov/content/dam/science/esd/eo/images"
_NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson"
SOURCES = {
    # Blue Marble NG with topography and bathymetry, July (green land, little snow). Other months: swap 'july'/'200407'.
    "day": (f"{_NASA}/bmng/bmng-topography-bathymetry/july/world.topo.bathy.200407.3x21600x10800.jpg",
            "bmng_topo_bathy_200407_21600x10800.jpg"),
    "night": (f"{_NASA}/imagerecords/144000/144898/BlackMarble_2016_3km.jpg", "blackmarble_2016_3km.jpg"),
    "countries_50m": (f"{_NE}/ne_50m_admin_0_countries.geojson", "ne_50m_admin_0_countries.geojson"),
    "countries_10m": (f"{_NE}/ne_10m_admin_0_countries.geojson", "ne_10m_admin_0_countries.geojson"),
    "places_50m": (f"{_NE}/ne_50m_populated_places.geojson", "ne_50m_populated_places.geojson"),
}
BASE_WIDTH = 8192
CROP_MAX_SIDE = 4096


# --------------------------------------------------------------------------------------------- download

def _fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, length=1 << 20)
    tmp.rename(dest)


def download(force: bool = False) -> None:
    """Fetch every source once into assets/maps/raw/ (skips files already there)."""
    for key, (url, name) in SOURCES.items():
        dest = RAW / name
        if dest.exists() and not force:
            print(f"  have {name}")
            continue
        print(f"  fetching {key}: {url}")
        _fetch(url, dest)
        print(f"    -> {dest.relative_to(ROOT)} ({dest.stat().st_size / 1e6:.1f} MB)")


def raw_path(key: str) -> Path:
    p = RAW / SOURCES[key][1]
    if not p.exists():
        raise FileNotFoundError(f"{p} missing: run `python -m pipeline.tools.map_prep download` first")
    return p


# --------------------------------------------------------------------------------------------- projection

def merc_y(lat_deg):
    """Mercator y in radians-units (0 at the equator, +pi at MAX_LAT)."""
    lat = np.radians(np.clip(lat_deg, -MAX_LAT, MAX_LAT))
    return np.log(np.tan(np.pi / 4 + lat / 2))


def merc_lat(y):
    return np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2)


def _row_remap(src: np.ndarray, src_lat_top: float, src_lat_bottom: float,
               out_h: int, y_top: float, y_bottom: float) -> np.ndarray:
    """Resample rows of an equirectangular strip (rows evenly spaced in latitude between the outer edges
    src_lat_top..src_lat_bottom) into out_h Mercator rows spanning merc y_top..y_bottom (edges).

    Where an output row covers more than one source row it is the exact box average (via a running sum);
    where it covers less it is a linear interpolation. Works on float32, returns uint8."""
    h = src.shape[0]
    edges_y = y_top + (y_bottom - y_top) * np.arange(out_h + 1) / out_h      # output row edges (merc y)
    edges_src = (src_lat_top - merc_lat(edges_y)) / (src_lat_top - src_lat_bottom) * h  # in source-row units
    edges_src = np.clip(edges_src, 0, h)
    centres_y = (edges_y[:-1] + edges_y[1:]) / 2
    centres_src = (src_lat_top - merc_lat(centres_y)) / (src_lat_top - src_lat_bottom) * h - 0.5

    out = np.empty((out_h,) + src.shape[1:], np.uint8)
    span = edges_src[1:] - edges_src[:-1]
    # Process in row bands to keep memory bounded on the 21600-wide master.
    band = 512
    for o0 in range(0, out_h, band):
        o1 = min(out_h, o0 + band)
        s0 = max(0, int(math.floor(min(edges_src[o0], centres_src[o0]))) - 2)
        s1 = min(h, int(math.ceil(max(edges_src[o1], centres_src[o1 - 1] + 1))) + 2)
        chunk = src[s0:s1].astype(np.float32)
        # Box average via cumulative sum with a leading zero row: C[k] = sum of rows < k.
        cs = np.concatenate([np.zeros((1,) + chunk.shape[1:], np.float32), np.cumsum(chunk, axis=0)])

        def integral(pos):  # continuous integral of the piecewise-constant rows, pos in chunk-local units
            pos = np.clip(pos, 0, chunk.shape[0])
            k = np.floor(pos).astype(int)
            k = np.minimum(k, chunk.shape[0] - 1)
            frac = (pos - k)[:, None, None] if chunk.ndim == 3 else (pos - k)[:, None]
            return cs[k] + frac * chunk[k]

        e0 = edges_src[o0:o1] - s0
        e1 = edges_src[o0 + 1:o1 + 1] - s0
        sp = np.maximum(span[o0:o1], 1e-6)
        box = (integral(e1) - integral(e0)) / (sp[:, None, None] if chunk.ndim == 3 else sp[:, None])
        # Linear interpolation for magnified rows.
        c = np.clip(centres_src[o0:o1] - s0, 0, chunk.shape[0] - 1)
        k0 = np.floor(c).astype(int)
        k1 = np.minimum(k0 + 1, chunk.shape[0] - 1)
        t = (c - k0)[:, None, None] if chunk.ndim == 3 else (c - k0)[:, None]
        lin = chunk[k0] * (1 - t) + chunk[k1] * t
        use_box = (span[o0:o1] >= 1.0)
        use_box = use_box[:, None, None] if chunk.ndim == 3 else use_box[:, None]
        out[o0:o1] = np.clip(np.where(use_box, box, lin) + 0.5, 0, 255).astype(np.uint8)
    return out


@lru_cache(maxsize=2)
def _master(style: str) -> Image.Image:
    key = "day" if style in ("day", "dark") else "night"
    im = Image.open(raw_path(key))
    im.load()
    return im.convert("RGB")


# Water colour ramp for the day map (by luminance, deep -> shallow): BMNG's saturated navy/royal-blue oceans
# become a softer teal that reads well on phones; the bathymetry detail (carried by luminance) is kept.
_WATER_LUM = np.array([0.0, 0.08, 0.2, 0.35, 0.6], np.float32)
_WATER_RGB = np.array([[0.08, 0.25, 0.32], [0.11, 0.31, 0.38], [0.17, 0.43, 0.50], [0.30, 0.58, 0.64],
                       [0.58, 0.80, 0.82]], np.float32)


def _grade_band(a: np.ndarray, style: str) -> np.ndarray:
    if style == "day":
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        lum = 0.299 * R + 0.587 * G + 0.114 * B
        ice = np.clip((np.minimum(np.minimum(R, G), B) - 0.6) * 4, 0, 1)
        w = (np.clip((B - np.maximum(R, G * 0.85)) * 5, 0, 1) * (1 - ice))[..., None]  # water weight
        ramp = np.stack([np.interp(lum, _WATER_LUM, _WATER_RGB[:, i]) for i in range(3)], -1).astype(np.float32)
        water = ramp * 0.85 + a * 0.15
        m = a.mean(-1, keepdims=True)
        land = m + (a - m) * 0.9                                       # gentle desaturation
        warm = np.array([1.03, 1.0, 0.95], np.float32)
        land = land * (warm + (1 - warm) * ice[..., None])             # warm land, neutral ice
        land = np.clip(land, 0, 1) ** 0.88                             # a little brighter
        return land * (1 - w) + water * w
    if style == "night":
        # Black Marble land is indigo; push the dark areas a little cooler (bluer), keep warm city lights.
        lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
        lights = np.clip((lum - 0.22) * 4, 0, 1)
        cool = a * np.array([0.78, 0.95, 1.06], np.float32)
        return np.clip((cool * (1 - lights) + a * lights) * 1.08, 0, 1) ** 0.95
    return a


def _grade(arr: np.ndarray, style: str) -> np.ndarray:
    """Colour grade baked into the images (the component adds vignette and tint on top). Row bands bound memory."""
    out = np.empty_like(arr)
    for r0 in range(0, arr.shape[0], 1024):
        a = arr[r0:r0 + 1024].astype(np.float32) / 255.0
        out[r0:r0 + 1024] = np.clip(_grade_band(a, style) * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


def _mercator_region(style: str, west: float, south: float, east: float, north: float,
                     out_w: int) -> np.ndarray:
    """Web Mercator image of a lon/lat box at a given output width, from the master (columns wrap)."""
    im = _master(style)
    W, H = im.size
    north, south = min(north, MAX_LAT), max(south, -MAX_LAT)
    y_top, y_bot = float(merc_y(north)), float(merc_y(south))  # merc y of the top and bottom edges
    lon_rad = math.radians(east - west)
    out_h = max(1, round(out_w * (y_top - y_bot) / lon_rad))
    # Source rows needed (with a margin), as an equirectangular strip.
    r0 = max(0, int(math.floor((90 - north) / 180 * H)) - 2)
    r1 = min(H, int(math.ceil((90 - south) / 180 * H)) + 2)
    lat_top = 90 - r0 / H * 180
    lat_bot = 90 - r1 / H * 180
    # Source columns (wrapping across the antimeridian).
    c0 = (west + 180) / 360 * W
    c1 = (east + 180) / 360 * W
    i0, i1 = int(math.floor(c0)), int(math.ceil(c1))
    cols = np.arange(i0, i1) % W
    # Contiguous runs, so we crop with PIL instead of fancy-indexing the whole master.
    pieces, start = [], 0
    for k in range(1, len(cols) + 1):
        if k == len(cols) or cols[k] != cols[k - 1] + 1:
            pieces.append(np.asarray(im.crop((int(cols[start]), r0, int(cols[k - 1]) + 1, r1))))
            start = k
    strip = np.concatenate(pieces, axis=1) if len(pieces) > 1 else pieces[0]
    # Horizontal resample (exact sub-pixel window), then Mercator row remap.
    strip_im = Image.fromarray(strip)
    strip_im = strip_im.resize((out_w, strip.shape[0]), Image.Resampling.LANCZOS,
                               box=(c0 - i0, 0, c1 - i0, strip.shape[0]))
    return _row_remap(np.asarray(strip_im), lat_top, lat_bot, out_h, y_top, y_bot)


def base(width: int = BASE_WIDTH) -> None:
    """Write assets/maps/base_day.jpg and base_night.jpg: whole world, Web Mercator, width x width."""
    MAPS.mkdir(parents=True, exist_ok=True)
    for style in ("day", "night"):
        print(f"  base {style} ...", flush=True)
        arr = _mercator_region(style, -180, -MAX_LAT, 180, MAX_LAT, width)
        arr = _grade(arr, style)
        out = MAPS / f"base_{style}.jpg"
        Image.fromarray(arr).save(out, quality=90, optimize=True, progressive=True, subsampling=0)
        print(f"    -> {out.relative_to(ROOT)} {arr.shape[1]}x{arr.shape[0]} ({out.stat().st_size / 1e6:.1f} MB)")


WORLD_LAYER = {"bounds": [-180, -MAX_LAT, 180, MAX_LAT]}


def crop(style: str, west: float, south: float, east: float, north: float, px_per_deg: float = 60,
         out_dir: Path | None = None, prefix: str = "maps/") -> dict:
    """Hi-res Web Mercator crop of a lon/lat box, for close zooms (drawn on top of the world base).

    style: "day" (Blue Marble, max useful ~60 px/deg) or "night" (Black Marble, max useful ~37.5 px/deg).
    Boxes may cross the antimeridian: use east > 180 (e.g. 150..250) or west < -180.
    The long side is capped at CROP_MAX_SIDE px (px_per_deg is lowered to fit).
    Returns {"src": prefix + filename, "bounds": [w, s, e, n], "path": absolute path}; copy the file into the
    run folder at `src` (relative to the Remotion public dir)."""
    if east <= west:
        raise ValueError("east must be > west (use east > 180 to cross the antimeridian)")
    south, north = max(south, -MAX_LAT), min(north, MAX_LAT)
    lon_span = east - west
    out_w = lon_span * px_per_deg
    out_h = out_w * float(merc_y(north) - merc_y(south)) / math.radians(lon_span)
    k = min(1.0, CROP_MAX_SIDE / max(out_w, out_h))
    out_w = max(16, round(out_w * k))
    ppd = out_w / lon_span
    out_dir = Path(out_dir) if out_dir else CROPS
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"{style}_{west:g}_{south:g}_{east:g}_{north:g}_{ppd:.0f}.jpg".replace("-", "m")
    dest = out_dir / name
    if not dest.exists():
        arr = _grade(_mercator_region(style, west, south, east, north, out_w), "night" if style == "night" else "day")
        Image.fromarray(arr).save(dest, quality=90, optimize=True, subsampling=0)
    return {"src": prefix + name, "bounds": [west, south, east, north], "path": str(dest)}


# --------------------------------------------------------------------------------------------- vectors

@lru_cache(maxsize=4)
def _geojson(key: str) -> dict:
    return json.loads(raw_path(key).read_text(encoding="utf-8"))


def _country_keys(props: dict) -> set[str]:
    keys = set()
    for f in ("ISO_A3", "ADM0_A3", "ISO_A3_EH", "SOV_A3", "NAME", "NAME_LONG", "ADMIN", "NAME_EN", "FORMAL_EN", "NAME_SORT"):
        v = props.get(f)
        if isinstance(v, str) and v and v != "-99":
            keys.add(v.strip().lower())
    return keys


def _dp(points: np.ndarray, tol: float) -> np.ndarray:
    """Douglas-Peucker on one ring/line (iterative). Keeps first and last points."""
    n = len(points)
    if n < 5 or tol <= 0:
        return points
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        p, q = points[a], points[b]
        seg = points[a + 1:b]
        d = q - p
        L = math.hypot(*d)
        if L == 0:
            dist = np.hypot(*(seg - p).T)
        else:
            dist = np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / L
        i = int(np.argmax(dist))
        if dist[i] > tol:
            m = a + 1 + i
            keep[m] = True
            stack.append((a, m))
            stack.append((m, b))
    return points[keep]


def _simplify_geom(geom: dict, tol: float, digits: int) -> dict | None:
    def ring(r):
        pts = _dp(np.asarray(r, float), tol)
        if len(pts) < 4:
            return None
        pts = np.round(pts, digits)
        return pts.tolist()

    def poly(rings):
        out = []
        for i, r in enumerate(rings):
            s = ring(r)
            if s is None:
                if i == 0:
                    return None
                continue
            out.append(s)
        return out

    if geom["type"] == "Polygon":
        p = poly(geom["coordinates"])
        return {"type": "Polygon", "coordinates": p} if p else None
    if geom["type"] == "MultiPolygon":
        ps = [p for p in (poly(x) for x in geom["coordinates"]) if p]
        return {"type": "MultiPolygon", "coordinates": ps} if ps else None
    return geom


def country_features(names_or_iso3: list[str], resolution: str = "50m", simplify_tolerance: float | None = None,
                     digits: int = 3) -> dict:
    """GeoJSON FeatureCollection with just these countries (matched case-insensitively on ISO_A3, ADM0_A3,
    NAME, NAME_LONG, ADMIN...). simplify_tolerance in degrees (default 0.02 at 50m, 0.005 at 10m); coordinates
    rounded to `digits` decimals. Each feature keeps NAME, ISO_A3, ADM0_A3, LABEL_X, LABEL_Y.
    Raises KeyError for names it cannot find."""
    if resolution not in ("50m", "10m"):
        raise ValueError("resolution must be '50m' or '10m'")
    tol = simplify_tolerance if simplify_tolerance is not None else (0.02 if resolution == "50m" else 0.005)
    data = _geojson(f"countries_{resolution}")
    wanted = [n.strip().lower() for n in names_or_iso3]
    found: dict[str, dict] = {}
    for feat in data["features"]:
        keys = _country_keys(feat["properties"])
        for w in wanted:
            if w in keys and w not in found:
                # Prefer a direct NAME/ISO match over SOV_A3 (sovereign) matches like France for its territories.
                pr = feat["properties"]
                direct = w in {str(pr.get(f, "")).lower() for f in ("ISO_A3", "ADM0_A3", "NAME", "NAME_LONG", "ADMIN")}
                if direct:
                    found[w] = feat
    missing = [n for n, w in zip(names_or_iso3, wanted) if w not in found]
    if missing:
        raise KeyError(f"countries not found in Natural Earth {resolution}: {missing}")
    feats = []
    for w in wanted:
        f = found[w]
        g = _simplify_geom(f["geometry"], tol, digits)
        if g is None:
            continue
        pr = f["properties"]
        feats.append({"type": "Feature",
                      "properties": {k: pr.get(k) for k in ("NAME", "ISO_A3", "ADM0_A3", "LABEL_X", "LABEL_Y")},
                      "geometry": g})
    return {"type": "FeatureCollection", "features": feats}


def place(name: str) -> list[float]:
    """[lon, lat] for a country (its Natural Earth label point) or a city (largest population match).
    "City, Country" narrows a city to one country."""
    q = name.strip().lower()
    city, _, country = q.partition(",")
    city, country = city.strip(), country.strip()
    if not country:
        for feat in _geojson("countries_50m")["features"]:
            pr = feat["properties"]
            if q in _country_keys(pr) and pr.get("LABEL_X") is not None:
                return [round(pr["LABEL_X"], 4), round(pr["LABEL_Y"], 4)]
    best = None
    for feat in _geojson("places_50m")["features"]:
        pr = feat["properties"]
        names = {str(pr.get(k, "")).lower() for k in ("NAME", "NAMEASCII", "NAMEALT", "NAME_EN")}
        if city not in names:
            continue
        if country and country not in {str(pr.get(k, "")).lower() for k in ("ADM0NAME", "SOV0NAME", "ADM0_A3", "ISO_A2")}:
            continue
        pop = pr.get("POP_MAX") or 0
        if best is None or pop > best[0]:
            lon, lat = feat["geometry"]["coordinates"][:2]
            best = (pop, [round(lon, 4), round(lat, 4)])
    if best is None:
        raise KeyError(f"place not found: {name!r}")
    return best[1]


# --------------------------------------------------------------------------------------------- icons

_FLUENT_RAW = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets"
_FLUENT_API = "https://api.github.com/repos/microsoft/fluentui-emoji/contents/assets"


def icon(name: str) -> Path:
    """Download a Microsoft Fluent Emoji 3D PNG (MIT) by its repo folder name, e.g. "Thermometer",
    "Cloud with rain", "Sailboat", "Desktop computer". Cached in assets/icons/fluent/<snake>.png."""
    snake = name.strip().lower().replace(" ", "_").replace("-", "_")
    for ch in ":'’.,!&()":
        snake = snake.replace(ch, "")
    snake = "_".join(s for s in snake.split("_") if s)
    dest = ICONS / f"{snake}.png"
    if dest.exists():
        return dest
    folder = urllib.parse.quote(name.strip())
    candidates = [f"{_FLUENT_RAW}/{folder}/3D/{snake}_3d.png",
                  f"{_FLUENT_RAW}/{folder}/Default/3D/{snake}_3d_default.png"]
    for url in candidates:
        try:
            _fetch(url, dest)
            return dest
        except Exception:
            continue
    # Fall back to listing the folder (GitHub API, no key, 60 requests/hour).
    for sub in ("3D", "Default/3D"):
        try:
            req = urllib.request.Request(f"{_FLUENT_API}/{folder}/{sub}", headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                items = json.load(r)
            pngs = [i["download_url"] for i in items if i["name"].endswith(".png")]
            if pngs:
                _fetch(pngs[0], dest)
                return dest
        except Exception:
            continue
    raise KeyError(f"Fluent emoji not found: {name!r} (use the folder name from github.com/microsoft/fluentui-emoji/tree/main/assets)")


# --------------------------------------------------------------------------------------------- demo

DEMO_DIR = VIDEO_DIR / "out" / "map_demo_public"


def put_file(src: Path, dest: Path, link: bool = True) -> None:
    """Place an asset in a Remotion public dir (a run folder). Symlinks do NOT work there (Remotion's
    bundler serves 404 for them), so this hard-links (no extra disk, same volume) and falls back to a copy."""
    src, dest = Path(src), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() or dest.is_symlink():
        dest.unlink()
    if link:
        try:
            dest.hardlink_to(src.resolve())
            return
        except OSError:
            pass
    shutil.copy2(src, dest)



def demo(link: bool = True) -> Path:
    """Build video/out/map_demo_public/ (assets) and props.json for the MapDemo composition."""
    if not (MAPS / "base_day.jpg").exists() or not (MAPS / "base_night.jpg").exists():
        base()
    out = DEMO_DIR
    if out.exists():
        shutil.rmtree(out)  # generated folder: rebuild from scratch
    out.mkdir(parents=True)
    for style in ("day", "night"):
        put_file(MAPS / f"base_{style}.jpg", out / "maps" / f"base_{style}.jpg", link)

    def layer_crop(*args, **kw) -> dict:
        c = crop(*args, **kw)
        put_file(Path(c["path"]), out / c["src"], link)
        return {"src": c["src"], "bounds": c["bounds"]}

    def geo(name: str, countries: list[str], **kw) -> str:
        fc = country_features(countries, **kw)
        p = out / "geo" / f"{name}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(fc, separators=(",", ":")))
        return f"geo/{name}.json"

    def ico(name: str) -> str:
        p = icon(name)
        put_file(p, out / "icons" / p.name, link)
        return f"icons/{p.name}"

    char = ROOT / "assets/characters/ready/tinku/t11_thumbs_up.png"
    put_file(char, out / "chars" / "tinku_thumbs_up.png", link)

    world = {"src": "maps/base_day.jpg", "bounds": WORLD_LAYER["bounds"]}
    night_world = {"src": "maps/base_night.jpg", "bounds": WORLD_LAYER["bounds"]}
    fps = 30
    nyc, london = place("New York"), place("London")

    scenes = [
        {   # 1. whole world drifting/zooming toward the Pacific, big title
            "durationInFrames": int(3.6 * fps), "style": "day", "layers": [world],
            "camera": {"from": {"center": [-120, 18], "span": 190}, "to": {"center": [-160, 5], "span": 145},
                       "startAt": 0, "endAt": 3.6, "ease": "inOut"},
            "labels": [{"at": [-140, 28], "text": "Pacific Ocean", "kind": "sea", "appear": 0.6}],
            "title": {"text": "El Niño", "appear": 1.2, "color": "#ff5a36"},
        },
        {   # 2. Pacific: camera follows the trade winds east -> west, from Peru to the warm pool and Indonesia
            "durationInFrames": int(4.8 * fps), "style": "day", "layers": [world],
            "camera": {"from": {"center": [-112, -6], "span": 115}, "to": {"center": [-198, -4], "span": 120},
                       "startAt": 0.3, "endAt": 4.4, "ease": "inOut"},
            "regions": [{"id": "per", "geojson": geo("peru", ["Peru"]), "color": "#5ad1ff", "at": 0.3, "label": "Peru"},
                        {"id": "idn", "geojson": geo("indonesia", ["Indonesia"]), "color": "#ffb347", "at": 3.1,
                         "label": "Indonesia"}],
            "streaks": [{"from": [-78, 2], "to": [-215, -2], "widthKm": 1700, "count": 8, "color": "#ffffff",
                         "at": 0.5, "label": "Trade winds"}],
            "glows": [{"center": [-182, -1], "radiusKm": 1400, "stretch": 3.6, "color": "#ff5a2e", "at": 1.5,
                       "pulse": True}],
            "markers": [{"at": [-170, -9], "src": ico("Thermometer"), "sizePx": 160, "appear": 2.5, "caption": "+3°C"}],
        },
        {   # 3. New York -> London with Tinku travelling
            "durationInFrames": int(4.0 * fps), "style": "day", "layers": [world],
            "camera": {"from": {"center": [-44, 40], "span": 112}, "to": {"center": [-37, 45], "span": 100},
                       "startAt": 0, "endAt": 4.0, "ease": "inOut"},
            "routes": [{"points": [nyc, london], "color": "#FCA311", "style": "dashed", "at": 0.4, "duration": 2.8,
                        "traveller": {"src": "chars/tinku_thumbs_up.png", "heightPx": 300}}],
            "labels": [{"at": nyc, "text": "New York", "kind": "city", "appear": 0.2},
                       {"at": london, "text": "London", "kind": "city", "appear": 2.6, "place": "below"},
                       {"at": [-40, 35], "text": "Atlantic Ocean", "kind": "sea", "appear": 0.5}],
        },
        {   # 4. Night: zoom onto India
            "durationInFrames": int(3.6 * fps), "style": "night",
            "layers": [night_world, layer_crop("night", 55, -5, 105, 40, 37.5)],
            "camera": {"from": {"center": [80, 22], "span": 120}, "to": {"center": [79, 21], "span": 38},
                       "startAt": 0, "endAt": 3.0, "ease": "inOut"},
            "regions": [{"id": "ind", "geojson": geo("india", ["India"]), "color": "#7cc4ff", "at": 1.6,
                         "label": "India"}],
            "labels": [{"at": [66.5, 15], "text": "Arabian Sea", "kind": "sea", "appear": 2.0},
                       {"at": [89, 15], "text": "Bay of Bengal", "kind": "sea", "appear": 2.2}],
        },
    ]
    props = {"scenes": scenes}
    (out.parent / "map_demo_props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False))
    print(f"  demo public dir: {out}\n  props: {out.parent / 'map_demo_props.json'}")
    return out


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "download":
        download(force="--force" in argv)
    elif cmd == "base":
        base()
    elif cmd == "demo":
        demo(link="--copy" not in argv)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
