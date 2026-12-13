/**
 * MapScene: one satellite-map scene (Web Mercator) with a moving camera and animated overlays.
 * Works at any frame size (1080x1920 Shorts, 1920x1080 long videos); sizes scale with min(width, height)/1080.
 *
 * How it is drawn
 *   - Everything lives in one "world pixel space": the Mercator world is a WORLD x WORLD (8192) square
 *     (see geo.ts). Image layers sit in a CSS-transformed div; map-attached vectors (regions, glows, streaks,
 *     routes) sit in one screen-sized SVG under the same camera transform (paths are memoised in world units);
 *     labels, icons, travellers and the title are HTML projected per frame, so they stay crisp at any zoom.
 *   - The world is drawn 3 times (x offsets -WORLD, 0, +WORLD): longitudes are NOT wrapped, so for a
 *     Pacific-centred view or a route across the antimeridian use lon > 180 (e.g. center [190, 0]) or < -180.
 *   - Times (at / appear / startAt / endAt / duration) are seconds from the scene start.
 *   - The bottom ~22% of a vertical frame is left for captions (drawn by the parent): labels and captions
 *     fade out as they reach it. Put important places above it with the camera.
 *   - Image layers must already be Web Mercator for their bounds (pipeline/tools/map_prep.py: base images
 *     maps/base_day.jpg, maps/base_night.jpg; crop() for hi-res boxes). Paths are relative to the Remotion
 *     public dir (the run folder) unless they are absolute URLs.
 *
 * Changes from the v1 spec (all additive, all optional):
 *   - style: also "dark" (history look: the day map desaturated, darkened and warmed).
 *   - camera: span is clamped so the frame never shows beyond the map vertically (a whole world in a
 *     1080x1920 frame is span ~202). A slow drift (2.5% push-in + tiny pan) runs over every scene.
 *   - regions[].geojson: a GeoJSON object OR a public-dir path to a .json file (fetched once).
 *     regions[].outline defaults to true. regions[].label is placed at Natural Earth's LABEL_X/LABEL_Y
 *     (when the GeoJSON is one country from map_prep.country_features) or the centroid.
 *   - glows[]: radiusKm = vertical radius; horizontal radius = radiusKm * stretch. + angle?: degrees
 *     (counter-clockwise tilt). label is drawn big and glowing in the glow's colour.
 *   - routes[]: + curve?: number (2-point routes bulge north by curve x length, default 0.18; 0 = straight;
 *     3+ points are joined by a smooth spline). traveller.heightPx default 280 at 1080 wide.
 *     traveller shows the character in a pop-out avatar badge in the route colour.
 *   - streaks[]: widthKm default 1200, count default 6, color default white.
 *   - labels[].color?: glow colour for the label. labels[].place?: "auto" | "left" | "right" | "above" | "below"
 *     (city labels: which side of the dot; auto = right, or left near the right edge).
 *   - labels whose anchor leaves the frame fade out; straight labels are nudged inside the frame edges.
 *   - markers[].sizePx default 150 (at 1080 wide).
 *   - title.color default "#ff5a36" (the glow colour; the text itself is white).
 *   - Overlap avoidance: title, marker icons (+ captions), travellers, region labels, labels and glow/streak
 *     labels never overlap. They are laid out greedily in that priority order (layout.ts); a lower item moves
 *     to the nearest free spot (below/above/right/left, up to ~1.5x its height). Layouts are solved every 0.2 s
 *     over the scene with hysteresis and eased between, so nothing jitters as the camera moves. A marker next
 *     to a label stands above its place (pin dot at the place) so the label can sit below it.
 */
