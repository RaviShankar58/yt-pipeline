"""Places: turn a place name from a scene plan into map coordinates, a camera view and a highlight shape.

    python -m pipeline.tools.places "Strait of Hormuz" "Kaliningrad" "Rotterdam" "Sahara"

resolve(name) looks in this order (case-insensitive, then a fuzzy match):
  1. sea waypoints and chokepoints below (hand-checked points IN the water, for sea routes);
  2. countries (Natural Earth 50m: label point and bounding box);
  3. provinces and regions (Natural Earth 10m admin-1: Kaliningrad, Crimea, Texas, Gujarat...);
  4. seas, gulfs and straits (Natural Earth 10m marine polygons);
  5. deserts, mountain ranges, peninsulas... (Natural Earth 10m geography regions);
  6. cities (Natural Earth 10m populated places; the biggest one when names repeat; "City, Country" narrows it).
Data: assets/maps/raw/ (python -m pipeline.tools.map_prep download, plus the 10m files fetched on first use).
"""
from __future__ import annotations

import json
import math
import sys
import urllib.request
from functools import lru_cache

from pipeline.tools import map_prep

RAW = map_prep.RAW
_NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson"
EXTRA = ["ne_10m_admin_1_states_provinces", "ne_10m_geography_marine_polys", "ne_10m_geography_regions_polys",
         "ne_10m_populated_places_simple"]

# Points in the water (lon, lat), for sea routes and labels. Routes list them in order, e.g.
# Shanghai -> Strait of Malacca -> Bab-el-Mandeb -> Suez Canal -> Strait of Gibraltar -> Rotterdam.
WAYPOINTS: dict[str, tuple[float, float]] = {
    "strait of hormuz": (56.45, 26.55), "strait of malacca": (100.4, 3.0), "singapore strait": (104.0, 1.2),
    "bab-el-mandeb": (43.35, 12.6), "bab el mandeb": (43.35, 12.6), "suez canal": (32.35, 30.6),
    "port said": (32.32, 31.35), "gulf of suez": (32.75, 29.4), "strait of gibraltar": (-5.6, 35.95),
    "panama canal": (-79.7, 9.1), "bosporus": (29.05, 41.1), "bosphorus": (29.05, 41.1), "dardanelles": (26.4, 40.2),
    "cape of good hope": (18.4, -34.9), "cape horn": (-67.3, -56.4), "taiwan strait": (119.6, 24.4),
    "english channel": (-1.8, 50.1), "strait of dover": (1.45, 51.0), "oresund": (12.7, 55.9),
    "kerch strait": (36.55, 45.3), "lombok strait": (115.75, -8.75), "sunda strait": (105.8, -6.0),
    "mozambique channel": (41.0, -18.0), "horn of africa": (52.5, 11.9), "south of sri lanka": (80.6, 5.3),
    "red sea": (38.3, 20.0), "gulf of aden": (48.0, 12.4), "arabian sea": (64.0, 15.0), "persian gulf": (51.5, 27.0),
    "gulf of oman": (58.6, 24.6), "bay of bengal": (88.0, 14.5), "south china sea": (114.0, 13.0),
    "east china sea": (126.0, 29.0), "sea of japan": (135.0, 40.0), "mediterranean sea": (18.0, 34.5),
    "black sea": (34.0, 43.3), "baltic sea": (19.5, 57.5), "north sea": (3.0, 56.0), "caribbean sea": (-75.0, 15.0),
    "gulf of mexico": (-90.0, 25.0), "atlantic ocean": (-35.0, 25.0), "north atlantic": (-35.0, 45.0),
    "south atlantic": (-15.0, -20.0), "pacific ocean": (-150.0, 10.0), "north pacific": (-160.0, 35.0),
    "south pacific": (-130.0, -20.0), "indian ocean": (80.0, -10.0), "southern ocean": (90.0, -60.0),
    "arctic ocean": (0.0, 82.0), "equatorial pacific": (-130.0, 0.0), "eastern pacific": (-100.0, 0.0),
    "western pacific": (150.0, 5.0), "equator": (0.0, 0.0),
}
# Longitude spans (degrees across the frame width) for each zoom word. A vertical frame shows ~1.8x as much
# north-south; the 8192 base is sharp down to ~50°, closer views get a hi-res crop (map_prep.crop).
ZOOMS = {"world": 190, "continent": 75, "region": 38, "country": None, "city": 9}
MIN_SPAN = 6
# Boxes people expect instead of the full extent (Alaska and the far east make these two views too wide)
BOX_OVERRIDES = {"United States of America": [-125.0, 24.0, -66.5, 49.5], "Russia": [27.0, 41.0, 140.0, 72.0]}


def _ensure(name: str):
    path = RAW / f"{name}.geojson"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{_NE}/{name}.geojson", path)
    return path


