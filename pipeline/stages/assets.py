"""Assets: scenes.json (the shot plan in plain terms) -> story_props.json (exact render props) + the files in the run
folder (maps, highlight shapes, icons, character poses, music). Replaces v1's Visuals.

    python -m pipeline.stages.assets <run_id>

Places become coordinates and camera views (pipeline/tools/places.py); close map views get a sharp crop of the
satellite map (map_prep.crop); highlights become GeoJSON shapes; icons are fetched from Fluent Emoji (MIT) and cached;
poses come from the cast library. Every file goes into the run folder, which is Remotion's public dir (hard links,
not symlinks: Remotion can't serve symlinks). Anything that can't be resolved is dropped from its shot with a note in
assets.json, so one bad place never stops the video. -> story_props.json, assets.json, credits.json, music.json
"""
from __future__ import annotations

import argparse
import json
import re

from pipeline import config
from pipeline.common.runs import Run, open_run
from pipeline.stages import craft
from pipeline.tools import map_prep, places

FPS = 30
COLORS = {"warm": "#ff7a2f", "cool": "#3fa9f5", "red": "#ff3b3b", "green": "#2ecc71", "gold": "#fca311",
          "white": "#ffffff", "blue": "#3fa9f5", "orange": "#ff7a2f", "yellow": "#ffd23f"}
WORLD_SPAN_MAX = 190
SHARP_SPAN = {"day": 50, "night": 50, "dark": 50}  # below this span the 8192 base gets soft: add a crop
CROP_PX_PER_DEG = {"day": 60, "night": 37.5, "dark": 60}
# Closest zoom the imagery supports in a 1080-wide frame (crops are 60 px/deg by day, 37.5 at night; ~1.3x upscale
# is fine). Closer views would need Sentinel-2 2016 (not built yet).
MIN_SPAN = {"day": 14, "night": 20, "dark": 14}
TRAVEL_POSE = {"tinku": "t11_thumbs_up", "pinku": "p04_presenting"}


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")[:40] or "x"


def _color(c) -> str:
    c = str(c or "gold").strip().lower()
    return c if c.startswith("#") else COLORS.get(c, COLORS["gold"])


class Ctx:
    """What one run's asset building needs: the run, a log of what was dropped, credits."""

    def __init__(self, run: Run):
        self.run = run
        self.notes: list[str] = []
        self.credits: set[str] = set()
        self.cast = craft.cast()

    def put(self, src, rel: str) -> str:
        map_prep.put_file(src, self.run.path / rel)
        return rel

    def icon(self, name) -> str | None:
        real = craft.find_icon(name)
        if not real:
            self.notes.append(f"icon '{name}' not found: dropped")
            return None
        try:
            path = map_prep.icon(real)
        except Exception as e:  # noqa: BLE001
            self.notes.append(f"icon '{real}' download failed ({str(e)[:80]}): dropped")
            return None
        self.credits.add("3D icons: Microsoft Fluent Emoji (MIT licence)")
        return self.put(path, f"icons/{path.name}")

    def pose(self, who: str, pose: str | None = None) -> dict | None:
        poses = self.cast.get(who)
        if not poses:
            self.notes.append(f"character '{who}' not found: dropped")
            return None
        pid = pose if pose in poses else (TRAVEL_POSE.get(who) if TRAVEL_POSE.get(who) in poses else next(iter(poses)))
        if pose and pid != pose:
            self.notes.append(f"{who} has no pose '{pose}': used {pid}")
        out = {}
        for k in ("src", "blink"):
            if poses[pid].get(k):
                f = craft.CAST_DIR / poses[pid][k]
                out[k] = self.put(f, f"chars/{f.name}")
        return out

    def where(self, v) -> list[float] | None:
        try:
            return places.resolve(v)["lonlat"]
        except KeyError as e:
            self.notes.append(str(e) + ": dropped")
            return None


# ---------------------------------------------------------------------------------------------- map shots

def _view(v: dict | None, fallback: dict | None, ctx: Ctx, style: str = "day") -> dict | None:
    out = _view_raw(v, fallback, ctx)
    if out and out["span"] < MIN_SPAN[style]:
        out = {**out, "span": float(MIN_SPAN[style])}
    return out