import React, { useEffect, useId, useMemo, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Img, useCurrentFrame, useVideoConfig } from "remotion";
import { fonts } from "../brand";
import {
  cameraAt, CameraSpec, Cam, latToY, LonLat, lonToX, nearestCopyX, project, smooth, toScreen, View, WORLD,
} from "./geo";
import {
  CAPTION, CITY_DOT, CITY_GAP, LABEL_STYLE, LabelKind, MapLabel, Marker, onScreen, Title, titleMetrics,
  Traveller, travellerBox,
} from "./hud";
import { LayoutItem, Offsets, Rect, resolve, textWidth } from "./layout";
import {
  GlowBlob, RegionGeom, RegionShape, regionGeom, RouteGeom, RouteLine, routeAt, routeGeom, routeProgress,
  StreakGeom, Streaks, streakGeom,
} from "./overlays";
import { asset, sid, useJsonFiles } from "./util";

export type { LonLat, View };
export type MapStyle = "day" | "night" | "dark";
export type MapLayer = { src: string; bounds: [number, number, number, number] }; // [west, south, east, north]
export type MapRegion = { id: string; geojson: any; color: string; at?: number; outline?: boolean; label?: string };
export type MapGlow = {
  center: LonLat; radiusKm: number; color: string; at?: number; pulse?: boolean; label?: string; stretch?: number;
  angle?: number;
};
export type MapRoute = {
  points: LonLat[]; color?: string; style?: "solid" | "dashed" | "arrow"; at?: number; duration?: number;
  curve?: number; traveller?: { src: string; heightPx?: number; flip?: boolean };
};
export type MapStreak = {
  from: LonLat; to: LonLat; widthKm?: number; color?: string; count?: number; at?: number; label?: string;
};
export type MapLabelSpec = {
  at: LonLat; text: string; kind?: "country" | "city" | "sea" | "title"; appear?: number; color?: string;
  place?: "auto" | "left" | "right" | "above" | "below"; // city labels: side of the dot (auto = right unless near the edge)
};
export type MapMarker = { at: LonLat; src: string; sizePx?: number; appear?: number; caption?: string };

export type MapSceneProps = {
  durationInFrames: number;
  style: MapStyle;
  layers: MapLayer[]; // first = world base (bounds [-180,-85.0511,180,85.0511]); later = hi-res crops on top
  camera: CameraSpec; // { from: View; to?: View; startAt?; endAt?; ease?: "inOut" | "out" | "linear" }
  regions?: MapRegion[];
  glows?: MapGlow[];
  routes?: MapRoute[];
  streaks?: MapStreak[];
  labels?: MapLabelSpec[];
  markers?: MapMarker[];
  title?: { text: string; appear?: number; color?: string };
};

const BG: Record<MapStyle, string> = { day: "#123c4b", night: "#05070f", dark: "#121212" };

// ---------------------------------------------------------------------------------------------- base images

const BaseLayers: React.FC<{ layers: MapLayer[]; cam: Cam; style: MapStyle }> = ({ layers, cam, style }) => {
  const tx = cam.W / 2 - cam.cx * cam.k;
  const ty = cam.H / 2 - cam.cy * cam.k;
  const feather =
    "linear-gradient(to right, transparent 0, #000 3%, #000 97%, transparent 100%), " +
    "linear-gradient(to bottom, transparent 0, #000 3%, #000 97%, transparent 100%)";
  return (
    <div style={{
      position: "absolute", left: 0, top: 0, width: WORLD, height: WORLD, transformOrigin: "0 0",
      transform: `translate(${tx}px, ${ty}px) scale(${cam.k})`,
      filter: style === "dark" ? "grayscale(0.8) sepia(0.35) brightness(0.5) contrast(1.15)" : undefined,
    }}>
      {[-1, 0, 1].map((c) =>
        layers.map((l, j) => {
          const x0 = lonToX(l.bounds[0]) + c * WORLD;
          const x1 = lonToX(l.bounds[2]) + c * WORLD;
          const y0 = latToY(l.bounds[3]);
          const y1 = latToY(l.bounds[1]);
          return (
            <Img key={`${c}:${j}`} src={asset(l.src)} style={{
              position: "absolute", left: x0, top: y0, width: x1 - x0 + (j === 0 ? 2 : 0), height: y1 - y0,
              maxWidth: "none",
              ...(j > 0 ? { WebkitMaskImage: feather, WebkitMaskComposite: "source-in", maskImage: feather, maskComposite: "intersect" } : {}),
            }} />
          );
        }),
      )}
    </div>
  );
};