@lru_cache(maxsize=None)
def _load(name: str) -> list[dict]:
    if name in EXTRA:
        return json.loads(_ensure(name).read_text(encoding="utf-8"))["features"]
    return map_prep._geojson(name)["features"]


def _rings(geom: dict) -> list[list[list[float]]]:
    if not geom:
        return []
    if geom["type"] == "Polygon":
        return geom["coordinates"]
    if geom["type"] == "MultiPolygon":
        return [r for poly in geom["coordinates"] for r in poly]
    return []


def _bbox(geom: dict) -> list[float] | None:
    """Bounding box of the polygon parts that matter (parts far smaller than the biggest are ignored, so e.g.
    France's overseas islands don't stretch it)."""
    outer = []
    if geom and geom["type"] == "Polygon":
        outer = [geom["coordinates"][0]]
    elif geom and geom["type"] == "MultiPolygon":
        outer = [p[0] for p in geom["coordinates"]]
    if not outer:
        return None

    def area(r):
        return abs(sum(x0 * y1 - x1 * y0 for (x0, y0, *_), (x1, y1, *_) in zip(r, r[1:]))) / 2
    sizes = [area(r) for r in outer]
    big = max(sizes)
    main = outer[sizes.index(big)]
    mx0, mx1 = min(p[0] for p in main), max(p[0] for p in main)
    my0, my1 = min(p[1] for p in main), max(p[1] for p in main)

    def near(r):  # parts within ~15° of the main part (drops e.g. French Guiana from France, Hawaii from the US)
        cx, cy = sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
        return mx0 - 15 <= cx <= mx1 + 15 and my0 - 15 <= cy <= my1 + 15
    keep = [r for r, a in zip(outer, sizes) if a >= big * 0.2 or (a >= big * 0.02 and near(r))] or [main]
    xs = [p[0] for r in keep for p in r]
    ys = [p[1] for r in keep for p in r]
    return [min(xs), min(ys), max(xs), max(ys)]


def _centre(geom: dict) -> list[float] | None:
    b = _bbox(geom)
    return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2] if b else None


def _keys(props: dict, fields: tuple[str, ...]) -> set[str]:
    return {props[f].strip().lower() for f in fields if isinstance(props.get(f), str) and props[f].strip()}


def _candidates() -> list[dict]:
    """Every named place, as {name, kind, lonlat, bbox, keys, rank} (rank: lower = more important)."""
    out = []
    for k, (lon, lat) in WAYPOINTS.items():
        out.append({"name": k.title(), "kind": "sea", "lonlat": [lon, lat], "bbox": None, "keys": {k}, "rank": 0})
    for f in _load("countries_50m"):
        p = f["properties"]
        out.append({"name": p.get("NAME"), "kind": "country", "lonlat": [p.get("LABEL_X"), p.get("LABEL_Y")],
                    "bbox": _bbox(f["geometry"]), "keys": map_prep._country_keys(p), "rank": 1, "country": p.get("NAME")})
    for f in _load("ne_10m_admin_1_states_provinces"):
        p = f["properties"]
        keys = _keys(p, ("name", "name_en", "woe_name", "gn_name"))
        keys |= {f"{k}, {p.get('admin', '').lower()}" for k in list(keys)}
        out.append({"name": p.get("name"), "kind": "province", "lonlat": [p.get("longitude"), p.get("latitude")],
                    "bbox": _bbox(f["geometry"]), "keys": keys, "rank": 2, "country": p.get("admin"), "feature": f})
    for f in _load("ne_10m_geography_marine_polys"):
        p = f["properties"]
        out.append({"name": p.get("name_en") or p.get("name"), "kind": "sea", "lonlat": _centre(f["geometry"]),
                    "bbox": _bbox(f["geometry"]), "keys": _keys(p, ("name", "name_en")), "rank": 3 + p.get("scalerank", 0) / 10})
    for f in _load("ne_10m_geography_regions_polys"):
        p = f["properties"]
        out.append({"name": p.get("NAME_EN") or p.get("NAME"), "kind": "region", "lonlat": _centre(f["geometry"]),
                    "bbox": _bbox(f["geometry"]), "keys": _keys(p, ("NAME", "NAME_EN")), "rank": 3 + p.get("SCALERANK", 0) / 10})
    for f in _load("ne_10m_populated_places_simple"):
        p = f["properties"]
        keys = _keys(p, ("name", "nameascii", "namealt"))
        keys |= {f"{k}, {p.get('adm0name', '').lower()}" for k in list(keys)}
        out.append({"name": p.get("name"), "kind": "city", "lonlat": [p.get("longitude"), p.get("latitude")],
                    "bbox": None, "keys": keys, "country": p.get("adm0name"),
                    # big cities beat provinces of the same name ("New York"); small ones come after seas and regions
                    "rank": 1.8 if p.get("pop_max", 0) > 5e6 else 4 - min(p.get("pop_max", 0), 5e6) / 5e6})
    return [c for c in out if c["lonlat"] and None not in c["lonlat"]]