def _view_raw(v: dict | None, fallback: dict | None, ctx: Ctx) -> dict | None:
    if not v:
        return fallback
    if v.get("center") and v.get("span"):
        return {"center": [float(v["center"][0]), float(v["center"][1])], "span": float(v["span"])}
    if v.get("place"):
        try:
            out = places.view(v["place"], v.get("zoom"))
        except KeyError as e:
            ctx.notes.append(f"camera: {e}")
            return fallback
        if v.get("span"):
            out["span"] = float(v["span"])
        return out
    return fallback


def _near(lon: float, centre: float) -> float:
    """The copy of a longitude nearest the camera (MapScene doesn't wrap longitudes)."""
    while lon - centre > 180:
        lon -= 360
    while lon - centre < -180:
        lon += 360
    return lon


def _crop_layer(style: str, view: dict, ctx: Ctx) -> dict | None:
    """A sharp crop around a close view (the visible box plus a margin for the drift and the move)."""
    span = view["span"]
    lon, lat = view["center"]
    half_w = span * 0.75
    half_h_merc = span * (1920 / 1080) * 0.75
    ym = places._merc(lat)
    import math
    s = math.degrees(math.atan(math.sinh(math.radians(ym - half_h_merc))))
    n = math.degrees(math.atan(math.sinh(math.radians(ym + half_h_merc))))
    west, east = lon - half_w, lon + half_w
    key = f"{style}_{west:.1f}_{s:.1f}_{east:.1f}_{n:.1f}"
    try:
        c = map_prep.crop("night" if style == "night" else "day", west, s, east, n, CROP_PX_PER_DEG[style],
                          prefix="maps/")
    except Exception as e:  # noqa: BLE001
        ctx.notes.append(f"crop {key} failed ({str(e)[:80]}): base map only")
        return None
    ctx.put(c["path"], c["src"])
    return {"src": c["src"], "bounds": c["bounds"]}