// ---------------------------------------------------------------------------------------------- grade

const Grade: React.FC<{ style: MapStyle }> = ({ style }) => {
  const vignette =
    style === "day"
      ? "radial-gradient(ellipse 80% 62% at 50% 44%, rgba(0,0,0,0) 52%, rgba(3,14,26,0.55) 100%)"
      : style === "night"
        ? "radial-gradient(ellipse 78% 60% at 50% 44%, rgba(0,0,0,0) 45%, rgba(0,2,10,0.75) 100%)"
        : "radial-gradient(ellipse 75% 58% at 50% 44%, rgba(0,0,0,0) 35%, rgba(8,4,0,0.85) 100%)";
  return (
    <>
      {style === "night" && (
        <AbsoluteFill style={{ background: "linear-gradient(180deg, #1d4fb8 0%, #123a8a 60%, #0a1f55 100%)", mixBlendMode: "soft-light", opacity: 0.55 }} />
      )}
      {style === "dark" && <AbsoluteFill style={{ background: "#7a4a1c", mixBlendMode: "soft-light", opacity: 0.35 }} />}
      <AbsoluteFill style={{ background: vignette }} />
      <AbsoluteFill style={{
        background: "linear-gradient(180deg, rgba(4,16,30,0.35) 0%, rgba(4,16,30,0) 16%, rgba(0,0,0,0) 72%, rgba(2,8,16,0.42) 100%)",
      }} />
    </>
  );
};

// ---------------------------------------------------------------------------------------------- overlap layout

const KEY = 0.2; // seconds between layout keyframes
const LEAD = 0.25; // an item takes part in the layout this long before it appears, so others make room in time

/** Free area for labels: inside the frame edges and above the caption band. */
const safeRect = (W: number, H: number, u: number): Rect => ({
  x0: 14 * u, y0: 14 * u, x1: W - 14 * u, y1: (H > W ? 0.78 : 0.82) * H - 4 * u,
});

type HudEnv = {
  props: MapSceneProps; regionGeoms: (RegionGeom | null)[]; streakGeoms: StreakGeom[]; routeGeoms: RouteGeom[];
  W: number; H: number; u: number; seconds: number; fontsReady: boolean;
};
type HudEntry = {
  item: LayoutItem;
  label?: { text: string; kind: LabelKind; appear: number; glow?: string; angle?: number };
  marker?: MapMarker;
  traveller?: MapRoute;
};

/** Waits for the web fonts so text can be measured with real metrics. */
function useFontsReady() {
  const [ready, setReady] = useState(() => typeof document === "undefined" || document.fonts?.status === "loaded");
  const [handle] = useState(() => (ready ? null : delayRender("map fonts")));
  useEffect(() => {
    if (handle === null) return;
    document.fonts.ready.then(() => {
      setReady(true);
      continueRender(handle);
    });
  }, [handle]);
  return ready;
}

const centred = (w: number, h: number): Rect => ({ x0: -w / 2, y0: -h / 2, x1: w / 2, y1: h / 2 });

/** Box of a label's text (rotated labels: the box around the rotated text). */
function labelRect(text: string, kind: LabelKind, u: number, ready: boolean, angle = 0): Rect {
  const st = LABEL_STYLE[kind];
  const px = st.size * u;
  const w = textWidth(text, fonts.heading, st.weight, px, { italic: st.italic, letterSpacing: st.ls, upper: st.upper, ready }) + 6 * u;
  const h = px * (st.upper ? 1.05 : 1.32); // mixed case: room for descenders and the glow
  if (!angle) return centred(w, h);
  const a = (angle * Math.PI) / 180;
  return centred(Math.abs(w * Math.cos(a)) + Math.abs(h * Math.sin(a)), Math.abs(w * Math.sin(a)) + Math.abs(h * Math.cos(a)));
}