@lru_cache(maxsize=1)
def _index() -> tuple[dict[str, list[dict]], list[str]]:
    idx: dict[str, list[dict]] = {}
    for c in _candidates():
        for k in c["keys"]:
            idx.setdefault(k, []).append(c)
    return idx, list(idx)


def resolve(name) -> dict:
    """A place name (or [lon, lat]) -> {name, kind, lonlat, bbox}. Raises KeyError with suggestions."""
    if isinstance(name, (list, tuple)) and len(name) == 2:
        return {"name": "", "kind": "point", "lonlat": [float(name[0]), float(name[1])], "bbox": None}
    q = str(name).strip().lower()
    q = q[4:] if q.startswith("the ") else q
    idx, keys = _index()
    hits = idx.get(q)
    if not hits:  # "Kaliningrad Oblast", "Gujarat state", "Sindh province" -> the bare name
        import re
        bare = re.sub(r"\s+(oblast|province|state|region|krai|territory|governorate|prefecture|district)$", "", q)
        hits = idx.get(bare)
    if not hits:
        from rapidfuzz import process, fuzz
        best = process.extract(q, keys, scorer=fuzz.WRatio, limit=3)
        if best and best[0][1] >= 92:
            hits = idx[best[0][0]]
        else:
            raise KeyError(f"unknown place '{name}'" + (f" (closest: {', '.join(b[0] for b in best)})" if best else ""))
    c = min(hits, key=lambda h: h["rank"])
    out = {k: c.get(k) for k in ("name", "kind", "lonlat", "bbox", "country")}
    if c["kind"] == "country" and c["name"] in BOX_OVERRIDES:
        out["bbox"] = BOX_OVERRIDES[c["name"]]
    return out


def _merc(lat: float) -> float:
    lat = max(min(lat, 85.0), -85.0)
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def view(place, zoom: str | None = None, aspect: float = 1080 / 1920) -> dict:
    """Camera view {center, span} for a place. zoom: world | continent | region | country | city; default from
    the kind of place. For a box (country, province, sea), the span fits the whole box with a margin."""
    p = resolve(place)
    lon, lat = p["lonlat"]
    kind = p["kind"]
    zoom = zoom or {"country": "country", "province": "country", "city": "city", "point": "region"}.get(kind, "region")
    if zoom == "world":
        return {"center": [lon if abs(lon) > 60 else 15, 18], "span": ZOOMS["world"]}
    span = ZOOMS.get(zoom)
    if span is None or (zoom in ("country", "region") and p["bbox"]):
        if p["bbox"]:
            w, s, e, n = p["bbox"]
            lon, lat = (w + e) / 2, (s + n) / 2
            height_deg = _merc(n) - _merc(s)  # Mercator "degrees" north-south
            span = max((e - w) * 1.5, height_deg * aspect * 1.6, MIN_SPAN)
        else:
            span = ZOOMS["region"]
    # keep the place above the caption band: aim the centre a little south of it
    vis_h = span / aspect
    lat_c = lat - vis_h * 0.06 * (1 if span < 100 else 0)
    return {"center": [round(lon, 3), round(lat_c, 3)], "span": round(min(span, 200), 2)}


def region_feature(name: str, digits: int = 3) -> dict:
    """GeoJSON FeatureCollection to highlight a country or a province/region."""
    p = resolve(name)
    if p["kind"] == "country":
        return map_prep.country_features([p["name"]], digits=digits)
    for c in _index()[0].get(str(name).strip().lower(), []) + _index()[0].get((p["name"] or "").lower(), []):
        if c["kind"] == "province" and c.get("feature"):
            f = c["feature"]
            geom = map_prep._simplify_geom(f["geometry"], 0.01, digits)
            pr = f["properties"]
            return {"type": "FeatureCollection", "features": [{
                "type": "Feature", "geometry": geom,
                "properties": {"NAME": pr.get("name"), "LABEL_X": pr.get("longitude"), "LABEL_Y": pr.get("latitude")}}]}
    raise KeyError(f"'{name}' is a {p['kind']}, not a country or province: use a glow instead")


def main(argv: list[str]) -> int:
    for a in argv:
        try:
            p = resolve(a)
            print(f"{a!r:28} -> {p['kind']:8} {p['name']} {p['lonlat']} bbox={p['bbox'] and [round(x, 1) for x in p['bbox']]}"
                  f"  view={view(a)}")
        except KeyError as e:
            print(f"{a!r:28} -> {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