def build_map(spec: dict, dur: float, ctx: Ctx, prev_view: dict | None) -> tuple[dict, dict]:
    """A map shot's plan -> MapSceneProps (video/src/map/MapScene.tsx). Returns (props, the view it ends on)."""
    style = spec.get("style") if spec.get("style") in ("day", "night", "dark") else "day"
    cam = spec.get("camera") or {}
    v_from = _view(cam.get("from"), prev_view, ctx, style) or {"center": [15.0, 18.0], "span": WORLD_SPAN_MAX}
    v_to = _view(cam.get("to"), None, ctx, style)
    end_view = v_to or v_from
    base = "maps/base_night.jpg" if style == "night" else "maps/base_day.jpg"
    ctx.put(map_prep.MAPS / base.split("/")[1], base)
    layers = [{"src": base, "bounds": list(map_prep.WORLD_LAYER["bounds"])}]
    closest = min(v_from["span"], end_view["span"])
    if closest < SHARP_SPAN[style]:
        crop = _crop_layer(style, v_from if v_from["span"] <= end_view["span"] else end_view, ctx)
        if crop:
            layers.append(crop)
    ctx.credits.add("Satellite maps: NASA Blue Marble / Black Marble (public domain); borders: Natural Earth")
    centre = end_view["center"][0]

    def at(v):
        p = ctx.where(v)
        return [_near(p[0], centre), p[1]] if p else None

    camera = {"from": v_from}
    if v_to and v_to != v_from:
        camera.update({"to": {"center": [_near(v_to["center"][0], v_from["center"][0]), v_to["center"][1]],
                              "span": v_to["span"]},
                       "startAt": 0.15, "endAt": round(max(dur * 0.85, 0.8), 2), "ease": "inOut"})
    props: dict = {"durationInFrames": max(int(round(dur * FPS)), 1), "style": style, "layers": layers, "camera": camera}

    regions = []
    for k, h in enumerate(spec.get("highlight", [])):
        name = h.get("area") or h.get("country") or h.get("place")
        try:
            fc = places.region_feature(name)
        except KeyError as e:
            ctx.notes.append(f"highlight: {e}")
            continue
        rel = f"geo/{_slug(name)}.json"
        (ctx.run.path / "geo").mkdir(exist_ok=True)
        (ctx.run.path / rel).write_text(json.dumps(fc))
        regions.append({"id": _slug(name), "geojson": rel, "color": _color(h.get("color")), "at": round(0.15 + 0.12 * k, 2),
                        **({"label": fc["features"][0]["properties"].get("NAME", name)} if h.get("label") else {})})
    if regions:
        props["regions"] = regions

    glows = []
    for k, g in enumerate(spec.get("glows", [])):
        c = at(g.get("at"))
        if c:
            glows.append({"center": c, "radiusKm": float(g.get("radius_km") or 800), "color": _color(g.get("color")),
                          "at": 0.2 + 0.2 * k, "pulse": bool(g.get("pulse")), "stretch": float(g.get("stretch") or 1),
                          **({"label": g["label"]} if g.get("label") else {})})
    if glows:
        props["glows"] = glows

    routes = []
    for r in spec.get("routes", []):
        pts = [p for p in (at(v) for v in r.get("via", [])) if p]
        for i in range(1, len(pts)):  # keep the path continuous across the date line
            pts[i] = [_near(pts[i][0], pts[i - 1][0]), pts[i][1]]
        if len(pts) < 2:
            ctx.notes.append(f"route {r.get('via')}: fewer than 2 places resolved: dropped")
            continue
        route = {"points": pts, "color": _color(r.get("color") or "gold"),
                 "style": r.get("style") if r.get("style") in ("solid", "dashed", "arrow") else "dashed",
                 "at": 0.2, "duration": round(max(dur * 0.7, 0.8), 2)}
        if len(pts) > 2 or r.get("sea"):
            route["curve"] = 0
        tr = r.get("traveller")
        if tr in ("tinku", "pinku"):
            pose = ctx.pose(tr, r.get("pose"))
            if pose:
                route["traveller"] = {"src": pose["src"], "flip": pts[-1][0] < pts[0][0]}
        elif tr:
            src = ctx.icon(tr)
            if src:
                route["traveller"] = {"src": src, "heightPx": 170, "flip": pts[-1][0] < pts[0][0]}
        routes.append(route)
    if routes:
        props["routes"] = routes

    streaks = []
    for k, st in enumerate(spec.get("streaks", [])):
        a, b = at(st.get("from")), at(st.get("to"))
        if a and b:
            streaks.append({"from": a, "to": b, "color": _color(st.get("color") or "white"), "at": 0.3 + 0.2 * k,
                            **({"label": st["label"]} if st.get("label") else {})})
    if streaks:
        props["streaks"] = streaks

    labels = []
    for k, lb in enumerate(spec.get("labels", [])):
        c = at(lb.get("place"))
        if not c:
            continue
        text = lb.get("text") or (places.resolve(lb["place"])["name"] if isinstance(lb.get("place"), str) else "")
        if text:
            labels.append({"at": c, "text": text, "kind": lb.get("kind") if lb.get("kind") in ("country", "city", "sea") else "city",
                           "appear": 0.3 + 0.25 * k})
    if labels:
        props["labels"] = labels

    markers = []
    for k, m in enumerate(spec.get("markers", [])):
        c, src = at(m.get("place")), ctx.icon(m.get("icon")) if m.get("icon") else None
        if c and src:
            markers.append({"at": c, "src": src, "appear": round(0.3 + 0.3 * k, 2),
                            **({"caption": m["caption"]} if m.get("caption") else {})})
    if markers:
        props["markers"] = markers

    if spec.get("title"):
        props["title"] = {"text": spec["title"], "appear": 0.2}
    return props, camera.get("to") or v_from


# ---------------------------------------------------------------------------------------------- other shots

MOOD_SET = {"tense": "tense", "calm": "calm", "curious": "neutral", "hopeful": "happy", "dramatic": "night"}
SET_MOODS = {"neutral", "calm", "tense", "happy", "night", "money", "nature"}
ACTOR_SIZE = {"large": (0.62, 1.0), "medium": (0.48, 0.93), "small": (0.34, 0.86)}  # height, feet line (y)
SPEAKER_OF = {"asker": "tinku", "explainer": "pinku"}


def _set(spec_set, video_mood: str, ctx: Ctx) -> dict:
    spec_set = spec_set or {}
    if spec_set.get("image"):
        for ext in (".png", ".jpg"):
            f = craft.SETS_DIR / f"{spec_set['image']}{ext}"
            if f.exists():
                return {"kind": "image", "src": ctx.put(f, f"sets/{f.name}"), "darken": 0.15}
        ctx.notes.append(f"setting '{spec_set['image']}' not found: mood set used")
    mood = spec_set.get("mood")
    return {"kind": "stage", "mood": mood if mood in SET_MOODS else MOOD_SET.get(video_mood, "neutral")}