/** Shift an offset so the box sits inside the frame horizontally (when it fits). */
function clampX(o: [number, number], r: Rect, ax: number, W: number, u: number): [number, number] {
  const m = 20 * u;
  const x0 = ax + o[0] + r.x0, x1 = ax + o[0] + r.x1;
  if (x1 - x0 > W - 2 * m) return o;
  if (x0 < m) return [o[0] + (m - x0), o[1]];
  if (x1 > W - m) return [o[0] - (x1 - (W - m)), o[1]];
  return o;
}

const dist = (x: number, y: number, r: Rect) =>
  Math.hypot(Math.max(r.x0 - x, 0, x - r.x1), Math.max(r.y0 - y, 0, y - r.y1));

/**
 * Every screen-space item at time t with its anchor, boxes and preferred offset. Priority: title (0) >
 * marker icons and travellers (1) > region labels (2) > labels (3) > glow and streak labels (4).
 * `forLayout`: include items about to appear (LEAD) and skip items whose place is off screen.
 */
function gatherHud(env: HudEnv, t: number, cam: Cam, forLayout: boolean): HudEntry[] {
  const { props, W, H, u, fontsReady: ready } = env;
  const out: HudEntry[] = [];
  const scr = (x: number, y: number) => toScreen(cam, nearestCopyX(cam, x), y);
  const at = (p: LonLat) => {
    const [x, y] = project(p);
    return scr(x, y);
  };
  const shown = (appear: number) => t >= appear - (forLayout ? LEAD : 0);
  const visible = (x: number, y: number) => !forLayout || onScreen(x, y, W, H) > 0.05;

  // Title (fixed).
  if (props.title && shown(props.title.appear ?? 0)) {
    const { size, y } = titleMetrics(props.title.text, W, H, u);
    const w = textWidth(props.title.text, fonts.heading, 800, size, { ready }) + 20 * u;
    out.push({ item: { key: "title", prio: 0, ax: W / 2, ay: y, rects: [centred(Math.min(w, W), size * 1.05)], pref: [0, 0], fixed: true } });
  }

  // Text labels first (markers need their default boxes to decide whether to stand above their place).
  const texts: HudEntry[] = [];
  const addText = (key: string, prio: number, ax: number, ay: number, text: string, kind: LabelKind, appear: number,
    glow?: string, angle = 0, place?: MapLabelSpec["place"]) => {
    if (!shown(appear) || !visible(ax, ay)) return;
    const r = labelRect(text, kind, u, ready, angle);
    const label = { text, kind, appear, glow, angle };
    if (kind === "city") {
      const w = r.x1 - r.x0, h = r.y1 - r.y0;
      const sides: Record<string, [number, number]> = {
        right: [CITY_GAP * u + w / 2, 0], left: [-(CITY_GAP * u + w / 2), 0],
        above: [0, -(CITY_GAP * u * 0.8 + h / 2)], below: [0, CITY_GAP * u * 0.8 + h / 2],
      };
      let side = place && place !== "auto" ? place : "right";
      if (!place || place === "auto") if (ax + sides.right[0] + w / 2 > W - 20 * u && ax > W * 0.45) side = "left";
      const pref = clampX(sides[side], r, ax, W, u);
      const alts = (["right", "left", "below", "above"] as const).filter((s) => s !== side).map((s) => clampX(sides[s], r, ax, W, u));
      const d = (CITY_DOT / 2 + 3) * u;
      // the dot is a fixed obstacle placed just before its text
      out.push({ item: { key: key + "d", prio: prio - 0.01, ax, ay, rects: [{ x0: -d, y0: -d, x1: d, y1: d }], pref: [0, 0], fixed: true } });
      texts.push({ item: { key, prio, ax, ay, rects: [r], pref, alts }, label });
      return;
    }
    const pref = Math.abs(angle) < 12 ? clampX([0, 0], r, ax, W, u) : ([0, 0] as [number, number]);
    texts.push({ item: { key, prio, ax, ay, rects: [r], pref }, label });
  };
  (props.regions ?? []).forEach((rg, i) => {
    const g = env.regionGeoms[i];
    if (!g || !rg.label) return;
    const [x, y] = scr(g.c[0], g.c[1]);
    addText(`rl${i}`, 2, x, y, rg.label, "country", (rg.at ?? 0) + 0.45, rg.color);
  });
  (props.labels ?? []).forEach((l, i) => {
    const [x, y] = at(l.at);
    addText(`l${i}`, 3, x, y, l.text, l.kind ?? "city", l.appear ?? 0, l.color, 0, l.place);
  });
  (props.glows ?? []).forEach((g, i) => {
    if (!g.label) return;
    const [x, y] = at(g.center);
    addText(`gl${i}`, 4, x, y, g.label, "title", (g.at ?? 0) + 0.5, g.color);
  });
  (props.streaks ?? []).forEach((s, i) => {
    if (!s.label) return;
    const a = streakLabelAnchor(env.streakGeoms[i], cam, W, u);
    if (a) addText(`sl${i}`, 4, a.x, a.y, s.label, "sea", (s.at ?? 0) + 0.6, undefined, a.angle);
  });

  // Marker icons (+ caption pill). A marker whose place is within ~1 label height of a label stands above
  // its place (icon bottom at the place), so the label can sit below it.
  (props.markers ?? []).forEach((m, i) => {
    const [x, y] = at(m.at);
    if (!shown(m.appear ?? 0) || !visible(x, y)) return;
    const size = (m.sizePx ?? 150) * u;
    const rects: Rect[] = [centred(size * 0.92, size * 0.92 + 12 * u)]; // icon incl. its bob
    if (m.caption) {
      const cw = textWidth(m.caption, fonts.heading, 800, CAPTION.size * u, { ready }) + 2 * (CAPTION.padX + CAPTION.border) * u;
      const ch = CAPTION.size * u * 1.2 + 2 * (CAPTION.padY + CAPTION.border) * u;
      rects.push({ x0: -cw / 2, y0: size * CAPTION.top, x1: cw / 2, y1: size * CAPTION.top + ch });
    }
    const near = texts.some((tx) => {
      const r = tx.item.rects[0];
      const lh = r.y1 - r.y0;
      return dist(x, y, { x0: tx.item.ax + tx.item.pref[0] + r.x0, y0: tx.item.ay + tx.item.pref[1] + r.y0,
        x1: tx.item.ax + tx.item.pref[0] + r.x1, y1: tx.item.ay + tx.item.pref[1] + r.y1 }) < lh * 1.2;
    });
    const pref: [number, number] = near ? [0, -size * 0.44] : [0, 0];
    // lifted icon: its pin dot stays at the place (relative to the lifted position it is size*0.44 lower)
    if (near) rects.push({ x0: -11 * u, y0: size * 0.44 - 11 * u, x1: 11 * u, y1: size * 0.44 + 11 * u });
    out.push({ item: { key: `m${i}`, prio: 1, ax: x, ay: y, rects, pref }, marker: m });
  });

  // Travellers (fixed: they belong on their route).
  (props.routes ?? []).forEach((r, i) => {
    if (!r.traveller || t < (r.at ?? 0)) return;
    const g = env.routeGeoms[i];
    const p = Math.max(0, routeProgress(r, t));
    const { head } = routeAt(g, p * g.L);
    const [x, y] = scr(head[0], head[1]);
    const box = travellerBox((r.traveller.heightPx ?? 280) * u);
    const rects: Rect[] = [box];
    if (forLayout) {
      // A moving traveller reserves its whole sweep around this keyframe (labels are interpolated between
      // keyframes, so they must clear every position it passes through meanwhile).
      for (const dt of [-KEY, -KEY / 2, KEY / 2, KEY]) {
        const q = Math.max(0, routeProgress(r, t + dt));
        const hq = routeAt(g, q * g.L).head;
        const [qx, qy] = scr(hq[0], hq[1]);
        rects.push({ x0: box.x0 + qx - x, y0: box.y0 + qy - y, x1: box.x1 + qx - x, y1: box.y1 + qy - y });
      }
    }
    out.push({ item: { key: `tr${i}`, prio: 1, ax: x, ay: y, rects, pref: [0, 0], fixed: true }, traveller: r });
  });

  return [...out, ...texts];
}

