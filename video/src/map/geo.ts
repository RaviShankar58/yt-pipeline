// World pixel space and camera maths for map scenes. Keep in sync with pipeline/tools/map_prep.py.
//
// The whole Web Mercator world (lat clipped to +-85.0511) is a WORLD x WORLD square of "world units".
// x is linear in longitude and NOT wrapped: lon 200 is x > WORLD (the copy east of the antimeridian), so
// Pacific-centred views and routes across the antimeridian just use lon > 180 (or < -180).
import { Easing } from "remotion";
import { interpolateZoom } from "d3-interpolate";
import { geoMercator, geoPath } from "d3-geo";

export type LonLat = [number, number];
export type View = { center: LonLat; span: number };

export const WORLD = 8192;
export const MAX_LAT = 85.0511287798066;
const R = WORLD / (2 * Math.PI); // world units per radian
const KM_PER_DEG = 111.32;

export const lonToX = (lon: number) => ((lon + 180) / 360) * WORLD;
export const latToY = (lat: number) => {
  const phi = (Math.max(-MAX_LAT, Math.min(MAX_LAT, lat)) * Math.PI) / 180;
  return WORLD / 2 - Math.log(Math.tan(Math.PI / 4 + phi / 2)) * R;
};
export const yToLat = (y: number) => (Math.atan(Math.sinh((WORLD / 2 - y) / R)) * 180) / Math.PI;
export const project = (p: LonLat): [number, number] => [lonToX(p[0]), latToY(p[1])];

/** World units for a distance in km at a given latitude (Mercator stretches by 1/cos(lat)). */
export const kmToWorld = (km: number, lat: number) =>
  ((km / KM_PER_DEG) * (WORLD / 360)) / Math.max(0.05, Math.cos((lat * Math.PI) / 180));

/** d3 projection that maps the world onto [0, WORLD]^2 (same as lonToX/latToY for lon in [-180, 180]). */
export const worldProjection = geoMercator()
  .scale(R)
  .translate([WORLD / 2, WORLD / 2])
  .precision(0.5);
export const worldPath = geoPath(worldProjection).digits(1);

// ---------------------------------------------------------------------------------------------- camera

export type CameraSpec = {
  from: View;
  to?: View;
  startAt?: number;
  endAt?: number;
  ease?: "inOut" | "out" | "linear";
};

/** Camera state: world point at the frame centre and screen px per world unit. */
export type Cam = { cx: number; cy: number; k: number; W: number; H: number };

const EASE = {
  inOut: Easing.bezier(0.65, 0, 0.35, 1),
  out: Easing.bezier(0.16, 1, 0.3, 1),
  linear: (t: number) => t,
};

const spanToWidth = (span: number) => (span / 360) * WORLD;

/**
 * Camera at time t (s) for a W x H frame. from -> to uses van Wijk smooth zoom (d3.interpolateZoom), so long
 * moves zoom out a little and back in, and zooms feel even. A slow drift (2.5% push-in over the scene plus a
 * tiny pan) keeps static shots alive. The view is clamped to the map: it never shows beyond +-85 deg latitude.
 */
export function cameraAt(spec: CameraSpec, t: number, sceneSeconds: number, W: number, H: number): Cam {
  const a = spec.from;
  const p0: [number, number, number] = [lonToX(a.center[0]), latToY(a.center[1]), spanToWidth(a.span)];
  let p = p0;
  if (spec.to) {
    const b = spec.to;
    const p1: [number, number, number] = [lonToX(b.center[0]), latToY(b.center[1]), spanToWidth(b.span)];
    const s0 = spec.startAt ?? 0;
    const s1 = spec.endAt ?? sceneSeconds;
    const u = s1 > s0 ? Math.max(0, Math.min(1, (t - s0) / (s1 - s0))) : 1;
    const e = EASE[spec.ease ?? "inOut"](u);
    // .rho() exists in d3-interpolate 3 but is missing from @types/d3-interpolate.
    const zoom = (interpolateZoom as unknown as { rho: (r: number) => typeof interpolateZoom }).rho(1.2);
    const z = zoom(p0, p1);
    p = z(e) as [number, number, number];
  }
  // Drift: slow push-in and a small sideways pan over the whole scene.
  const d = sceneSeconds > 0 ? Math.max(0, Math.min(1, t / sceneSeconds)) : 0;
  const width = p[2] * (1 - 0.025 * d);
  const cx = p[0] + p[2] * 0.012 * d;
  let k = W / width;
  // Clamp: the frame may not show more than the whole map vertically.
  k = Math.max(k, H / WORLD);
  const halfH = H / (2 * k);
  const cy = Math.max(halfH, Math.min(WORLD - halfH, p[1]));
  return { cx, cy, k, W, H };
}

export const toScreen = (cam: Cam, x: number, y: number): [number, number] => [
  (x - cam.cx) * cam.k + cam.W / 2,
  (y - cam.cy) * cam.k + cam.H / 2,
];

/** Visible world x range of the camera. */
export const viewX = (cam: Cam): [number, number] => [cam.cx - cam.W / (2 * cam.k), cam.cx + cam.W / (2 * cam.k)];

/** Which world copies (-1, 0, +1 -> x offsets of -WORLD, 0, +WORLD) of a feature spanning [x0, x1] are visible. */
export function visibleCopies(cam: Cam, x0: number, x1: number, pad = 0): number[] {
  const [v0, v1] = viewX(cam);
  const out: number[] = [];
  for (const c of [-1, 0, 1]) {
    const o = c * WORLD;
    if (x1 + o >= v0 - pad && x0 + o <= v1 + pad) out.push(o);
  }
  return out;
}

/** World x shifted by whole worlds so it sits nearest the camera centre (for screen-space items). */
export const nearestCopyX = (cam: Cam, x: number) => x + Math.round((cam.cx - x) / WORLD) * WORLD;

export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const smooth = (a: number, b: number, v: number) => {
  const t = clamp01((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