def _talk(who: str, start: float, end: float, words: list[dict], speakers: dict[str, str]) -> list[list[float]]:
    """Windows (s from the shot start) when this character's words are spoken during the shot."""
    out: list[list[float]] = []
    for w in words:
        if speakers.get(w["line"]) != who or w["end"] <= start or w["start"] >= end:
            continue
        a, b = max(w["start"], start) - start, min(w["end"], end) - start
        if out and a - out[-1][1] < 0.35:
            out[-1][1] = round(b, 2)
        else:
            out.append([round(a, 2), round(b, 2)])
    return out


def _icon_or_none(ctx: Ctx, name) -> str | None:
    return ctx.icon(name) if name else None


def build_other(sh: dict, dur: float, ctx: Ctx, video_mood: str, words: list[dict], speakers: dict[str, str],
                heads: dict[str, dict]) -> dict | None:
    """A non-map shot's plan -> the StoryShort shot props (video/src/story/types.ts). None = nothing usable."""
    t, sp = sh["type"], sh.get("spec") or {}
    if t == "character":
        actors = []
        for a in sp.get("actors", []):
            pose = ctx.pose(a.get("who", ""), a.get("pose"))
            if not pose:
                continue
            h, y = ACTOR_SIZE.get(a.get("size"), ACTOR_SIZE["large"])
            act = {"src": pose["src"], "x": float(a.get("x", 0.5)), "y": y, "height": h, "flip": bool(a.get("flip")),
                   "enter": a.get("enter") if a.get("enter") in ("left", "right", "pop", "rise", "none") else "rise",
                   "talk": _talk(a["who"], sh["start"], sh["end"], words, speakers)}
            if pose.get("blink"):
                act["blink"] = pose["blink"]
            if a.get("reaction"):
                ic = _icon_or_none(ctx, a["reaction"])
                if ic:
                    act["reaction"] = {"icon": ic, "at": round(min(dur * 0.4, 1.2), 2)}
            actors.append(act)
        props = []
        for k, pr in enumerate(sp.get("props", [])):
            ic = _icon_or_none(ctx, pr.get("icon"))
            if ic:
                props.append({"src": ic, "x": float(pr.get("x", 0.5)), "y": float(pr.get("y", 0.4)),
                              "size": float(pr.get("size", 0.2)), "at": round(0.15 + 0.2 * k, 2),
                              "anim": pr.get("anim") if pr.get("anim") in ("pop", "float", "drop", "shake", "slide-left", "slide-right") else "pop",
                              **({"label": pr["label"]} if pr.get("label") else {})})
        if not actors and not props:
            return None
        out = {"set": _set(sp.get("set"), video_mood, ctx), "actors": actors, "props": props}
        if sp.get("sign") and sp["sign"].get("text"):
            out["sign"] = {"text": sp["sign"]["text"], "x": float(sp["sign"].get("x", 0.5)), "y": float(sp["sign"].get("y", 0.18))}
        if sp.get("bubble") and sp["bubble"].get("text") and actors:
            out["bubble"] = {"actor": min(int(sp["bubble"].get("actor", 0)), len(actors) - 1), "text": sp["bubble"]["text"], "at": 0.3}
        return out
    if t == "counter":
        try:
            to = float(sp["to"])
        except (KeyError, TypeError, ValueError):
            ctx.notes.append(f"counter without a number: {sp}")
            return None
        out = {"to": to, "from": float(sp.get("from") or 0), "prefix": sp.get("prefix", ""), "suffix": sp.get("suffix", ""),
               "decimals": int(sp.get("decimals") or 0), "label": sp.get("label", ""), "color": _color(sp.get("color")),
               "set": _set(sp.get("set"), video_mood, ctx)}
        ic = _icon_or_none(ctx, sp.get("icon"))
        if ic:
            out["icon"] = ic
        return out
    if t == "versus":
        out = {"set": _set(sp.get("set"), video_mood, ctx)}
        for side in ("left", "right"):
            d = sp.get(side) or {}
            v = {"title": d.get("title", ""), **({"value": str(d["value"])} if d.get("value") not in (None, "") else {})}
            ic = _icon_or_none(ctx, d.get("icon"))
            if ic:
                v["icon"] = ic
            if d.get("color"):
                v["color"] = _color(d["color"])
            out[side] = v
        if sp.get("label"):
            out["label"] = sp["label"]
        return out
    if t == "icons":
        items = [{"icon": ic, "label": i.get("label", "")} for i in sp.get("items", [])
                 if (ic := _icon_or_none(ctx, i.get("icon")))]
        if not items:
            return None
        return {"items": items[:9], **({"title": sp["title"]} if sp.get("title") else {}),
                "set": _set(sp.get("set"), video_mood, ctx)}
    if t == "timeline":
        events = []
        for e in sp.get("events", [])[:6]:
            ev = {"year": str(e.get("year", "")), "text": e.get("text", "")}
            ic = _icon_or_none(ctx, e.get("icon"))
            if ic:
                ev["icon"] = ic
            events.append(ev)
        if len(events) < 2:
            return None
        return {"events": events, **({"focus": int(sp["focus"])} if isinstance(sp.get("focus"), int) else {}),
                "set": _set(sp.get("set"), video_mood, ctx)}
    if t == "title":
        if not sp.get("text"):
            return None
        out = {"text": sp["text"], "style": sp.get("style") if sp.get("style") in ("glow", "question", "stamp", "imagine") else "glow"}
        if sp.get("sub"):
            out["sub"] = sp["sub"]
        ic = _icon_or_none(ctx, sp.get("icon"))
        if ic:
            out["icon"] = ic
        if sp.get("set"):
            out["set"] = _set(sp.get("set"), video_mood, ctx)
        return out
    if t == "headlines":
        cards = [{"source": h["source"], "title": h["title"], **({"date": h["date"]} if h.get("date") else {})}
                 for c in sp.get("cards", []) if (h := heads.get(c.get("headline_id")))]
        if not cards:
            return None
        return {"cards": cards[:3], "set": _set(sp.get("set"), video_mood, ctx)}
    ctx.notes.append(f"unknown shot type '{t}': dropped")
    return None