/** Streak label anchor: the middle of the on-screen part of the band's centre line, just above the band. */
function streakLabelAnchor(g: StreakGeom, cam: Cam, W: number, u: number) {
  const [ax, ay] = toScreen(cam, nearestCopyX(cam, g.x0), g.y0);
  const [bx, by] = toScreen(cam, nearestCopyX(cam, g.x0) + (g.x1 - g.x0), g.y1);
  const lo = 0.12 * W, hi = 0.88 * W;
  let u0 = 0, u1 = 1;
  if (Math.abs(bx - ax) > 1) {
    const ua = (lo - ax) / (bx - ax), ub = (hi - ax) / (bx - ax);
    u0 = Math.max(0, Math.min(ua, ub));
    u1 = Math.min(1, Math.max(ua, ub));
  }
  if (u1 <= u0) return null;
  const um = (u0 + u1) / 2;
  const x = ax + (bx - ax) * um, y = ay + (by - ay) * um;
  let a = g.angle;
  if (a > 90) a -= 180;
  if (a < -90) a += 180;
  const off = (g.band / 2) * cam.k + 34 * u;
  const rad = (a * Math.PI) / 180;
  return { x: x + Math.sin(rad) * off, y: y - Math.cos(rad) * off, angle: a };
}

// ---------------------------------------------------------------------------------------------- scene