def _fallback_title(sh: dict, words: list[dict]) -> dict:
    """When a shot can't be built: a glow title with the words spoken during it, so the picture never goes blank."""
    said = " ".join(w["text"] for w in words if sh["start"] - 0.05 <= w["start"] < sh["end"])
    return {"text": (said[:60] or "…").rstrip(",;"), "style": "glow"}


# ---------------------------------------------------------------------------------------------- main

def build(run: Run) -> dict:
    """Turn every shot of scenes.json into StoryShort props (frames, transitions, files in the run folder)."""
    plan = run.read_json("scenes.json")
    script = run.read_json("script.json")
    words = run.read_json("captions.json")["words"]
    speakers = {s["id"]: SPEAKER_OF.get(s.get("speaker"), "pinku") for s in script["scenes"]}
    heads = {h["id"]: h for h in plan.get("headlines", [])}
    ctx = Ctx(run)
    run.set_stage("assets", "running")
    shots, prev_view, prev_type = [], None, None
    for k, sh in enumerate(plan["shots"], 1):
        dur = sh["end"] - sh["start"]
        if sh["type"] == "map":
            props, prev_view = build_map(sh.get("spec") or {}, dur, ctx, prev_view)
            shot = {"type": "map", "props": props}
        else:
            props = build_other(sh, dur, ctx, plan.get("mood", "curious"), words, speakers, heads)
            shot = {"type": sh["type"], "props": props} if props else {"type": "title", "props": _fallback_title(sh, words)}
            if not props:
                ctx.notes.append(f"shot {k} ({sh['type']}) couldn't be built: a title card shows the words instead")
        start_f = int(round(sh["start"] * FPS))
        end_f = int(round(sh["end"] * FPS))
        trans = sh.get("transition") if sh.get("transition") in ("cut", "fade", "zoom", "whip", "slide") else "cut"
        if prev_type == "map" and shot["type"] == "map":
            trans = "cut"
        if shot["type"] == "map":
            shot["props"]["durationInFrames"] = max(end_f - start_f, 1)  # the camera timing follows the shot
        shots.append({"id": f"shot{k}", "from": start_f, "durationInFrames": max(end_f - start_f, 1),
                      "transition": trans, "shot": shot})
        prev_type = shot["type"]
    info = {"shots": shots, "notes": ctx.notes, "credits": sorted(ctx.credits)}
    run.write_json("assets.json", info)
    run.write_json("credits.json", sorted(ctx.credits))
    run.set_stage("assets", "done", shots=len(shots), notes=len(ctx.notes))
    print(f"  Assets: {len(shots)} shots, {len(ctx.notes)} note(s)" + "".join(f"\n    - {n}" for n in ctx.notes[:12]))
    return info


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    build(open_run(ap.parse_args().run_id))


if __name__ == "__main__":
    main()