export const MapScene: React.FC<MapSceneProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  const uid = "m" + sid(useId());
  const u = Math.min(W, H) / 1080;
  const seconds = props.durationInFrames / fps;
  const cam = cameraAt(props.camera, t, seconds, W, H);

  const regions = props.regions ?? [];
  const glows = props.glows ?? [];
  const streaks = props.streaks ?? [];
  const routes = props.routes ?? [];
  const files = useJsonFiles(regions.map((r) => r.geojson).filter((g): g is string => typeof g === "string"));
  const regionGeoms = useMemo(
    () => regions.map((r) => regionGeom(typeof r.geojson === "string" ? files[r.geojson] : r.geojson)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.regions, files],
  );
  const streakGeoms = useMemo(() => streaks.map((s, i) => streakGeom(s, 1234 + i * 97)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.streaks]);
  const routeGeoms = useMemo(() => routes.map((r) => routeGeom(r.points, r.curve ?? 0.18)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [props.routes]);

  const fontsReady = useFontsReady();
  const hudDeps = [props.labels, props.markers, props.regions, props.glows, props.streaks, props.routes, props.title,
    props.camera, regionGeoms, streakGeoms, routeGeoms, W, H, fps, seconds, fontsReady];
  const env: HudEnv = { props, regionGeoms, streakGeoms, routeGeoms, W, H, u, seconds, fontsReady };
  // Overlap layout at keyframes over the whole scene (sequential, with hysteresis), interpolated per frame.
  const layouts = useMemo(() => {
    const out: Offsets[] = [];
    let prev: Offsets | undefined;
    for (let k = 0; k * KEY <= seconds + KEY; k++) {
      const tk = k * KEY;
      const items = gatherHud(env, tk, cameraAt(props.camera, tk, seconds, W, H), true);
      prev = resolve(items.map((h) => h.item), safeRect(W, H, u), 14 * u, prev);
      out.push(prev);
    }
    return out;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, hudDeps);
  const hud = gatherHud(env, t, cam, false);
  const k0 = Math.min(layouts.length - 1, Math.floor(t / KEY));
  const k1 = Math.min(layouts.length - 1, k0 + 1);
  const f = smooth(0, 1, (t - k0 * KEY) / KEY);
  const off = (h: HudEntry): [number, number] => {
    const a = layouts[k0][h.item.key] ?? layouts[k1][h.item.key] ?? h.item.pref;
    const b = layouts[k1][h.item.key] ?? a;
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  };

  const camT = `matrix(${cam.k} 0 0 ${cam.k} ${W / 2 - cam.cx * cam.k} ${H / 2 - cam.cy * cam.k})`;

  return (
    <AbsoluteFill style={{ backgroundColor: BG[props.style], overflow: "hidden" }}>
      <BaseLayers layers={props.layers} cam={cam} style={props.style} />

      <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, overflow: "hidden" }}>
        <defs>
          <radialGradient id={`${uid}-reveal`}>
            <stop offset="0.72" stopColor="#fff" />
            <stop offset="1" stopColor="#000" />
          </radialGradient>
        </defs>
        <g transform={camT}>
          {glows.map((g, i) => <GlowBlob key={`g${i}`} uid={uid} i={i} glow={g} cam={cam} t={t} frame={frame} fps={fps} />)}
          {regions.map((r, i) => {
            const g = regionGeoms[i];
            return g ? (
              <RegionShape key={`r${i}`} uid={uid} id={`${i}-${r.id}`} geom={g} color={r.color} at={r.at ?? 0}
                outline={r.outline ?? true} cam={cam} t={t} night={props.style === "night"} />
            ) : null;
          })}
          {streaks.map((s, i) => <Streaks key={`s${i}`} uid={uid} i={i} s={s} g={streakGeoms[i]} cam={cam} t={t} />)}
          {routes.map((r, i) => <RouteLine key={`l${i}`} uid={uid} i={i} r={r} g={routeGeoms[i]} cam={cam} t={t} />)}
        </g>
      </svg>

      <Grade style={props.style} />

      {/* screen-space items, placed by the overlap layout (lowest priority drawn first) */}
      {[...hud].sort((p, q) => q.item.prio - p.item.prio).map((h) => {
        const [ox, oy] = off(h);
        const { ax, ay } = h.item;
        if (h.label) {
          const l = h.label;
          return <MapLabel key={h.item.key} ax={ax} ay={ay} ox={ox} oy={oy} text={l.text} kind={l.kind} t={t}
            appear={l.appear} u={u} W={W} H={H} glow={l.glow} angle={l.angle} />;
        }
        if (h.marker) {
          const m = h.marker;
          return <Marker key={h.item.key} ax={ax} ay={ay} ox={ox} oy={oy} src={m.src} size={(m.sizePx ?? 150) * u}
            caption={m.caption} t={t} frame={frame} fps={fps} appear={m.appear ?? 0} u={u} W={W} H={H} />;
        }
        if (h.traveller) {
          const r = h.traveller;
          const p = Math.max(0, routeProgress(r, t));
          return <Traveller key={h.item.key} x={ax} y={ay} src={r.traveller!.src} height={(r.traveller!.heightPx ?? 280) * u}
            flip={r.traveller!.flip} color={r.color ?? "#FCA311"} t={t} frame={frame} fps={fps} appear={r.at ?? 0}
            moving={p > 0 && p < 1 ? 1 : 0.25} u={u} />;
        }
        return null;
      })}

      {props.title && (
        <Title text={props.title.text} color={props.title.color ?? "#ff5a36"} t={t} frame={frame} fps={fps}
          appear={props.title.appear ?? 0} W={W} H={H} u={u} />
      )}
    </AbsoluteFill>
  );
};
